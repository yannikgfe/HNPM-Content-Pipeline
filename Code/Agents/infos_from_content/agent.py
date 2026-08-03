"""Infos-from-content agent: consolidates the information in a folder of documents.

Public entry point: `run(source_dir, output_dir=None) -> list[Path]`.

Four phases — extract, deduplicate, merge, render. Two of them call the model
once per unit of work; the other two do not call it at all. The number of calls
follows from the data, never from a model decision, so this is a map/reduce and
not an agentic loop. See doc.md.
"""

from __future__ import annotations

import argparse
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from Code.core import artifacts, base, client, cli, embeddings, parsing, prompts, schemas
from Code.core import settings as core_settings

from . import settings

log = logging.getLogger("hnpm.infos_from_content")

NAME = "infos_from_content"
SUMMARY = "Consolidate the information in a folder of source documents into one Markdown list."
IO = base.IOSpec(
    input_formats=settings.SUPPORTED_FORMATS,
    max_input_bytes=settings.MAX_DOCUMENT_BYTES,
    input_kind="directory",
    max_input_documents=settings.MAX_DOCUMENTS,
    output_kind="directory",
    outputs=(
        f"{settings.INFOS_DIR_NAME}/<stem>.json",
        settings.CLUSTERS_NAME,
        settings.MERGED_NAME,
        settings.RESULT_NAME,
    ),
)


def run(source_dir: str | Path, output_dir: str | Path | None = None) -> list[Path]:
    """Consolidate every document in `source_dir` into one Markdown list.

    Returns the paths of everything written, the result last.
    """
    source = artifacts.resolve(source_dir)
    documents = artifacts.validate_input_dir(
        source,
        formats=settings.SUPPORTED_FORMATS,
        max_documents=settings.MAX_DOCUMENTS,
        max_bytes=settings.MAX_DOCUMENT_BYTES,
        label="Source directory",
    )

    out_dir = (
        artifacts.resolve(output_dir)
        if output_dir is not None
        else default_output_dir(source)
    )

    written: list[Path] = []
    calls: list[client.ModelResponse] = []

    # --- Phase 1: extract ------------------------------------------------
    infos: list[dict] = []
    for document, (extracted, response) in zip(documents, _extract_all(documents)):
        calls.append(response)
        items = [
            {
                "id": f"{document.stem}#{index:03d}",
                "text": info["text"],
                "source_section": info["source_section"],
                "source_document": document.name,
            }
            for index, info in enumerate(extracted, start=1)
        ]
        infos.extend(items)
        written.append(
            artifacts.write_json(
                {"source_document": document.name, "infos": items},
                out_dir / settings.INFOS_DIR_NAME / f"{document.stem}.json",
            )
        )

    log.info("extracted %s infos from %s documents", len(infos), len(documents))

    # --- Phase 2: deduplicate --------------------------------------------
    clusters = embeddings.cluster(
        embeddings.embed([info["text"] for info in infos]),
        threshold=settings.SIMILARITY_THRESHOLD,
        max_size=settings.MAX_CLUSTER_SIZE,
    )
    written.append(
        artifacts.write_json(
            _clusters_payload(clusters, infos), out_dir / settings.CLUSTERS_NAME
        )
    )

    # --- Phase 3: merge ---------------------------------------------------
    merged, merge_calls = _merge_all(clusters, infos)
    calls.extend(merge_calls)
    written.append(artifacts.write_json(merged, out_dir / settings.MERGED_NAME))

    # --- Phase 4: render --------------------------------------------------
    provenance = _provenance(calls, source, documents, infos, merged)
    written.append(
        artifacts.write_text(
            render(merged, source.name, document_count=len(documents), extracted=len(infos)),
            out_dir / settings.RESULT_NAME,
            provenance=provenance,
        )
    )
    return written


# --- Phase 1 --------------------------------------------------------------


