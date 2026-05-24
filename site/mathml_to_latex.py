"""MathML -> LaTeX converter.

Targets the subset of MathML that MathJax emits inside <mjx-assistive-mml>:
  mi, mn, mo, mtext, mspace, mrow, mstyle, msub, msup, msubsup,
  mfrac, msqrt, mroot, munder, mover, munderover, mtable, mtr, mtd, mfenced.

Good enough for Obsidian Publish notes; not a full MathML compliance tool.
"""

from __future__ import annotations

import re
from html import unescape
from xml.etree import ElementTree as ET


# Unicode -> LaTeX command map (for operators, identifiers, ...).
UNI = {
    # Greek letters (lowercase)
    'α': r'\alpha', 'β': r'\beta', 'γ': r'\gamma', 'δ': r'\delta',
    'ε': r'\varepsilon', 'ϵ': r'\epsilon', 'ζ': r'\zeta', 'η': r'\eta',
    'θ': r'\theta', 'ϑ': r'\vartheta', 'ι': r'\iota', 'κ': r'\kappa',
    'λ': r'\lambda', 'μ': r'\mu', 'ν': r'\nu', 'ξ': r'\xi',
    'π': r'\pi', 'ϖ': r'\varpi', 'ρ': r'\rho', 'ϱ': r'\varrho',
    'σ': r'\sigma', 'ς': r'\varsigma', 'τ': r'\tau', 'υ': r'\upsilon',
    'φ': r'\varphi', 'ϕ': r'\phi', 'χ': r'\chi', 'ψ': r'\psi', 'ω': r'\omega',
    # Greek uppercase
    'Γ': r'\Gamma', 'Δ': r'\Delta', 'Θ': r'\Theta', 'Λ': r'\Lambda',
    'Ξ': r'\Xi', 'Π': r'\Pi', 'Σ': r'\Sigma', 'Υ': r'\Upsilon',
    'Φ': r'\Phi', 'Ψ': r'\Psi', 'Ω': r'\Omega',
    # Operators
    '−': '-', '×': r'\times', '÷': r'\div', '·': r'\cdot', '⋅': r'\cdot',
    '∗': r'\ast', '⊕': r'\oplus', '⊗': r'\otimes', '⊙': r'\odot',
    '∘': r'\circ', '±': r'\pm', '∓': r'\mp',
    '≤': r'\le', '≥': r'\ge', '≠': r'\ne', '≈': r'\approx', '≡': r'\equiv',
    '≪': r'\ll', '≫': r'\gg', '∼': r'\sim', '≃': r'\simeq', '≅': r'\cong',
    '∝': r'\propto',
    '∈': r'\in', '∉': r'\notin', '∋': r'\ni', '⊂': r'\subset', '⊆': r'\subseteq',
    '⊃': r'\supset', '⊇': r'\supseteq', '∪': r'\cup', '∩': r'\cap',
    '∅': r'\varnothing', '∀': r'\forall', '∃': r'\exists', '¬': r'\neg',
    '∧': r'\land', '∨': r'\lor',
    '⇒': r'\Rightarrow', '⇐': r'\Leftarrow', '⇔': r'\Leftrightarrow',
    '→': r'\to', '←': r'\leftarrow', '↔': r'\leftrightarrow',
    '↦': r'\mapsto', '↑': r'\uparrow', '↓': r'\downarrow',
    '∞': r'\infty', '∂': r'\partial', '∇': r'\nabla',
    '∑': r'\sum', '∏': r'\prod', '∫': r'\int', '∮': r'\oint',
    '√': r'\sqrt{}',  # rare as raw char
    '…': r'\dots', '⋯': r'\cdots', '⋮': r'\vdots', '⋱': r'\ddots',
    '∥': r'\|', '∣': r'\mid', '‖': r'\|',
    '⟨': r'\langle', '⟩': r'\rangle', '⌊': r'\lfloor', '⌋': r'\rfloor',
    '⌈': r'\lceil', '⌉': r'\rceil',
    "′": "'", "″": "''", "‴": "'''",
    '⁡': '',  # invisible function application
    '⁢': '',  # invisible times
    '⁣': '',  # invisible separator
    '⁤': '',  # invisible plus
    '\xa0': ' ',   # nbsp
    ' ': r'\,', ' ': r'\,', ' ': r'\,', ' ': r'\;',
    # Blackboard / common script
    'ℝ': r'\mathbb{R}', 'ℕ': r'\mathbb{N}', 'ℤ': r'\mathbb{Z}',
    'ℚ': r'\mathbb{Q}', 'ℂ': r'\mathbb{C}', '𝔼': r'\mathbb{E}',
    'ℙ': r'\mathbb{P}',
    # Misc letter-like
    'ℓ': r'\ell', 'ℏ': r'\hbar', 'ℵ': r'\aleph', 'ℑ': r'\Im', 'ℜ': r'\Re',
    '∗': r'\ast', '◦': r'\circ',
    # Arrows / extras
    '⊤': r'\top',
    '⊥': r'\perp',
    '⇌': r'\rightleftharpoons', '⟶': r'\longrightarrow', '⟵': r'\longleftarrow',
    '⟷': r'\longleftrightarrow', '⟹': r'\Longrightarrow',
    '⊥': r'\perp', '⟂': r'\perp', '⊢': r'\vdash', '⊨': r'\vDash',
    '⊕': r'\oplus', '⊖': r'\ominus',
}

