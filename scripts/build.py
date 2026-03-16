#!/usr/bin/env python3
"""
Economic Knowledge Base - Build Script
Converts markdown files to HTML with auto-generated TOC and SNB.
"""

import os
import re
import json
import html
from pathlib import Path
from datetime import datetime

REPO_ROOT = Path(__file__).parent.parent
ECONOMICS_DIR = REPO_ROOT / "economics"
DOCS_DIR = REPO_ROOT / "docs"

CATEGORIES = {
    "economic-theory": {"name": "경제 이론", "badge": "badge-theory", "order": 1},
    "economic-news": {"name": "경제 뉴스", "badge": "badge-news", "order": 2},
    "trading-journal": {"name": "매매 일지", "badge": "badge-journal", "order": 3},
}


def parse_markdown(text):
    """Convert markdown to HTML with support for common syntax."""
    lines = text.split("\n")
    result = []
    in_table = False
    in_ul = False
    in_ol = False
    in_blockquote = False
    table_header_done = False

    for line in lines:
        stripped = line.strip()

        # Skip empty lines but close open lists
        if not stripped:
            if in_ul:
                result.append("</ul>")
                in_ul = False
            if in_ol:
                result.append("</ol>")
                in_ol = False
            if in_blockquote:
                result.append("</blockquote>")
                in_blockquote = False
            if in_table:
                result.append("</table>")
                in_table = False
                table_header_done = False
            result.append("")
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", stripped) or re.match(r"^\*{3,}$", stripped):
            result.append("<hr>")
            continue

        # Headers
        header_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if header_match:
            level = len(header_match.group(1))
            content = inline_format(header_match.group(2))
            anchor = re.sub(r"[^a-zA-Z0-9가-힣\s-]", "", header_match.group(2))
            anchor = re.sub(r"\s+", "-", anchor).lower()
            result.append(f'<h{level} id="{anchor}">{content}</h{level}>')
            continue

        # Table
        if "|" in stripped and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if all(re.match(r"^[-:]+$", c) for c in cells):
                continue  # separator row
            if not in_table:
                result.append("<table>")
                in_table = True
                tag = "th"
                table_header_done = False
            else:
                tag = "td"
            row = "".join(f"<{tag}>{inline_format(c)}</{tag}>" for c in cells)
            result.append(f"<tr>{row}</tr>")
            if tag == "th":
                table_header_done = True
            continue

        # Unordered list
        ul_match = re.match(r"^[-*]\s+(.+)$", stripped)
        if ul_match:
            if not in_ul:
                result.append("<ul>")
                in_ul = True
            result.append(f"<li>{inline_format(ul_match.group(1))}</li>")
            continue

        # Ordered list
        ol_match = re.match(r"^\d+\.\s+(.+)$", stripped)
        if ol_match:
            if not in_ol:
                result.append("<ol>")
                in_ol = True
            result.append(f"<li>{inline_format(ol_match.group(1))}</li>")
            continue

        # Blockquote
        if stripped.startswith(">"):
            if not in_blockquote:
                result.append("<blockquote>")
                in_blockquote = True
            result.append(inline_format(stripped[1:].strip()))
            continue

        # Regular paragraph
        result.append(f"<p>{inline_format(stripped)}</p>")

    # Close any open tags
    if in_ul:
        result.append("</ul>")
    if in_ol:
        result.append("</ol>")
    if in_blockquote:
        result.append("</blockquote>")
    if in_table:
        result.append("</table>")

    return "\n".join(result)


def inline_format(text):
    """Apply inline markdown formatting."""
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return text


def extract_title(text):
    """Extract the first H1 title from markdown."""
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return "Untitled"


def extract_description(text):
    """Extract first meaningful paragraph as description."""
    lines = text.split("\n")
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and not stripped.startswith("-") and stripped != "---":
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped)
            clean = re.sub(r"\*(.+?)\*", r"\1", clean)
            if len(clean) > 100:
                clean = clean[:100] + "..."
            return clean
    return ""


def extract_headings(text):
    """Extract H2 headings for page TOC."""
    return re.findall(r"^##\s+(.+)$", text, re.MULTILINE)


def collect_articles():
    """Scan economics/ directory and collect all articles."""
    articles = []
    for category_dir, meta in CATEGORIES.items():
        cat_path = ECONOMICS_DIR / category_dir
        if not cat_path.exists():
            continue
        for md_file in sorted(cat_path.glob("*.md")):
            if md_file.name.startswith("_"):
                continue
            content = md_file.read_text(encoding="utf-8")
            title = extract_title(content)
            desc = extract_description(content)
            headings = extract_headings(content)
            html_filename = md_file.stem + ".html"
            articles.append({
                "title": title,
                "description": desc,
                "category": category_dir,
                "category_name": meta["name"],
                "badge": meta["badge"],
                "order": meta["order"],
                "filename": md_file.name,
                "html_filename": html_filename,
                "headings": headings,
                "content": content,
                "path": str(md_file),
            })
    articles.sort(key=lambda a: (a["order"], a["filename"]))
    return articles


