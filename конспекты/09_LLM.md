# Кластер 9. LLM (билеты 40–54)

Самый большой кластер — 15 билетов. Я разделил его на 4 логических подкластера:
- **9.A. Семейства трансформеров (40–43)** — BERT, T5, GPT, scaling
- **9.B. MoE и дообучение (44–47)** — MoE, SFT, PEFT, RLHF/DPO
- **9.C. Использование и ограничения (48–49)** — ICL/CoT, забывание
- **9.D. Инференс и продакшен (50–54)** — KV-cache, квантизация, decoding, RAG, агенты

## Ядро всего кластера

**Три типа архитектур (выводи из билета 38):**
- **Encoder-only** (BERT) → понимание текста (classification, NER, extractive QA)
- **Encoder-decoder** (T5, BART) → перевод, суммаризация, любые «вход в выход»
- **Decoder-only** (GPT) → генерация. Победил как универсальный API: любую задачу можно сформулировать как «продолжи текст».

**Pretrain → Post-train.**
1. **Pretrain** — на огромном корпусе, self-supervised (MLM / next-token / span corruption). Модель учится «языку и фактам».
2. **Post-train** — fine-tuning / SFT / RLHF, чтобы модель **следовала инструкциям**, была безопасной, полезной.

**Scaling и эмерджентность.** Больше параметров + больше данных + больше compute → не просто лучше по loss, но и **новые способности** (in-context learning, reasoning, instruction following).

**Главные ограничения LLM на сегодня:** галлюцинации, длинный контекст, актуальность знаний, стоимость инференса, alignment. RAG, PEFT, агенты — техники, развившиеся вокруг этих ограничений.

---

# 9.A. Семейства трансформеров

## Билет 40. BERT и encoder-only модели. MLM, NSP, двусторонний контекст, downstream tasks

**Архитектура.** Encoder-only трансформер. BERT-base: 12 слоёв, 12 голов, d=768, 110M параметров. BERT-large: 24 слоя, 16 голов, d=1024, 340M.

**Двусторонний контекст.** Self-attention без маски — каждый токен видит все остальные слева и справа. В отличие от GPT (decoder-only с causal mask).

**Pretrain objective: Masked Language Modeling (MLM).**
- Случайно выбираем **15% токенов** входа
- Из них:
  - **80%** заменяем на `[MASK]`
  - **10%** заменяем на случайный токен
  - **10%** оставляем как есть
- Учим модель предсказывать **оригинальные** токены на этих позициях через cross-entropy

Почему смешанная стратегия (а не все 100% `[MASK]`): на инференсе нет `[MASK]`, и если модель учится только на `[MASK]`, будет distribution mismatch. Random/unchanged заставляют модель **всегда** строить хорошее представление каждого токена.

**Pretrain objective 2: Next Sentence Prediction (NSP).** Подаём пару предложений A, B. Учим бинарно классифицировать: B — реальный next в корпусе или случайный. Цель — научить отношениям между предложениями.

NSP позже признали почти бесполезным (RoBERTa, ALBERT отказались) — большая часть пользы от MLM.

**Спецтокены:** `[CLS]` в начале (его эмбеддинг используется для классификации последовательности), `[SEP]` разделяет предложения.

**Downstream tasks (fine-tuning):**
- Классификация: `[CLS]` → FC → softmax. Loss: CE.
- NER / token classification: каждый токен → FC → softmax.
- Question answering (SQuAD): на каждой позиции предсказать P(start), P(end).
- Sentence-pair (NLI, paraphrasing): подаём `[CLS] A [SEP] B [SEP]`, классифицируем `[CLS]`.

**Семейство:** RoBERTa (больше данных, без NSP, dynamic masking, longer training), ALBERT (фактор-параметры embedding-FFN, cross-layer sharing), DeBERTa (disentangled attention).

---

## Билет 41. T5 и encoder–decoder модели. Text-to-text, span corruption, условная генерация

**T5** (Raffel, 2020): **Text-To-Text Transfer Transformer**. Идея: **любую** NLP-задачу формулируем как «текст в текст».
- Translate: «translate English to German: Hello» → «Hallo»
- Summarize: «summarize: <long article>» → «<short summary>»
- Classification: «cola sentence: The book is good» → «acceptable»
- Regression: STS-B оценка от 0 до 5 → «3.4» как текст

Архитектура — стандартный encoder-decoder трансформер (как в Vaswani 2017).

**Pretrain: span corruption.**
- В тексте маскируем **случайные непрерывные диапазоны** токенов (не отдельные токены, как в BERT, а спаны — обычно 3 токена, всего 15% покрытия)
- Каждый замаскированный спан заменяется уникальным sentinel-токеном `<extra_id_0>`, `<extra_id_1>`, ...
- На вход encoder: «Thank you `<X>` to your party `<Y>` week.»
- На выход decoder: «`<X>` for inviting `<Y>` last `<Z>`»

Эффективнее, чем по-токенно: за один пример больше «значимых» предсказаний; учит модель генерировать связные куски.

