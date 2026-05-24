"""Rebuild конспекты/0X_*.md for all clusters from Obsidian raw markdown
(under /tmp/dl_raw/) plus the existing hand-written Ядро / FAQ / Self-check
from the current .md files.

Strategy:
  - For each cluster, take one or two raw lecture .md sources.
  - Map raw "## N. Heading" sections to the right ticket number.
  - Demote everything (## -> ###, ### -> ####, ...) so the only top-level
    ## headings stay: "Ядро темы", "Билет N. ...", "Что часто спрашивают",
    "Self-check".
  - Pull the hand-written Ядро / Что часто спрашивают / Self-check blocks
    from the existing конспекты/0X_*.md, when they exist there.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = Path('/tmp/dl_raw')
OUT_DIR = ROOT / 'конспекты'


# ── Helpers ───────────────────────────────────────────────────────────────

def split_h2(md: str):
    """Split a markdown text by top-level '## ...' headings.

    Returns (prelude, [(title, body), ...]) where each body INCLUDES the title.
    """
    parts = re.split(r'(?m)^## (?!##)', md)
    prelude = parts[0]
    sections = []
    for p in parts[1:]:
        first_nl = p.find('\n')
        title = p[:first_nl].strip() if first_nl != -1 else p.strip()
        body = '## ' + p
        sections.append((title, body))
    return prelude, sections


def section_number(title: str):
    m = re.match(r'(\d+)(?:\.(\d+))?\.?\s', title)
    if not m:
        return None
    main = int(m.group(1))
    sub = int(m.group(2)) if m.group(2) else 0
    return (main, sub)


def demote(text: str) -> str:
    """Демотируем уровни # на один.  Все ## -> ###, ### -> ####, и т.п."""
    out_lines = []
    for ln in text.split('\n'):
        if re.match(r'^#+\s', ln):
            ln = '#' + ln
        out_lines.append(ln)
    return '\n'.join(out_lines)


def extract_named_blocks(existing_md_path: Path):
    """From the OLD .md, pull out the hand-written
    ## Ядро темы / ## Что часто спрашивают / ## Self-check blocks
    (so we can preserve them in the new file)."""
    if not existing_md_path.exists():
        return {}
    text = existing_md_path.read_text(encoding='utf-8')
    _, secs = split_h2(text)
    blocks = {}
    for title, body in secs:
        key = title.lower().strip()
        if key.startswith('ядро темы'):
            blocks['core'] = body
        elif key.startswith('что часто спрашивают') or key.startswith('частые вопросы'):
            blocks['faq'] = body
        elif key.startswith('self-check'):
            blocks['selfcheck'] = body
    return blocks


def gather(raw_path: Path, picker):
    """Read /tmp/dl_raw/lecN.md, split into sections, return concatenated
    demoted body of sections for which picker(title) is True."""
    if not raw_path.exists() or raw_path.stat().st_size < 100:
        return ''
    text = raw_path.read_text(encoding='utf-8')
    _, secs = split_h2(text)
    chosen = []
    for title, body in secs:
        # always drop boilerplate sections
        norm = title.lower().strip()
        if any(norm.startswith(s) for s in (
                'cheat sheet', 'литература', 'итог', 'дополнение',
                'что нужно вынести', 'walkthrough', 'приложение',
                'содержание', 'оглавление', 'источники',
                'предварительный итог',
                'почему эта лекция фундаментальна',
                'почему эта лекция выглядит',
                'тонкие места',
                'исследовательский и инженерный контекст',
                'исторический контекст',
                'как эти режимы складываются',
                'как эта глава связана с прошлой',
                'почему эта лекция стоит именно здесь',
                'мотивация',
                'почему развернуть картинку в вектор',
                'применение',
                'важно!',
                'что в итоге влияет на устойчивость обучения',
                'ссылки',
                'зачем мы разбираем эту тему',
                'почему трансформер победил',
                'почему трансформеры вытеснили',
                'где рекуррентность всё ещё полезна',
                'как выбирать архитектуру под задачу',
                'почему инференс — это совсем не то же самое',
                'почему после dense-моделей возникает',
        )):
            continue
        if picker(title):
            chosen.append(demote(body))
    return '\n\n'.join(chosen).strip()


