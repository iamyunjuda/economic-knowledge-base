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
    "economic-theory": {"name": "경제 이론", "icon": "💡", "badge": "badge-theory", "order": 1},
    "economic-news": {"name": "경제 뉴스", "icon": "📰", "badge": "badge-news", "order": 2},
    "trading-journal": {"name": "매매 일지", "icon": "📊", "badge": "badge-journal", "order": 3},
}


def parse_markdown(text):
    """Convert markdown to HTML with support for common syntax."""
    lines = text.split("\n")
    result = []
    in_table = False
    in_ul = False
    in_ol = False
    in_blockquote = False
    in_code_block = False

    for line in lines:
        stripped = line.strip()

        # Code blocks
        if stripped.startswith("```"):
            if in_code_block:
                result.append("</code></pre>")
                in_code_block = False
            else:
                lang = stripped[3:].strip()
                cls = f' class="language-{lang}"' if lang else ""
                result.append(f"<pre><code{cls}>")
                in_code_block = True
            continue

        if in_code_block:
            result.append(html.escape(line))
            continue

        # Empty lines — close open blocks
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
                result.append("</tbody></table></div>")
                in_table = False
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
            raw_text = header_match.group(2)
            content = inline_format(raw_text)
            anchor = make_anchor(raw_text)
            result.append(f'<h{level} id="{anchor}">{content}</h{level}>')
            continue

        # Table
        if "|" in stripped and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if all(re.match(r"^[-:]+$", c) for c in cells):
                continue  # separator row
            if not in_table:
                result.append('<div class="table-wrapper"><table>')
                in_table = True
                row = "".join(f"<th>{inline_format(c)}</th>" for c in cells)
                result.append(f"<thead><tr>{row}</tr></thead><tbody>")
            else:
                row = "".join(f"<td>{inline_format(c)}</td>" for c in cells)
                result.append(f"<tr>{row}</tr>")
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
            result.append(f"<p>{inline_format(stripped[1:].strip())}</p>")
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
        result.append("</tbody></table></div>")
    if in_code_block:
        result.append("</code></pre>")

    return "\n".join(result)


def inline_format(text):
    """Apply inline markdown formatting."""
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return text


def make_anchor(text):
    """Create URL-safe anchor from heading text."""
    clean = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    clean = re.sub(r"\*(.+?)\*", r"\1", clean)
    anchor = re.sub(r"[^a-zA-Z0-9가-힣\s-]", "", clean)
    anchor = re.sub(r"\s+", "-", anchor).strip("-").lower()
    return anchor


def extract_title(text):
    """Extract the first H1 title from markdown."""
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else "Untitled"


def extract_description(text):
    """Extract first meaningful paragraph as description."""
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and not stripped.startswith("-") and stripped != "---" and not stripped.startswith("*작성일"):
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped)
            clean = re.sub(r"\*(.+?)\*", r"\1", clean)
            clean = re.sub(r"^\d+\.", "", clean).strip()
            if len(clean) > 120:
                clean = clean[:120] + "..."
            return clean
    return ""


def extract_headings(text):
    """Extract H2 headings for page TOC."""
    return re.findall(r"^##\s+(.+)$", text, re.MULTILINE)


def count_words(text):
    """Rough word/character count for reading time estimate."""
    clean = re.sub(r"[#*\-|`>\[\]\(\)]", "", text)
    chars = len(clean.replace(" ", "").replace("\n", ""))
    return max(1, chars // 500)  # ~500 chars/min for Korean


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
            reading_min = count_words(content)
            html_filename = md_file.stem + ".html"
            articles.append({
                "title": title,
                "description": desc,
                "category": category_dir,
                "category_name": meta["name"],
                "category_icon": meta["icon"],
                "badge": meta["badge"],
                "order": meta["order"],
                "filename": md_file.name,
                "html_filename": html_filename,
                "headings": headings,
                "reading_min": reading_min,
                "content": content,
                "path": str(md_file),
            })
    articles.sort(key=lambda a: (a["order"], a["filename"]))
    return articles


def build_snb_html(articles, current_file=None):
    """Generate sidebar navigation HTML."""
    lines = []
    lines.append('<nav class="snb">')
    lines.append('  <div class="snb-header">')
    lines.append('    <h1>Economic KB</h1>')
    lines.append('    <p>경제 지식 베이스</p>')
    lines.append('  </div>')
    lines.append('  <div class="snb-nav">')

    active = " active" if current_file == "index.html" else ""
    lines.append(f'    <a class="snb-home{active}" href="index.html"><span class="icon">🏠</span> 홈</a>')

    current_category = None
    for article in articles:
        if article["category"] != current_category:
            if current_category is not None:
                lines.append("    </div>")
            current_category = article["category"]
            lines.append('    <div class="snb-category">')
            lines.append(f'      <div class="snb-category-title">{article["category_icon"]} {article["category_name"]}</div>')

        active = " active" if current_file == article["html_filename"] else ""
        lines.append(f'      <a class="snb-link{active}" href="{article["html_filename"]}">{html.escape(article["title"])}</a>')

    if current_category is not None:
        lines.append("    </div>")

    lines.append('  </div>')
    lines.append('  <div class="snb-footer"><p>Economic Knowledge Base</p></div>')
    lines.append('</nav>')
    return "\n".join(lines)


def build_page(title, body_html, snb_html, has_progress=False):
    """Wrap content in full HTML page."""
    progress = '<div class="reading-progress"></div>' if has_progress else ''
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} - Economic KB</title>
  <link rel="stylesheet" href="css/style.css">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📊</text></svg>">