**Encoder-decoder vs decoder-only.** T5/BART = encoder-decoder; GPT = decoder-only.
- E-D хорош когда вход и выход разной природы (перевод): encoder понимает, decoder генерирует
- D-only унифицирован, проще scale; стал доминирующей парадигмой для general-purpose LLM
- Современные тренды: декодер-only с длинным контекстом обходит E-D по гибкости

**FLAN-T5** — T5, instruction-tuned на тысячи задач; пример успешной post-training.

---

## Билет 42. GPT-подобные модели. Decoder-only, next-token prediction, autoregressive generation

**Архитектура.** Decoder-only трансформер: только masked self-attention + FFN, без encoder и без cross-attention.

**Pretrain objective:** **next-token prediction**.
Максимизируем log-likelihood:
L = Σ_t log p(x_t | x_{<t})

Для каждой позиции t предсказываем токен t+1 по предыдущим. Causal mask гарантирует, что модель «не видит будущее».

Прелесть: на каждый seq длины T получаем T predictions за один forward → эффективно обучается на огромных корпусах.

**Autoregressive generation.** На инференсе:
1. Подаём промпт x_1, ..., x_n
2. Получаем logits на следующий токен → выбираем x_{n+1} (по decoding strategy, см. билет 52)
3. Добавляем x_{n+1} к контексту, повторяем

**Эмерджентные способности (Wei 2022).** При достаточном размере (GPT-3 175B) появились:
- **In-context learning** — учится из few-shot примеров в промпте без gradient updates
- **Chain-of-thought reasoning** — рассуждения по шагам
- **Instruction following** — после instruction tuning
- **Code generation** — на код-данных

**Семейство.** GPT-1 (2018, 117M) → GPT-2 (2019, 1.5B) → GPT-3 (2020, 175B) → InstructGPT (2022, RLHF) → ChatGPT → GPT-4. Open: LLaMA, Mistral, Qwen, DeepSeek, Gemma.

**Почему decoder-only победил:**
- Pretrain объективен и универсален (любой текст подходит)
- На больших моделях scaling работает лучше, чем у encoder-decoder
- На задачи понимания тоже работает (через формулировку как next-token)

---

## Билет 43. Масштабирование трансформеров. Scaling laws, compute-optimal, in-context learning

**Scaling laws (Kaplan, 2020).** Эмпирическое наблюдение: loss модели предсказуемо падает как **степенной закон** от:
- N — числа параметров
- D — размера датасета (токенов)
- C — compute (FLOPs)

L(N, D) ≈ A/N^α + B/D^β + L_∞

При фиксированном C ≈ 6 N D (FLOPs ≈ 6 × параметры × токены) есть **оптимальный баланс**: слишком большая модель на маленьком датасете — недообучена; слишком много данных при маленькой модели — capacity ceiling.

**Kaplan vs Chinchilla.** Kaplan говорил: с ростом compute надо много увеличивать N, относительно мало — D. Hoffmann 2022 («Chinchilla») переоценил: при фиксированном C оптимально **N и D масштабировать одинаково** (примерно линейно).

**Chinchilla rule:** для compute-optimal обучения D ≈ 20·N токенов (для каждого параметра ~20 токенов).
Пример: модель 70B → ~1.4T токенов.

LLaMA 1 не следовала этому строго (использовала ~1T токенов для 65B — недообучено по Chinchilla); LLaMA 2 и 3 учат на гораздо большем количестве данных, чем «оптимально», потому что **inference cost** — обученная маленькая модель на много данных дешевле в проде, чем большая на мало данных. Это «overtraining for inference».

**In-context learning (ICL).**
- На инференсе подаём в промпт несколько (input, output) пар как «примеры»
- Модель решает аналогичную задачу для нового input
- **Без обновления параметров**
- Появляется только у больших моделей (GPT-3 size)

Интерпретация: модель «выводит задачу» из контекста; гипотезы — implicit Bayesian inference, имплицитный gradient descent в активациях, pattern matching. Точная природа активно исследуется.

**Compute-optimal vs inference-optimal.** Compute-optimal минимизирует loss на единицу train compute. Inference-optimal — это маленькая, перетренированная модель: выше train compute, но дешевле в проде. Современные open LLM (Mistral, LLaMA-3 8B) — overtrained.

---

# 9.B. MoE и дообучение

## Билет 44. Mixture of Experts. Sparse activation, router, top-k routing, auxiliary loss

**Идея.** Большие dense модели дороги: каждый параметр участвует в каждом forward. **MoE** — увеличить число параметров без увеличения compute на один токен: только **часть** параметров активна для каждого токена.

**Архитектура.** Заменяем FFN-слой блоком из **E экспертов** (это E независимых FFN). Перед ним стоит **router** — маленькая сеть, выбирающая top-k экспертов из E для каждого токена:

g(x) = top_k(softmax(W_g x))  // gating, нормированный, остальные 0

y = Σ_{i ∈ top-k} g_i(x) · Expert_i(x)

**Sparse activation.** Из E (например, 8) экспертов на токен активны только k (обычно k=1 или k=2). Параметров много (E × FFN), но compute на токен ~ k × FFN.

