"""Сборка single-file сайта DL Exam Prep."""

import re
import json
import html as html_mod
from pathlib import Path

import markdown
from diagrams import all_diagrams

ROOT = Path('/Users/mihaillastuhin/DL_prepare')
KONSPECTS = ROOT / 'конспекты'
OUT = ROOT / 'index.html'  # repo root для GitHub Pages

CLUSTERS = [
    dict(id=1, slug='basics', name='Основы DL', icon='⚙', color='#6366f1',
         tickets=list(range(1, 11)), file='01_основы_DL.md',
         tagline='Композиция → loss → grad → optimizer',
         core='Сеть как композиция f = L∘σ∘…; обучение через loss/grad/optim; backprop по chain rule; стабильность через init+norm; обобщение через регуляризацию.',
         difficulty='Базовый — обязательно сначала.'),
    dict(id=2, slug='cnn', name='CNN и зрение', icon='🖼', color='#0ea5e9',
         tickets=list(range(11, 18)), file='02_CNN.md',
         tagline='Свёртки, classical → modern архитектуры',
         core='Свёртка = локальная weight-shared линейная операция; receptive field; backbone+head. Эволюция: LeNet→AlexNet→VGG→Inception→ResNet→MobileNet→EfficientNet→ConvNeXt.',
         difficulty='Средний.'),
    dict(id=3, slug='seg', name='Сегментация', icon='🎨', color='#06b6d4',
         tickets=list(range(18, 22)), file='03_сегментация.md',
         tagline='Per-pixel классификация',
         core='Encoder-decoder со skip connections. Виды: semantic / instance / panoptic. Метрики IoU/Dice.',
         difficulty='Узкий, лёгкий.'),
    dict(id=4, slug='det', name='Детекция', icon='🎯', color='#10b981',
         tickets=list(range(22, 26)), file='04_детекция.md',
         tagline='Bbox + class, IoU, NMS, mAP',
         core='Two-stage (Faster R-CNN) vs one-stage (YOLO). IoU — везде: позитивы, NMS, метрика mAP.',
         difficulty='Средний.'),
    dict(id=5, slug='kd', name='Дистилляция', icon='📦', color='#84cc16',
         tickets=list(range(26, 29)), file='05_дистилляция.md',
         tagline='Сжатие модели или датасета',
         core='KD: teacher → soft labels (temperature) → student. Dataset distillation: performance/gradient/distribution matching.',
         difficulty='Узкий, лёгкий.'),
    dict(id=6, slug='rnn', name='RNN', icon='🔁', color='#eab308',
         tickets=list(range(29, 33)), file='06_RNN.md',
         tagline='Hidden state, LSTM, attention',
         core='Hidden state, BPTT, vanishing → gating (LSTM/GRU), seq2seq + attention → подводка к трансформеру.',
         difficulty='Средний.'),
    dict(id=7, slug='nlp', name='NLP-основы', icon='🔤', color='#f59e0b',
         tickets=list(range(33, 37)), file='07_NLP_основы.md',
         tagline='Эмбеддинги и токенизация',
         core='Distributional hypothesis → LSA, Word2Vec (skip-gram, CBOW, NS), GloVe. Tokenization: BPE/WordPiece/byte-BPE.',
         difficulty='Лёгкий.'),
    dict(id=8, slug='tf', name='Трансформер', icon='⚡', color='#f97316',
         tickets=list(range(37, 40)), file='08_трансформер.md',
         tagline='Q, K, V — основа всех LLM',
         core='Self-attention (scaled dot-product, multi-head), residual+LN, FFN. Positional encoding (sinusoidal/learned/RoPE/ALiBi).',
         difficulty='⭐ Ключевой — это база всего что после.'),
    dict(id=9, slug='llm', name='LLM', icon='🤖', color='#ef4444',
         tickets=list(range(40, 55)), file='09_LLM.md',
         tagline='BERT, GPT, RLHF, RAG, агенты',
         core='Encoder/encoder-decoder/decoder. Pretrain (MLM/span/NTP) → SFT → RLHF/DPO. Scaling, MoE, LoRA. Inference: KV-cache, квантизация, decoding.',
         difficulty='⭐ Самый большой — 15 билетов.'),
    dict(id=10, slug='audio', name='Аудио и речь', icon='🎙', color='#a855f7',
         tickets=list(range(55, 65)), file='10_аудио.md',
         tagline='DSP → ASR → TTS',
         core='Sampling, Nyquist, STFT, mel-spec → ASR (CTC, LAS, RNN-T, WER) → TTS (Tacotron2/FastSpeech + HiFi-GAN/WaveNet).',
         difficulty='Средний.'),
]

DIAGRAMS = all_diagrams()

# Куда вставлять диаграмму. Ключ — (cluster_id, после_какого_заголовка_h2/h3).
# Мы вставим diagram сразу после ## Билет N. <name>
DIAGRAM_INJECT = {
    (1, 'Билет 1.'): DIAGRAMS['nn_composition'],
    (1, 'Билет 3.'): DIAGRAMS['backprop'],
    (2, 'Билет 11.'): DIAGRAMS['convolution'],
    (2, 'Билет 15.'): DIAGRAMS['resnet'],
    (3, 'Билет 18.'): DIAGRAMS['unet'],
    (5, 'Билет 26.'): DIAGRAMS['kd'],
    (6, 'Билет 29.'): DIAGRAMS['rnn'],
    (6, 'Билет 31.'): DIAGRAMS['lstm'],
    (8, 'Билет 37.'): DIAGRAMS['attention'],
    (8, 'Билет 38.'): DIAGRAMS['transformer'],
    (10, 'Билет 57.'): DIAGRAMS['stft'],
    (10, 'Билет 61.'): DIAGRAMS['ctc'],
}


def md_to_html(md_text):
    mdc = markdown.Markdown(extensions=['tables', 'fenced_code', 'extra', 'sane_lists', 'attr_list'])
    return mdc.convert(md_text)


def inject_diagrams(cluster_id, html):
    """Найти заголовки 'Билет N.' и после них вставить диаграмму."""
    for (cid, marker), svg in DIAGRAM_INJECT.items():
        if cid != cluster_id:
            continue
        # Заголовки билетов рендерятся как <h2>Билет N. ...</h2>
        # Найдём такой <h2>, вставим svg после закрывающего </h2>
        pattern = r'(<h2[^>]*>' + re.escape(marker) + r'[^<]*</h2>)'
        m = re.search(pattern, html)
        if m:
            html = html[:m.end()] + '\n' + svg + '\n' + html[m.end():]
    return html


def add_ticket_anchors(html, cluster_id):
    """Добавляем id="t-N" каждому <h2>Билет N..</h2>"""
    def replace(m):
        h_open = m.group(1)
        full_heading = m.group(0)
        num_match = re.search(r'Билет\s+(\d+)\.', full_heading)
        if num_match:
            num = num_match.group(1)
            return full_heading.replace('<h2>', f'<h2 id="t-{num}" class="ticket-heading" data-ticket="{num}">')
        return full_heading
    return re.sub(r'(<h2[^>]*>)Билет\s+\d+\.[^<]*</h2>', replace, html)