# Mathematical Alphanumeric Symbols block (U+1D400 ... U+1D7FF):
# convert italic / bold / etc. letters back to plain LaTeX.
def _normalize_math_alpha(ch: str) -> str:
    cp = ord(ch)
    # Mathematical Italic A-Z (U+1D434–U+1D44D, hole at U+1D455 -> h)
    if 0x1D434 <= cp <= 0x1D44D:
        if cp == 0x1D455:  # reserved, maps to plain h
            return 'h'
        return chr(ord('A') + (cp - 0x1D434))
    # Mathematical Italic a-z (U+1D44E–U+1D467)
    if 0x1D44E <= cp <= 0x1D467:
        return chr(ord('a') + (cp - 0x1D44E))
    # Mathematical Bold A-Z (U+1D400–U+1D419)
    if 0x1D400 <= cp <= 0x1D419:
        return r'\mathbf{' + chr(ord('A') + (cp - 0x1D400)) + '}'
    if 0x1D41A <= cp <= 0x1D433:
        return r'\mathbf{' + chr(ord('a') + (cp - 0x1D41A)) + '}'
    return ch


def _to_latex_text(s: str) -> str:
    out = []
    for ch in s:
        if ch in UNI:
            out.append(UNI[ch])
        elif ord(ch) >= 0x1D400:
            out.append(_normalize_math_alpha(ch))
        else:
            out.append(ch)
    return ''.join(out)


def _strip_ns(tag: str) -> str:
    return tag.split('}', 1)[-1] if '}' in tag else tag


def _text(el) -> str:
    return (el.text or '').strip()


def _children(el):
    return [c for c in el if isinstance(c.tag, str)]


_MACRO_TAIL = re.compile(r'\\[A-Za-z]+$')


def _join(parts):
    """Concatenate latex fragments, inserting a space between a TeX macro
    (e.g. ``\\cdot``) and a following identifier/digit, so we don't get
    ``\\cdotmin``.
    """
    out = ''
    for p in parts:
        if not p:
            continue
        if out and _MACRO_TAIL.search(out) and p[:1].isalpha():
            out += ' '
        out += p
    return out