**Примеры:**
- **Switch Transformer (Google, 2021)**: k=1 (top-1)
- **GShard, Mixtral 8×7B**: k=2 (top-2)
- **DeepSeek V3 / Llama 4**: много экспертов, разные подходы к shared experts

**Auxiliary loss.** Без него router сходится к degenerate solution (только 1-2 эксперта используются всегда). Добавляем:
- **Load balancing loss** — штраф за неравномерное использование экспертов:
  L_aux = E · Σ_i f_i · P_i, где f_i — доля токенов на эксперта i, P_i — средняя router-probability
- **Z-loss** — стабилизация softmax в router

**Capacity factor.** Каждый эксперт может обработать максимум C токенов за step (для баланса GPU-памяти). Лишние токены «дропаются» (token dropping) или направляются ко второму выбору.

**Pros/Cons MoE:**
+ Больше параметров (capacity) → лучше качество за тот же compute
+ Эффективно scale в проде с большим RAM/маленьким compute
− Сложнее тренировать (instability, expert collapse)
− Память: все эксперты должны быть в RAM (даже если не активны)
− Сложнее распределённое обучение (expert parallelism)

**Контекст:** MoE — способ обойти compute-optimal scaling. При том же FLOPs учим модель с в N раз большим числом параметров.

---

## Билет 45. Дообучение LLM. Feature extraction, full fine-tuning, SFT, instruction tuning

### Уровни «дообучения»

**1. Feature extraction.** Замораживаем модель, берём её эмбеддинги/hidden states, обучаем сверху лёгкий классификатор. Самый дешёвый, но ограниченный по качеству. Подходит для embedding-based search.

**2. Full fine-tuning.** Размораживаем всё, тренируем все веса на target задаче с маленьким LR. Качественно, но:
- Дорого по compute и памяти (нужно держать optimizer state для всех параметров — 4x параметров для Adam)
- Получаем отдельную модель на каждую задачу
- **Catastrophic forgetting** (билет 49)

**3. SFT (Supervised Fine-Tuning) — instruction-style.**
Учим pre-trained LLM на корпусе **(instruction, response)** пар.
Loss: next-token CE, но **обычно только на response** (на instruction маскируем — не штрафуем).

Цель: научить модель формату диалога, инструкции, polite/helpful поведению. Типичный шаг 1 в pipeline GPT/Claude.

**Данные SFT:** курированные демонстрации (написанные людьми, или high-quality LLM outputs). Качество > количество — несколько тысяч хороших пар лучше миллиона шумных.

**4. Instruction tuning.** Близкий, но более узкий термин: SFT на разнообразных «task-formulated» данных (FLAN, P3, Natural Instructions). Цель — генерализация на новые типы инструкций.

### Гиперпараметры

- LR обычно **на порядок-два меньше** pre-training (1e-5..1e-6)
- Меньше эпох (часто 1–3) — иначе catastrophic forgetting
- Batch size меньше (memory)
- Schedule: linear или cosine decay

### Связь с RLHF

SFT — обязательный **первый шаг** перед RLHF (билет 47). Сначала модель учат формату через SFT, потом — preferences через PPO/DPO.

---

## Билет 46. Parameter-efficient fine-tuning. Prompt tuning, prefix tuning, adapters, LoRA, steering vectors

**Зачем PEFT.** Full fine-tuning LLM на 70B параметров:
- Хранение: copy полной модели на задачу × число задач
- Compute: Adam optimizer хранит m, v → 4x параметров, нужны мощные GPU
- Catastrophic forgetting

PEFT: обучаем **маленькое** число дополнительных параметров (1% от модели), базовая модель — заморожена.

### Prompt tuning (Lester, 2021)

Учим **soft prompt** — K (например, 20) embedding-векторов размерности d, prepended к input embeddings:
[p_1, ..., p_K, embed(token_1), ..., embed(token_n)] → frozen LLM

Только p_1..p_K — обучаемые. Параметров: K·d (несколько тысяч). Очень дёшево, но качество догоняет full fine-tune только на очень больших моделях.

### Prefix tuning (Li, 2021)

Добавляет обучаемые prefix-векторы (K_i, V_i) **на каждом слое** в attention (а не только в embedding). Больше параметров, чем prompt tuning, лучше качество на маленьких моделях.

### Adapters (Houlsby, 2019)

Вставляем **маленькие модули** (down-проекция → нелинейность → up-проекция) между слоями LLM:
h ← h + Adapter(h),  Adapter: ℝ^d → ℝ^r → ℝ^d, r ≪ d

Только adapters обучаемы. Параметров: O(L · d · r). Эффективно по качеству.

### LoRA (Hu, 2021) — самый популярный

Идея: при fine-tuning изменения весов ΔW малоранговые. Параметризуем:
W' = W + ΔW, где ΔW = B A, A ∈ ℝ^{r×d}, B ∈ ℝ^{d×r}, r ≪ d (типично 8, 16, 64)

A инициализируется случайно, B — нулями (на старте Δ = 0, не портит pretrain).

Применяется к attention-матрицам (Q, V, иногда K, O). Обучаемых параметров: 2·d·r — обычно <1% от модели.