def _extract_all(documents: list[Path]) -> list[tuple[list[dict], client.ModelResponse]]:
    """One call per document, in parallel, results in input order.

    A failure here aborts the run. Skipping a document would drop everything it
    knows from the result — and the result gives no hint that it is missing,
    which is exactly the kind of silent loss this agent exists to prevent.
    """
    with ThreadPoolExecutor(max_workers=settings.EXTRACT_MAX_WORKERS) as pool:
        return list(pool.map(_extract, documents))


def _extract(document: Path) -> tuple[list[dict], client.ModelResponse]:
    task_rules = prompts.load(settings.PROMPTS_DIR / "extract_task_rules.md")
    system = prompts.load(
        settings.PROMPTS_DIR / "extract_system.md", task_rules=task_rules
    )
    user = prompts.load(
        settings.PROMPTS_DIR / "extract_user.md",
        source_name=document.name,
        source_content=artifacts.read_text(document),
    )

    response = client.complete(settings.EXTRACT_MODEL, system=system, content=user)
    extracted = schemas.parse_extracted_infos(
        parsing.extract_fenced_block(response.text, "json")
    )
    log.info("%s: %s infos", document.name, len(extracted))
    return extracted, response


# --- Phase 2 --------------------------------------------------------------


def _clusters_payload(clusters: list[embeddings.Cluster], infos: list[dict]) -> dict:
    """`clusters.json` — the artifact the threshold is calibrated against.

    Singletons are included even though they carry no pair. The file is meant to
    show what the measurement did to the whole set, and a file that only lists
    the groups cannot show what stayed apart.
    """
    return {
        "embedding_model": core_settings.DEFAULT_EMBEDDING_MODEL,
        "similarity_threshold": settings.SIMILARITY_THRESHOLD,
        "max_cluster_size": settings.MAX_CLUSTER_SIZE,
        "info_count": len(infos),
        "cluster_count": len(clusters),
        "duplicate_count": len(infos) - len(clusters),
        "clusters": [
            {
                "cluster_id": f"c{number:03d}",
                "member_ids": [infos[index]["id"] for index in cluster.members],
                "max_similarity": round(cluster.max_similarity, 4),
                "min_similarity": round(cluster.min_similarity, 4),
                "pairs": [
                    [infos[left]["id"], infos[right]["id"], round(score, 4)]
                    for left, right, score in cluster.edges
                ],
            }
            for number, cluster in enumerate(clusters, start=1)
        ],
    }


# --- Phase 3 --------------------------------------------------------------


def _merge_all(
    clusters: list[embeddings.Cluster], infos: list[dict]
) -> tuple[list[dict], list[client.ModelResponse]]:
    """One call per cluster of more than one item; singletons pass through free."""
    groups = [
        (number, cluster)
        for number, cluster in enumerate(clusters)
        if len(cluster.members) > 1
    ]

    with ThreadPoolExecutor(max_workers=settings.MERGE_MAX_WORKERS) as pool:
        results = dict(
            zip(
                (number for number, _ in groups),
                pool.map(lambda group: _merge(group[1], infos), groups),
            )
        )

    merged: list[dict] = []
    calls: list[client.ModelResponse] = []
    for number, cluster in enumerate(clusters):
        if number not in results:
            [only] = cluster.members
            merged.append(_entry(infos[only]["text"], [infos[only]], merged=False))
            continue

        text, response = results[number]
        members = [infos[index] for index in cluster.members]
        if response is not None:
            calls.append(response)
        if text is None:
            # The merge failed. Keep every member as it was rather than losing a
            # cluster's worth of information to one bad call, and mark them so
            # the duplication in the result is explained rather than mysterious.
            merged.extend(
                _entry(member["text"], [member], merged=False, merge_failed=True)
                for member in members
            )
            continue
        merged.append(_entry(text, members, merged=True))

    for number, entry in enumerate(merged, start=1):
        entry["id"] = f"i{number:03d}"
    return merged, calls


