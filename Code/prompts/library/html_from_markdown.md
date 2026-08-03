## Task

Convert the provided Markdown website content into **one** self-contained `.html` file.

## Style

- Copy `Code/assets/hnpm_stylesheet.css` verbatim into a single `<style>` in the `<head>`. No `<link>`, no external files.
- Use only the classes that stylesheet defines. No new classes, no inline styles, no extra CSS.
- Exception: `.hero` reads `--hero-image`, so set that one property on the hero element.
- Images and icons are inline `<svg>` or data URIs.
- Map the sections in the Markdown to CSS elements that fit.