def _convert(el) -> str:
    tag = _strip_ns(el.tag)
    kids = _children(el)

    if tag == 'math':
        return _join(_convert(c) for c in kids)

    if tag in ('mrow', 'mstyle', 'mpadded', 'menclose', 'merror'):
        return _join(_convert(c) for c in kids)

    if tag in ('mi',):
        t = _to_latex_text(_text(el))
        # Multi-letter identifier -> \mathrm{}
        # (e.g. "sin", "log", "softmax")
        if len(t) > 1 and t.isalpha() and t.isascii():
            known_func = {'sin','cos','tan','cot','sec','csc',
                          'sinh','cosh','tanh','log','ln','lg','exp',
                          'min','max','arg','det','dim','ker','lim',
                          'sup','inf','gcd'}
            if t in known_func:
                return '\\' + t
            return r'\mathrm{' + t + '}'
        return t

    if tag == 'mn':
        return _to_latex_text(_text(el))

    if tag == 'mo':
        t = _text(el)
        t = unescape(t)
        # Stretchy delimiter info is in attrs; ignore for now.
        return _to_latex_text(t)

    if tag == 'mtext':
        t = _text(el)
        if not t:
            return ''
        return r'\text{' + t + '}'

    if tag == 'mspace':
        # interpret @width
        w = el.attrib.get('width', '')
        if 'thin' in w or '0.16' in w: return r'\,'
        if 'medium' in w or '0.22' in w: return r'\:'
        if 'thick' in w or '0.27' in w: return r'\;'
        return ' '

    if tag == 'msub':
        if len(kids) >= 2:
            base, sub = kids[0], kids[1]
            return f'{_wrap(base)}_{{{_convert(sub)}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'msup':
        if len(kids) >= 2:
            base, sup = kids[0], kids[1]
            return f'{_wrap(base)}^{{{_convert(sup)}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'msubsup':
        if len(kids) >= 3:
            base, sub, sup = kids[0], kids[1], kids[2]
            return f'{_wrap(base)}_{{{_convert(sub)}}}^{{{_convert(sup)}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'mfrac':
        if len(kids) >= 2:
            return f'\\frac{{{_convert(kids[0])}}}{{{_convert(kids[1])}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'msqrt':
        return f'\\sqrt{{{_join(_convert(c) for c in kids)}}}'

    if tag == 'mroot':
        if len(kids) >= 2:
            return f'\\sqrt[{_convert(kids[1])}]{{{_convert(kids[0])}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'munder':
        if len(kids) >= 2:
            base, sub = kids[0], kids[1]
            base_txt = _convert(base).strip()
            # Common: \sum, \prod, \lim etc with under -> _{...}
            if base_txt in (r'\sum', r'\prod', r'\int', r'\lim',
                            r'\bigcup', r'\bigcap', r'\max', r'\min',
                            r'\arg', r'\sup', r'\inf'):
                return f'{base_txt}_{{{_convert(sub)}}}'
            return f'\\underset{{{_convert(sub)}}}{{{base_txt}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'mover':
        if len(kids) >= 2:
            base, sup = kids[0], kids[1]
            sup_txt = _convert(sup).strip()
            base_txt = _convert(base).strip()
            # Common accents
            accent_map = {
                '^': r'\hat', '~': r'\tilde', '¯': r'\bar', '˙': r'\dot',
                '¨': r'\ddot', '→': r'\vec', '←': r'\overleftarrow',
                '↔': r'\overleftrightarrow', '⏞': r'\overbrace',
            }
            if sup_txt in accent_map:
                return f'{accent_map[sup_txt]}{{{base_txt}}}'
            if base_txt in (r'\sum', r'\prod', r'\int', r'\lim'):
                return f'{base_txt}^{{{sup_txt}}}'
            return f'\\overset{{{sup_txt}}}{{{base_txt}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'munderover':
        if len(kids) >= 3:
            base, sub, sup = kids[0], kids[1], kids[2]
            base_txt = _convert(base).strip()
            if base_txt in (r'\sum', r'\prod', r'\int', r'\lim',
                            r'\bigcup', r'\bigcap'):
                return f'{base_txt}_{{{_convert(sub)}}}^{{{_convert(sup)}}}'
            return f'\\underset{{{_convert(sub)}}}{{\\overset{{{_convert(sup)}}}{{{base_txt}}}}}'
        return _join(_convert(c) for c in kids)

    if tag == 'mfenced':
        opn = el.attrib.get('open', '(')
        cls = el.attrib.get('close', ')')
        sep = el.attrib.get('separators', ',')
        parts = [_convert(c) for c in kids]
        body = sep.join(parts) if len(sep) == 1 else sep.join(parts)
        return f'{_to_latex_text(opn)}{body}{_to_latex_text(cls)}'

    if tag == 'mtable':
        rows = []
        for row in kids:
            if _strip_ns(row.tag) != 'mtr':
                continue
            cells = [_convert(c) for c in _children(row) if _strip_ns(c.tag) == 'mtd']
            rows.append(' & '.join(cells))
        return r'\begin{matrix}' + r' \\ '.join(rows) + r'\end{matrix}'

    if tag == 'mtr':
        cells = [_convert(c) for c in kids if _strip_ns(c.tag) == 'mtd']
        return ' & '.join(cells)

    if tag == 'mtd':
        return _join(_convert(c) for c in kids)

    # Fallback: just concat children + own text
    txt = _to_latex_text(_text(el))
    inner = _join(_convert(c) for c in kids)
    return txt + inner


def _wrap(el) -> str:
    """Wrap base of sub/sup in braces if it's complex."""
    s = _convert(el)
    # Single token? Don't wrap.
    if re.fullmatch(r'[A-Za-z0-9]|\\[A-Za-z]+|\\mathbb\{.\}|\\mathrm\{[^}]+\}', s):
        return s
    return '{' + s + '}'


def mathml_to_latex(mathml_str: str) -> str:
    """Convert a MathML string (whole <math>...</math>) to LaTeX source."""
    # Strip xmlns to make ET parsing predictable
    s = re.sub(r'\sxmlns(:\w+)?="[^"]*"', '', mathml_str)
    try:
        root = ET.fromstring(s)
    except ET.ParseError:
        # try wrapping
        try:
            root = ET.fromstring('<math>' + s + '</math>')
        except ET.ParseError:
            return ''
    latex = _convert(root).strip()
    # Collapse repeated whitespace but keep single spaces.
    latex = re.sub(r'[ \t]+', ' ', latex)
    # Tidy up spaces directly before sub/sup operators.
    latex = re.sub(r' +(_|\^)', r'\1', latex)
    # Drop stray space before/after braces.
    latex = re.sub(r'\{ +', '{', latex)
    latex = re.sub(r' +\}', '}', latex)
    return latex.strip()


if __name__ == '__main__':
    # quick self-tests
    tests = [
        ('<math><mi>x</mi></math>', 'x'),
        ('<math><msub><mi>x</mi><mi>i</mi></msub></math>', 'x_{i}'),
        ('<math><mfrac><mn>1</mn><mn>2</mn></mfrac></math>', r'\frac{1}{2}'),
        ('<math><msqrt><mi>d</mi></msqrt></math>', r'\sqrt{d}'),
        ('<math><mi>Q</mi><mi>K</mi></math>', 'QK'),
    ]
    for mml, exp in tests:
        got = mathml_to_latex(mml)
        status = 'OK ' if got == exp else 'FAIL'
        print(f'{status}  {got!r} (want {exp!r})')
