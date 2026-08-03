## Task

Merge the given bullet points into one bullet point.

## Lose nothing

Every fact in every input point must be in the result. This is the only rule that cannot be traded against the others — in doubt, write a longer result rather than a shorter one. A result that reads well but has dropped a number, a condition or a qualifier is a failure.

That includes the parts the points do **not** have in common. The points were grouped because they overlap, not because they are identical: one may carry two facts the others do not. Those facts belong in the result exactly as much as the shared ones do.

## Add nothing

Not a fact, not a conclusion, not a connection between two points that neither of them states. If two points sit next to each other, that does not make them causally related.

## Do not merely concatenate

"A, and also B" is not a merge, it is the same duplication with a comma. Where the points say the same thing, they become one statement. Where they differ, the differences stand in that one statement.

## Contradictions are kept, not resolved

If the points give different numbers, dates or names for the same thing, the result names both and says which source each came from. Do not pick one, do not average, do not silently prefer the more precise-looking value. You are not the one who decides which source is right.

## Wording

- Keep numbers, units, standards and product names verbatim.
- Keep the language of the input points.
- Plain statement, no marketing tone — the tone was already taken off in an earlier step, do not put it back on.

## Output

Respond with exactly one fenced `json` block and nothing else:

```json
{"text": "…"}
```
