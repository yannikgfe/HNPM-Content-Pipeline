## Task

Analyze the attached image of a web page and extract its content structure as a JSON blueprint.

Read the page top to bottom. For each region that contains text a copywriter would have to write, decide which section type it is, then describe what belongs there — the intent, the message, the length, the tone the design implies. The blueprint does NOT contain final website copy.

## Reading the design

- **Work from the visual hierarchy.** Type size, weight, position and whitespace tell you what is a heading, what is body text, and where one section ends and the next begins.
- **Count what is countable.** If the design shows three cards, `card_count` is 3. If it shows five FAQ rows, `question_count` is 5. Match the design; do not round to a nicer number.
- **Derive length guidance from the space.** A two-line subheadline in the design becomes guidance for roughly two lines, not a paragraph.
- **Use the visible copy as evidence of intent, never as output.** If a card reads "ISO 13485 certified", the guidance is "state the relevant quality certification" — the certification itself is a fact the copywriter must confirm, not one you carry over.
- **Repeated components are one section.** A row of four identical cards is one Cards section with four cards, not four sections.

## Relevant Website Elements

Only include regions where text needs to be generated later:

- Hero Banner — eyebrow/category label, main heading, subheadline
- Text Section — section heading, body (paragraphs, lists, checklists)
- Cards — section heading, optional intro, repeated cards with title and text
- FAQ — questions and answers

## Irrelevant Website Elements

Do not include these in the blueprint, even when they are prominent in the design:

- Navigation and header bars
- Footer
- Buttons and CTAs as standalone elements
- Forms and input fields
- Testimonials and logo walls
- Images, icons, illustrations, maps
- Decorative elements and layout-only sections without generated text

{{blueprint_schema}}

## Rules

- Include a section only if you can actually see it in the image. Do not add sections a page like this "usually" has.
- Keep the section order the same as the visual order in the design.
- Where the design is cut off, low-resolution, or ambiguous, say so in that section's `generation_guidance` rather than guessing at the content.
- `page_name` describes the page as a whole; `source_summary` summarises what the page is about, based on what the design shows.

## Output

Respond with exactly one fenced `json` block and nothing else. No prose before it, no explanation after it.