def make_picker_by_nums(allowed_main, allowed_sub_of=None):
    """Return picker(title): True if section's leading 'N. ' or 'N.M ' lies
    in allowed_main, or if (main, sub) where main is in allowed_sub_of."""
    allowed_main = set(allowed_main)
    allowed_sub_of = allowed_sub_of or set()
    def p(title):
        n = section_number(title)
        if n is None:
            return False
        return n[0] in allowed_main or n[0] in allowed_sub_of
    return p


def make_picker_by_titles(*substrings):
    """Return picker that matches if any substring (case-insensitive) is in
    the title."""
    subs = [s.lower() for s in substrings]
    def p(title):
        t = title.lower()
        return any(s in t for s in subs)
    return p


def picker_or(*pickers):
    def p(title):
        return any(f(title) for f in pickers)
    return p


def assemble(cluster_id, cluster_name, ticket_range, ядро_summary,
             ticket_blocks, existing_filename):
    """Build the final .md content.

    Args:
        cluster_id: int (1..10)
        cluster_name: e.g. "Основы DL"
        ticket_range: (a, b) inclusive
        ядро_summary: optional fallback Ядро text if old file has none
        ticket_blocks: list of (ticket_num, title, body_md)
        existing_filename: path under конспекты/ to read FAQ/Self-check from
    """
    existing = extract_named_blocks(OUT_DIR / existing_filename)

    lo, hi = ticket_range
    lines = [f'# Кластер {cluster_id}. {cluster_name} (билеты {lo}–{hi})\n']

    # Core: prefer the existing hand-written one
    if 'core' in existing:
        lines.append(existing['core'].strip())
    else:
        lines.append('## Ядро темы\n')
        lines.append(ядро_summary.strip())
    lines.append('\n---\n')

    # Tickets
    for tnum, ttitle, body in ticket_blocks:
        head = f'## Билет {tnum}. {ttitle}'
        lines.append(head)
        if body.strip():
            lines.append(body.strip())
        else:
            lines.append('_Раздел в исходных материалах не выделен отдельно; см. соседние билеты этого кластера._')
        lines.append('\n---\n')

    # FAQ
    if 'faq' in existing:
        lines.append(existing['faq'].strip())
    # Self-check
    if 'selfcheck' in existing:
        lines.append('\n' + existing['selfcheck'].strip())

    return '\n\n'.join(lines).rstrip() + '\n'


# ── Cluster builders ──────────────────────────────────────────────────────

def build_cluster1():
    """1. Основы DL — lec1 + lec2"""
    lec1 = RAW / 'lec1.md'
    lec2 = RAW / 'lec2.md'

    tickets = [
        (1, 'Нейронная сеть как композиция функций. Линейный слой, активация, глубина и нелинейность',
         '\n\n'.join([
            gather(lec1, make_picker_by_nums({1, 2, 3, 4})),
         ])),
        (2, 'Обучение нейронной сети. Функция потерь, градиентный спуск, mini-batch training',
         gather(lec1, make_picker_by_nums({5}))),
        (3, 'Backpropagation. Вычислительный граф, правило цепочки, reverse-mode autodiff',
         gather(lec2, make_picker_by_nums({3, 4}))),
        (4, 'Автоматическое дифференцирование. Forward-mode и reverse-mode, gradient check, PyTorch autograd',
         gather(lec2, make_picker_by_nums({1, 2, 5}))),
        (5, 'Оптимизация в DL. SGD, Momentum, Nesterov, RMSProp, Adam, AdamW',
         gather(lec2, make_picker_by_nums({6, 7}))),
        (6, 'Learning rate, batch size и schedulers',
         gather(lec2, make_picker_by_nums({8}))),
        (7, 'Инициализация и нормализация. Xavier/He, BatchNorm, LayerNorm, GroupNorm',
         gather(lec2, make_picker_by_nums({9, 10, 11}))),
        (8, 'Регуляризация и контроль переобучения. Weight decay, dropout, early stopping, augmentation',
         gather(lec1, make_picker_by_nums({6, 7}))),
        (9, 'PyTorch-пайплайн эксперимента', ''),
        (10, 'Диагностика обучения. Leakage, tiny-overfit, train/val curves', ''),
    ]
    fallback = 'Сеть как композиция $f = L \\circ \\sigma \\circ \\dots$, обучение через loss / grad / optimizer, backprop по chain rule, стабильность через init и normalization, обобщение через регуляризацию.'
    return assemble(1, 'Основы DL', (1, 10), fallback, tickets, '01_основы_DL.md')


