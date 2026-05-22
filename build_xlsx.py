from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import CellIsRule

wb = Workbook()

# ── Стили ────────────────────────────────────────────────────────────────
FONT_HEADER = Font(name='Arial', bold=True, size=11, color='FFFFFFFF')
FONT_TITLE = Font(name='Arial', bold=True, size=14)
FONT_BODY = Font(name='Arial', size=10)
FONT_BODY_BOLD = Font(name='Arial', size=10, bold=True)

FILL_HEADER = PatternFill('solid', fgColor='FF1F4E79')
FILL_CLUSTER_BG = PatternFill('solid', fgColor='FFDEEBF7')
FILL_DAY_BG = PatternFill('solid', fgColor='FFFFF2CC')
FILL_TODO = PatternFill('solid', fgColor='FFFCE4D6')
FILL_DONE = PatternFill('solid', fgColor='FFC6E0B4')

thin = Side(border_style='thin', color='FFBFBFBF')
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
ALIGN_WRAP = Alignment(wrap_text=True, vertical='top')
ALIGN_CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)


def style_header(row_cells):
    for c in row_cells:
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = ALIGN_CENTER
        c.border = BORDER


def style_body(row_cells):
    for c in row_cells:
        c.font = FONT_BODY
        c.alignment = ALIGN_WRAP
        c.border = BORDER