def wrap_core(html):
    """Найти секцию '## Ядро темы' и обернуть её содержимое в .core-box."""
    # Это <h2>Ядро темы</h2> ... <hr/> (или до следующего h2)
    pattern = r'<h2[^>]*>Ядро темы[^<]*</h2>(.*?)(?=<h2|<hr)'
    def replace(m):
        return f'<div class="core-box"><h2 class="core-title">🧠 Ядро темы</h2>{m.group(1)}</div>'
    return re.sub(pattern, replace, html, count=1, flags=re.DOTALL)


def wrap_self_check(html):
    """Обернуть Self-check в collapsible."""
    pattern = r'<h2[^>]*>Self-check[^<]*</h2>(.*?)(?=<h2|\Z)'
    def replace(m):
        return f'''<details class="self-check"><summary class="self-check-summary">✅ Self-check (закрой страницу и проговори)</summary>{m.group(1)}</details>'''
    return re.sub(pattern, replace, html, count=1, flags=re.DOTALL)


def wrap_typical_qs(html):
    """Выделить блок 'Что часто спрашивают'."""
    pattern = r'<h2[^>]*>Что часто спрашивают[^<]*</h2>(.*?)(?=<h2|<hr|\Z)'
    def replace(m):
        return f'<div class="hot-box"><h2 class="hot-title">🔥 Что часто спрашивают</h2>{m.group(1)}</div>'
    return re.sub(pattern, replace, html, count=1, flags=re.DOTALL)


def clean_hrs(html):
    return html.replace('<hr />', '').replace('<hr/>', '').replace('<hr>', '')


def strip_first_h1(md_text):
    """Убираем первый '# Кластер ...' — он дублирует hero-карточку."""
    lines = md_text.split('\n')
    out = []
    skipped = False
    for line in lines:
        if not skipped and line.lstrip().startswith('# '):
            skipped = True
            continue
        out.append(line)
    return '\n'.join(out)


def process_cluster(cluster):
    md_text = (KONSPECTS / cluster['file']).read_text(encoding='utf-8')
    md_text = strip_first_h1(md_text)
    html = md_to_html(md_text)
    html = inject_diagrams(cluster['id'], html)
    html = add_ticket_anchors(html, cluster['id'])
    html = wrap_core(html)
    html = wrap_typical_qs(html)
    html = wrap_self_check(html)
    html = clean_hrs(html)
    return html


# Сборка билетов для поиска
TICKETS_DATA = []
TICKET_TEXTS = {
    1: "Нейронная сеть как композиция функций. Линейный слой, функция активации, глубина и нелинейность.",
    2: "Обучение нейронной сети. Функция потерь, градиентный спуск, mini-batch training.",
    3: "Backpropagation. Вычислительный граф, правило цепочки, reverse-mode autodiff.",
    4: "Автоматическое дифференцирование. Forward-mode и reverse-mode, gradient check, PyTorch autograd.",
    5: "Оптимизация в DL. SGD, Momentum, Nesterov, RMSProp, Adam, AdamW.",
    6: "Learning rate, batch size и schedulers.",
    7: "Инициализация и нормализация. Xavier/He, BatchNorm, LayerNorm, GroupNorm.",
    8: "Регуляризация и контроль переобучения. Weight decay, dropout, early stopping, augmentation.",
    9: "PyTorch-пайплайн эксперимента.",
    10: "Диагностика обучения. Leakage, tiny-overfit, train/val curves.",
    11: "Операция свёртки. Receptive field, padding, stride, dilation.",
    12: "Базовая CNN для классификации.",
    13: "Виды свёрток. 1×1, group, depthwise separable.",
    14: "Классические CNN. LeNet, AlexNet, VGG, Inception.",
    15: "ResNet и skip connections. Residual, bottleneck, ResNeXt.",
    16: "Современные backbone. MobileNet, EfficientNet, ConvNeXt.",
    17: "Transfer learning в CV. Fine-tuning, layer-wise LR.",
    18: "Семантическая сегментация. FCN, encoder-decoder, U-Net.",
    19: "Современные подходы. DeepLab, HRNet, SegFormer, SAM.",
    20: "Instance и panoptic segmentation. Mask R-CNN.",
    21: "Loss и метрики сегментации. IoU/mIoU, Dice/F1.",
    22: "Object detection. Bbox, IoU, постановка.",
    23: "Метрики и post-processing. Precision/recall, AP/mAP, NMS.",
    24: "Two-stage. R-CNN, Fast, Faster R-CNN, RPN.",
    25: "One-stage. YOLO v1 — сетка, confidence, loss.",
    26: "Knowledge distillation. Soft labels, temperature, KL.",
    27: "Расширения дистилляции. Feature/attention/relational, offline/online/self.",
    28: "Dataset distillation. Performance/distribution/gradient matching.",
    29: "RNN. Hidden state, BPTT, many-to-one / many-to-many.",
    30: "Проблемы RNN. Vanishing, exploding, teacher forcing, scheduled sampling.",
    31: "LSTM и GRU. Gating, forget/input/output gates.",
    32: "Seq2seq и attention. Bottleneck, мягкое выравнивание.",
    33: "Эмбеддинги слов. One-hot, distributional, PMI, LSA.",
    34: "Word2Vec. Skip-gram, CBOW, negative sampling.",
    35: "Ускорение эмбеддингов. Hierarchical softmax, NCE, GloVe, аналогии.",
    36: "Токенизация. BPE, byte-BPE, WordPiece.",
    37: "Attention. Q, K, V, scaled dot-product, multi-head.",
    38: "Трансформер. Self/masked/cross-attention, FFN, residual, LN.",
    39: "Позиционная информация. PE, RoPE, ALiBi, выходной слой.",
    40: "BERT. MLM, NSP, encoder-only.",
    41: "T5. Text-to-text, span corruption.",
    42: "GPT. Decoder-only, NTP, autoregressive.",
    43: "Scaling laws. Chinchilla, compute-optimal, in-context learning.",
    44: "MoE. Sparse activation, router, top-k, auxiliary loss.",
    45: "Дообучение LLM. SFT, instruction tuning.",
    46: "PEFT. Prompt/prefix tuning, adapters, LoRA, steering.",
    47: "RLHF. Reward model, KL, DPO.",
    48: "ICL и Chain-of-Thought.",
    49: "Catastrophic forgetting. PEFT, EWC.",
    50: "Inference LLM. KV-cache, FlashAttention.",
    51: "Квантизация LLM. INT8/INT4, AWQ.",
    52: "Декодирование. Greedy, sampling, temperature, top-k/top-p.",
    53: "Prompt engineering, длинный контекст и RAG.",
    54: "LLM-агенты. Tools, риски.",
    55: "Звук как сигнал. Sampling, Nyquist, PCM, aliasing.",
    56: "Частоты. Фурье, DFT, FFT.",
    57: "STFT и спектрограммы.",
    58: "Audio features. Mel-spec, MFCC.",
    59: "ASR. Уровни предсказания.",
    60: "Метрики ASR. WER, CER.",
    61: "CTC. Blank, collapse.",
    62: "Архитектуры ASR. CTC vs LAS vs RNN-T.",
    63: "TTS. Pipeline, acoustic model.",
    64: "Vocoders. Griffin-Lim, WaveNet, HiFi-GAN, Tacotron 2, FastPitch.",
}

ticket_to_cluster = {}
for cl in CLUSTERS:
    for t in cl['tickets']:
        ticket_to_cluster[t] = cl['id']

