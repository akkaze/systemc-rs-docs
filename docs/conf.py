"""systemc-rs 文档构建配置（Sphinx + Read the Docs 主题）。"""

from pathlib import Path

project = "systemc-rs"
author = "anchor"
copyright = "2026, anchor"

# 与 crate 版本保持一致
version = "0.2"
release = "0.2.0"
html_title = f"systemc-rs {release} 文档"

extensions = [
    "sphinx.ext.githubpages",
]

root = Path(__file__).resolve().parent
exclude_patterns = ["_build"]
source_suffix = {".rst": "restructuredtext"}

# -- HTML 输出 --------------------------------------------------------------
html_theme = "sphinx_rtd_theme"
html_show_sourcelink = False
html_logo = "_static/logo.svg"
html_favicon = "_static/logo.svg"
html_static_path = ["_static"]
html_css_files = ["css/custom.css"]
html_theme_options = {
    "collapse_navigation": False,
    "sticky_navigation": True,
    "navigation_depth": 4,
    "includehidden": True,
    "prev_next_buttons_location": "bottom",
}
html_sidebars = {"**": ["globaltoc.html", "relations.html", "searchbox.html"]}