# ── Данные: 64 билета + кластеры ────────────────────────────────────────
TICKETS = [
    (1, "Нейронная сеть как композиция функций. Линейный слой, функция активации, глубина и нелинейность."),
    (2, "Обучение нейронной сети. Функция потерь, градиентный спуск, mini-batch training."),
    (3, "Backpropagation. Вычислительный граф, правило цепочки, reverse-mode autodiff."),
    (4, "Автоматическое дифференцирование. Forward-mode и reverse-mode, gradient check, роль PyTorch autograd."),
    (5, "Оптимизация в DL. SGD, Momentum, Nesterov, RMSProp, Adam и AdamW."),
    (6, "Learning rate, batch size и schedulers. Как они влияют на устойчивость и скорость обучения."),
    (7, "Инициализация и нормализация. Xavier/He, BatchNorm, LayerNorm, GroupNorm."),
    (8, "Регуляризация и контроль переобучения. Weight decay, dropout, early stopping, data augmentation."),
    (9, "PyTorch-пайплайн эксперимента. nn.Module, Dataset, DataLoader, train/eval loop, loss и optimizer."),
    (10, "Диагностика обучения. Train/validation split, leakage, tiny-overfit test, анализ train/val curves."),
    (11, "Операция свёртки. Локальность, разделение весов, receptive field, padding, stride, dilation."),
    (12, "Базовая CNN для классификации изображений. Conv-блок, pooling, feature maps, head классификатора."),
    (13, "Виды свёрток и экономия параметров. 1x1, group convolution, depthwise separable convolution."),
    (14, "Классические CNN-архитектуры. LeNet, AlexNet, VGG, Inception/GoogLeNet."),
    (15, "ResNet и skip connections. Проблема глубоких сетей, residual block, bottleneck, ResNeXt."),
    (16, "Современные CNN-backbone. MobileNet, EfficientNet, ConvNeXt: основные идеи и trade-off."),
    (17, "Transfer learning в компьютерном зрении. Feature extractor, fine-tuning, заморозка слоёв, layer-wise LR."),
    (18, "Семантическая сегментация. Постановка задачи, FCN, encoder–decoder и U-Net."),
    (19, "Современные подходы к сегментации. DeepLab, HRNet, SegFormer, SAM: что меняется относительно U-Net."),
    (20, "Instance и panoptic segmentation. Mask R-CNN, things vs stuff, отличие от semantic segmentation."),
    (21, "Loss и метрики для сегментации. Pixel-wise cross-entropy, IoU/mIoU, Dice/F1."),
    (22, "Object detection. Постановка задачи, bounding boxes, classification + localization, IoU."),
    (23, "Метрики и post-processing в детекции. Precision/recall, AP/mAP, Non-Maximum Suppression."),
    (24, "Two-stage detection. R-CNN, Fast R-CNN, Faster R-CNN, region proposals и RPN."),
    (25, "One-stage detection. YOLO v1: сетка, bounding boxes, confidence, классы и общий смысл loss."),
    (26, "Knowledge distillation. Teacher–student схема, soft labels, temperature, KL-divergence."),
    (27, "Расширения дистилляции. Feature-based, attention-based, relational distillation, offline/online/self-distillation."),
    (28, "Dataset distillation. Идея сжатия обучающего набора, performance/distribution/gradient matching."),
    (29, "Рекуррентные нейронные сети. Последовательности, hidden state, BPTT, many-to-one и many-to-many задачи."),
    (30, "Проблемы RNN. Vanishing/exploding gradients, teacher forcing, exposure bias, scheduled sampling."),
    (31, "LSTM и GRU. Gating-механизмы, память, forget/input/output gates, отличие от vanilla RNN."),
    (32, "Seq2seq и attention в RNN. Encoder–decoder, bottleneck одного вектора, мягкое выравнивание."),
    (33, "Эмбеддинги слов. One-hot, distributional hypothesis, co-occurrence matrix, PMI/PPMI, LSA."),
    (34, "Word2Vec. Skip-gram, CBOW, full softmax, negative sampling."),
    (35, "Ускорение и интерпретация word embeddings. Hierarchical softmax, NCE, GloVe, косинусная близость, аналогии."),
    (36, "Токенизация в NLP. Word-level, char-level, subword, BPE, byte-level BPE, WordPiece."),
    (37, "Attention mechanism. Query, Key, Value, scaled dot-product attention, multi-head attention."),
    (38, "Архитектура трансформера. Self-attention, masked self-attention, cross-attention, FFN, residual, LayerNorm."),
    (39, "Позиционная информация и выходной слой трансформера. Token embeddings, positional encoding, logits."),
    (40, "BERT и encoder-only модели. Masked language modeling, NSP, двусторонний контекст, downstream tasks."),
    (41, "T5 и encoder–decoder модели. Text-to-text подход, span corruption, условная генерация."),
    (42, "GPT-подобные модели. Decoder-only архитектура, next-token prediction, autoregressive generation."),
    (43, "Масштабирование трансформеров. Scaling laws, compute-optimal обучение, in-context learning."),
    (44, "Mixture of Experts. Sparse activation, router, top-k routing, auxiliary loss, балансировка экспертов."),
    (45, "Дообучение LLM. Feature extraction, full fine-tuning, SFT, instruction tuning."),
    (46, "Parameter-efficient fine-tuning. Prompt tuning, prefix tuning, adapters, LoRA, steering vectors."),
    (47, "RLHF и preference optimization. Reward model, KL-регуляризация, DPO, отличие от SFT."),
    (48, "In-context learning и Chain-of-Thought. Few-shot prompting, reasoning prompts, ограничения CoT."),
    (49, "Catastrophic forgetting. Почему возникает при дообучении, как PEFT и EWC помогают его уменьшить."),
    (50, "Использование LLM на инференсе. Autoregressive generation, latency, KV-cache, FlashAttention."),
    (51, "Квантизация LLM. INT8/INT4, ошибка квантизации, AWQ, зачем квантизация нужна на инференсе."),
    (52, "Декодирование LLM. Greedy, sampling, temperature, top-k/top-p, связь правила декодирования с качеством."),
    (53, "Prompt engineering, длинный контекст и RAG. Как добавлять внешнее знание без переобучения модели."),
    (54, "LLM-агенты. Инструменты, внешний контур действий, ограничения и риски агентной схемы."),
    (55, "Звук как сигнал. Waveform, дискретизация, квантизация, PCM, sampling rate, aliasing."),
    (56, "Частотное представление звука. Ряд Фурье, DFT, FFT, частотные бины, спектр."),
    (57, "STFT и спектрограммы. Окно, hop, FFT size, trade-off между временным и частотным разрешением."),
    (58, "Audio features для моделей. Mel-scale, log-mel spectrogram, MFCC, связь признаков с задачами речи."),
    (59, "ASR/STT. Постановка задачи, уровни предсказания: слова, символы, BPE, фонемы."),
    (60, "Метрики ASR. WER, CER, расстояние Левенштейна, ограничения этих метрик."),
    (61, "CTC для распознавания речи. Blank token, collapse operation, alignment без forced alignment."),
    (62, "Архитектуры ASR. RNN-T и LAS: streaming recognition, attention alignment, сравнение с CTC."),
    (63, "TTS. Постановка задачи, text normalization, acoustic model, mel-spectrogram, vocoder."),
    (64, "Вокодеры и TTS-архитектуры. Griffin–Lim, WaveNet, HiFi-GAN, Tacotron 2, FastPitch."),
]

