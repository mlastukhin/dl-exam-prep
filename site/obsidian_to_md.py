"""Convert Obsidian Publish single-page HTML -> Markdown with LaTeX formulas.

Each top-level node inside ``div.markdown-preview-section`` is wrapped by
Obsidian Publish in ``<div class="el-{type}">`` where ``{type}`` is one of:
``h1`` ... ``h6``, ``p``, ``ul``, ``ol``, ``pre``, ``blockquote``, ``table``,
``hr``, ``div``, ``mathblock``, ``embed``, ``img``, ``frontmatter``, etc.

We walk those blocks in order and emit Markdown.

Inline elements supported: ``strong``, ``em``, ``code``, ``a``, ``img``, ``br``,
``mark``, plus ``<mjx-container>`` (replaced by ``$LaTeX$`` / ``$$LaTeX$$``).
"""

from __future__ import annotations

import re
import sys
import argparse
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathml_to_latex import mathml_to_latex  # noqa: E402


# ── Math handling ──────────────────────────────────────────────────────────

def _math_from_container(node: Tag) -> tuple[str, bool]:
    """Return (latex, is_block) for a <mjx-container>."""
    mathml = node.select_one('math')
    latex = mathml_to_latex(str(mathml)) if mathml else ''
    is_block = False
    # display attr on <mjx-container> or on <mjx-assistive-mml>
    for tag in (node, node.select_one('mjx-assistive-mml')):
        if not tag: continue
        if tag.get('display') == 'block' or 'mjx-block' in (tag.get('class') or []):
            is_block = True
            break
    # ``el-mathblock`` wrapper is the strongest signal for display mode
    parent = node.parent
    while parent and getattr(parent, 'get', None):
        cls = parent.get('class') or []
        if any('mathblock' in c for c in cls):
            is_block = True
            break
        if any(c.startswith('el-') for c in cls):
            break
        parent = parent.parent
    return latex, is_block


# ── Inline conversion ─────────────────────────────────────────────────────

INLINE_MAP = {
    'strong': ('**', '**'),
    'b': ('**', '**'),
    'em': ('*', '*'),
    'i': ('*', '*'),
    'mark': ('==', '=='),
    'del': ('~~', '~~'),
    's': ('~~', '~~'),
    'sub': ('<sub>', '</sub>'),
    'sup': ('<sup>', '</sup>'),
}


def inline_to_md(node) -> str:
    """Convert an inline DOM subtree to Markdown text."""
    parts: list[str] = []
    for child in node.children:
        parts.append(_inline_node(child))
    return ''.join(parts).strip('\n')


def _inline_node(child) -> str:
    if isinstance(child, NavigableString):
        text = str(child)
        # Collapse whitespace around but preserve internal spaces
        return re.sub(r'\s+', ' ', text)
    if not isinstance(child, Tag):
        return ''

    name = child.name.lower()

    # Math: replace whole container with $...$ / $$...$$
    if name == 'mjx-container':
        latex, is_block = _math_from_container(child)
        if not latex:
            return ''
        if is_block:
            return f'\n\n$$\n{latex}\n$$\n\n'
        return f'${latex}$'

    # Skip MathJax internals that may leak outside mjx-container (rare).
    if name.startswith('mjx-') or name in ('math',):
        return ''

    # Wikilinks rendered by Obsidian as <a data-href="...">
    if name == 'a':
        href = child.get('href') or child.get('data-href') or ''
        text = inline_to_md(child)
        if not text:
            text = href
        if not href:
            return text
        # Internal wiki links (relative): keep just the text
        if not href.startswith(('http://', 'https://', '/', '#')):
            return text
        return f'[{text}]({href})'

    if name == 'img':
        src = child.get('src') or child.get('data-src') or ''
        alt = child.get('alt') or ''
        return f'![{alt}]({src})'

    if name == 'br':
        return '  \n'

    if name == 'code':
        text = child.get_text()
        return f'`{text}`'

    if name in INLINE_MAP:
        op, cl = INLINE_MAP[name]
        return op + inline_to_md(child) + cl

    if name == 'span':
        # Common decorative spans -> drop wrapping, keep content
        return inline_to_md(child)

    # Fallback
    return inline_to_md(child)


# ── Block conversion ──────────────────────────────────────────────────────

def list_to_md(node: Tag, ordered: bool = False, depth: int = 0) -> str:
    out = []
    idx = 1
    indent = '  ' * depth
    for li in node.find_all('li', recursive=False):
        marker = f'{idx}. ' if ordered else '- '
        # Pull out nested lists, render them after the li content
        nested = []
        for nb in list(li.find_all(['ul', 'ol'], recursive=False)):
            nested.append((nb.name == 'ol', nb.extract()))
        content = inline_to_md(li).strip()
        content = re.sub(r'\s+', ' ', content)
        out.append(f'{indent}{marker}{content}')
        for is_ord, nb in nested:
            out.append(list_to_md(nb, ordered=is_ord, depth=depth + 1))
        idx += 1
    return '\n'.join(out)


def table_to_md(table: Tag) -> str:
    rows = table.find_all('tr')
    if not rows:
        return ''
    lines = []
    head_done = False
    for ri, row in enumerate(rows):
        cells = row.find_all(['th', 'td'])
        if not cells:
            continue
        line = '| ' + ' | '.join(inline_to_md(c).strip().replace('|', '\\|') or ' ' for c in cells) + ' |'
        lines.append(line)
        if not head_done and (row.find('th') or ri == 0):
            sep = '| ' + ' | '.join('---' for _ in cells) + ' |'
            lines.append(sep)
            head_done = True
    if not head_done:
        # Synthesize a header row from first row
        first = rows[0].find_all(['th', 'td'])
        sep = '| ' + ' | '.join('---' for _ in first) + ' |'
        lines.insert(1, sep)
    return '\n'.join(lines)