# Обработать кластеры
cluster_html = {}
for cl in CLUSTERS:
    cluster_html[cl['id']] = process_cluster(cl)

# Метаданные для JS
cluster_meta = []
for cl in CLUSTERS:
    cluster_meta.append({
        'id': cl['id'],
        'slug': cl['slug'],
        'name': cl['name'],
        'icon': cl['icon'],
        'color': cl['color'],
        'tickets': cl['tickets'],
        'tagline': cl['tagline'],
        'difficulty': cl['difficulty'],
    })

ticket_meta = []
for num, text in TICKET_TEXTS.items():
    cid = ticket_to_cluster[num]
    ticket_meta.append({
        'num': num,
        'text': text,
        'cluster': cid,
    })


# ── HTML шаблон ───────────────────────────────────────────────────────────
CSS = r"""
:root {
  --bg: #0f172a;
  --bg-elev: #1e293b;
  --bg-card: #334155;
  --border: #475569;
  --text: #f1f5f9;
  --text-muted: #94a3b8;
  --text-dim: #64748b;
  --primary: #6366f1;
  --primary-hover: #818cf8;
  --accent: #10b981;
  --warn: #f59e0b;
  --danger: #ef4444;
  --code-bg: #1e293b;
  --shadow: 0 4px 12px rgba(0,0,0,0.3);
  --shadow-lg: 0 12px 36px rgba(0,0,0,0.4);
  --transition: 160ms ease;
}
[data-theme="light"] {
  --bg: #f8fafc;
  --bg-elev: #ffffff;
  --bg-card: #f1f5f9;
  --border: #cbd5e1;
  --text: #0f172a;
  --text-muted: #475569;
  --text-dim: #64748b;
  --primary: #4f46e5;
  --primary-hover: #6366f1;
  --code-bg: #f1f5f9;
  --shadow: 0 4px 12px rgba(0,0,0,0.08);
  --shadow-lg: 0 12px 36px rgba(0,0,0,0.12);
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.55;
  min-height: 100vh;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--primary-hover); text-decoration: none; }
a:hover { text-decoration: underline; }
code {
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  background: var(--code-bg);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.9em;
  border: 1px solid var(--border);
}
pre {
  background: var(--code-bg);
  border: 1px solid var(--border);
  padding: 14px 16px;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 0.88em;
  line-height: 1.5;
}
pre code { background: none; border: none; padding: 0; }
strong { color: var(--text); font-weight: 600; }
em { color: var(--text); }

/* ── Layout ── */
.app {
  display: grid;
  grid-template-columns: 320px 1fr;
  grid-template-rows: 60px 1fr;
  grid-template-areas: "topbar topbar" "sidebar main";
  min-height: 100vh;
}
.topbar {
  grid-area: topbar;
  background: var(--bg-elev);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  padding: 0 20px;
  gap: 16px;
  position: sticky;
  top: 0;
  z-index: 50;
}
.brand {
  font-weight: 700;
  font-size: 16px;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 8px;
}
.brand-icon {
  width: 28px; height: 28px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  border-radius: 8px;
  display: grid; place-items: center;
  font-size: 16px;
}
.search {
  flex: 1;
  max-width: 480px;
  position: relative;
}
.search input {
  width: 100%;
  background: var(--bg-card);
  border: 1px solid var(--border);
  color: var(--text);
  border-radius: 8px;
  padding: 8px 12px 8px 36px;
  font-size: 14px;
  outline: none;
  transition: border-color var(--transition);
}
.search input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(99,102,241,0.15);
}
.search::before {
  content: "🔍";
  position: absolute;
  left: 10px;
  top: 50%; transform: translateY(-50%);
  font-size: 14px;
  opacity: 0.6;
}
.search-results {
  position: absolute;
  top: calc(100% + 4px);
  left: 0; right: 0;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 8px;
  box-shadow: var(--shadow-lg);
  max-height: 400px;
  overflow-y: auto;
  display: none;
  z-index: 100;
}
.search-results.open { display: block; }
.search-result {
  padding: 10px 14px;
  cursor: pointer;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}
.search-result:hover { background: var(--bg-card); }
.search-result:last-child { border-bottom: none; }
.search-result-num {
  display: inline-block;
  background: var(--primary);
  color: white;
  font-weight: 600;
  padding: 1px 8px;
  border-radius: 4px;
  font-size: 11px;
  margin-right: 8px;
  min-width: 28px;
  text-align: center;
}
.topbar-right { margin-left: auto; display: flex; align-items: center; gap: 12px; }
.progress-pill {
  background: var(--bg-card);
  padding: 6px 12px;
  border-radius: 16px;
  font-size: 13px;
  font-weight: 500;
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 6px;
}
.progress-pill-num { color: var(--accent); font-weight: 700; }
.theme-toggle, .sidebar-toggle {
  background: var(--bg-card);
  border: 1px solid var(--border);
  color: var(--text);
  width: 34px; height: 34px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 16px;
  display: grid; place-items: center;
  transition: background var(--transition);
}
.theme-toggle:hover, .sidebar-toggle:hover { background: var(--border); }
.sidebar-toggle { display: none; }

/* ── Sidebar ── */
.sidebar {
  grid-area: sidebar;
  background: var(--bg-elev);
  border-right: 1px solid var(--border);
  padding: 16px 0;
  overflow-y: auto;
  height: calc(100vh - 60px);
  position: sticky;
  top: 60px;
}
.sidebar-link {
  display: block;
  padding: 10px 20px;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 14px;
  border-left: 3px solid transparent;
  transition: all var(--transition);
}
.sidebar-link:hover { background: var(--bg-card); color: var(--text); }
.sidebar-link.active { background: var(--bg-card); color: var(--text); border-left-color: var(--primary); }
.sidebar-link.home { font-weight: 600; }

.cluster-item {
  margin-bottom: 4px;
}
.cluster-head {
  padding: 10px 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-muted);
  border-left: 3px solid transparent;
  transition: all var(--transition);
}
.cluster-head:hover { background: var(--bg-card); color: var(--text); }
.cluster-head.active { background: var(--bg-card); color: var(--text); }
.cluster-head .cluster-icon {
  font-size: 16px;
  width: 24px; text-align: center;
}
.cluster-head .cluster-name { flex: 1; }
.cluster-head .cluster-count {
  font-size: 11px;
  color: var(--text-dim);
  background: var(--bg-card);
  padding: 2px 7px;
  border-radius: 10px;
  border: 1px solid var(--border);
}
.cluster-head .cluster-chevron {
  font-size: 10px;
  color: var(--text-dim);
  transition: transform var(--transition);
}
.cluster-item.open .cluster-head .cluster-chevron { transform: rotate(90deg); }
.cluster-tickets {
  display: none;
  padding: 4px 0 8px 50px;
}
.cluster-item.open .cluster-tickets { display: block; }
.cluster-ticket {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 14px 5px 0;
  font-size: 12.5px;
  cursor: pointer;
  color: var(--text-muted);
  border-radius: 4px;
  transition: color var(--transition);
}
.cluster-ticket:hover { color: var(--text); }
.cluster-ticket.active { color: var(--primary-hover); font-weight: 500; }
.ticket-status {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--border);
  flex-shrink: 0;
  transition: background var(--transition);
}
.cluster-ticket[data-status="learning"] .ticket-status { background: var(--warn); }
.cluster-ticket[data-status="done"] .ticket-status { background: var(--accent); }
.cluster-ticket[data-status="review"] .ticket-status { background: var(--danger); }
.ticket-num {
  font-family: ui-monospace, monospace;
  color: var(--text-dim);
  font-size: 11.5px;
  flex-shrink: 0;
  min-width: 22px;
}

/* ── Main ── */
.main {
  grid-area: main;
  padding: 32px 48px 80px;
  max-width: 980px;
  margin: 0 auto;
  width: 100%;
}
.main h1 {
  font-size: 30px;
  margin: 0 0 8px;
  font-weight: 700;
  letter-spacing: -0.5px;
}
.main h2 {
  font-size: 22px;
  margin: 32px 0 14px;
  font-weight: 600;
  letter-spacing: -0.3px;
}
.main h3 {
  font-size: 17px;
  margin: 24px 0 10px;
  font-weight: 600;
  color: var(--text);
}
.main h2.ticket-heading {
  font-size: 24px;
  margin: 40px 0 16px;
  padding: 16px 18px;
  background: linear-gradient(90deg, var(--bg-elev) 0%, var(--bg) 100%);
  border-left: 4px solid var(--primary);
  border-radius: 0 8px 8px 0;
  scroll-margin-top: 76px;
}
.main p { margin: 10px 0; }
.main ul, .main ol { padding-left: 24px; margin: 10px 0; }
.main li { margin: 4px 0; }
.main table {
  border-collapse: collapse;
  margin: 16px 0;
  background: var(--bg-elev);
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--border);
  font-size: 13.5px;
}
.main th, .main td {
  padding: 10px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border);
}
.main th {
  background: var(--bg-card);
  font-weight: 600;
  font-size: 13px;
}
.main tr:last-child td { border-bottom: none; }
.main blockquote {
  border-left: 4px solid var(--primary);
  margin: 16px 0;
  padding: 8px 16px;
  background: var(--bg-elev);
  color: var(--text-muted);
  border-radius: 0 6px 6px 0;
}

/* ── Custom boxes ── */
.core-box {
  background: linear-gradient(135deg, rgba(99,102,241,0.12), rgba(16,185,129,0.08));
  border: 1px solid rgba(99,102,241,0.3);
  border-radius: 12px;
  padding: 18px 22px;
  margin: 24px 0;
}
.core-box .core-title {
  margin-top: 0;
  font-size: 18px;
  color: var(--primary-hover);
}
.hot-box {
  background: rgba(245,158,11,0.06);
  border: 1px solid rgba(245,158,11,0.3);
  border-radius: 12px;
  padding: 16px 22px;
  margin: 28px 0;
}
.hot-box .hot-title {
  margin-top: 0;
  font-size: 17px;
  color: var(--warn);
}
.self-check {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 8px 22px;
  margin: 28px 0;
}
.self-check[open] { padding-bottom: 18px; }
.self-check-summary {
  font-size: 17px;
  font-weight: 600;
  color: var(--accent);
  cursor: pointer;
  padding: 12px 0;
  list-style: none;
  user-select: none;
}
.self-check-summary::-webkit-details-marker { display: none; }
.self-check-summary::before {
  content: "▶";
  display: inline-block;
  margin-right: 8px;
  font-size: 11px;
  transition: transform var(--transition);
}
.self-check[open] .self-check-summary::before { transform: rotate(90deg); }
.self-check ol { padding-left: 26px; }
.self-check li { margin: 8px 0; }

/* ── Diagram ── */
.diagram {
  margin: 20px 0 28px;
  padding: 16px;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 12px;
  text-align: center;
}
.diagram svg { max-width: 100%; height: auto; }
.diagram figcaption {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-muted);
  font-style: italic;
}

/* ── Ticket status badge ── */
.ticket-status-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 0 18px;
  flex-wrap: wrap;
}
.ticket-status-bar .label {
  font-size: 13px;
  color: var(--text-muted);
  margin-right: 4px;
}
.status-btn {
  background: var(--bg-card);
  border: 1px solid var(--border);
  color: var(--text-muted);
  padding: 5px 12px;
  border-radius: 16px;
  font-size: 12px;
  cursor: pointer;
  font-weight: 500;
  transition: all var(--transition);
}
.status-btn:hover { color: var(--text); }
.status-btn.active[data-status="learning"] { background: rgba(245,158,11,0.15); color: var(--warn); border-color: var(--warn); }
.status-btn.active[data-status="done"] { background: rgba(16,185,129,0.15); color: var(--accent); border-color: var(--accent); }
.status-btn.active[data-status="review"] { background: rgba(239,68,68,0.15); color: var(--danger); border-color: var(--danger); }
.status-btn.active[data-status="todo"] { background: var(--bg-elev); color: var(--text-muted); border-color: var(--border); }

/* ── Home page ── */
.home-hero {
  text-align: center;
  padding: 40px 20px 32px;
  background: linear-gradient(135deg, rgba(99,102,241,0.1), rgba(16,185,129,0.05));
  border-radius: 16px;
  margin-bottom: 32px;
  border: 1px solid var(--border);
}
.home-hero h1 {
  font-size: 36px;
  margin: 0;
  background: linear-gradient(135deg, var(--primary-hover), var(--accent));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.home-hero .subtitle {
  margin-top: 10px;
  color: var(--text-muted);
  font-size: 16px;
}
.home-hero .stat-row {
  margin-top: 20px;
  display: flex;
  gap: 20px;
  justify-content: center;
  flex-wrap: wrap;
}
.home-stat {
  background: var(--bg-elev);
  padding: 14px 22px;
  border-radius: 12px;
  border: 1px solid var(--border);
  text-align: left;
  min-width: 140px;
}
.home-stat-value {
  font-size: 26px;
  font-weight: 700;
  color: var(--text);
}
.home-stat-label {
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.cluster-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  margin-top: 12px;
}
.cluster-card {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px;
  cursor: pointer;
  transition: all var(--transition);
  position: relative;
  overflow: hidden;
}
.cluster-card::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 4px;
  background: var(--card-color);
}
.cluster-card:hover {
  transform: translateY(-2px);
  border-color: var(--card-color);
  box-shadow: var(--shadow);
}
.cluster-card-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.cluster-card-icon {
  font-size: 24px;
}
.cluster-card-name {
  font-size: 16px;
  font-weight: 600;
}
.cluster-card-num {
  margin-left: auto;
  background: var(--bg-card);
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  color: var(--text-muted);
}
.cluster-card-tagline {
  color: var(--text-muted);
  font-size: 13px;
  margin: 6px 0 12px;
}
.cluster-card-progress {
  height: 6px;
  background: var(--bg-card);
  border-radius: 3px;
  overflow: hidden;
  margin-top: 12px;
}
.cluster-card-progress-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--accent), var(--primary));
  border-radius: 3px;
  transition: width 200ms ease;
}
.cluster-card-progress-text {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
  display: flex;
  justify-content: space-between;
}

.plan-list {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 4px 0;
  margin: 16px 0;
}
.plan-row {
  display: grid;
  grid-template-columns: 80px 1fr auto;
  gap: 16px;
  padding: 12px 20px;
  border-bottom: 1px solid var(--border);
  align-items: center;
}
.plan-row:last-child { border-bottom: none; }
.plan-day {
  font-weight: 600;
  color: var(--primary-hover);
  font-size: 13px;
}
.plan-task {
  font-size: 14px;
}
.plan-task small { color: var(--text-muted); }
.plan-tickets {
  font-size: 11px;
  color: var(--text-dim);
  font-family: ui-monospace, monospace;
}
.plan-section-header {
  padding: 10px 20px;
  background: var(--bg-card);
  font-weight: 600;
  font-size: 13px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* ── Cluster intro ── */
.cluster-intro {
  background: linear-gradient(135deg, var(--bg-elev), var(--bg-card));
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px 28px;
  margin-bottom: 28px;
}
.cluster-intro-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 8px;
}
.cluster-intro-icon {
  font-size: 36px;
  width: 56px; height: 56px;
  background: var(--bg-elev);
  border-radius: 14px;
  display: grid; place-items: center;
  border: 2px solid var(--intro-color);
}
.cluster-intro-title {
  font-size: 26px;
  font-weight: 700;
  margin: 0;
}
.cluster-intro-meta {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-muted);
  flex-wrap: wrap;
}
.cluster-intro-meta span {
  background: var(--bg-card);
  padding: 3px 10px;
  border-radius: 10px;
  border: 1px solid var(--border);
}
.cluster-intro-tagline {
  margin: 12px 0 0;
  color: var(--text-muted);
  font-size: 14px;
}
.cluster-progress-bar {
  height: 4px;
  background: var(--bg-card);
  border-radius: 2px;
  margin-top: 16px;
  overflow: hidden;
}
.cluster-progress-fill {
  height: 100%;
  background: var(--intro-color);
  transition: width 200ms ease;
}

/* ── Print ── */
@media print {
  .sidebar, .topbar { display: none; }
  .app { display: block; }
  .main { max-width: none; padding: 0; }
}

/* ── Responsive ── */
@media (max-width: 900px) {
  .app {
    grid-template-columns: 1fr;
    grid-template-areas: "topbar" "main";
  }
  .sidebar {
    position: fixed;
    top: 60px;
    left: -320px;
    width: 320px;
    height: calc(100vh - 60px);
    z-index: 40;
    transition: left var(--transition);
  }
  .sidebar.open { left: 0; }
  .sidebar-toggle { display: grid; }
  .main { padding: 20px; }
  .home-hero h1 { font-size: 28px; }
  .search { max-width: none; }
  .progress-pill { display: none; }
}

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 5px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-dim); }

/* ── KaTeX ── */
.katex { font-size: 1.05em; }
.katex-display {
  margin: 18px 0;
  overflow-x: auto;
  overflow-y: hidden;
  padding: 6px 2px;
}
.katex-display > .katex { white-space: nowrap; }
[data-theme="dark"] .katex { color: var(--text); }

.fade-in { animation: fadein 200ms ease; }
@keyframes fadein {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: none; }
}
"""


