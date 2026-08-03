## Allowed JSON Structure

Write valid JSON using this exact top-level shape:

```json
[
  {
    "page_name": "string — descriptive name of the page",
    "source_summary": "string — concise summary of what this page is about, not final copy",
    "sections": [
      {
        "section_name": "string — internal descriptive name",
        "section_type": "Hero Banner",
        "generation_guidance": "string — tone, length, message hierarchy, and constraints",
        "structure": {
          "eyebrow": "string — guidance for the category label, not final copy",
          "heading": "string — guidance for the main hero heading, not final copy",
          "subheadline": "string — guidance for the supporting hero line, not final copy"
        }
      },
      {
        "section_name": "string — internal descriptive name",
        "section_type": "Text Section",
        "generation_guidance": "string — e.g. 'approx. 120 words, two short paragraphs and one checklist'",
        "structure": {
          "heading": "string — guidance for the section heading, not final copy",
          "body": [
            { "type": "paragraph", "guidance": "string — what this paragraph should explain" },
            { "type": "list", "guidance": "string — what the list should cover" },
            { "type": "checklist", "guidance": "string — what the checklist should help confirm" }
          ]
        }
      },
      {
        "section_name": "string — internal descriptive name",
        "section_type": "Cards",
        "generation_guidance": "string — e.g. '3 cards, each title max 4 words, text 1-2 sentences'",
        "structure": {
          "heading": "string — guidance for the card section heading, not final copy",
          "intro": "string — optional guidance for a short intro, or empty string",
          "card_count": 3,
          "cards": [
            {
              "title_guidance": "string — what this card title should communicate",
              "text_guidance": "string — what this card text should explain"
            }
          ]
        }
      },
      {
        "section_name": "string — internal descriptive name",
        "section_type": "FAQ",
        "generation_guidance": "string — e.g. '4-6 questions, answers 2-3 sentences each'",
        "structure": {
          "question_count": 5,
          "questions": [
            {
              "question_guidance": "string — what concern or search intent this question should address",
              "answer_guidance": "string — what the answer should clarify"
            }
          ]
        }
      }
    ]
  }
]
```

### JSON rules

- `section_type` must be exactly one of: {{section_types}}. No other value is accepted.
- Every section needs all four keys: `section_name`, `section_type`, `generation_guidance`, `structure`. No additional keys.
- Use guidance and placeholders only. Never write final website copy into the blueprint.
- Do not invent specific facts, statistics, guarantees, prices, names, credentials, or claims.
- The JSON must be valid: no comments, no trailing commas, all strings double-quoted.