CLUSTERS = [
    {"id": 1, "name": "Основы DL", "tickets": list(range(1, 11)), "file": "01_основы_DL.md",
     "core": "Композиция f(x)=L∘σ∘…, обучение (loss → grad → optimizer step), backprop через chain rule, autograd, регуляризация и диагностика. Ядро для всех остальных кластеров."},
    {"id": 2, "name": "CNN и компьютерное зрение", "tickets": list(range(11, 18)), "file": "02_CNN.md",
     "core": "Свёртка как локальная weight-shared линейная операция, receptive field, типичная архитектура backbone + head. Эволюция: LeNet→AlexNet→VGG→Inception→ResNet→MobileNet→EfficientNet→ConvNeXt."},
    {"id": 3, "name": "Сегментация", "tickets": list(range(18, 22)), "file": "03_сегментация.md",
     "core": "Per-pixel классификация. Encoder-decoder со skip connections. Виды задачи: semantic / instance / panoptic. Метрики IoU/Dice."},
    {"id": 4, "name": "Object Detection", "tickets": list(range(22, 26)), "file": "04_детекция.md",
     "core": "Bbox+class, IoU, NMS. Two-stage (R-CNN→Faster R-CNN) vs one-stage (YOLO). Метрика mAP."},
    {"id": 5, "name": "Дистилляция", "tickets": list(range(26, 29)), "file": "05_дистилляция.md",
     "core": "Сжатие модели (KD с soft labels + температура + KL) или датасета (gradient/distribution matching)."},
    {"id": 6, "name": "RNN и seq2seq", "tickets": list(range(29, 33)), "file": "06_RNN.md",
     "core": "Hidden state, BPTT, vanishing→gating (LSTM/GRU), seq2seq encoder-decoder + attention. Подводит к трансформеру."},
    {"id": 7, "name": "NLP-основы", "tickets": list(range(33, 37)), "file": "07_NLP_основы.md",
     "core": "Distributional hypothesis → эмбеддинги: LSA, Word2Vec (skip-gram, CBOW, NS), GloVe, HS/NCE. Токенизация: BPE/WordPiece/byte-BPE."},
    {"id": 8, "name": "Трансформер", "tickets": list(range(37, 40)), "file": "08_трансформер.md",
     "core": "Self-attention (Q,K,V, scaled dot-product, multi-head), residual+LN, FFN. Positional encoding (sinusoidal/learned/RoPE/ALiBi). Базис всех LLM."},
    {"id": 9, "name": "LLM", "tickets": list(range(40, 55)), "file": "09_LLM.md",
     "core": "Три типа архитектур (encoder/encoder-decoder/decoder). Pretrain (MLM/span/next-token) → SFT → RLHF/DPO. Scaling, MoE, PEFT (LoRA). Инференс: KV-cache, квантизация, decoding. RAG, агенты."},
    {"id": 10, "name": "Аудио и речь", "tickets": list(range(55, 65)), "file": "10_аудио.md",
     "core": "DSP-основы (sampling, Nyquist, STFT, mel-spec) → ASR (CTC, LAS, RNN-T, WER) → TTS (Tacotron2/FastSpeech + HiFi-GAN/WaveNet)."},
]

ticket_to_cluster = {}
for cl in CLUSTERS:
    for t in cl["tickets"]:
        ticket_to_cluster[t] = cl["id"]


# ────────────────────────────────────────────────────────────────────────
# Лист 1: Главная (как пользоваться)
# ────────────────────────────────────────────────────────────────────────
ws = wb.active
ws.title = "Главная"

ws["A1"] = "Подготовка к экзамену по DL — навигатор"
ws["A1"].font = Font(name='Arial', bold=True, size=18)
ws.merge_cells("A1:F1")

ws["A3"] = "Как пользоваться этим файлом"
ws["A3"].font = FONT_TITLE

instructions = [
    "1. Открой лист «План_2_недели» — там расписан порядок изучения по дням и связь с конспектами.",
    "2. Лист «Карта_тем» — обзор всех 10 кластеров: что внутри, к каким билетам относится, путь к конспекту.",
    "3. Лист «Билеты» — все 64 билета с привязкой к кластеру и колонкой статуса (Не начат / В процессе / Готов).",
    "4. Лист «Прогресс» — счётчики по кластерам, видишь сколько билетов готово.",
    "5. Лист «Самопроверка» — список ключевых вопросов по каждому кластеру (повтор перед экзаменом).",
    "6. Лист «Связки_тем» — какие билеты пересекаются (один ответ закрывает несколько билетов).",
    "",
    "Папка «конспекты/» рядом с этим файлом — markdown-конспекты по 10 кластерам.",
    "Каждый конспект: ядро темы → ответ на каждый билет → типовые доп. вопросы → self-check.",
]
for i, line in enumerate(instructions, start=4):
    ws.cell(row=i, column=1, value=line).font = FONT_BODY
    ws.cell(row=i, column=1).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)

ws["A14"] = "Стратегия подготовки (1–2 недели)"
ws["A14"].font = FONT_TITLE