def build_snb_html(articles, current_file=None):
    """Generate sidebar navigation HTML."""
    snb = []
    snb.append('<nav class="snb">')
    snb.append('  <div class="snb-header">')
    snb.append("    <h1>Economic KB</h1>")
    snb.append("    <p>경제 지식 베이스</p>")
    snb.append("  </div>")
    snb.append(f'  <a class="snb-link{" active" if current_file == "index.html" else ""}" href="index.html">홈</a>')

    current_category = None
    for article in articles:
        if article["category"] != current_category:
            if current_category is not None:
                snb.append("  </div>")
            current_category = article["category"]
            snb.append('  <div class="snb-category">')
            snb.append(f'    <div class="snb-category-title">{article["category_name"]}</div>')

        active = " active" if current_file == article["html_filename"] else ""
        snb.append(f'    <a class="snb-link{active}" href="{article["html_filename"]}">{article["title"]}</a>')

    if current_category is not None:
        snb.append("  </div>")
    snb.append("</nav>")
    return "\n".join(snb)


def build_page(title, body_html, snb_html):
    """Wrap content in full HTML page."""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} - Economic KB</title>
  <link rel="stylesheet" href="css/style.css">
</head>
<body>
  <button class="snb-toggle" aria-label="메뉴 열기">☰</button>
  <div class="layout">
    {snb_html}
    <main class="main-content">
      {body_html}
    </main>
  </div>
  <script src="js/main.js"></script>
</body>
</html>
"""


def build_article_page(article, snb_html):
    """Build an individual article page."""
    headings = article["headings"]

    # Page TOC
    toc_html = ""
    if headings:
        toc_items = []
        for h in headings:
            anchor = re.sub(r"[^a-zA-Z0-9가-힣\s-]", "", h)
            anchor = re.sub(r"\s+", "-", anchor).lower()
            toc_items.append(f'<li><a href="#{anchor}">{html.escape(h)}</a></li>')
        toc_html = f"""
    <div class="toc-box">
      <h3>목차</h3>
      <ul>
        {"".join(toc_items)}
      </ul>
    </div>"""

    # Article body
    body = parse_markdown(article["content"])

    body_html = f"""
    <article>
      <div class="article-header">
        <span class="category-badge {article['badge']}">{article['category_name']}</span>
        <h1>{html.escape(article['title'])}</h1>
        <div class="article-meta">
          <span>📁 {article['category_name']}</span>
        </div>
      </div>
      {toc_html}
      <div class="article-body">
        {body}
      </div>
    </article>"""

    return build_page(article["title"], body_html, snb_html)


def build_index_page(articles, snb_html):
    """Build the main index page."""
    cards = []
    for article in articles:
        cards.append(f"""
      <a class="index-card" href="{article['html_filename']}">
        <span class="category-badge {article['badge']}">{article['category_name']}</span>
        <h3>{html.escape(article['title'])}</h3>
        <p>{html.escape(article['description'])}</p>
      </a>""")

    body_html = f"""
    <div class="article-header">
      <h1>Economic Knowledge Base</h1>
      <div class="article-meta">
        <span>총 {len(articles)}개의 글</span>
      </div>
    </div>
    <div class="index-grid">
      {"".join(cards)}
    </div>"""

    return build_page("홈", body_html, snb_html)


def main():
    print("🔨 Building Economic Knowledge Base...")

    articles = collect_articles()
    print(f"  Found {len(articles)} articles")

    # Build all SNBs and pages
    # Index page
    snb_html = build_snb_html(articles, "index.html")
    index_html = build_index_page(articles, snb_html)
    (DOCS_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print("  ✅ index.html")

    # Article pages
    for article in articles:
        snb_html = build_snb_html(articles, article["html_filename"])
        page_html = build_article_page(article, snb_html)
        (DOCS_DIR / article["html_filename"]).write_text(page_html, encoding="utf-8")
        print(f"  ✅ {article['html_filename']}")

    # Write manifest for reference
    manifest = [{
        "title": a["title"],
        "category": a["category_name"],
        "file": a["html_filename"],
    } for a in articles]
    (DOCS_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\n✅ Build complete! {len(articles)} articles generated in docs/")


if __name__ == "__main__":
    main()