def build_cluster2():
    """2. CNN — lec4 + lec5"""
    lec4 = RAW / 'lec4.md'
    lec5 = RAW / 'lec5.md'

    tickets = [
        (11, 'Операция свёртки. Receptive field, padding, stride, dilation',
         gather(lec4, make_picker_by_titles(
             'идея и базовые формулы',
             'что делает свёртка',
             'отступ',
             'шаг',
             'рецептивное поле',
             'расширение',
         ))),
        (12, 'Базовая CNN для классификации',
         '\n\n'.join([
            gather(lec4, make_picker_by_titles(
                'зачем нужен пулинг',
                'базовый блок cnn',
                'как перейти от карт признаков',
                'как сделать обучение стабильнее',
                'что обычно делают в современных архитектурах',
            )),
            gather(lec5, make_picker_by_titles(
                'что такое хорошая архитектура',
                'свёртка как линейный оператор',
                'сколько параметров',
                'pooling vs strided',
                'receptive field',
            )),
         ])),
        (13, 'Виды свёрток. 1×1, group, depthwise separable',
         '\n\n'.join([
            gather(lec4, make_picker_by_titles(
                'каналы',
                '1×1',
                'spatial separable',
                'group convolution',
                'depth‑wise', 'depth-wise',
                'смысл свёрток 1×1',
                'как ускорять cnn',
                'свёртка как произведение матриц',
                'многоканальная',
                'несколько фильтров',
            )),
            gather(lec5, make_picker_by_titles(
                '1×1 свёртки',
                'анизотропная факторизация',
            )),
         ])),
        (14, 'Классические CNN. LeNet, AlexNet, VGG, Inception',
         gather(lec5, make_picker_by_titles(
             'почему lenet',
             'почему каскад',
             'googlenet',
         ))),
        (15, 'ResNet и skip connections. Residual, bottleneck, ResNeXt',
         gather(lec5, make_picker_by_titles(
             'почему skip',
             'bottleneck',
             'что делать если размеры',
             'дискретизация ode',
             'две дополнительные вещи про skip',
             'resnext',
             'highway',
         ))),
        (16, 'Современные backbone. MobileNet, EfficientNet, ConvNeXt',
         gather(lec5, make_picker_by_titles(
             'mobilenet',
             'squeezenet',
             'depthwise separable',
             'где separable',
             'интуиция se',
             'где se встречается',
             'compound',
             'gelu vs relu',
             'bn vs ln',
             'если vit',
         ))),
        (17, 'Transfer learning в CV. Fine-tuning, layer-wise LR',
         gather(lec5, make_picker_by_titles(
             'transfer learning',
             'vanishing',
             'регуляризация',
             'stochastic depth',
             'attention как обобщение',
         ))),
    ]
    fallback = 'CNN: свёртка как локальная weight-shared линейная операция; receptive field растёт с глубиной; backbone + head; эволюция LeNet → AlexNet → VGG → Inception → ResNet → MobileNet → EfficientNet → ConvNeXt.'
    return assemble(2, 'CNN и зрение', (11, 17), fallback, tickets, '02_CNN.md')


def build_cluster3():
    """3. Сегментация — lec6"""
    lec6 = RAW / 'lec6.md'

    tickets = [
        (18, 'Семантическая сегментация. FCN, encoder-decoder, U-Net',
         gather(lec6, make_picker_by_nums({1, 2, 3, 4, 5, 6}))),
        (19, 'Современные подходы. DeepLab, HRNet, SegFormer, SAM',
         gather(lec6, make_picker_by_nums({8, 9, 10, 11, 12, 13}))),
        (20, 'Instance и panoptic segmentation. Mask R-CNN',
         gather(lec6, make_picker_by_nums({14, 15, 16, 17}))),
        (21, 'Loss и метрики сегментации. IoU/mIoU, Dice/F1',
         gather(lec6, make_picker_by_nums({7, 18, 19}))),
    ]
    fallback = 'Сегментация — per-pixel классификация. Encoder-decoder со skip connections (U-Net), виды: semantic / instance / panoptic. Метрики IoU и Dice.'
    return assemble(3, 'Сегментация', (18, 21), fallback, tickets, '03_сегментация.md')