strategy = [
    "• НЕ учи 64 билета по одному. Учи 10 тем — каждая тема закрывает 3–15 билетов сразу.",
    "• По каждой теме сначала прочти «Ядро темы» в конспекте — это даёт каркас, на который вешаются детали.",
    "• Затем по каждому билету прочитай ответ-конспект (3–5 мин устно).",
    "• В конце каждого конспекта есть self-check — закрой страницу и проговори ответы вслух.",
    "• На 2-й неделе пройди только self-check всех 10 кластеров — это самое эффективное повторение.",
    "• День перед экзаменом: лист «Связки_тем» + поверхностный обзор всех самопроверок.",
    "",
    "Приоритеты по сложности (если времени мало):",
    "  ВЫСОКИЙ: 1 (Основы), 8 (Трансформер), 9 (LLM) — это база, обычно идут как «лёгкие» билеты, не запутайся.",
    "  СРЕДНИЙ: 2 (CNN), 6 (RNN), 7 (NLP-основы), 10 (Аудио).",
    "  СПЕЦИАЛИЗИРОВАННЫЕ: 3 (Сегментация), 4 (Детекция), 5 (Дистилляция) — учи если попалось или есть время.",
]
for i, line in enumerate(strategy, start=15):
    ws.cell(row=i, column=1, value=line).font = FONT_BODY
    ws.cell(row=i, column=1).alignment = Alignment(wrap_text=True, vertical='top')
    ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)

ws.column_dimensions['A'].width = 130


# ────────────────────────────────────────────────────────────────────────
# Лист 2: Карта тем
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Карта_тем")
headers = ["#", "Кластер", "Билеты", "Кол-во", "Ядро темы (что объединяет билеты)", "Конспект"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=1, column=i, value=h)
style_header([ws.cell(row=1, column=i) for i in range(1, len(headers) + 1)])

for r, cl in enumerate(CLUSTERS, start=2):
    tickets = cl["tickets"]
    rng = f"{tickets[0]}–{tickets[-1]}"
    ws.cell(row=r, column=1, value=cl["id"])
    ws.cell(row=r, column=2, value=cl["name"]).font = FONT_BODY_BOLD
    ws.cell(row=r, column=3, value=rng)
    ws.cell(row=r, column=4, value=len(tickets))
    ws.cell(row=r, column=5, value=cl["core"])
    ws.cell(row=r, column=6, value=f"конспекты/{cl['file']}")
    style_body([ws.cell(row=r, column=i) for i in range(1, 7)])
    ws.cell(row=r, column=2).fill = FILL_CLUSTER_BG
    ws.row_dimensions[r].height = 75

widths = [5, 28, 10, 9, 80, 35]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w


# ────────────────────────────────────────────────────────────────────────
# Лист 3: Билеты
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Билеты")
headers = ["№", "Билет", "Кластер", "Конспект", "Статус", "Заметки"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=1, column=i, value=h)
style_header([ws.cell(row=1, column=i) for i in range(1, len(headers) + 1)])

# Data validation для статуса
from openpyxl.worksheet.datavalidation import DataValidation
dv = DataValidation(type="list", formula1='"Не начат,В процессе,Готов,Повторить"', allow_blank=True)
ws.add_data_validation(dv)

for r, (num, text) in enumerate(TICKETS, start=2):
    cl_id = ticket_to_cluster[num]
    cl = next(c for c in CLUSTERS if c["id"] == cl_id)
    ws.cell(row=r, column=1, value=num)
    ws.cell(row=r, column=2, value=text)
    ws.cell(row=r, column=3, value=f"{cl_id}. {cl['name']}")
    ws.cell(row=r, column=4, value=f"конспекты/{cl['file']}")
    ws.cell(row=r, column=5, value="Не начат")
    ws.cell(row=r, column=6, value="")
    style_body([ws.cell(row=r, column=i) for i in range(1, 7)])
    ws.cell(row=r, column=3).fill = FILL_CLUSTER_BG
    ws.row_dimensions[r].height = 38
    dv.add(ws.cell(row=r, column=5))

# Условное форматирование колонки Статус
status_col = "E"
status_range = f"{status_col}2:{status_col}{len(TICKETS) + 1}"
for status_val, color in [("Готов", "FFC6E0B4"), ("В процессе", "FFFFF2CC"),
                          ("Не начат", "FFFCE4D6"), ("Повторить", "FFF8CBAD")]:
    rule = CellIsRule(operator="equal", formula=[f'"{status_val}"'],
                      fill=PatternFill('solid', fgColor=color))
    ws.conditional_formatting.add(status_range, rule)

widths = [5, 75, 22, 30, 14, 35]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws.freeze_panes = "A2"


# ────────────────────────────────────────────────────────────────────────
# Лист 4: План на 2 недели
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("План_2_недели")
ws["A1"] = "Учебный план на 14 дней"
ws["A1"].font = FONT_TITLE
ws.merge_cells("A1:E1")

ws["A2"] = ("Темп ≈ 5 билетов/день в первую неделю (с конспектом), "
            "2-я неделя — повторение через self-check + связки. "
            "Если времени меньше, проходи приоритеты ВЫСОКИЙ и СРЕДНИЙ (см. главную).")
