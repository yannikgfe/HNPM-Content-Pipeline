# How to Write GEO-Optimized Content

A prompt-style guide for writing content that gets cited by ChatGPT, Perplexity, Claude, Gemini, and Google AI Overviews.

Use this document as a system prompt or briefing when writing a new page. Every section is an instruction you can copy.

---

## 1. What GEO Is (and How It Differs From SEO)

GEO (Generative Engine Optimization) is the practice of writing content that AI engines pull, quote, and cite inside their synthesized answers. Classic SEO wins clicks from a list of 10 blue links. GEO wins a sentence inside the single AI answer.

Key shift:
- The retrieval unit is no longer the page — it is a **40–200 token passage**. The AI scores each passage independently, picks the best one, and quotes it.
- You are not optimizing a document. You are optimizing dozens of self-contained, extractable blocks living inside that document.
- Backlinks still matter, but **named brand mentions on third-party sites correlate 3× stronger with AI citations than backlinks** (0.664 vs 0.218).
- JavaScript-rendered content is invisible. GPTBot, ClaudeBot, and PerplexityBot do not execute JS. Only Googlebot does. Server-side render or static-generate everything.

---

## 2. Information You Must Gather Before Writing

Do not start drafting until you have all of this. Treat it as a checklist.

**Audience & intent**
- Who is the reader (job role, industry, expertise level)?
- What is their intent: informational ("what is X"), commercial ("best X for Y"), comparison ("X vs Y"), or procedural ("how to do X")?
- What problem are they trying to solve in one sentence?

**The actual prompts users ask**
- Collect 20–50 real prompts users type into LLMs about this topic. Sources:
  - Profound, Peec AI, Otterly.ai — daily LLM prompt tracking.
  - AlsoAsked and AnswerThePublic — question fanout from Google's "People Also Ask".
  - Sales-call transcripts, support tickets, Reddit/forum threads, comment sections.
- Write each prompt down verbatim. These become your H2/H3 headings.

**Brand entity**
- Confirm the brand exists as a machine-readable entity: Wikidata QID, Wikipedia article (if eligible), consistent name/address/phone across the web, Organization schema with `sameAs` linking to LinkedIn, Crunchbase, GitHub, official socials.
- If the brand is not yet a recognized entity, plan to build that signal in parallel — content alone will not fix it.

**Source material**
- Original data: internal benchmarks, survey results, case-study numbers, proprietary research.
- Named expert quotes from real people with credentials.
- Citations to primary sources (.gov, .edu, peer-reviewed studies, original research).
- Recent industry statistics with dates and source attribution.
- Customer stories with concrete numbers ("reduced cycle time from 4.2h to 1.8h").

**Competitor / citation-gap analysis**
- For each target prompt, ask ChatGPT, Perplexity, Claude, and Gemini today. Note which domains they cite.
- Use Ahrefs Brand Radar or Semrush AI Visibility Toolkit to find sources citing competitors but not you.
- Identify the 3–5 third-party sites where you most need a brand mention.

**Topic cluster**
- Map a pillar page + 5–15 spoke pages, each answering one prompt fanout. LLMs reward semantic depth across an ecosystem, not single pages.

---

## 3. Core Writing Rules (research-backed)

Apply every rule. Each one has measurable lift.

**Lead with the answer (BLUF — Bottom Line Up Front).**
The first 30% of the page produces 44% of all citations. Open every section with a 2–3 sentence direct answer, then elaborate. ChatGPT often lifts the opening sentences verbatim.

**Write one idea per paragraph. Cap at 2–4 sentences (40–75 words).**
Passages of 40–75 words are cited 3.1× more than longer prose. Long paragraphs get truncated or skipped because they confuse the chunker.

**Definition-first opening pattern.**
`[Entity] is a [category] that [differentiator].`
Example: "The HNPM OEM platform is a modular high-throughput system that lets machine builders integrate sample preparation without designing it from scratch."

**Use named entities, not pronouns.**
Replace every "it", "they", "this" with the real noun. LLMs extract sentences out of context — pronouns break the citation.

**Add statistics. Every section should have at least one number with a source.**
Adding statistics produced the largest single lift in the Princeton GEO study (+32.8% visibility). Use real numbers with dates and named sources: "According to [Source, 2025], X grew 41%."

**Add quotes from named experts.**
Quotation addition lifted visibility +42.6% in the same study — the single highest-impact technique. Use real attributed quotes inside `<blockquote>` tags.

**Cite sources by name inline, not just as hyperlinks.**
LLMs may not follow links. Write "Princeton's 2024 GEO study found…" not just "[a study]". Naming sources lifted visibility +27.7% overall and +115% for lower-ranked content.