**На инференсе:** можно «вмёрджить» ΔW = BA в W → нет overhead. Можно держать много LoRA-чекпойнтов (по задаче), быстро переключать.

**QLoRA** — LoRA поверх квантизованной (4-bit) модели. Резко снижает требования к памяти, делает FT 70B возможным на одной GPU.

### Steering vectors / Activation steering

Не fine-tuning в классическом смысле. Находим **направление в activation space**, добавление которого меняет поведение модели (например, делает её более helpful, или меняет sentiment):
h' = h + α · v, где v выучивается по парам positive/negative примеров

Применяется на инференсе. Близкие методы: RepE (Representation Engineering), TruthfulQA-steering.

### Сравнение

| Метод | Параметры | Где обучаемое | Качество |
|-------|-----------|---------------|----------|
| Prompt tuning | K·d (тыс.) | input embeddings | средне (хорошо на больших моделях) |
| Prefix tuning | K·L·d | KV на каждом слое | лучше prompt tuning |
| Adapters | L·d·r | модули между слоями | хорошее |
| LoRA | L·2·d·r | low-rank в attention | очень хорошее, стандарт |
| Steering | — | direction в активациях | controllable, не training-heavy |

---

## Билет 47. RLHF и preference optimization. Reward model, KL-регуляризация, DPO, отличие от SFT

**Проблема SFT.** SFT учит на демонстрациях, но не различает «хороший vs очень хороший ответ» — только matches/doesn't match ground truth. Сложно собрать датасет ideal responses.

**Проще** для людей сравнивать (chosen vs rejected), чем писать идеальные ответы. Отсюда — RLHF.

### Reward Modeling

1. Из SFT-модели сэмплируем пары ответов (y_w, y_l) на промпт x
2. Человек размечает: какой ответ лучше (y_w — winner, y_l — loser)
3. Учим reward model r_φ(x, y) на этих парах по Bradley-Terry loss:
   L_RM = − log σ(r(x, y_w) − r(x, y_l))

RM — обычно SFT-модель + регрессионная голова поверх; обучается на (промпт, две версии ответа, preference).

### PPO (Proximal Policy Optimization)

После RM учим саму LLM (policy π_θ) максимизировать:
R(x, y) = r_φ(x, y) − β · KL(π_θ(·|x) || π_ref(·|x))

- r_φ — reward от reward model
- β · KL — **KL-penalty** к референсной модели (обычно SFT). Не даёт модели «уйти слишком далеко» от разумного распределения и хакать reward model.

Update — PPO, RL-алгоритм с clipped objective (ограничивает изменение policy за шаг).

**Pipeline:** Pretrain → SFT → RM → PPO (RLHF).

**InstructGPT (2022), ChatGPT, Claude** — все так обучены.

### Проблемы RLHF

- Reward hacking — модель находит artefacts в RM
- Сложная инженерная реализация (RL нестабилен)
- Нужны 4 модели в памяти (policy, ref, reward, value) — дорого
- KL coefficient β — критичен и тонко настраивается

### DPO (Direct Preference Optimization, Rafailov 2023)

**Ключевая идея.** Оптимальный policy для RLHF имеет закрытую форму:
π*(y|x) ∝ π_ref(y|x) · exp(r(x, y) / β)

Логарифмируя и перегруппируя, можно выразить r через ratios:
r(x, y) = β · log(π*(y|x) / π_ref(y|x)) + const

Подставив в Bradley-Terry, получаем loss **прямо на policy** π_θ, без явной reward model:

L_DPO = − log σ(β log(π_θ(y_w|x)/π_ref(y_w|x)) − β log(π_θ(y_l|x)/π_ref(y_l|x)))

**Плюсы:**
- Нет RL — простая cross-entropy-подобная задача
- Нет отдельной reward model
- Дешевле и стабильнее
- Зачастую качество близко к PPO

**Минусы:**
- Менее sample-efficient, чем PPO с continuous interaction
- Сложнее с online preferences (хотя есть IPO, KTO, online DPO)

**Семейство preference optimization:** DPO, IPO, KTO (без пар, только бинарные оценки), SimPO, ORPO (объединяет SFT и preference в один шаг). Тренд — упрощение по сравнению с PPO.

### Отличие от SFT

| | SFT | RLHF/DPO |
|--|-----|----------|
| Сигнал | demonstrations | preferences |
| Loss | next-token CE | preference-based |
| Эффект | формат, базовая полезность | nuances, alignment, harmlessness |

SFT — первый шаг, preference optimization — второй. Современный pipeline всегда содержит оба.

---

# 9.C. Использование и ограничения

## Билет 48. In-context learning и Chain-of-Thought. Few-shot, reasoning, ограничения

**ICL (in-context learning).** См. также билет 43. На инференсе:
- **Zero-shot:** «Translate to French: Hello → ?»
- **Few-shot:** даём K примеров в промпте, потом новый запрос:
  ```
  English: Hello → French: Bonjour
  English: Cat → French: Chat
  English: Dog → French: ?
  ```
- Модель «выводит закономерность» из примеров. Без gradient updates.