ws["A2"].font = FONT_BODY
ws["A2"].alignment = ALIGN_WRAP
ws.merge_cells("A2:E2")
ws.row_dimensions[2].height = 50

# Расписание
plan = [
    ("Неделя 1 — изучение", "", "", "", ""),
    ("День 1", "Кластер 1: Основы DL", "1–10", "конспекты/01_основы_DL.md",
     "База. Без неё не понять остальное. Удели больше времени."),
    ("День 2", "Кластер 2: CNN и CV", "11–17", "конспекты/02_CNN.md",
     "Архитектуры classical→modern. Понимай эволюцию как сюжет, не зубри."),
    ("День 3", "Кластер 3: Сегментация + Кластер 4: Детекция", "18–25", "03_сегментация.md, 04_детекция.md",
     "Идут парой: общая логика (per-pixel vs bbox), переиспользуют CNN-backbones."),
    ("День 4", "Кластер 5: Дистилляция + Кластер 6: RNN", "26–32", "05_дистилляция.md, 06_RNN.md",
     "Дистилляция короткая (3 билета); RNN важен — ведёт к трансформеру."),
    ("День 5", "Кластер 7: NLP-основы + Кластер 8: Трансформер", "33–39", "07_NLP_основы.md, 08_трансформер.md",
     "Трансформер — кульминация всего. Удели больше всего внимания самому attention."),
    ("День 6", "Кластер 9 (1/2): LLM-семейства и обучение", "40–49", "09_LLM.md (части A, B, C)",
     "BERT/T5/GPT, scaling, MoE, PEFT, RLHF/DPO, ICL/CoT."),
    ("День 7", "Кластер 9 (2/2) + Кластер 10: Аудио", "50–64", "09_LLM.md (часть D), 10_аудио.md",
     "Инференс LLM + весь аудио-блок."),
    ("Неделя 2 — повторение", "", "", "", ""),
    ("День 8", "Self-check: кластеры 1–3", "1–21", "разделы Self-check соответствующих .md",
     "Закрой конспект, проговори ответы вслух. Помечай в листе «Билеты» что 'Готов' / 'Повторить'."),
    ("День 9", "Self-check: кластеры 4–6", "22–32", "разделы Self-check соответствующих .md",
     "То же."),
    ("День 10", "Self-check: кластер 7–8 (трансформер)", "33–39", "разделы Self-check 07, 08",
     "Особенно внимательно — это любимая тема экзаменаторов."),
    ("День 11", "Self-check: кластер 9 (LLM)", "40–54", "раздел Self-check 09",
     "Самый большой кластер — раздели на 2 захода (40–47, 48–54)."),
    ("День 12", "Self-check: кластер 10 (аудио)", "55–64", "раздел Self-check 10",
     "Аудио часто слабее всего — проверь формулы Найквиста, mel, WER, CTC."),
    ("День 13", "Связки тем + повторение помеченных «Повторить»", "—", "лист «Связки_тем»",
     "Один ответ часто закрывает 3–4 билета. Найди эти 'смежные' и закрепи."),
    ("День 14", "Лёгкое повторение, отдых", "—", "—",
     "Только обзор. Не пытайся учить новое перед экзаменом — это вредит."),
]

headers = ["День", "Что делать", "Билеты", "Файлы", "Совет"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=4, column=i, value=h)
style_header([ws.cell(row=4, column=i) for i in range(1, len(headers) + 1)])

for r, row in enumerate(plan, start=5):
    for i, val in enumerate(row, start=1):
        cell = ws.cell(row=r, column=i, value=val)
        if row[1] == "":  # заголовок раздела
            cell.font = FONT_BODY_BOLD
            cell.fill = FILL_DAY_BG
            cell.alignment = ALIGN_WRAP
        else:
            cell.font = FONT_BODY
            cell.alignment = ALIGN_WRAP
            cell.border = BORDER
    ws.row_dimensions[r].height = 35 if row[1] != "" else 22

widths = [10, 35, 12, 30, 75]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws.freeze_panes = "A5"


# ────────────────────────────────────────────────────────────────────────
# Лист 5: Прогресс
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Прогресс")
ws["A1"] = "Прогресс подготовки"
ws["A1"].font = FONT_TITLE
ws.merge_cells("A1:F1")

headers = ["Кластер", "Всего билетов", "Готовы", "В процессе", "Повторить", "% готовности"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=3, column=i, value=h)
style_header([ws.cell(row=3, column=i) for i in range(1, len(headers) + 1)])