**Optimize for fluency.**
Smooth, well-connected, grammatically clean prose was worth +28.7% on its own. Read every paragraph aloud. Remove hedging, warmup phrases, marketing fluff.

**Authoritative voice, neutral tone.**
Write like a knowledgeable analyst, not a salesperson. Active voice. Confident statements. Avoid "we believe", "perhaps", "could potentially".

**Use precise domain terminology — but define it.**
Technical terms lifted +18.5%. Jargon-for-jargon's-sake hurts. Use the exact industry term, then explain it in plain language in the next sentence.

**Keep one verifiable claim per sentence.**
Numbers, dates, names, dollar amounts. Each sentence should be quotable standalone.

**Do NOT keyword-stuff.**
The Princeton study showed zero lift and slight degradation on Perplexity. Write naturally.

**Reading level: Flesch 60–70.**
Plain language wins. Short sentences. Strip filler.

---

## 4. Content Patterns That Get Cited Most

Build the page out of these blocks. Each one is independently extractable.

**TL;DR / Key Takeaways block at the top** — 3–5 bullet summary. Cited 28–40% more often than pages without one.

**Question-style H2/H3 headings** — mirror real user prompts verbatim. Each H2 + the paragraph below it = one "candidate answer" the AI scores.

**Definition paragraph** under each heading — 40–60 words, answer-first.

**Listicles** ("Best X for Y", "7 ways to…", "Top X tools") — account for 21–60% of all AI citations depending on platform. Dominant format.

**Comparison tables** — cited 4.2× more than equivalent prose. Use real `<table>` HTML. One row per option, columns for each criterion.

**Numbered how-to steps** — explicit step numbers, one action per step, in `<ol>` tags.

**FAQ block at the bottom** — 5–10 Q&As mirroring "People Also Ask" phrasing. Use real `<dl>/<dt>/<dd>` or `<details>/<summary>` markup, plus FAQPage schema. Pages with FAQ schema appear 3.2× more often in AI Overviews.

**Statistic-dense passages** — 2–3 numbered facts in a row with citations.

**Block quotes with named attribution** — `<blockquote>` + author name + title + company.

**Glossary entries** for key terms, even if short.

---

## 5. Website Elements That Matter for GEO

These are the technical and structural elements every GEO page needs.

**Server-side rendering.** Main content must be in the initial HTML. No client-only React/Vue/Angular for content pages. Use Next.js SSR, Nuxt, Astro, or static HTML.

**Schema.org markup** (JSON-LD in `<head>`):
- `Article` or `BlogPosting` with `author`, `datePublished`, `dateModified`.
- `FAQPage` for the FAQ block — highest-leverage schema for GEO.
- `HowTo` for step-by-step content.
- `Organization` with `sameAs` array (LinkedIn, Wikipedia, Wikidata, Crunchbase).
- `Person` for the author, with `sameAs` (LinkedIn, ORCID).
- `Product` and `AggregateRating` for commercial pages.
- `BreadcrumbList` for hierarchy.

**Semantic HTML** — real `<article>`, `<section>`, `<table>`, `<ul>`, `<ol>`, `<dl>`, `<blockquote>`, `<figure>`. No styled `<div>` soup. Disable CSS as a test: if structure collapses, AI crawlers can't read it.

**One H1 per page, descriptive, not branded.** H2 = sub-question, H3 = drill-down.

**Named author byline + bio box** with credentials, photo, link to author page. The author page uses Person schema. 96% of AI Overview citations come from sources with verified E-E-A-T signals.

**`dateModified` updated whenever the page changes.** 76% of ChatGPT's most-cited pages were updated within 30 days. Refresh every quarter at minimum.

**Outbound citations to primary sources** — link to studies, .gov, .edu, original research. Helps the AI verify your claims.

**`robots.txt` must allow AI bots:**
```
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: CCBot
Allow: /
```
Unblock search bots specifically (OAI-SearchBot, PerplexityBot) — blocking them removes you from live citations.

**Fast first paint.** Pages with FCP under 0.4s are cited 3× more by ChatGPT than pages over 1.13s.

**No paywall or login wall** on content you want cited. Retrievers cannot pass auth.

**`/llms.txt` file** — a markdown index of key pages. Perplexity actively retrieves it; ChatGPT/Claude/Google do not officially. Low effort, modest expected lift.

**Internal linking** with descriptive anchor text between cluster pages.

---

## 6. Common Mistakes to Avoid