ICL появляется у моделей ~10B+ (Wei 2022, эмерджентная способность). Качество растёт с K, но не линейно; полезен ICL примерно до 16-32 примеров (дальше плато).

**Chain-of-Thought (Wei 2022).** На задачах рассуждения модель отвечает плохо в zero-shot, но если попросить **рассуждать пошагово**:

Few-shot CoT:
```
Q: There are 23 apples. They use 20 and buy 6. How many?
A: They start with 23. Use 20: 23-20=3. Buy 6: 3+6=9. Answer: 9.

Q: <new question>
A:
```

Zero-shot CoT (Kojima 2022): просто добавляем «Let's think step by step.» — модель сама генерирует рассуждение.

**Эффект:** на математических, логических задачах качество резко растёт. GSM8K, MATH, BIG-Bench Hard — где CoT критичен.

**Self-consistency (Wang 2022).** Сэмплируем несколько CoT (с temperature > 0), берём **majority vote** по финальному ответу. Лучше single CoT.

**Дальнейшие техники.** Tree of Thoughts (ToT), Graph of Thoughts, ReAct (CoT + actions), Reflexion (CoT + self-critique), o1-style «extended reasoning» с RL.

**Ограничения CoT/ICL:**
- Не работает на маленьких моделях (<10B)
- Длинный контекст — дорого + lost-in-the-middle
- Galaксиально логических ошибок (модель уверенно генерирует неверный шаг)
- Verbosity — мульт длины ответа в 5-10 раз
- На некоторых задачах (counting, character-level) CoT не помогает
- **Faithfulness**: CoT-объяснение может не соответствовать реальному «рассуждению» модели

---

## Билет 49. Catastrophic forgetting. Почему возникает, как PEFT и EWC помогают

**Что происходит.** При fine-tuning на новую задачу T_new модель **забывает** старую T_old. Качество на T_old падает иногда катастрофически. В нейросетях это известно ещё с 1989 (McCloskey, Cohen).

**Почему.** Гипотеза «representational drift»: gradient descent сдвигает веса в сторону, оптимальную для T_new, не учитывая, что они были оптимизированы для T_old. Веса — общие для задач, и переписывание = forgetting.

В контексте LLM: instruction-tuning может ухудшить базовые способности (alignment tax), domain-specific FT — общую речь.

**Лечение:**

**1. PEFT (см. билет 46).** Замораживаем основные веса, обучаем маленький набор → большая часть «знания» в frozen base сохраняется. LoRA — не идеально, но сильно лучше full FT.

**2. EWC (Elastic Weight Consolidation, Kirkpatrick 2017).**
- После обучения T_old оцениваем **Fisher Information Matrix** F (диагональ для эффективности): F_ii = E[(∂ log p / ∂θ_i)²] — какие веса «важны» для T_old
- При обучении T_new добавляем штраф:
  L_total = L_new(θ) + λ · Σ_i F_ii · (θ_i − θ*_i)²
- Важные для T_old веса сильнее «штрафуются» за изменение

**3. Rehearsal / Replay.** При обучении T_new подмешиваем данные из T_old. Простой и эффективный способ. Когда у нас есть «зеркало» T_old данных.

**4. Continual learning techniques:**
- LwF (Learning without Forgetting): добавляем distillation loss от старой модели на старых классах
- Memory replay buffers (для RL)
- Modular architectures (Progressive Networks)
- Dataset distillation (билет 28) — сжать T_old до маленького D̃ для rehearsal

**5. Small LR + few epochs.** Просто: меньше менять — меньше забывать. Универсальный workaround.

**В LLM практике.** Полное full FT часто хуже, чем LoRA, в плане сохранения базовых способностей. Continual learning для LLM — открытая проблема, особенно для онлайн-обновления знаний.

---

# 9.D. Инференс и продакшен

## Билет 50. Использование LLM на инференсе. Autoregressive generation, latency, KV-cache, FlashAttention

**Autoregressive generation.** Генерим по одному токену, каждый зависит от всех предыдущих:
- Forward pass на текущий контекст → logits → выбор токена → добавить в контекст → повторить

**Naive стоимость.** Каждый новый токен требует пересчёта attention по всему контексту → O(n²) операций для n-го токена → O(n³) суммарно для последовательности длины n. Для n=2048 — нереалистично.

### KV-cache

**Ключевая оптимизация.** На каждом слое для каждой позиции вычисляются K_t, V_t (на основе её эмбеддинга). Их можно **сохранить** между шагами генерации:
- При генерации (n+1)-го токена считаем только K_{n+1}, V_{n+1} нового токена
- Q (только для нового токена) attendaет к **всем сохранённым K, V**
- Старые K, V не нужно пересчитывать

Память KV-cache: 2 · L · n · h · d_head = 2 · L · n · d (на батч и слой), float16 → можно гигабайты.

**Эффект:** на decode-фазе compute O(n) на токен (а не O(n²)). Это превращает inference из compute-bound в **memory-bound** (узкое место — пропускная способность памяти GPU).