for r, cl in enumerate(CLUSTERS, start=4):
    tickets = cl["tickets"]
    # Билеты этого кластера в листе «Билеты» — найдём их через формулу COUNTIFS
    # Кластер записан в колонке C как "id. name"
    cl_label = f"{cl['id']}. {cl['name']}"
    ws.cell(row=r, column=1, value=cl_label).font = FONT_BODY_BOLD
    ws.cell(row=r, column=2, value=len(tickets))
    ws.cell(row=r, column=3, value=f'=COUNTIFS(Билеты!C:C,A{r},Билеты!E:E,"Готов")')
    ws.cell(row=r, column=4, value=f'=COUNTIFS(Билеты!C:C,A{r},Билеты!E:E,"В процессе")')
    ws.cell(row=r, column=5, value=f'=COUNTIFS(Билеты!C:C,A{r},Билеты!E:E,"Повторить")')
    ws.cell(row=r, column=6, value=f'=IFERROR(C{r}/B{r},0)')
    ws.cell(row=r, column=6).number_format = "0%"
    style_body([ws.cell(row=r, column=i) for i in range(1, 7)])
    ws.cell(row=r, column=1).fill = FILL_CLUSTER_BG

# Итог
last_row = 3 + len(CLUSTERS) + 1
ws.cell(row=last_row, column=1, value="ИТОГО").font = FONT_BODY_BOLD
ws.cell(row=last_row, column=2, value=f"=SUM(B4:B{last_row - 1})")
ws.cell(row=last_row, column=3, value=f'=COUNTIF(Билеты!E:E,"Готов")')
ws.cell(row=last_row, column=4, value=f'=COUNTIF(Билеты!E:E,"В процессе")')
ws.cell(row=last_row, column=5, value=f'=COUNTIF(Билеты!E:E,"Повторить")')
ws.cell(row=last_row, column=6, value=f'=IFERROR(C{last_row}/B{last_row},0)')
ws.cell(row=last_row, column=6).number_format = "0%"
for i in range(1, 7):
    ws.cell(row=last_row, column=i).font = FONT_BODY_BOLD
    ws.cell(row=last_row, column=i).fill = FILL_DAY_BG
    ws.cell(row=last_row, column=i).border = BORDER

widths = [30, 14, 10, 12, 12, 14]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w


# ────────────────────────────────────────────────────────────────────────
# Лист 6: Самопроверка
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Самопроверка")
ws["A1"] = "Ключевые вопросы для самопроверки (выдержки из .md-конспектов)"
ws["A1"].font = FONT_TITLE
ws.merge_cells("A1:C1")

headers = ["Кластер", "Вопрос", "Где ответ"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=3, column=i, value=h)
style_header([ws.cell(row=3, column=i) for i in range(1, len(headers) + 1)])

