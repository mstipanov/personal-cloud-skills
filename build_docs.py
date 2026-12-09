#!/usr/bin/env python3
"""Build the public docs site from Markdown sources in docs/src/."""
from pathlib import Path
import re

import markdown

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "docs" / "src"
OUT = ROOT / "docs"

PAGES = {
    "how-to-build-your-own-personal-cloud.md": ("index.html", "Guide"),
    "manual-install.md": ("manual-install.html", "Manual install"),
    "manual-cloudflare.md": ("manual-cloudflare.html", "Cloudflare by hand"),
    "manual-web-service.md": ("manual-web-service.html", "Web service templates"),
    "manual-android.md": ("manual-android.html", "Android build & distribution"),
}

DESCRIPTION = (
    "Build your own personal cloud from a laptop: a Hermes agent on Telegram, "
    "Cloudflare Tunnel and Access, supervised web services, and Android apps "
    "distributed without the Play Store."
)

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Personal Cloud</title>
<meta name="description" content="{description}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#0b0f14">
<link rel="canonical" href="https://mstipanov.github.io/personal-cloud-skills/{page}">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<header class="site">
  <div class="wrap">
    <a class="brand" href="index.html">Personal Cloud</a>
    <nav>
      <a href="index.html">Guide</a>
      <a href="https://github.com/mstipanov/personal-cloud-skills">GitHub</a>
    </nav>
  </div>
</header>
<main class="wrap">
  <article class="prose">
{body}
  </article>
</main>
<footer class="site">
  <div class="wrap">
    <span>MIT · Marko Stipanov</span>
    <span><a href="https://github.com/mstipanov/personal-cloud-skills">source &amp; skills</a></span>
  </div>
</footer>
</body>
</html>
"""


def build() -> None:
    for src_name, (out_name, label) in PAGES.items():
        text = (SRC / src_name).read_text(encoding="utf-8")
        m = re.search(r"^#\s+(.+)$", text, re.M)
        title = m.group(1).strip() if m else label
        body = markdown.markdown(
            text, extensions=["extra", "sane_lists", "toc", "fenced_code"]
        )
        html = TEMPLATE.format(
            title=title, description=DESCRIPTION, page=out_name, body=body
        )
        (OUT / out_name).write_text(html, encoding="utf-8")
        print(f"wrote docs/{out_name}")


if __name__ == "__main__":
    build()
