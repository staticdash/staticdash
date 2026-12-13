"""Compatibility checks through StaticDash's public Python entry points."""

import inspect
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
import pandas as pd
import plotly.graph_objects as go

from staticdash import Dashboard, Directory, MiniPage, Page, __all__
from staticdash.dashboard import split_paragraphs_preserving_math


class PublicAPI(unittest.TestCase):
    def test_public_signatures(self):
        self.assertEqual(__all__, ["Dashboard", "MiniPage", "Page", "Directory"])
        signatures = {
            Dashboard: "(title='Dashboard', page_width=900, marking=None, distribution=None)",
            Dashboard.add_page: "(self, page)",
            Dashboard.publish: "(self, output_dir='output')",
            Page: "(slug, title, page_width=None, marking=None)",
            Page.add_subpage: "(self, page)",
            Page.add_header: "(self, text, level=1, width=None)",
            Page.add_text: "(self, text, width=None)",
            Page.add_plot: "(self, plot, el_width=None, height=None, width=None, align='center')",
            Page.add_table: "(self, df, table_id=None, sortable=True, width=None)",
            Page.add_download: "(self, file_path, label=None, width=None)",
            Page.add_minipage: "(self, minipage, width=None)",
            Page.add_syntax: "(self, code, language='python', width=None)",
            Page.render: "(self, index, downloads_dir=None, relative_prefix='', inherited_width=None, inherited_marking=None, inherited_distribution=None)",
            MiniPage: "(page_width=None)",
            MiniPage.render: "(self, index=None, downloads_dir=None, relative_prefix='', inherited_width=None, inherited_marking=None, inherited_distribution=None)",
            Directory: "(title='Dashboard Directory', page_width=900)",
            Directory.add_dashboard: "(self, dashboard, slug=None)",
            Directory.publish: "(self, output_dir='output')",
        }
        for public_callable, expected in signatures.items():
            with self.subTest(callable=public_callable.__qualname__):
                self.assertEqual(str(inspect.signature(public_callable)), expected)

    def test_page_elements_render_and_keep_sizing(self):
        page = Page("main", "Main")
        page.add_header("Heading", level=2, width=0.5)
        page.add_text("**Bold** and $x_y$\n\n```mermaid\ngraph LR\nA --> B\n```")
        page.add_syntax('x = "<tag>"')
        page.add_table(pd.DataFrame({"Metric": [23]}))
        chart = go.Figure(go.Scatter(y=[1, 2]))
        page.add_plot(chart, height=200, width=400, align="left")
        mpl_figure = Figure()
        mpl_figure.subplots().plot([1, 2], [2, 3])
        page.add_plot(mpl_figure)
        card = MiniPage(page_width=320)
        card.add_text("Mini page", width=0.25)
        page.add_minipage(card)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "source.txt"
            path.write_text("readable", encoding="utf-8")
            page.add_download(str(path), "Download source")
            rendered = str(page.render(1, inherited_width=720)[0])

        for fragment in (
            "<h2>Heading</h2>", "width: 50.0%;", "<strong>Bold</strong>",
            "$x_y$", 'class="mermaid"', 'class="language-python"', "&lt;tag&gt;",
            'id="table-1"', "Metric", "Plotly.newPlot(", "width:400px;",
            "justify-content:flex-start", "data:image/png;base64,",
            'class="minipage-row"', "max-width: 320px", "width: 25.0%;",
            "Mini page", "Download source", "max-width: 720px",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, rendered)
        with self.assertRaises(ValueError):
            page.add_header("Invalid", level=0)
        with self.assertRaises(FileNotFoundError):
            page.add_download(str(path))

    def test_bookkeeping_preserves_math_paragraphs(self):
        raw = "one $x_y$\n\n$$a\n\nb$$\n\n two "
        self.assertEqual(
            split_paragraphs_preserving_math(raw),
            ["one $x_y$", "$$a\n\nb$$", "two"],
        )

    def test_publish_directory_retains_nested_pages_and_local_assets(self):
        board = Dashboard("Review Desk", marking="Internal", distribution="Team only")
        start = Page("start", "Overview")
        child = Page("child", "Nested")
        grandchild = Page("detail", "Detail", marking="Project only")
        child.add_subpage(grandchild)
        start.add_subpage(child)
        board.add_page(start)
        board.add_page(Page("summary", "Summary"))
        directory = Directory("Reports")
        directory.add_dashboard(board)

        with TemporaryDirectory() as output_dir:
            root = Path(output_dir)
            output = root / "review-desk"
            added = output / "assets" / "custom.txt"
            added.parent.mkdir(parents=True)
            added.write_text("leave me", encoding="utf-8")
            self.assertIsNone(directory.publish(root))

            self.assertIn("review-desk/index.html", (root / "index.html").read_text())
            index = (output / "index.html").read_text()
            self.assertIn("pages/child.html", index)
            self.assertIn("pages/summary.html", index)
            self.assertIn("assets/css/style.css", index)
            self.assertIn("Internal", index)
            self.assertIn("Team only", index)
            detail = (output / "pages" / "detail.html").read_text()
            self.assertIn("../index.html", detail)
            self.assertIn("../assets/vendor/plotly/plotly.min.js", detail)
            self.assertIn("Project only", detail)
            self.assertNotIn("Internal", detail)
            for asset_root in (root, output):
                self.assertTrue((asset_root / "assets" / "js" / "script.js").is_file())
            self.assertEqual(added.read_text(encoding="utf-8"), "leave me")


if __name__ == "__main__":
    unittest.main()
