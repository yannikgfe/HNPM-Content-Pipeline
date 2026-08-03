## Task

Analyze the provided source content and infer a strong website content structure from it.
Research what a clear, conversion-oriented page structure should look like for this topic, audience, offer, or business type.

Create two files in the same folder as the source content:

1. A Markdown research note explaining your structural reasoning.
2. A valid JSON blueprint describing the recommended website sections.

The JSON does NOT contain final website copy. It only describes the sections that should exist and gives precise instructions for how a later copywriting step should generate the text.

## Research Note Requirements

The Markdown file should include:

- A short summary of the source content.
- The likely audience, intent, and conversion goal.
- The recommended page flow and why it fits the content.
- Any assumptions you made because the source content was incomplete or ambiguous.
- A brief list of sections that should be included or skipped.
- Include all Sources you used as links in the text/claims.

Do not write final marketing copy in the research note. Keep the focus on structure, rationale, and copy guidance.

## Relevant Website Elements

Only include website elements where text needs to be generated later.

- Hero Banner
  - Eyebrow/category label
  - Main hero heading
  - Hero subheadline

- Text Section
  - Section heading
  - Section text
    - Paragraphs
    - List
    - Checklist

- Cards Section
  - Section heading
  - Section intro text (optional)
  - Cards
    - Card title guidance
    - Card text guidance

- FAQ
  - Question guidance
  - Answer guidance

## Irrelevant Website Elements

Do not include these in the JSON blueprint:

- Navigation
- Footer
- Buttons or CTAs as standalone elements
- Forms
- Testimonials
- Images
- Decorative elements
- Layout-only sections without generated text

{{blueprint_schema}}

## Rules

- Include only sections that are justified by the source content and research.
- Keep the section order intentional: start broad, build trust and understanding, then answer likely objections.
- Nothing in the blueprint may go beyond what the source content supports. Where the source is thin, say so in the generation guidance rather than filling the gap.
- The Markdown research note may mention assumptions; the JSON should express those assumptions as cautious generation guidance.
