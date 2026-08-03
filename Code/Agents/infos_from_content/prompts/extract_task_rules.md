## Task

Read the source document and return the information it contains as a list of bullet points.

## Take the tone off, leave the information

Remove:

- advertising language, superlatives and value judgements ("führend", "hochmodern", "einzigartig", "optimal")
- direct address of the reader and calls to action ("Sprechen Sie uns an", "Jetzt anfragen", "Mehr erfahren →")
- rhetorical framing, build-up, transitions and questions posed for effect
- filler that carries no statement ("Wir bei HNPM sind der Meinung, dass …")

Keep:

- every factual statement, including the ones that only survive as a claim once the adjectives are gone
- all numbers, units, tolerances, standards, norms and product or platform names, **verbatim**
- conditions, restrictions and qualifications ("ab Stückzahl X", "nur bei", "in der Regel")
- who does what for whom, and in which application

A sentence that consists of nothing but tone produces no bullet point. Say nothing rather than inventing a statement to justify the sentence.

## Do not restructure

- **Do not split.** If one statement carries three facts, it stays one bullet point with three facts. Splitting it would be a decision about what belongs together, and that decision is not yours.
- **Do not merge.** Two statements in the document stay two bullet points, even when they are about the same thing. A later step handles duplicates.
- **Do not reorder.** Keep the order of the document.
- **Do not summarise.** The list is not shorter than the document's information content, only shorter than its prose.

## Do not add

- No conclusions, no interpretation, no context you know from elsewhere.
- No statements about the document itself ("Der Text beschreibt …", "Die Seite gliedert sich in …").
- Nothing that is not in the document, however obvious it seems.

## Ignore

- navigation, menus, breadcrumbs
- footer, address blocks, contact details, legal notices
- link lists and button labels
- headings that are pure labels with no statement of their own

Headings are not content, but they are location: record the nearest heading a bullet point came from in `source_section`.

## Language

Write the bullet points in the language of the source document. German source, German bullet points. Do not translate technical terms.

## Output

Respond with exactly one fenced `json` block and nothing else — no prose before it, no explanation after it:

```json
[
  {"text": "…", "source_section": "…"},
  {"text": "…", "source_section": "…"}
]
```

`source_section` is the heading the information sits under, or `null` if the document has none there. An empty array `[]` is a valid answer for a document that contains nothing but navigation and boilerplate.