def js_script(cluster_meta, ticket_meta):
    return r"""
const CLUSTERS = """ + json.dumps(cluster_meta, ensure_ascii=False) + r""";
const TICKETS = """ + json.dumps(ticket_meta, ensure_ascii=False) + r""";

const STORAGE_KEY = 'dl_prep_state_v1';
const State = {
  status: {},   // ticket_num -> 'todo' | 'learning' | 'done' | 'review'
  theme: 'dark',
  sidebar: { open: {} },  // cluster_id -> true/false
};

function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const obj = JSON.parse(raw);
      Object.assign(State, obj);
    }
  } catch (e) {}
}
function saveState() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(State)); } catch (e) {}
}

function setStatus(num, status) {
  if (status === 'todo') {
    delete State.status[num];
  } else {
    State.status[num] = status;
  }
  saveState();
  updateUIAfterStatusChange();
}

function getStatus(num) {
  return State.status[num] || 'todo';
}

function clusterStats(cid) {
  const cl = CLUSTERS.find(c => c.id === cid);
  const total = cl.tickets.length;
  let done = 0, learning = 0, review = 0;
  for (const t of cl.tickets) {
    const s = getStatus(t);
    if (s === 'done') done++;
    else if (s === 'learning') learning++;
    else if (s === 'review') review++;
  }
  return { total, done, learning, review };
}

function totalStats() {
  let total = 64, done = 0, learning = 0, review = 0;
  for (const t of TICKETS) {
    const s = getStatus(t.num);
    if (s === 'done') done++;
    else if (s === 'learning') learning++;
    else if (s === 'review') review++;
  }
  return { total, done, learning, review };
}

// ── Sidebar ──
function buildSidebar() {
  const sb = document.getElementById('sidebar');
  sb.innerHTML = '';
  const home = document.createElement('div');
  home.className = 'sidebar-link home';
  home.textContent = '📊 Главная';
  home.onclick = () => navigate({ view: 'home' });
  sb.appendChild(home);

  const plan = document.createElement('div');
  plan.className = 'sidebar-link';
  plan.textContent = '🗓 План на 2 недели';
  plan.onclick = () => navigate({ view: 'plan' });
  sb.appendChild(plan);

  const links = document.createElement('div');
  links.className = 'sidebar-link';
  links.textContent = '🔗 Связки тем';
  links.onclick = () => navigate({ view: 'links' });
  sb.appendChild(links);

  const divider = document.createElement('div');
  divider.style.cssText = 'margin: 12px 20px; border-bottom: 1px solid var(--border);';
  sb.appendChild(divider);

  for (const cl of CLUSTERS) {
    const item = document.createElement('div');
    item.className = 'cluster-item';
    item.dataset.clusterId = cl.id;
    if (State.sidebar.open[cl.id]) item.classList.add('open');

    const head = document.createElement('div');
    head.className = 'cluster-head';
    head.innerHTML = `
      <span class="cluster-icon">${cl.icon}</span>
      <span class="cluster-name">${cl.name}</span>
      <span class="cluster-count">${cl.tickets[0]}–${cl.tickets[cl.tickets.length-1]}</span>
      <span class="cluster-chevron">▶</span>
    `;
    head.onclick = (e) => {
      e.stopPropagation();
      State.sidebar.open[cl.id] = !State.sidebar.open[cl.id];
      saveState();
      item.classList.toggle('open');
      navigate({ view: 'cluster', cid: cl.id });
    };
    item.appendChild(head);

    const tickets = document.createElement('div');
    tickets.className = 'cluster-tickets';
    for (const tn of cl.tickets) {
      const t = TICKETS.find(x => x.num === tn);
      const row = document.createElement('div');
      row.className = 'cluster-ticket';
      row.dataset.ticketNum = tn;
      row.dataset.status = getStatus(tn);
      row.innerHTML = `
        <span class="ticket-status"></span>
        <span class="ticket-num">${tn}</span>
        <span class="ticket-text">${truncate(t.text.split('.')[0], 40)}</span>
      `;
      row.onclick = (e) => {
        e.stopPropagation();
        navigate({ view: 'cluster', cid: cl.id, tnum: tn });
      };
      tickets.appendChild(row);
    }
    item.appendChild(tickets);
    sb.appendChild(item);
  }
}

function truncate(s, n) { return s.length > n ? s.slice(0, n) + '…' : s; }

// ── Routing ──
const Route = { view: 'home' };

function navigate(target) {
  Object.assign(Route, target);
  // обновить hash, чтобы можно было поделиться/обновить
  let h = '';
  if (Route.view === 'cluster') {
    h = `#c${Route.cid}` + (Route.tnum ? `-t${Route.tnum}` : '');
  } else if (Route.view !== 'home') {
    h = `#${Route.view}`;
  }
  if (h !== location.hash) {
    history.replaceState(null, '', location.pathname + h);
  }
  render();
}

function parseHash() {
  const h = location.hash.replace(/^#/, '');
  if (!h) { Route.view = 'home'; return; }
  if (h === 'plan' || h === 'links') { Route.view = h; return; }
  const m = h.match(/^c(\d+)(?:-t(\d+))?$/);
  if (m) {
    Route.view = 'cluster';
    Route.cid = parseInt(m[1]);
    Route.tnum = m[2] ? parseInt(m[2]) : null;
  }
}

// ── Main rendering ──
function renderMath(el) {
  if (window.renderMathInElement) {
    window.renderMathInElement(el, {
      delimiters: [
        {left: '$$', right: '$$', display: true},
        {left: '\\[', right: '\\]', display: true},
        {left: '$', right: '$', display: false},
        {left: '\\(', right: '\\)', display: false},
      ],
      throwOnError: false,
      strict: false,
      trust: false,
      macros: { '\\R': '\\mathbb{R}', '\\N': '\\mathbb{N}' },
    });
  }
}

function render() {
  const main = document.getElementById('main');
  main.classList.remove('fade-in');
  void main.offsetWidth;
  main.classList.add('fade-in');

  // Update sidebar active state
  document.querySelectorAll('.sidebar-link, .cluster-head, .cluster-ticket').forEach(el => el.classList.remove('active'));
  if (Route.view === 'home') {
    document.querySelector('.sidebar-link.home')?.classList.add('active');
  } else if (Route.view === 'cluster') {
    const ch = document.querySelector(`.cluster-item[data-cluster-id="${Route.cid}"] .cluster-head`);
    ch?.classList.add('active');
    if (Route.tnum) {
      const tr = document.querySelector(`.cluster-ticket[data-ticket-num="${Route.tnum}"]`);
      tr?.classList.add('active');
    }
  }

  if (Route.view === 'home') {
    main.innerHTML = renderHome();
  } else if (Route.view === 'plan') {
    main.innerHTML = renderPlan();
  } else if (Route.view === 'links') {
    main.innerHTML = renderLinks();
  } else if (Route.view === 'cluster') {
    main.innerHTML = renderCluster(Route.cid);
    attachStatusButtons();
    if (Route.tnum) {
      setTimeout(() => {
        const el = document.getElementById(`t-${Route.tnum}`);
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 50);
    } else {
      main.scrollIntoView({ behavior: 'auto' });
      window.scrollTo({ top: 0 });
    }
  }
  updateProgressPill();
  closeSidebarMobile();
  renderMath(main);
}

function updateProgressPill() {
  const s = totalStats();
  document.getElementById('progressPill').innerHTML =
    `<span>Готово</span><span class="progress-pill-num">${s.done}/${s.total}</span>`;
}

function updateUIAfterStatusChange() {
  for (const t of TICKETS) {
    const row = document.querySelector(`.cluster-ticket[data-ticket-num="${t.num}"]`);
    if (row) row.dataset.status = getStatus(t.num);
  }
  // Re-render current view to update cards/progress bars
  if (Route.view === 'home') {
    document.getElementById('main').innerHTML = renderHome();
  } else if (Route.view === 'cluster') {
    // Update only status buttons + cluster progress
    document.querySelectorAll('.status-btn').forEach(btn => {
      const num = parseInt(btn.dataset.ticket);
      const s = btn.dataset.status;
      btn.classList.toggle('active', getStatus(num) === s);
    });
    const cs = clusterStats(Route.cid);
    const fill = document.querySelector('.cluster-progress-fill');
    if (fill) fill.style.width = `${(cs.done/cs.total)*100}%`;
  }
  updateProgressPill();
}

// ── Home ──
function renderHome() {
  const s = totalStats();
  const cards = CLUSTERS.map(cl => {
    const cs = clusterStats(cl.id);
    const pct = Math.round(cs.done / cs.total * 100);
    return `
      <div class="cluster-card" style="--card-color:${cl.color}" onclick="navigate({view:'cluster',cid:${cl.id}})">
        <div class="cluster-card-head">
          <span class="cluster-card-icon">${cl.icon}</span>
          <span class="cluster-card-name">${cl.id}. ${cl.name}</span>
          <span class="cluster-card-num">${cl.tickets[0]}–${cl.tickets[cl.tickets.length-1]}</span>
        </div>
        <div class="cluster-card-tagline">${cl.tagline}</div>
        <div class="cluster-card-progress">
          <div class="cluster-card-progress-bar" style="width:${pct}%"></div>
        </div>
        <div class="cluster-card-progress-text">
          <span>${cs.done}/${cs.total} билетов</span>
          <span>${pct}%</span>
        </div>
      </div>
    `;
  }).join('');

  return `
    <div class="home-hero fade-in">
      <h1>Подготовка к экзамену по DL</h1>
      <p class="subtitle">64 билета сгруппированы в 10 тематических кластеров. Учи темы — не зубри билеты.</p>
      <div class="stat-row">
        <div class="home-stat"><div class="home-stat-value">${s.done}</div><div class="home-stat-label">готово</div></div>
        <div class="home-stat"><div class="home-stat-value" style="color:var(--warn)">${s.learning}</div><div class="home-stat-label">в работе</div></div>
        <div class="home-stat"><div class="home-stat-value" style="color:var(--danger)">${s.review}</div><div class="home-stat-label">повторить</div></div>
        <div class="home-stat"><div class="home-stat-value">${s.total}</div><div class="home-stat-label">всего</div></div>
      </div>
    </div>
    <h2 style="margin-top:16px">10 кластеров</h2>
    <div class="cluster-grid">${cards}</div>
    <h2>Стратегия</h2>
    <ol>
      <li><strong>Не учи 64 билета по одному.</strong> Каждый кластер закрывает 3–15 билетов одной темой.</li>
      <li>Для каждого кластера сначала прочти <em>Ядро темы</em> (выделенный блок наверху).</li>
      <li>Затем по каждому билету прочти конспект-ответ (3–5 минут устно).</li>
      <li>В конце кластера разверни <em>Self-check</em> и проговори ответы вслух.</li>
      <li>На 2-й неделе — только self-check'и + лист «Связки тем».</li>
      <li>Отмечай прогресс кнопками статуса — он сохраняется в браузере.</li>
    </ol>
  `;
}

// ── Plan ──
function renderPlan() {
  const plan = [
    ['week', 'Неделя 1 — изучение тем (≈5 билетов/день)'],
    ['День 1', '⚙ Кластер 1: Основы DL', '1–10'],
    ['День 2', '🖼 Кластер 2: CNN и зрение', '11–17'],
    ['День 3', '🎨🎯 Кластеры 3+4: Сегментация и Детекция', '18–25'],
    ['День 4', '📦🔁 Кластеры 5+6: Дистилляция и RNN', '26–32'],
    ['День 5', '🔤⚡ Кластеры 7+8: NLP-основы и Трансформер', '33–39'],
    ['День 6', '🤖 Кластер 9 (часть 1): LLM-семейства и обучение', '40–49'],
    ['День 7', '🤖🎙 Кластер 9 (часть 2) + 10: Inference LLM и Аудио', '50–64'],
    ['week', 'Неделя 2 — повторение через self-check'],
    ['День 8', 'Self-check: кластеры 1–3', '1–21'],
    ['День 9', 'Self-check: кластеры 4–6', '22–32'],
    ['День 10', 'Self-check: кластеры 7–8 (трансформер — особенно)', '33–39'],
    ['День 11', 'Self-check: кластер 9 (LLM)', '40–54'],
    ['День 12', 'Self-check: кластер 10 (аудио)', '55–64'],
    ['День 13', 'Связки тем + повторение помеченных «Повторить»', '—'],
    ['День 14', 'Лёгкое повторение, отдых. Не учи новое.', '—'],
  ];
  let html = `<h1>🗓 План подготовки на 14 дней</h1>
    <p style="color:var(--text-muted)">≈5 билетов/день в первую неделю; вторая — повторение. Если времени меньше — пройди кластеры 1, 8, 9 (это база и большая часть билетов).</p>
    <div class="plan-list">`;
  for (const row of plan) {
    if (row[0] === 'week') {
      html += `<div class="plan-section-header">${row[1]}</div>`;
    } else {
      html += `<div class="plan-row">
        <div class="plan-day">${row[0]}</div>
        <div class="plan-task">${row[1]}</div>
        <div class="plan-tickets">${row[2]}</div>
      </div>`;
    }
  }
  html += `</div>
    <h2>Приоритеты (если очень мало времени)</h2>
    <ul>
      <li><strong style="color:var(--danger)">КРИТИЧНО:</strong> Кластеры 1 (основы), 8 (трансформер), 9 (LLM)</li>
      <li><strong style="color:var(--warn)">ВАЖНО:</strong> Кластеры 2 (CNN), 6 (RNN), 7 (NLP-основы), 10 (аудио)</li>
      <li><strong style="color:var(--accent)">ОПЦИОНАЛЬНО:</strong> Кластеры 3 (сегментация), 4 (детекция), 5 (дистилляция)</li>
    </ul>`;
  return html;
}

// ── Links ──
const CONNECTIONS = [
  ['Self-attention (Q, K, V, softmax(QKᵀ/√d) V)', [37,38,39,40,41,42,44,46,50],
   'Базовая операция трансформера. Знаешь её — открыл BERT/T5/GPT, MoE, LoRA, KV-cache.'],
  ['Cross-entropy + softmax', [2,21,25,33,34,40,42],
   'Один и тот же loss для классификации (включая per-pixel, per-token, MLM, NTP).'],
  ['Backprop + chain rule + autograd', [3,4,9],
   'Один механизм, описанный с разных сторон.'],
  ['Encoder-decoder', [18,32,38,41,63],
   'Универсальный паттерн: понять вход → сгенерировать выход. U-Net, RNN seq2seq, T5, TTS — все так.'],
  ['Residual / skip connection', [15,18,38,16],
   'Идея «добавь x к sublayer(x)» одна и та же в ResNet, U-Net, Transformer, MobileNet v2.'],
  ['Normalization (BN/LN/GroupNorm)', [7,12,15,16,38],
   'Во всех современных архитектурах. LN → трансформеры; BN → CNN.'],
  ['Attention в seq2seq → трансформер', [32,37,38],
   'Эволюция: соft alignment в RNN → "attention is all you need".'],
  ['Softmax → NS / HS / NCE', [34,35],
   'Все три метода — обход дороговизны полного softmax.'],
  ['Pre-train → fine-tune парадигма', [17,40,41,42,45,46,47],
   'Transfer learning в CV, BERT/GPT pretrain, RLHF — один шаблон.'],
  ['IoU как метрика и для positive sampling', [21,22,23,24,25],
   'В сегментации — метрика; в детекции — и метрика, и критерий назначения позитивов.'],
  ['Distillation вообще', [26,27,28,49,51],
   'Главная идея «передать знания меньшей сущности»: модель, данные, веса (квантизация).'],
  ['Decoder-only autoregressive', [29,32,42,50,52],
   'От RNN-генерации до GPT inference — единая идея «предсказать → добавить → повторить».'],
  ['Trade-off параметры vs данные vs compute', [6,43,44,51],
   'Scaling laws + MoE (больше параметров без compute) + квантизация (та же модель в меньше байтах).'],
  ['Spectrogram = "изображение" для аудио', [57,58,59,63],
   'Превращаем аудио в 2D mel-spec → можно применять CNN/трансформер.'],
  ['Alignment без forced alignment', [32,61,62],
   'Три способа: soft attention, CTC (blank+collapse), RNN-T.'],
];

function renderLinks() {
  let html = `<h1>🔗 Связки тем</h1>
    <p style="color:var(--text-muted)">Одна идея — несколько билетов. Это золото для финального повторения и для ситуаций «забыл точно, но общую картину знаю».</p>`;
  for (const [idea, tickets, expl] of CONNECTIONS) {
    const ticketLinks = tickets.map(t => {
      const cid = TICKETS.find(x => x.num === t).cluster;
      return `<a href="#c${cid}-t${t}" onclick="navigate({view:'cluster',cid:${cid},tnum:${t}});return false;" style="background:var(--bg-card);border:1px solid var(--border);padding:2px 7px;border-radius:6px;font-family:ui-monospace,monospace;font-size:11px;margin:0 3px;display:inline-block">${t}</a>`;
    }).join('');
    html += `<div style="background:var(--bg-elev);border:1px solid var(--border);border-radius:12px;padding:18px 22px;margin:14px 0">
      <div style="font-weight:600;font-size:16px;color:var(--primary-hover);margin-bottom:6px">${idea}</div>
      <div style="margin:8px 0">${ticketLinks}</div>
      <div style="color:var(--text-muted);font-size:13px">${expl}</div>
    </div>`;
  }
  return html;
}

// ── Cluster ──
const CLUSTER_CONTENT = """ + json.dumps({c['id']: cluster_html[c['id']] for c in CLUSTERS}, ensure_ascii=False) + r""";

function renderCluster(cid) {
  const cl = CLUSTERS.find(c => c.id === cid);
  const cs = clusterStats(cid);
  const pct = Math.round(cs.done/cs.total*100);
  const content = CLUSTER_CONTENT[cid];
  // Inject status bar after each ticket heading
  const augmented = content.replace(/<h2 id="t-(\d+)" class="ticket-heading" data-ticket="(\d+)">/g,
    (m, num) => `<h2 id="t-${num}" class="ticket-heading" data-ticket="${num}">`)
    .replace(/(<h2 id="t-(\d+)"[^>]*>[^<]*<\/h2>)/g,
      (m, h2, num) => `${h2}<div class="ticket-status-bar" data-ticket-bar="${num}">
        <span class="label">Прогресс по билету:</span>
        ${statusButton(num, 'todo', '⚪ Не начат')}
        ${statusButton(num, 'learning', '🟡 Изучаю')}
        ${statusButton(num, 'done', '✅ Готов')}
        ${statusButton(num, 'review', '🔴 Повторить')}
      </div>`);
  return `
    <div class="cluster-intro fade-in" style="--intro-color:${cl.color}">
      <div class="cluster-intro-head">
        <div class="cluster-intro-icon" style="border-color:${cl.color}">${cl.icon}</div>
        <div>
          <h1 class="cluster-intro-title">Кластер ${cl.id}. ${cl.name}</h1>
          <div class="cluster-intro-meta">
            <span>Билеты ${cl.tickets[0]}–${cl.tickets[cl.tickets.length-1]}</span>
            <span>${cl.tickets.length} билетов</span>
            <span>${cl.difficulty}</span>
            <span>${cs.done}/${cs.total} готовы</span>
          </div>
        </div>
      </div>
      <div class="cluster-intro-tagline">${cl.tagline}</div>
      <div class="cluster-progress-bar"><div class="cluster-progress-fill" style="width:${pct}%"></div></div>
    </div>
    ${augmented}
  `;
}

function statusButton(num, status, label) {
  const isActive = getStatus(num) === status;
  return `<button class="status-btn ${isActive ? 'active' : ''}" data-ticket="${num}" data-status="${status}">${label}</button>`;
}

function attachStatusButtons() {
  document.querySelectorAll('.status-btn').forEach(btn => {
    btn.onclick = () => {
      const num = parseInt(btn.dataset.ticket);
      const status = btn.dataset.status;
      setStatus(num, status);
      // Update sibling buttons
      btn.parentElement.querySelectorAll('.status-btn').forEach(b => {
        b.classList.toggle('active', getStatus(num) === b.dataset.status);
      });
    };
  });
}

// ── Search ──
function setupSearch() {
  const input = document.getElementById('searchInput');
  const results = document.getElementById('searchResults');
  let activeIdx = -1;

  function doSearch(q) {
    if (!q.trim()) { results.classList.remove('open'); return; }
    const ql = q.toLowerCase();
    const matches = TICKETS.filter(t => t.text.toLowerCase().includes(ql) || ('билет ' + t.num).includes(ql)).slice(0, 12);
    if (matches.length === 0) {
      results.innerHTML = `<div class="search-result" style="color:var(--text-muted);font-style:italic">Ничего не найдено</div>`;
    } else {
      results.innerHTML = matches.map((t, i) =>
        `<div class="search-result" data-idx="${i}" data-num="${t.num}" data-cid="${t.cluster}">
          <span class="search-result-num">${t.num}</span>${highlight(t.text, q)}
        </div>`
      ).join('');
      results.querySelectorAll('.search-result').forEach(el => {
        el.onclick = () => {
          const num = parseInt(el.dataset.num);
          const cid = parseInt(el.dataset.cid);
          input.value = '';
          results.classList.remove('open');
          navigate({ view: 'cluster', cid, tnum: num });
        };
      });
    }
    results.classList.add('open');
    activeIdx = -1;
  }

  function highlight(text, q) {
    const re = new RegExp('(' + q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
    return text.replace(re, '<mark style="background:rgba(245,158,11,0.3);color:inherit;padding:0 2px;border-radius:2px">$1</mark>');
  }

  input.oninput = (e) => doSearch(e.target.value);
  input.onkeydown = (e) => {
    if (e.key === 'Escape') { input.value=''; results.classList.remove('open'); input.blur(); }
    if (e.key === 'Enter') {
      const first = results.querySelector('.search-result');
      if (first) first.click();
    }
  };
  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search')) results.classList.remove('open');
  });
}

// ── Theme ──
function applyTheme() {
  document.documentElement.dataset.theme = State.theme;
  document.getElementById('themeToggle').textContent = State.theme === 'dark' ? '☀' : '🌙';
}
function toggleTheme() {
  State.theme = State.theme === 'dark' ? 'light' : 'dark';
  saveState();
  applyTheme();
}

// ── Mobile sidebar ──
function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('open');
}
function closeSidebarMobile() {
  if (window.innerWidth < 900) {
    document.getElementById('sidebar').classList.remove('open');
  }
}

function randomTicket() {
  // Приоритет: не-готовые билеты. Если все готовы — любой.
  const candidates = TICKETS.filter(t => getStatus(t.num) !== 'done');
  const pool = candidates.length > 0 ? candidates : TICKETS;
  const t = pool[Math.floor(Math.random() * pool.length)];
  navigate({ view: 'cluster', cid: t.cluster, tnum: t.num });
}

// ── Keyboard ──
document.addEventListener('keydown', (e) => {
  if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
    e.preventDefault();
    document.getElementById('searchInput').focus();
  }
  if (e.key === 'g' && !e.metaKey && !e.ctrlKey && document.activeElement.tagName !== 'INPUT') {
    navigate({ view: 'home' });
  }
  if (e.key === 'r' && !e.metaKey && !e.ctrlKey && document.activeElement.tagName !== 'INPUT') {
    randomTicket();
  }
});

// ── Init ──
function init() {
  loadState();
  applyTheme();
  buildSidebar();
  parseHash();
  render();
  setupSearch();
  document.getElementById('themeToggle').onclick = toggleTheme;
  document.getElementById('sidebarToggle').onclick = toggleSidebar;
  window.addEventListener('hashchange', () => { parseHash(); render(); });
  window.navigate = navigate;
}

document.addEventListener('DOMContentLoaded', init);
"""