self_check = [
    # Cluster 1
    ("1. Основы DL", "Сформулируй universal approximation и почему она не делает глубину ненужной.", "01_основы_DL.md, билет 1"),
    ("1. Основы DL", "Напиши шаг Adam с bias-correction. Зачем AdamW отдельно делает weight decay.", "01_основы_DL.md, билет 5"),
    ("1. Основы DL", "Чем LayerNorm отличается от BatchNorm и почему LN победил в трансформерах.", "01_основы_DL.md, билет 7"),
    ("1. Основы DL", "Что такое tiny-overfit test и data leakage (3 примера).", "01_основы_DL.md, билеты 8–10"),
    # Cluster 2
    ("2. CNN и CV", "Формула выходного размера Conv с padding/stride/dilation.", "02_CNN.md, билет 11"),
    ("2. CNN и CV", "Сравни обычную 3×3 и depthwise separable conv по числу параметров.", "02_CNN.md, билет 13"),
    ("2. CNN и CV", "Зачем skip connections в ResNet — какую проблему решает.", "02_CNN.md, билет 15"),
    ("2. CNN и CV", "Что такое compound scaling в EfficientNet.", "02_CNN.md, билет 16"),
    # Cluster 3
    ("3. Сегментация", "Опиши U-Net. Почему skip-конкатенация, а не сумма.", "03_сегментация.md, билет 18"),
    ("3. Сегментация", "Что такое atrous (dilated) conv и зачем в DeepLab.", "03_сегментация.md, билет 19"),
    ("3. Сегментация", "Чем semantic / instance / panoptic отличаются.", "03_сегментация.md, билет 20"),
    ("3. Сегментация", "Связь IoU и Dice. Когда какая метрика.", "03_сегментация.md, билет 21"),
    # Cluster 4
    ("4. Детекция", "Шаги NMS. Зачем Soft-NMS.", "04_детекция.md, билет 23"),
    ("4. Детекция", "Что такое mAP@.5:.95 и почему COCO так считает.", "04_детекция.md, билет 23"),
    ("4. Детекция", "Что предсказывает RPN, какой у неё loss.", "04_детекция.md, билет 24"),
    ("4. Детекция", "Структура выхода YOLO v1 (что в каждой ячейке).", "04_детекция.md, билет 25"),
    # Cluster 5
    ("5. Дистилляция", "Напиши loss KD с температурой. Зачем τ².", "05_дистилляция.md, билет 26"),
    ("5. Дистилляция", "Чем feature-based отличается от response-based KD.", "05_дистилляция.md, билет 27"),
    ("5. Дистилляция", "Сравни performance/gradient/distribution matching в dataset distillation.", "05_дистилляция.md, билет 28"),
    # Cluster 6
    ("6. RNN", "Откуда vanishing gradient в RNN (через произведение jacobians).", "06_RNN.md, билет 30"),
    ("6. RNN", "Напиши уравнения LSTM (4 гейта). Зачем 2 состояния c и h.", "06_RNN.md, билет 31"),
    ("6. RNN", "Опиши Bahdanau attention: scores → weights → context.", "06_RNN.md, билет 32"),
    # Cluster 7
    ("7. NLP-основы", "Формула PMI. Зачем PPMI = max(PMI,0).", "07_NLP_основы.md, билет 33"),
    ("7. NLP-основы", "Опиши skip-gram и negative sampling loss.", "07_NLP_основы.md, билет 34"),
    ("7. NLP-основы", "Почему аналогии (king-man+woman≈queen) работают.", "07_NLP_основы.md, билет 35"),
    ("7. NLP-основы", "Опиши шаги BPE и чем byte-level BPE отличается.", "07_NLP_основы.md, билет 36"),
    # Cluster 8
    ("8. Трансформер", "Формула scaled dot-product attention. Зачем √d_k.", "08_трансформер.md, билет 37"),
    ("8. Трансформер", "Опиши один encoder layer трансформера.", "08_трансформер.md, билет 38"),
    ("8. Трансформер", "Чем self-/masked self-/cross-attention отличаются.", "08_трансформер.md, билет 38"),
    ("8. Трансформер", "Опиши идею RoPE — почему это natural relative encoding.", "08_трансформер.md, билет 39"),
    # Cluster 9
    ("9. LLM", "Опиши MLM в BERT (15%, 80-10-10). Зачем смешанная стратегия.", "09_LLM.md, билет 40"),
    ("9. LLM", "Сформулируй Chinchilla scaling law.", "09_LLM.md, билет 43"),
    ("9. LLM", "Опиши схему MoE (router, top-k, auxiliary loss).", "09_LLM.md, билет 44"),
    ("9. LLM", "Опиши LoRA: что параметризуется, инициализация, экономия.", "09_LLM.md, билет 46"),
    ("9. LLM", "Шаги RLHF: SFT → RM → PPO. Что такое KL-регуляризация.", "09_LLM.md, билет 47"),
    ("9. LLM", "В чём ключевое отличие DPO от PPO.", "09_LLM.md, билет 47"),
    ("9. LLM", "Что такое KV-cache и FlashAttention.", "09_LLM.md, билет 50"),
    ("9. LLM", "Опиши AWQ.", "09_LLM.md, билет 51"),
    ("9. LLM", "Сравни greedy/beam/top-k/top-p decoding.", "09_LLM.md, билет 52"),
    ("9. LLM", "Опиши RAG-pipeline.", "09_LLM.md, билет 53"),
    # Cluster 10
    ("10. Аудио", "Sampling rate, частота Найквиста, aliasing.", "10_аудио.md, билет 55"),
    ("10. Аудио", "Trade-off Гейзенберга в STFT.", "10_аудио.md, билет 57"),
    ("10. Аудио", "Зачем log-mel, формула mel-scale.", "10_аудио.md, билет 58"),
    ("10. Аудио", "Формула WER. Когда WER > 100%.", "10_аудио.md, билет 60"),
    ("10. Аудио", "Опиши CTC: blank, collapse, loss.", "10_аудио.md, билет 61"),
    ("10. Аудио", "Сравни CTC vs LAS vs RNN-T (streaming, LM, качество).", "10_аудио.md, билет 62"),
    ("10. Аудио", "Pipeline TTS: text norm → acoustic → vocoder.", "10_аудио.md, билеты 63–64"),
]

for r, (cluster, q, ref) in enumerate(self_check, start=4):
    ws.cell(row=r, column=1, value=cluster).font = FONT_BODY_BOLD
    ws.cell(row=r, column=2, value=q)
    ws.cell(row=r, column=3, value=ref)
    style_body([ws.cell(row=r, column=i) for i in range(1, 4)])
    ws.cell(row=r, column=1).fill = FILL_CLUSTER_BG

widths = [22, 75, 35]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws.freeze_panes = "A4"


# ────────────────────────────────────────────────────────────────────────
# Лист 7: Связки тем (что закрывает несколько билетов)
# ────────────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Связки_тем")
ws["A1"] = "Связки: одно знание — несколько билетов"
ws["A1"].font = FONT_TITLE
ws.merge_cells("A1:C1")