def _merge(
    cluster: embeddings.Cluster, infos: list[dict]
) -> tuple[str | None, client.ModelResponse | None]:
    members = [infos[index] for index in cluster.members]
    task_rules = prompts.load(settings.PROMPTS_DIR / "merge_task_rules.md")
    system = prompts.load(settings.PROMPTS_DIR / "merge_system.md", task_rules=task_rules)
    user = prompts.load(
        settings.PROMPTS_DIR / "merge_user.md",
        infos="\n".join(
            f"- ({member['source_document']}) {member['text']}" for member in members
        ),
    )

    try:
        response = client.complete(settings.MERGE_MODEL, system=system, content=user)
        text = schemas.parse_merged_text(
            parsing.extract_fenced_block(response.text, "json")
        )
    except Exception as e:
        log.warning(
            "merge failed for %s — keeping the members unmerged: %s",
            [member["id"] for member in members],
            e,
        )
        return None, None
    return text, response


def _entry(
    text: str, members: list[dict], *, merged: bool, merge_failed: bool = False
) -> dict:
    entry = {
        "id": "",  # assigned once the full list is known
        "text": text,
        "merged": merged,
        "source_ids": [member["id"] for member in members],
        "source_documents": sorted({member["source_document"] for member in members}),
        "source_sections": sorted(
            {
                member["source_section"]
                for member in members
                if member["source_section"]
            }
        ),
    }
    if merge_failed:
        entry["merge_failed"] = True
    return entry


# --- Phase 4 --------------------------------------------------------------


def render(merged: list[dict], source_name: str, *, document_count: int, extracted: int) -> str:
    """`infos.md` — a flat list, in order of first appearance.

    No model call. A closing "write this up nicely" call is exactly where
    information would quietly disappear, and the whole point of the agent is
    that it does not.
    """
    lines = [
        f"# Informationen aus {source_name}",
        "",
        f"{document_count} Dokumente · {extracted} Infos extrahiert · "
        f"{extracted - len(merged)} zusammengeführt · {len(merged)} im Ergebnis",
        "",
    ]
    for entry in merged:
        sources = ", ".join(entry["source_documents"])
        lines.append(f"- {entry['text']} `[{sources}]`")
    return "\n".join(lines) + "\n"


# --- Plumbing -------------------------------------------------------------


def _provenance(
    calls: list[client.ModelResponse],
    source: Path,
    documents: list[Path],
    infos: list[dict],
    merged: list[dict],
) -> dict:
    """One record for a run made of many calls: the totals, not the last call."""
    return {
        "agent": NAME,
        "source": str(source),
        "model": calls[0].model if calls else core_settings.DEFAULT_MODEL,
        "model_calls": len(calls),
        "input_tokens": sum(call.input_tokens for call in calls),
        "output_tokens": sum(call.output_tokens for call in calls),
        "finished_at": calls[-1].finished_at if calls else None,
        "documents": [document.name for document in documents],
        "extracted_infos": len(infos),
        "result_infos": len(merged),
        "failed_merges": sum(1 for entry in merged if entry.get("merge_failed")),
        "embedding_model": core_settings.DEFAULT_EMBEDDING_MODEL,
        "similarity_threshold": settings.SIMILARITY_THRESHOLD,
        "max_cluster_size": settings.MAX_CLUSTER_SIZE,
        "prompt_fingerprint": prompts.fingerprint(
            *(
                (settings.PROMPTS_DIR / name).read_text(encoding="utf-8")
                for name in sorted(
                    path.name for path in settings.PROMPTS_DIR.glob("*.md")
                )
            )
        ),
    }


def default_output_dir(source: Path) -> Path:
    """`$OUTPUT_DIR/<source-folder-name>/`.

    Not next to the source: the input directory is read-only in the container
    (Design Principle 10).
    """
    return core_settings.output_dir() / source.name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=NAME,
        description=SUMMARY,
    )
    parser.add_argument(
        "source", help="Folder of source documents (.md/.markdown/.txt, not recursive)."
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Where to write the artifacts (default: $OUTPUT_DIR/<folder-name>/).",
    )
    args = parser.parse_args(argv)

    return cli.execute(lambda: run(args.source, args.output_dir))


if __name__ == "__main__":
    raise SystemExit(main())