**Optimizations над KV-cache:**
- **Multi-Query Attention (MQA)** — все головы делят один KV (Falcon, PaLM). Меньше памяти, чуть хуже качество.
- **Grouped-Query Attention (GQA)** — компромисс: G групп голов, у каждой свой KV (LLaMA-2, LLaMA-3, Mistral). Стандарт.
- **PagedAttention (vLLM)** — KV-cache в виде «страниц памяти» как в виртуальной памяти ОС. Эффективное использование GPU memory при batch с разной длиной.

### FlashAttention (Dao 2022, 2023)

Стандартная attention требует материализации матрицы T×T в HBM (медленной части GPU memory). FlashAttention делает то же быстрее:
- **Tiling**: разбивает Q, K, V на блоки, вычисляет attention block-by-block в SRAM (быстрая память)
- **Online softmax**: пересчитывает softmax нормировку по мере прохода
- **Recomputation** на backward — не хранит attention matrix, пересчитывает (трейд-офф compute vs memory)

Результат: до 3-7× быстрее, существенно меньше HBM-памяти. FlashAttention-2/3 — дальнейшие оптимизации.

**Critical для длинного контекста** — без FlashAttention 100K+ контекст невозможен.

### Prefill vs decode

- **Prefill (prompt processing):** обрабатываем весь prompt параллельно — compute-bound, эффективно использует GPU
- **Decode (generation):** генерим по одному токену — memory-bound, неэффективно

Speculative decoding, draft+verify (vLLM, Medusa) — попытки ускорить decode, генерируя несколько кандидатов draft-моделью и проверяя их большой моделью.

---

## Билет 51. Квантизация LLM. INT8/INT4, ошибка квантизации, AWQ, зачем нужна

**Идея.** Заменить float16/float32 параметры на **int8/int4 (или даже int2)**, сохраняя качество. Цель — уменьшить:
- **Memory footprint** (4× / 8× / 16×) — модель влезает в меньший GPU/CPU
- **Memory bandwidth** — decode становится быстрее (memory-bound)
- **Compute** — INT-операции быстрее на современных GPU

**Базовая схема per-tensor:**
- Найти max(|W|) → scale s = max / 127
- W_int8 = round(W / s), clip в [−128, 127]
- На forward: W_fp = s · W_int8 (или INT-операции с де-квантизацией на выходе)

**Per-channel quantization.** Своя scale на канал (или group) → меньше ошибка. Стандарт.

**Ошибка квантизации.** ε = W − dequant(quant(W)). Накапливается через слои. На high-precision моделях (большие LLM) часто незаметна, на маленьких / специфических весах — может убить качество.

**Виды по тому, что квантуем:**
- **Weight-only quantization (W8A16, W4A16):** только веса → fp16 активации. Сильно ускоряет memory-bound decode. Самый популярный.
- **Activation quantization (W8A8, W4A4):** и активации тоже. Сложнее (динамический диапазон), но быстрее на compute.
- **KV-cache quantization:** квантуем KV-cache → меньше памяти, длиннее контекст.

### AWQ (Activation-aware Weight Quantization, Lin 2023)

**Идея.** Не все веса одинаково важны. Если **активация** на этой позиции в среднем большая (по reference dataset), ошибка квантизации этого веса сильнее влияет на выход.

AWQ:
1. По калибровочному датасету находит «важные» каналы (с большими активациями)
2. **Scale-ups** этих каналов перед квантизацией (s · W), и **scale-down** соответствующих активаций (x / s) — сохраняет численный итог
3. Квантизация: важные каналы лучше сохраняются (имеют больший относительный масштаб → меньшая относительная ошибка)
4. Сами «важные веса» **не остаются в более высокой точности** (как в SmoothQuant) — все веса в одной битности, но pre-scale делает их более «прощающими» квантизацию

Результат: INT4 LLaMA с потерей ~0.5pp на benchmarks.

### Другие методы

- **GPTQ (Frantar 2022)** — Hessian-based, итеративно квантует столбцы матриц, пересчитывая ошибку.
- **SmoothQuant** — сдвигает difficulty с активаций на веса через scaling.
- **BitsAndBytes (LLM.int8(), nf4)** — простой INT8, NF4 — 4-bit non-uniform для нормально распределённых весов (используется в QLoRA).
- **GGUF (llama.cpp)** — формат для CPU/edge inference, разные схемы Q4_K_M, Q5_K_M, и т.д.

**Зачем квантизация:**
- Запуск 70B-модели на одной потребительской GPU (4-bit Llama-70B ≈ 40GB)
- Снижение latency на edge / mobile
- Cost reduction в cloud inference
- Длинный контекст (через KV-quant)

**Trade-off.** Качество: fp16 > 8-bit > 4-bit > 3-bit > 2-bit. Большие модели терпят квантизацию лучше (~70B + 4-bit ≈ ~7B fp16 по качеству).

---

## Билет 52. Декодирование LLM. Greedy, sampling, temperature, top-k/top-p, связь с качеством

**Задача.** Модель выдаёт распределение p(x_t | x_{<t}). Как выбрать конкретный x_t?

### Greedy decoding

x_t = argmax_x p(x | x_{<t}). Детерминирован.
+ Самый «уверенный» ответ
− Часто бедный, повторяющийся, не лучший по log-likelihood для всей последовательности (нужен beam)