- Burying the answer below a long intro or marketing pitch.
- Writing paragraphs over 75 words.
- Using pronouns ("it", "they") that strip context when sentences are extracted.
- Vague claims without numbers or named sources.
- Marketing fluff and superlatives without proof ("world-class", "industry-leading").
- Keyword stuffing.
- Hiding key content behind JavaScript, accordions that don't render, or tabs.
- One-page-fits-all — multiple unrelated topics on the same page confuses chunk scoring.
- Stale pages — content not refreshed quarterly loses citations 3× faster.
- Generic stock-image visuals with no informational value.
- Gated PDFs / login walls.
- Schema in the wrong place (must be in `<head>` or near the top of `<body>`).

---

## 7. Pre-Publish Checklist

Run this before publishing every page.

- [ ] TL;DR at the top, 3–5 bullets.
- [ ] One H1, descriptive.
- [ ] H2/H3s mirror real user prompts verbatim.
- [ ] Every section opens with a 2–3 sentence direct answer.
- [ ] Paragraphs are 40–75 words, one idea each.
- [ ] At least one statistic with named source per section.
- [ ] At least one named expert quote in the page.
- [ ] At least one comparison table or structured list.
- [ ] FAQ block with 5–10 Q&As + FAQPage schema.
- [ ] Article/BlogPosting + Organization + Person schema in JSON-LD.
- [ ] Named author byline with bio and credentials.
- [ ] `dateModified` set to today.
- [ ] All key content in initial HTML (view-source check).
- [ ] `robots.txt` allows GPTBot, ClaudeBot, PerplexityBot, Google-Extended, OAI-SearchBot.
- [ ] Outbound links to primary sources.
- [ ] No paywall, no JS-only content blocks.
- [ ] Internal links to 3+ related cluster pages.
- [ ] Read the page with CSS disabled — structure still makes sense.
- [ ] Read each section aloud — flows cleanly, no filler.

---

## 8. Master Prompt Template

Use this as the system prompt when generating a new GEO page with an AI assistant.

> Write a [page type] about [topic] for [target audience]. The reader's intent is [informational / commercial / comparison / how-to].
>
> Structure: TL;DR (3–5 bullets), then sections answering these real user prompts as H2s: [list 5–10 prompts verbatim]. Each H2 opens with a 40–60 word direct answer, then elaborates in paragraphs of 2–4 sentences each.
>
> Required elements: one comparison table, one numbered step list, one block quote from a named expert, at least 5 statistics with cited sources from 2024–2026, an FAQ block of 7 Q&As at the bottom.
>
> Voice: neutral, authoritative, plain language (Flesch 60–70). No marketing fluff. No keyword stuffing. Active voice. Replace every pronoun with the real noun.
>
> Sources to draw from: [paste research, statistics, expert quotes, internal data].
>
> Brand entity: [Brand name, one-sentence definition, key differentiators, Wikidata QID if available].
>
> Output: HTML with semantic tags (`<article>`, `<section>`, `<h2>`, `<table>`, `<blockquote>`, `<dl>`), plus JSON-LD for Article, FAQPage, and Organization schema.

---

## Sources

- Aggarwal et al., "GEO: Generative Engine Optimization", Princeton/Georgia Tech, KDD 2024 — https://arxiv.org/abs/2311.09735
- Search Engine Land, "How to get cited by AI: insights from 8,000 AI citations" — https://searchengineland.com/how-to-get-cited-by-ai-seo-insights-from-8000-ai-citations-455284
- Ahrefs, "SEO vs GEO" — https://ahrefs.com/blog/seo-vs-geo/
- Semrush, "GEO vs SEO" — https://www.semrush.com/blog/geo-vs-seo/
- HubSpot, "Simple semantics increased our AI citations by 642%" — https://blog.hubspot.com/marketing/how-simple-semantics-increased-our-ai-citations-by-642-new-results
- Omniscient Digital, "Content types cited in LLMs (23,000-citation study)" — https://beomniscient.com/blog/content-types-cited-in-llms/
- Frase, "FAQ Schema for AI Search/GEO/AEO" — https://www.frase.io/blog/faq-schema-ai-search-geo-aeo
- Vercel, "The rise of the AI crawler" — https://vercel.com/blog/the-rise-of-the-ai-crawler
- Discovered Labs, "How AI systems decide what to cite" — https://discoveredlabs.com/blog/how-ai-systems-decide-what-to-cite-the-technical-mechanics-of-llm-content-retrieval
- Profound, "Generative Engine Optimization Guide 2025" — https://www.tryprofound.com/resources/articles/generative-engine-optimization-geo-guide-2025
- Search Engine Journal, "How LLMs interpret content structure" — https://www.searchenginejournal.com/how-llms-interpret-content-structure-information-for-ai-search/544308/
- Kime.ai, "Structure content for LLM extraction" — https://kime.ai/blog/how-to-structure-content-for-llm-extraction-geo-guide-2026