def build_cluster4():
    """4. Детекция — lec8 (мало материала)"""
    lec8 = RAW / 'lec8.md'

    tickets = [
        (22, 'Object detection. Bbox, IoU, постановка',
         gather(lec8, make_picker_by_titles('мотивация', 'iou', '2.1'))),
        (23, 'Метрики и post-processing. Precision/recall, AP/mAP, NMS',
         gather(lec8, make_picker_by_titles('precision', 'recall', 'ap', 'mAP', '2.2'))),
        (24, 'Two-stage. R-CNN, Fast, Faster R-CNN, RPN',
         gather(lec8, make_picker_by_titles('r-cnn', 'r‑cnn', '4.1', '4.2', '4.3'))),
        (25, 'One-stage. YOLO v1 — сетка, confidence, loss',
         gather(lec8, make_picker_by_titles('yolo'))),
    ]
    fallback = 'Two-stage (Faster R-CNN, RPN) vs one-stage (YOLO). IoU — везде: для позитивов, для NMS, как метрика mAP.'
    return assemble(4, 'Детекция', (22, 25), fallback, tickets, '04_детекция.md')


def build_cluster6():
    """6. RNN — lec10"""
    lec10 = RAW / 'lec10.md'

    tickets = [
        (29, 'RNN. Hidden state, BPTT, many-to-one / many-to-many',
         gather(lec10, make_picker_by_nums({1, 2, 3, 4}))),
        (30, 'Проблемы RNN. Vanishing, exploding, teacher forcing, scheduled sampling',
         gather(lec10, make_picker_by_nums({5, 6, 7}))),
        (31, 'LSTM и GRU. Gating, forget/input/output gates',
         gather(lec10, make_picker_by_nums({8, 9, 10}))),
        (32, 'Seq2seq и attention. Bottleneck, мягкое выравнивание',
         gather(lec10, make_picker_by_nums({11, 12, 13, 14, 15}))),
    ]
    fallback = 'Hidden state — сжатая память; обучение через BPTT; vanishing → gating (LSTM/GRU); seq2seq + attention как подводка к трансформеру.'
    return assemble(6, 'RNN', (29, 32), fallback, tickets, '06_RNN.md')


def build_cluster7():
    """7. NLP-основы — lec9 (Word2Vec) + lec11 разделы 1-5 (токенизация)"""
    lec9 = RAW / 'lec9.md'
    lec11 = RAW / 'lec11.md'

    tickets = [
        (33, 'Эмбеддинги слов. One-hot, distributional, PMI, LSA',
         gather(lec9, make_picker_by_nums({1, 2, 3, 4, 5}))),
        (34, 'Word2Vec. Skip-gram, CBOW, negative sampling',
         gather(lec9, make_picker_by_nums({6, 7, 8, 9, 10, 11, 12}))),
        (35, 'Ускорение эмбеддингов. Hierarchical softmax, NCE, GloVe, аналогии',
         gather(lec9, make_picker_by_nums({13, 14, 15, 16, 17}))),
        (36, 'Токенизация. BPE, byte-BPE, WordPiece',
         gather(lec11, make_picker_by_nums({1, 2, 3, 4, 5}))),
    ]
    fallback = 'Distributional hypothesis → LSA, Word2Vec (skip-gram, CBOW, negative sampling), GloVe. Токенизация: BPE / WordPiece / byte-level BPE.'
    return assemble(7, 'NLP-основы', (33, 36), fallback, tickets, '07_NLP_основы.md')