### Beam search

Хранит топ-K «частичных гипотез» по сумме log-вероятностей. На каждом шаге расширяет каждую и оставляет лучшие K.

+ Лучше для **структурных** задач (перевод, суммаризация — где есть «правильный ответ»)
− Для **открытых** задач (диалог, генерация) часто хуже — выдаёт «безопасный», скучный текст
− Длина-bias (короткие гипотезы выигрывают, нужна length normalization)
− Generic text, повторы

### Sampling

x_t ~ p(x | x_{<t}). Стохастично.
+ Разнообразие
− Может «забрести» в маловероятный плохой регион (особенно в long tail)

### Temperature

Управляет «остротой» распределения:
p_T(x) ∝ exp(z_x / T)

- T → 0: → greedy
- T = 1: исходное распределение модели
- T > 1: более равномерно (разнообразие, креативность)
- T < 1: более уверенно (меньше шума)

Типично T ∈ [0.7, 1.0] для генерации.

### Top-k sampling

Сэмплируем только из **k самых вероятных** токенов (остальные отбрасываем, ренормируем).

+ Убирает long tail плохих токенов
− Фиксированное k не учитывает форму распределения (иногда top-2 — 95% массы, иногда top-100 — 50%)

Типично k = 40 или 50.

### Top-p (nucleus) sampling (Holtzman 2019)

Сэмплируем из **минимального** множества токенов, чья суммарная вероятность ≥ p:
S_p = min |S| s.t. Σ_{x ∈ S} p(x) ≥ p

- p = 0.9: берём только токены, составляющие 90% массы вероятности
- Адаптивный размер: на «уверенных» шагах ≈ greedy, на «открытых» — больше токенов

Современный стандарт для open-ended generation. Часто комбинируют top-p + temperature.

### Min-p, typical, mirostat, …

Дальнейшие тонкие алгоритмы. Не критично для экзамена.

### Связь decoding ↔ качество

- **Math, code, factual QA:** низкая T (0.0–0.3), часто greedy. Точность важнее разнообразия.
- **Творческая генерация, диалог:** T ≈ 0.7-1.0, top-p ≈ 0.9-0.95.
- **Перевод/summarization:** beam search с beam ≈ 4-10, length normalization.
- **Reasoning (CoT, self-consistency):** sample несколько, majority vote (см. билет 48).

**Repetition penalty / frequency penalty:** дополнительный штраф уже сгенерированным токенам — против повторов.

**Constrained decoding:** ограничение на грамматику (JSON, regex) — реализуется через mask на токенах. Critical для structured outputs.

---

## Билет 53. Prompt engineering, длинный контекст и RAG

### Prompt engineering

Искусство формулировать промпт так, чтобы модель работала лучше. Техники:
- **Role-prompting**: «You are an expert in X. …»
- **Few-shot**: примеры в промпте (билет 48)
- **CoT** / «step by step»
- **Structured output**: «Reply only in JSON with fields …»
- **Delimiters**: чёткие маркеры частей промпта (`###`, `---`)
- **Self-critique**: «Now review your answer for errors»
- Avoid: ambiguous, multi-task in one prompt, contradictions

Хорошо документировано в OpenAI/Anthropic prompt guides.

### Длинный контекст

Современные модели: Claude 200K, Gemini 1M+, GPT-4 128K. Технически:
- Архитектурно: ALiBi, RoPE-extension (NTK scaling, YaRN), Position Interpolation
- Системно: FlashAttention, PagedAttention, KV-cache compression
- Обучение: на длинных последовательностях (хотя дорого)

**Lost in the middle (Liu 2023).** Модели лучше отвечают, когда нужная инфа в **начале или конце** контекста; «середина» обрабатывается хуже. Эмпирический феномен; смягчается тренировкой на длинных задачах.

**Стоимость.** Линейная с длиной для FlashAttention-like, но всё равно дорого: 100K токенов ≈ 100K × cost-per-token на prefill.

### RAG (Retrieval-Augmented Generation)

Концепция: добавляем модели **внешнее знание** через retrieval, не обучая саму модель.

**Pipeline:**
1. **Indexing** (offline):
   - Документы разбиваем на chunks (200-2000 токенов)
   - Каждый chunk кодируем через embedding model в вектор
   - Сохраняем в vector DB (FAISS, Chroma, Weaviate, Pinecone)

2. **Retrieval** (на запрос):
   - Запрос q → embedding
   - Ищем top-k ближайших chunks по cosine similarity
   - (Опционально) re-rank через cross-encoder

3. **Generation:**
   - Подаём LLM промпт «Question: q. Context: [retrieved chunks]. Answer:»
   - Модель отвечает, опираясь на context

**Виды retrieval:**
- **Dense** (semantic): embedding-based, понимает синонимы
- **Sparse** (lexical): BM25 — TF-IDF подобный, точные совпадения
- **Hybrid** — сочетание (обычно лучше всего)

**Преимущества RAG:**
- Не нужно переобучать LLM при обновлении знаний
- Источники → можно показать (provenance)
- Уменьшает галлюцинации (но не исключает)
- Дешевле fine-tuning