def build():
    css = CSS
    js = js_script(cluster_meta, ticket_meta)
    html_doc = f"""<!doctype html>
<html lang="ru" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DL Exam Prep — подготовка к экзамену</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" integrity="sha384-nB0miv6/jRmo5UMMR1wu3Gz6NLsoTkbqJghGIsx//Rlm+ZU03BU6SQNC66uf4l5+" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" integrity="sha384-7zkQWkzuo3B5mTepMUcHkMB5jZaolc2xDwL6VFqjFALcbeS9Ggm/Yr2r3Dy4lfFg" crossorigin="anonymous"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" integrity="sha384-43gviWU0YVjaDtb/GhzOouOXtZMP/7XUzwPTstBeZFe/+rCMvRwr4yROQP43s0Xk" crossorigin="anonymous"></script>
<style>{css}</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <button class="sidebar-toggle" id="sidebarToggle" aria-label="Toggle sidebar">☰</button>
    <div class="brand">
      <div class="brand-icon">🧠</div>
      <span>DL Exam Prep</span>
    </div>
    <div class="search">
      <input id="searchInput" type="text" placeholder="Поиск по 64 билетам…  (нажми /)" autocomplete="off" spellcheck="false">
      <div class="search-results" id="searchResults"></div>
    </div>
    <div class="topbar-right">
      <button class="theme-toggle" id="randomBtn" aria-label="Случайный билет" title="Случайный билет (R)">🎲</button>
      <div class="progress-pill" id="progressPill"></div>
      <button class="theme-toggle" id="themeToggle" aria-label="Toggle theme">🌙</button>
    </div>
  </div>
  <aside class="sidebar" id="sidebar"></aside>
  <main class="main" id="main"></main>
</div>
<script>{js}</script>
</body>
</html>"""
    OUT.write_text(html_doc, encoding='utf-8')
    print(f'Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KB)')


if __name__ == '__main__':
    build()