def build_cluster9():
    """9. LLM — lec12 (pretrain), lec13 (fine-tune), lec14 (inference)"""
    lec12 = RAW / 'lec12.md'
    lec13 = RAW / 'lec13.md'
    lec14 = RAW / 'lec14.md'

    tickets = [
        (40, 'BERT. MLM, NSP, encoder-only',
         gather(lec12, make_picker_by_nums({4, 5, 6}))),
        (41, 'T5. Text-to-text, span corruption',
         gather(lec12, make_picker_by_nums({7, 8}))),
        (42, 'GPT. Decoder-only, NTP, autoregressive',
         gather(lec12, make_picker_by_nums({9, 10}))),
        (43, 'Scaling laws. Chinchilla, compute-optimal, in-context learning',
         gather(lec12, make_picker_by_nums({11, 12}))),
        (44, 'MoE. Sparse activation, router, top-k, auxiliary loss',
         gather(lec12, make_picker_by_nums({13, 14, 15, 16}))),
        (45, 'Дообучение LLM. SFT, instruction tuning',
         gather(lec13, make_picker_by_nums({1, 2, 4}))),
        (46, 'PEFT. Prompt/prefix tuning, adapters, LoRA, steering',
         gather(lec13, make_picker_by_nums({3}))),
        (47, 'RLHF. Reward model, KL, DPO',
         gather(lec13, make_picker_by_nums({5}))),
        (48, 'ICL и Chain-of-Thought',
         gather(lec13, make_picker_by_nums({6, 7}))),
        (49, 'Catastrophic forgetting. PEFT, EWC',
         gather(lec13, make_picker_by_nums({8, 9}))),
        (50, 'Inference LLM. KV-cache, FlashAttention',
         gather(lec14, make_picker_by_nums({2, 3, 4, 5, 6}))),
        (51, 'Квантизация LLM. INT8/INT4, AWQ',
         gather(lec14, make_picker_by_nums({7, 8}))),
        (52, 'Декодирование. Greedy, sampling, temperature, top-k/top-p',
         gather(lec14, make_picker_by_nums({9}))),
        (53, 'Prompt engineering, длинный контекст и RAG',
         gather(lec14, make_picker_by_nums({10, 11, 12}))),
        (54, 'LLM-агенты. Tools, риски',
         gather(lec14, make_picker_by_nums({13}))),
    ]
    fallback = 'Encoder / encoder-decoder / decoder-only. Pretrain (MLM / span / NTP) → SFT → RLHF / DPO. Scaling, MoE, LoRA, PEFT. Inference: KV-cache, FlashAttention, квантизация, decoding.'
    return assemble(9, 'LLM', (40, 54), fallback, tickets, '09_LLM.md')


def build_cluster10():
    """10. Аудио — lec15 (signal + STFT), lec16 (ASR/TTS)"""
    lec15 = RAW / 'lec15.md'
    lec16 = RAW / 'lec16.md'

    tickets = [
        (55, 'Звук как сигнал. Sampling, Nyquist, PCM, aliasing',
         gather(lec15, make_picker_by_nums({1, 2, 3}))),
        (56, 'Частоты. Фурье, DFT, FFT',
         gather(lec15, make_picker_by_nums({4, 5, 6, 7, 8, 9}))),
        (57, 'STFT и спектрограммы',
         gather(lec15, make_picker_by_nums({10, 11, 12, 13}))),
        (58, 'Audio features. Mel-spec, MFCC',
         gather(lec15, make_picker_by_nums({14, 15}))),
        (59, 'ASR. Уровни предсказания',
         gather(lec16, make_picker_by_nums({2, 3}))),
        (60, 'Метрики ASR. WER, CER',
         gather(lec16, make_picker_by_nums({4}))),
        (61, 'CTC. Blank, collapse',
         gather(lec16, make_picker_by_nums({5, 6}))),
        (62, 'Архитектуры ASR. CTC vs LAS vs RNN-T',
         gather(lec16, make_picker_by_nums({7, 8, 9}))),
        (63, 'TTS. Pipeline, acoustic model',
         '\n\n'.join([
             gather(lec16, make_picker_by_nums({10})),
             gather(lec16, make_picker_by_titles('tacotron', 'fastpitch')),
         ])),
        (64, 'Vocoders. Griffin-Lim, WaveNet, HiFi-GAN, Tacotron 2, FastPitch',
         gather(lec16, make_picker_by_nums({11}))),
    ]
    fallback = 'Sampling, Nyquist, STFT, mel-spec → ASR (CTC, LAS, RNN-T, WER) → TTS (Tacotron 2 / FastSpeech + HiFi-GAN / WaveNet).'
    return assemble(10, 'Аудио и речь', (55, 64), fallback, tickets, '10_аудио.md')


# ── Main ──────────────────────────────────────────────────────────────────

def main():
    builders = [
        ('01_основы_DL.md',     build_cluster1),
        ('02_CNN.md',           build_cluster2),
        ('03_сегментация.md',   build_cluster3),
        ('04_детекция.md',      build_cluster4),
        # cluster 5 (Дистилляция, lec7) — нет исходного материала, оставляем как есть
        ('06_RNN.md',           build_cluster6),
        ('07_NLP_основы.md',    build_cluster7),
        # cluster 8 (Трансформер) уже собран отдельным скриптом
        ('09_LLM.md',           build_cluster9),
        ('10_аудио.md',         build_cluster10),
    ]
    for name, fn in builders:
        md = fn()
        path = OUT_DIR / name
        path.write_text(md, encoding='utf-8')
        print(f'{name:24} -> {path.stat().st_size/1024:6.1f} KB')


if __name__ == '__main__':
    main()
