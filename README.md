# StaticDash

StaticDash is a Python library for building multi-page HTML dashboards. Open the exported files in a browser or host them on a static site. No server required.

## Install

```bash
pip install staticdash
```

Requires Python 3.8 or newer.

## Quick start

```python
from staticdash import Dashboard, Page

dashboard = Dashboard("Results")
overview = Page("overview", "Overview")
overview.add_text("## Summary\nAdd charts, tables, and notes here.")
dashboard.add_page(overview)
dashboard.publish("output")
```

Open `output/index.html`. Keep the exported folders together when sharing or hosting the dashboard.

## What you can add

- Interactive Plotly charts, static Matplotlib figures, and sortable pandas tables
- Markdown with code blocks, LaTeX math via MathJax, and Mermaid diagrams
- Nested pages, file downloads, and a directory linking multiple dashboards

## Examples

- [Tutorial dashboard](https://staticdash.github.io/staticdash/tutorial_output/)
- [Dashboard directory](https://staticdash.github.io/staticdash/directory_out/)

Run [`python tutorial.py`](./tutorial.py) from the checkout to build both examples.
