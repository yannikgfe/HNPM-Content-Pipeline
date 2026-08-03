"""Turning request strings into paths that are guaranteed to stay inside a mount.

Path-based I/O means the request body names files. That makes the API trivial
for a caller sharing the volumes — and makes path traversal the single most
important thing to get right. Everything a request supplies goes through here.

The guarantee: a resolved path is inside its base directory, or it raises.
`resolve()` follows symlinks before the check, so a symlink inside `INPUT_DIR`
pointing at `/etc/passwd` is rejected too.
"""

from __future__ import annotations

from pathlib import Path

from Code.core import settings


class UnsafePathError(ValueError):
    """The request named a path outside the directory it is allowed to touch."""


def input_root() -> Path:
    return settings.input_dir().resolve()


def output_root() -> Path:
    return settings.output_dir().resolve()


def _contain(relative: str, root: Path, label: str) -> Path:
    if not relative or not relative.strip():
        raise UnsafePathError(f"{label} path is empty.")

    candidate = Path(relative)
    if candidate.is_absolute():
        raise UnsafePathError(
            f"{label} path must be relative to {label.upper()}_DIR, got an absolute path."
        )

    resolved = (root / candidate).resolve()
    if resolved != root and root not in resolved.parents:
        raise UnsafePathError(
            f"{label} path escapes {label.upper()}_DIR: {relative!r}"
        )
    return resolved


def resolve_input(relative: str) -> Path:
    """`"Content/briefing.md"` → `<INPUT_DIR>/Content/briefing.md`."""
    return _contain(relative, input_root(), "input")


def resolve_output(relative: str | None) -> Path | None:
    """`"oem/Structure"` → `<OUTPUT_DIR>/oem/Structure`. `None` keeps the agent default."""
    if relative is None:
        return None
    return _contain(relative, output_root(), "output")


def as_output_relative(path: Path) -> str:
    """Report artifacts as paths relative to OUTPUT_DIR, never as host paths.

    Absolute server paths in a response leak the container's layout to callers
    and are meaningless to them anyway.
    """
    resolved = Path(path).resolve()
    root = output_root()
    if resolved == root or root in resolved.parents:
        return str(resolved.relative_to(root))
    return str(resolved)