ws["A2"] = ("Если ты понимаешь это — закрываешь сразу N билетов. "
            "Используй для финального повторения и для случаев 'не помню что-то конкретное, но общую идею знаю'.")
ws["A2"].font = FONT_BODY
ws["A2"].alignment = ALIGN_WRAP
ws.merge_cells("A2:C2")
ws.row_dimensions[2].height = 35

headers = ["Идея / концепт", "Билеты, которые она закрывает", "Краткое объяснение"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=4, column=i, value=h)
style_header([ws.cell(row=4, column=i) for i in range(1, len(headers) + 1)])

connections = [
    ("Self-attention (Q,K,V, softmax(QK^T/√d)V)", "37, 38, 39, 40, 41, 42, 44, 46, 50",
     "Базовая операция трансформера. Если знаешь её — открываешь всю архитектуру, BERT/T5/GPT, MoE (FFN-замена), LoRA (где применяется), KV-cache."),
    ("Cross-entropy + softmax", "2, 21, 25, 33, 34, 40, 42",
     "Стандартный loss для классификации (включая per-pixel, per-token, MLM, NTP). По сути один и тот же loss."),
    ("Backprop через chain rule + autograd", "3, 4, 9",
     "Один и тот же механизм, описанный разными словами."),
    ("Encoder-decoder архитектура", "18 (U-Net), 32 (RNN seq2seq), 38, 41 (T5), 63 (TTS acoustic)",
     "Универсальный паттерн: 'понять вход → сгенерировать выход разной длины'. Видишь его повсюду."),
    ("Residual / skip connection", "15 (ResNet), 18 (U-Net skip), 38 (трансформер Add&Norm), 16 (MobileNet v2)",
     "Идея 'добавить input к output' одна и та же. Решает vanishing, упрощает learning identity."),
    ("Normalization (BN/LN/GroupNorm)", "7, 12, 15, 16, 38",
     "Появляется во всех современных архитектурах. LN → трансформеры; BN → CNN; GroupNorm → детекция/сегментация при маленьком батче."),
    ("Attention в seq2seq → трансформер", "32 → 37, 38",
     "Attention был добавкой к RNN (мягкое выравнивание), потом её хватило одной. Видеть это как эволюцию — ключ к пониманию обоих билетов."),
    ("Softmax → negative sampling/HS/NCE", "34, 35",
     "Все три метода — обход дороговизны полного softmax по большому словарю."),
    ("Pre-train → fine-tune парадигма", "17, 40, 41, 42, 45, 46, 47",
     "Один и тот же шаблон: тренируем на большом self-supervised, потом дообучаем на target. Transfer learning в CV, BERT/GPT pretrain в NLP, RLHF — все вариации."),
    ("IoU как метрика и для positive sampling", "21, 22, 23, 24, 25",
     "В сегментации — метрика (IoU/mIoU). В детекции — метрика (mAP) и критерий назначения позитивов (anchor matching, NMS)."),
    ("Distillation вообще", "26, 27, 28, 49 (PEFT/EWC как mitigation), 51 (квантизация как сжатие)",
     "Главная идея 'передать знания меньшей сущности'. Сжатие модели (26-27), данных (28), весов (51 квантизация). Все — компрессия."),
    ("Decoder-only autoregressive", "29 (RNN-decoder), 32, 42, 50, 52",
     "От RNN-генерации до GPT inference — общая идея 'предскажи следующий, добавь, повтори'. Decoding (52) уточняет, как именно выбирать токен."),
    ("Trade-off параметры vs данные vs compute", "6, 43, 44, 51",
     "Scaling laws + MoE (больше параметров без compute) + квантизация (та же модель в меньше байтах). Всё про эту тройку."),
    ("Spectrogram = 'изображение' для аудио", "57, 58, 59, 63",
     "Превращаем аудио в 2D mel-spec → можно применять CNN/трансформер. ASR (на mel-spec вход), TTS (на mel-spec выход)."),
    ("Alignment без forced alignment", "32 (attention), 61 (CTC), 62 (RNN-T)",
     "Три способа справиться с 'не знаем явное выравнивание входа и выхода': soft attention, CTC через blank+collapse, RNN-T."),
]

for r, (idea, tickets, expl) in enumerate(connections, start=5):
    ws.cell(row=r, column=1, value=idea).font = FONT_BODY_BOLD
    ws.cell(row=r, column=2, value=tickets)
    ws.cell(row=r, column=3, value=expl)
    style_body([ws.cell(row=r, column=i) for i in range(1, 4)])
    ws.cell(row=r, column=1).fill = FILL_CLUSTER_BG
    ws.row_dimensions[r].height = 60

widths = [38, 35, 75]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws.freeze_panes = "A5"


# ────────────────────────────────────────────────────────────────────────
wb.save("/Users/mihaillastuhin/DL_prepare/подготовка.xlsx")
print("OK")