</head>
<body>
  {progress}
  <button class="snb-toggle" aria-label="메뉴 열기">☰</button>
  <div class="snb-overlay"></div>
  <div class="layout">
    {snb_html}
    <main class="main-content">
      {body_html}
      <footer class="page-footer">
        <p>Economic Knowledge Base</p>
      </footer>
    </main>
  </div>
  <button class="back-to-top" aria-label="맨 위로">↑</button>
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
            anchor = make_anchor(h)
            toc_items.append(f'        <li><a href="#{anchor}">{html.escape(h)}</a></li>')
        toc_html = f"""
      <div class="toc-box">
        <h3>목차</h3>
        <ul>
{chr(10).join(toc_items)}
        </ul>
      </div>"""

    body = parse_markdown(article["content"])

    body_html = f"""
      <article>
        <div class="article-header">
          <span class="category-badge {article['badge']}">{article['category_icon']} {article['category_name']}</span>
          <h1>{html.escape(article['title'])}</h1>
          <div class="article-meta">
            <span class="article-meta-item"><span class="icon">📁</span> {article['category_name']}</span>
            <span class="article-meta-item"><span class="icon">⏱</span> {article['reading_min']}분 읽기</span>
          </div>
        </div>
        {toc_html}
        <div class="article-body">
          {body}
        </div>
      </article>"""

    return build_page(article["title"], body_html, snb_html, has_progress=True)


def build_index_page(articles, snb_html):
    """Build the main index page."""

    # Group by category
    by_category = {}
    for a in articles:
        by_category.setdefault(a["category"], []).append(a)

    # Stats
    cat_counts = {cat: len(arts) for cat, arts in by_category.items()}
    total = len(articles)

    stats_items = []
    stats_items.append(f'<div class="stat-item"><div class="stat-number">{total}</div><div class="stat-label">총 글</div></div>')
    for cat_key in ["economic-theory", "economic-news", "trading-journal"]:
        if cat_key in CATEGORIES:
            cnt = cat_counts.get(cat_key, 0)
            stats_items.append(f'<div class="stat-item"><div class="stat-number">{cnt}</div><div class="stat-label">{CATEGORIES[cat_key]["name"]}</div></div>')

    # Sections by category
    sections_html = []
    for cat_key in ["economic-theory", "economic-news", "trading-journal"]:
        cat_articles = by_category.get(cat_key, [])
        if not cat_articles:
            continue
        meta = CATEGORIES[cat_key]
        cards = []
        for a in cat_articles:
            cards.append(f"""
          <a class="index-card" href="{a['html_filename']}">
            <span class="category-badge {a['badge']}">{a['category_icon']} {a['category_name']}</span>
            <h3>{html.escape(a['title'])}</h3>
            <p>{html.escape(a['description'])}</p>
            <span class="card-arrow">읽기 →</span>
          </a>""")

        sections_html.append(f"""
      <div class="index-section">
        <div class="index-section-header">
          <h2>{meta['icon']} {meta['name']}</h2>
          <span class="index-section-count">{len(cat_articles)}개</span>
        </div>
        <div class="index-grid">
          {"".join(cards)}
        </div>
      </div>""")

    body_html = f"""
      <div class="index-hero">
        <h1>Economic<br>Knowledge Base</h1>
        <p class="subtitle">경제 이론 · 뉴스 분석 · 매매 일지</p>
        <div class="index-stats">
          {"".join(stats_items)}
        </div>
      </div>
      {"".join(sections_html)}"""

    return build_page("홈", body_html, snb_html)


def main():
    print("Building Economic Knowledge Base...")

    articles = collect_articles()
    print(f"  Found {len(articles)} articles")

    # Ensure output dirs exist
    (DOCS_DIR / "css").mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "js").mkdir(parents=True, exist_ok=True)

    # Index page
    snb_html = build_snb_html(articles, "index.html")
    index_html = build_index_page(articles, snb_html)
    (DOCS_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print("  -> index.html")

    # Article pages
    for article in articles:
        snb_html = build_snb_html(articles, article["html_filename"])
        page_html = build_article_page(article, snb_html)
        (DOCS_DIR / article["html_filename"]).write_text(page_html, encoding="utf-8")
        print(f"  -> {article['html_filename']}")

    # Write manifest
    manifest = [{
        "title": a["title"],
        "category": a["category_name"],
        "file": a["html_filename"],
        "reading_min": a["reading_min"],
    } for a in articles]
    (DOCS_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"\nBuild complete! {len(articles)} articles -> docs/")


if __name__ == "__main__":
    main()
