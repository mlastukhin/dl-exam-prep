"""One-off: split the converted Obsidian transformer lecture
into the 3 tickets of cluster 8 and write конспекты/08_трансформер.md.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
HTML = ROOT / "11. Токенизация, механизм внимания и архитектура трансформера - cudl2026 - Obsidian Publish.html"
OUT  = ROOT / 'конспекты' / '08_трансформер.md'
RAW  = Path('/tmp/transformer_raw.md')

# 1. Generate raw markdown (if not fresh)
subprocess.check_call([sys.executable, str(SITE / 'obsidian_to_md.py'),
                       str(HTML), '-o', str(RAW)])

src = RAW.read_text(encoding='utf-8')

# 2. Split by ## headings into sections
# Each section starts at a line matching ^## (not ###)
parts = re.split(r'(?m)^## (?!##)', src)
# parts[0] is whatever was before the first '## ' (the top h1 lines).
# Each subsequent part is "Heading...\nbody"
header = parts[0]                       # contains the # H1
sections = ['## ' + p for p in parts[1:]]


def section_title(sec: str) -> str:
    line = sec.splitlines()[0]
    # Strip leading '## '
    return line[3:].strip()


# 3. Group by which ticket they belong to.
# Section numbers come from the original lecture: '1. ...' through '20. ...',
# plus a few unnumbered intro sections we want to keep at the very top.
intro_titles = {
    'зачем мы разбираем эту тему и как устроена логика главы',
    'почему токенизация — это часть модели, а не просто предобработка',
}

ticket_37_nums = {6, 7, 8, 9}        # attention basics + MHA
ticket_38_nums = {10, 12, 14}        # transformer block, attention kinds, training
ticket_39_nums = {11, 13, 15}        # positional info, output layer, why won

dropped_nums = {1, 2, 3, 4, 5,       # tokenization (cluster 7)
                16, 17, 18, 19, 20}  # appendices / boilerplate

intro_blocks   = []
ticket_37_blocks = []
ticket_38_blocks = []
ticket_39_blocks = []

for sec in sections:
    title = section_title(sec)
    norm = title.lower().strip()
    # Walkthrough section -> drop (it's a recap)
    if norm.startswith('walkthrough'):
        continue
    # Match leading number "N. ..."
    m = re.match(r'(\d+)\.\s', title)
    if not m:
        # An unnumbered section. Keep only the intro ones.
        if norm in intro_titles:
            intro_blocks.append(sec)
        continue
    num = int(m.group(1))
    if num in dropped_nums:
        continue
    if num in ticket_37_nums:
        ticket_37_blocks.append(sec)
    elif num in ticket_38_nums:
        ticket_38_blocks.append(sec)
    elif num in ticket_39_nums:
        ticket_39_blocks.append(sec)


def demote(sec: str) -> str:
    """Демотируем все ## -> ###, ### -> #### и т.п., чтобы они стали
    подзаголовками внутри билета."""
    out = []
    for ln in sec.split('\n'):
        m = re.match(r'^(#+) ', ln)
        if m:
            ln = '#' + ln
        out.append(ln)
    return '\n'.join(out)


def join(blocks):
    return '\n\n'.join(demote(b).strip() for b in blocks).strip()


# 4. Build the new файл
output = []
output.append('# Кластер 8. Трансформер (билеты 37–39)\n')
output.append('## Ядро темы\n')
output.append(
    'Трансформер — архитектура, в которой каждый токен может «посмотреть» '
    'на любой другой за один шаг, а все позиции обрабатываются параллельно. '
    'Сердце — **scaled dot-product attention** '
    r'$A(Q,K,V) = \mathrm{softmax}\!\left(\tfrac{Q K^\top}{\sqrt{d_k}}\right) V$, '
    'обёрнутое в multi-head, поверх — FFN, residual и LayerNorm. '
    'Чтобы attention перестал быть permutation-invariant, к эмбеддингам '
    'добавляют **позиционную информацию** (синусоиды, RoPE, ALiBi). '
    'Маска делает self-attention каузальным для GPT-семейства, '
    'cross-attention связывает энкодер с декодером в T5/BART.\n'
)

output.append('---\n')
output.append('## Вводный контекст\n')
output.append(join(intro_blocks))
output.append('\n---\n')

output.append('## Билет 37. Attention. Query, Key, Value, scaled dot-product, multi-head.\n')
output.append(join(ticket_37_blocks))
output.append('\n---\n')

output.append('## Билет 38. Трансформер. Self / masked / cross-attention, FFN, residual, LayerNorm.\n')
output.append(join(ticket_38_blocks))
output.append('\n---\n')

output.append('## Билет 39. Позиционная информация. PE, RoPE, ALiBi, выходной слой.\n')
output.append(join(ticket_39_blocks))
output.append('\n---\n')

output.append('## Что часто спрашивают\n')
output.append('''- **Зачем делить на $\\sqrt{d_k}$?** Иначе с ростом $d_k$ дисперсия скалярных произведений растёт линейно, softmax насыщается, градиенты затухают.
- **Чем отличается self / masked / cross-attention?** Источник $Q, K, V$: одни и те же входы / одни и те же + каузальная маска / $Q$ от декодера, $K, V$ от энкодера.
- **Почему именно multi-head, а не один большой head?** Разные головы учат разные «связи» (синтаксис, дальние зависимости, co-reference). Эмпирически работает заметно лучше.
- **Что даёт LayerNorm перед/после attention (Pre-LN vs Post-LN)?** Pre-LN стабильнее на больших моделях — у вас всегда есть «чистый» residual-путь без norm, и градиент не взрывается.
- **Зачем позиционные эмбеддинги, если attention видит все позиции?** Без них модель permutation-invariant: для неё «кот укусил собаку» = «собака укусила кота».
- **RoPE vs sinusoidal PE — в чём идея RoPE?** Вместо добавления отдельного вектора $p_i$ компоненты $q$ и $k$ поворачиваются на угол, зависящий от позиции; скалярное произведение тогда естественно зависит от **относительного** расстояния.
- **Зачем gradient clipping и warmup?** На старте обучения градиенты бывают большими и нестабильными — warmup плавно вводит большой LR, clipping не даёт одному батчу испортить веса.
- **Сложность self-attention?** $O(T^2 d)$ из-за матрицы $QK^\\top$ размера $T \\times T$ — основное узкое место для длинных контекстов.''')

output.append('\n## Self-check\n')
output.append('''<ol>
<li>Запиши формулу scaled dot-product attention и объясни роль каждой матрицы и масштабирующего множителя.</li>
<li>Что произойдёт, если убрать LayerNorm? А если убрать residual? Как это влияет на глубину, которую можно стабильно обучать?</li>
<li>Чем self-attention в энкодере отличается от masked self-attention в декодере? Где появляется cross-attention?</li>
<li>Почему чистый self-attention permutation-invariant и какие способы внести позицию ты знаешь (PE Vaswani, learned, RoPE, ALiBi)?</li>
<li>Объясни идею Multi-Head Attention: размерность каждой головы, конкатенация, итоговая матрица $W^O$.</li>
<li>Как устроен FFN внутри блока (две линейные операции, активация, $d_\\text{model} \\to d_{ff} \\to d_\\text{model}$)?</li>
<li>Покажи, как из последнего скрытого состояния получают распределение над словарём (LayerNorm → линейное → softmax, tied weights).</li>
<li>Что такое KV-cache и почему хранят именно $K$ и $V$, а не $Q$?</li>
<li>Чем LoRA отличается от полного fine-tune и почему она работает «достаточно хорошо»?</li>
<li>Сложность self-attention по времени и по памяти. Что меняется при $T \\to 10^5$?</li>
</ol>''')

OUT.write_text('\n\n'.join(output) + '\n', encoding='utf-8')
print(f'Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KB)')