def block_to_md(node: Tag) -> str:
    """Convert a single ``div.el-*`` (or other block) to Markdown."""
    cls = node.get('class') or []
    el_type = next((c[3:] for c in cls if c.startswith('el-')), None)

    # Find the actual content tag inside the el-* wrapper.
    # We try the heading/paragraph/list/etc. inside, then fall back to node.
    if el_type in {'h1','h2','h3','h4','h5','h6'}:
        h = node.find(el_type) or node
        text = inline_to_md(h).strip()
        # Strip trailing pilcrow / link icon left by Obsidian
        text = re.sub(r'\s*[¶¶#]\s*$', '', text).strip()
        level = int(el_type[1])
        return '#' * level + ' ' + text

    if el_type == 'p':
        p = node.find('p') or node
        text = inline_to_md(p).strip()
        return text

    if el_type == 'ul':
        ul = node.find('ul') or node
        return list_to_md(ul, ordered=False)

    if el_type == 'ol':
        ol = node.find('ol') or node
        return list_to_md(ol, ordered=True)

    if el_type == 'pre':
        pre = node.find('pre') or node
        code = pre.find('code')
        lang = ''
        if code and code.get('class'):
            for c in code.get('class'):
                if c.startswith('language-'):
                    lang = c[len('language-'):]
                    break
        text = (code or pre).get_text()
        return f'```{lang}\n{text.rstrip()}\n```'

    if el_type == 'blockquote':
        bq = node.find('blockquote') or node
        text = inline_to_md(bq).strip()
        return '\n'.join('> ' + ln for ln in text.split('\n'))

    if el_type == 'table':
        tbl = node.find('table') or node
        return table_to_md(tbl)

    if el_type == 'hr':
        return '---'

    if el_type in {'mathblock', 'math'}:
        mc = node.find('mjx-container')
        if mc:
            latex, _ = _math_from_container(mc)
            return f'$$\n{latex}\n$$'
        return ''

    if el_type == 'frontmatter':
        pre = node.find('pre')
        if pre:
            return '---\n' + pre.get_text().rstrip() + '\n---'
        return ''

    if el_type == 'embed':
        # Wiki embed - just drop or fallback to its text
        return inline_to_md(node).strip()

    if el_type in {'callout', 'div'} or el_type is None:
        # Obsidian callouts -> render as blockquote with admonition syntax
        callout = node.find(attrs={'data-callout': True})
        if callout:
            kind = callout.get('data-callout') or 'note'
            title = callout.find(class_='callout-title-inner')
            body = callout.find(class_='callout-content')
            title_txt = inline_to_md(title).strip() if title else kind.title()
            body_txt = inline_to_md(body).strip() if body else ''
            lines = [f'> [!{kind}] {title_txt}'.rstrip()]
            for ln in body_txt.split('\n'):
                lines.append('> ' + ln)
            return '\n'.join(lines)
        # Otherwise, treat children as nested blocks
        chunks = []
        for kid in node.children:
            if isinstance(kid, Tag):
                chunks.append(block_to_md(kid))
        return '\n\n'.join(c for c in chunks if c)

    # Default fallback: serialize inline
    return inline_to_md(node).strip()


# ── Page driver ───────────────────────────────────────────────────────────

def html_to_md(html: str) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    container = soup.select_one('div.markdown-preview-section') or \
                soup.select_one('div.published-container') or soup.body or soup
    # Strip headerlinks and navigation widgets
    for sel in ['.heading-anchor', '.cm-link', '.published-nav',
                '.publish-sidebar', '.mod-frontmatter']:
        for n in container.select(sel):
            n.decompose()

    out_blocks: list[str] = []
    skip_toc = False  # set true while we're inside a Содержание/TOC section
    for child in container.children:
        if not isinstance(child, Tag):
            continue
        cls = child.get('class') or []
        # Skip Obsidian Publish header / footer chrome
        if any(c in cls for c in ('mod-header', 'mod-footer', 'markdown-preview-pusher')):
            continue
        el_type = next((c[3:] for c in cls if c.startswith('el-')), None)

        # Detect TOC heading -> skip until the next heading of same level
        if el_type and el_type.startswith('h'):
            heading_text = child.get_text(' ', strip=True).strip().lower()
            if heading_text in {'содержание', 'оглавление', 'table of contents', 'contents'}:
                skip_toc = True
                continue
            # On any heading, exit TOC-skip mode
            if skip_toc:
                skip_toc = False

        if skip_toc:
            continue

        md = block_to_md(child)
        if md:
            out_blocks.append(md)

    text = '\n\n'.join(out_blocks)
    # Clean up: collapse 3+ newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Fix space before punctuation that BeautifulSoup introduces
    text = re.sub(r' +([,.;:!?])', r'\1', text)
    return text.strip() + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input', help='Path to Obsidian Publish HTML file')
    ap.add_argument('-o', '--output', help='Output markdown path; default = stdout')
    args = ap.parse_args()
    html = Path(args.input).read_text(encoding='utf-8')
    md = html_to_md(html)
    if args.output:
        Path(args.output).write_text(md, encoding='utf-8')
        print(f'Wrote {args.output} ({len(md)} chars)', file=sys.stderr)
    else:
        sys.stdout.write(md)


if __name__ == '__main__':
    main()