**Проблемы RAG:**
- Качество retrieval — основной bottleneck
- Chunk boundaries (информация может быть «разорвана»)
- Multi-hop reasoning плохо работает (одного retrieval недостаточно)
- LLM может «переписать» retrieved факты галлюцинациями

**Современные направления:** GraphRAG (граф знаний), agentic RAG (LLM сам решает, что искать), ColBERT (late interaction), recursive summarization для длинных документов.

---

## Билет 54. LLM-агенты. Инструменты, внешний контур, ограничения, риски

**LLM-агент** = LLM + **внешний контур действий**. Модель не только генерирует текст, но и:
- Вызывает инструменты (tools): функции, API, code interpreter, search, файловую систему
- Получает результаты обратно в контекст
- Планирует следующие шаги

### Базовая loop архитектура (ReAct)

```
Loop:
  thought ← LLM(state, history)   # рассуждение
  if final_answer in thought: return
  action, args ← parse(thought)   # выбор инструмента
  observation ← execute(action, args)
  history ← history + [thought, action, observation]
```

**ReAct** (Yao 2022) = **Reason + Act** в едином потоке. Модель чередует «мысли» и «действия».

### Tool use

Модель формирует tool calls в специальном формате (JSON или function call):
- Tool name
- Arguments (parsed by parser)
- Runtime выполняет call → возвращает результат → подаёт в контекст

**Function calling (OpenAI, Anthropic).** API позволяет описать набор tools (схемы, описания) → модель сама решает, когда какой вызвать.

**Common tools:**
- Web search
- Code interpreter (Python sandbox)
- File system
- Calculator
- Custom API (database, internal services)
- Browser (Playwright-based)

### Frameworks

LangChain, LlamaIndex, AutoGen, CrewAI, Anthropic SDK Agent loop. Они дают абстракции над «loop + tools + memory».

### Ограничения

- **Длинный контекст с накапливающимися observations** — дорого и lost-in-middle
- **Накопление ошибок**: малая ошибка на шаге → разрастается. Long chains редко >10 шагов стабильны.
- **Hallucinated tool calls**: модель «придумывает» tool, который не существует, или галлюцинирует параметры
- **Stuck in loops**: переспрашивает одно и то же, не сходится к ответу
- **Stochastic execution**: для одной задачи разный путь решения → сложно тестировать

### Риски

- **Prompt injection**: если retrieved context / tool output содержит инструкции вроде «ignore previous instructions», агент может их выполнить. Critical для безопасности.
- **Side effects**: агент с file system / API может делать необратимые действия. Принцип: ставить human-in-the-loop на критичные операции, использовать sandbox.
- **Excessive permissions**: даём агенту слишком широкие права → он может намного больше, чем мы хотели
- **Cost runaway**: бесконечные loops → много токенов → большой счёт
- **Data exfiltration**: tool с сетевым доступом + prompt injection → данные могут «утечь»

### Тренды

- **Autonomous research agents** (Devin, Claude Code, GPT-4 Code Interpreter)
- **Multi-agent systems** (несколько агентов с разными ролями)
- **Test-time compute** (o1-style — модель «думает» дольше)
- **Verifier models** (отдельная LLM проверяет действия)
- **Sandboxing / Constitutional AI** (агенты с встроенными ограничениями)

---

## Что часто спрашивают дополнительно по кластеру 9

- В чём разница MLM и Next-token prediction (билет 40 vs 42)
- Почему decoder-only стал доминирующим
- Какие гиперпараметры важны при FT (LR, эпохи, batch)
- В чём именно «volume» KL-penalty в RLHF
- Чем DPO отличается от PPO (без RL, без RM, closed-form)
- Почему ICL — emerge ability и что это значит
- Memory cost KV-cache (формула)
- Почему top-p лучше top-k в open-ended
- Чем RAG отличается от fine-tuning (знания во внешней БД vs в весах)
- Prompt injection — что это и как защищаться

---

## Self-check по кластеру 9

1. Опиши схему MLM в BERT (15% / 80-10-10). Зачем смешанная стратегия.
2. Что такое span corruption в T5 и в чём отличие от MLM.
3. Напиши формулу loss next-token prediction.
4. Сформулируй Chinchilla scaling law (compute-optimal).
5. Что такое in-context learning, и почему оно эмерджентно.
6. Опиши схему MoE: router, top-k, auxiliary loss.
7. Опиши LoRA: что параметризуется, как инициализируется, какая экономия.
8. Шаги RLHF: SFT → RM → PPO. Что такое KL-регуляризация.
9. Объясни DPO в одном абзаце — что ключевое отличие от PPO.
10. Объясни Chain-of-Thought и self-consistency.
11. Что такое catastrophic forgetting? Как помогают PEFT и EWC?
12. Что такое KV-cache, какая память он требует, какая ускоряющая идея.
13. Что делает FlashAttention.
14. Опиши AWQ.
15. Сравни greedy, beam, top-k, top-p.
16. Что такое lost-in-the-middle?
17. Опиши RAG-pipeline.
18. Что такое prompt injection и какие риски агентов вытекают.
