# Кластер 2. CNN и компьютерное зрение (билеты 11–17)

## Ядро темы

**Зачем CNN, а не MLP, для изображений:**
- MLP на 224×224×3 = 150K входов → миллиарды параметров на первый слой, плохо обобщается
- Изображение имеет **локальные** корреляции (пиксели рядом связаны)
- Признаки **трансляционно-инвариантны** (кошка — кошка, где бы её ни сняли)

CNN использует две идеи: **локальность** (фильтр смотрит на маленькое окно) и **разделение весов** (один фильтр применяется ко всем позициям).

**Размерности:** тензор изображения = (B, C, H, W). Каждый сверточный слой: вход (B, C_in, H, W) → выход (B, C_out, H', W').

**Receptive field** — какая область входа влияет на один пиксель выхода. С глубиной растёт; через свёртки stride>1 / pooling / dilation растёт быстрее.

**Эволюция архитектур, которую важно понять как сюжет:**
LeNet → AlexNet (GPU + ReLU + dropout) → VGG (только 3×3, глубже) → Inception (multi-scale, 1×1 для экономии) → ResNet (skip connections → можно делать 100+ слоёв) → ResNeXt (group conv) → MobileNet / EfficientNet (мобильно/масштабирование) → ConvNeXt (CNN, переосмысленная через приёмы трансформеров).

---

## Билет 11. Операция свёртки. Локальность, разделение весов, receptive field, padding, stride, dilation

**Свёртка (точнее, кросс-корреляция):**
y[i, j] = Σ_a Σ_b Σ_{c_in} x[c_in, i·s + a, j·s + b] · k[c_out, c_in, a, b] + b[c_out]

Параметры одного слоя: k ∈ ℝ^{C_out × C_in × K × K}, bias ∈ ℝ^{C_out}. Всего C_out·C_in·K² + C_out.

**Локальность:** один выходной элемент зависит только от K×K окна входа.
**Разделение весов:** один фильтр k_{c_out} применяется во всех позициях (i, j) → эквивариантность к сдвигам.

**Receptive field.** После L слоёв с ядром K и stride 1: RF = 1 + L·(K−1). Padding не меняет RF в плане «откуда смотрим». Pooling/stride увеличивают RF мультипликативно. Dilation тоже расширяет RF, не добавляя параметров.

**Padding:** добавление нулей по краям, чтобы H_out = H_in (same padding) или для контроля размера. Без padding (valid) выход сокращается на K−1.

**Stride:** шаг, с которым сдвигаем фильтр. s=2 → выход вдвое меньше. Заменяет pooling.

**Dilation:** «дыры» в фильтре. Эффективный размер ядра = (K−1)·d + 1, но параметров столько же. Используется в DeepLab для семантической сегментации, чтобы получить большой RF без потери разрешения.

**Формула выходного размера:**
H_out = ⌊(H_in + 2p − d(K − 1) − 1) / s⌋ + 1

---

## Билет 12. Базовая CNN для классификации изображений

**Типичная структура:** Backbone (стек Conv-блоков с пулингом) → Head (классификатор).

**Conv-блок:** Conv → BatchNorm → ReLU. Иногда добавляют Dropout (редко). Часто 2–3 таких блока + Pool.

**Pooling:**
- MaxPool — берёт максимум в окне, инвариантен к малым сдвигам, агрессивнее
- AvgPool — среднее, мягче, для финального aggregation
- Global Average Pooling (GAP) — пул по всему spatial (H×W → 1×1); популярная альтернатива Flatten+FC (меньше параметров)

**Feature maps:** по ходу сети растут в каналах (8→16→32→64→...→512) и уменьшаются в spatial (224→112→56→28→14→7). Логика: глубже = семантичнее, ниже разрешение, больше «концептов».

**Head классификатора:**
- Старый стиль: Flatten → FC(4096) → Dropout → FC(4096) → Dropout → FC(C) (VGG)
- Современный: GAP → FC(C) (ResNet) — меньше параметров, лучше регуляризация

**Финальный слой:** logits → softmax → cross-entropy. Обычно softmax «встроен» в CrossEntropyLoss (логнумерически стабильно), на инференсе при выборе класса softmax вообще не нужен (argmax от логитов).

**Подсчёт параметров (важно уметь):**
- Conv 3×3 с C_in=64, C_out=128: 64·128·9 + 128 = 73 856
- FC 4096→4096: ~16.8M (вот почему GAP+FC сильно экономит)

---

## Билет 13. Виды свёрток и экономия параметров

**Обычная свёртка** K×K: параметры C_in·C_out·K². Дорогая.

**1×1 свёртка (pointwise).** Параметры C_in·C_out. По сути — линейная комбинация каналов на каждой позиции независимо. Применения:
- Уменьшение размерности каналов (bottleneck): C_in→r, затем 3×3, затем →C_out
- Меняет число каналов без изменения spatial
- В Inception / ResNet bottleneck / depthwise-separable

**Group convolution.** Делим C_in каналов на g групп; каждая группа свёртывается своим набором фильтров; выходы конкатенируются. Параметров: C_in·C_out·K² / g. Используется в AlexNet (исторически — два GPU), ResNeXt (cardinality), MobileNet.

**Depthwise convolution.** Group convolution с g = C_in: каждый канал свёртывается своим одиночным K×K фильтром. Параметры: C_in·K². Не смешивает каналы.

**Pointwise convolution** = 1×1 conv (см. выше), смешивает каналы.

**Depthwise separable convolution = depthwise + pointwise.** Замена обычной свёртки K×K → две операции:
1. Depthwise K×K (без смешивания каналов)
2. Pointwise 1×1 (смешивание каналов)

Параметры: C_in·K² + C_in·C_out ≈ C_in·C_out·(1/C_out + 1/K²) ≈ C_in·C_out / K² для больших C_out.
**Экономия ~ K² раз** (например, в 9 раз для 3×3). Идея MobileNet, Xception. ConvNeXt вернулся к глубоким depthwise свёрткам с большим ядром (7×7).

---

## Билет 14. Классические CNN-архитектуры. LeNet, AlexNet, VGG, Inception/GoogLeNet

**LeNet (LeCun, 1998).** Для MNIST. 2 свёрточных слоя (6, 16 каналов, ядро 5×5) + 2 FC. Активации tanh, average pooling. Первая успешная CNN.

**AlexNet (Krizhevsky, 2012).** Победитель ImageNet'12 (top-5 ошибка 16% vs 26% второго места).
- 5 conv + 3 FC слоя
- **ReLU** вместо tanh — революция
- **Dropout** в FC
- **Data augmentation** (random crops, flips)
- Тренировка на 2 GPU (отсюда group conv в начале)
- Local Response Normalization (потом отказались)

**VGG (Simonyan, 2014).** Идея простоты:
- Только 3×3 свёртки (stack из двух 3×3 = receptive field 5×5, но меньше параметров и больше нелинейностей)
- Только 2×2 maxpool
- Глубина 16 (VGG-16) / 19 (VGG-19)
- Параметров много (138M), но архитектура регулярная и стала эталоном
- Сегодня используется как backbone в perceptual loss / style transfer

**GoogLeNet / Inception v1 (Szegedy, 2014).** Idea «inception module»: параллельно несколько ветвей с разными размерами фильтра (1×1, 3×3, 5×5, 3×3 maxpool) → concat по каналам. **1×1 свёртки** как bottleneck — уменьшают каналы перед дорогими 3×3/5×5.
- 22 слоя, но всего 6.8M параметров (vs VGG-16: 138M)
- Auxiliary classifiers (выходы из промежуточных слоёв) — борьба с vanishing
- Inception v2/v3/v4 — последующие улучшения (BatchNorm, факторизация 5×5 → 3×3+3×3, асимметричные ядра 1×7+7×1)

---

## Билет 15. ResNet и skip connections

**Проблема глубоких сетей.** До ResNet наблюдали: больше слоёв → train loss выше, чем у мелкой сети. Не overfitting (train loss растёт!), а **проблема оптимизации**: глубокие сети сложно обучать (vanishing + плохая loss surface).

**Идея residual learning.** Вместо обучения F(x) учим F(x) = H(x) − x, где H — желаемое отображение. Реализация: блок выдаёт y = F(x) + x. Если оптимально H(x) = x (identity), то блоку легко выучить F=0 → identity «бесплатна».

**Residual block (basic):** Conv3×3 → BN → ReLU → Conv3×3 → BN → +x → ReLU.

**Bottleneck block (для глубоких ResNet-50+):** 1×1 (сжатие до C/4) → 3×3 → 1×1 (расширение обратно) → +x. Экономит параметры/FLOPs.

**Skip connection** = тождественное соединение от входа блока к его выходу. Когда меняется число каналов / spatial, делают «projection» — 1×1 conv с stride, чтобы привести размерности.

**Эффекты:**
- Решает vanishing — градиент течёт через skip напрямую
- Позволяет обучать сети 50, 101, 152, 200+ слоёв
- Эмпирический мощный регуляризатор
- ResNet-50 — рабочая лошадка как backbone

**ResNeXt:** ResNet bottleneck + group conv в среднем 3×3 слое. Вводит «cardinality» — число групп — как новое измерение масштабирования (помимо ширины и глубины).

**Wide ResNet:** меньше слоёв, но шире (больше каналов) — иногда лучше.

---

## Билет 16. Современные CNN-backbone. MobileNet, EfficientNet, ConvNeXt

**MobileNet** (Howard, 2017). Для мобильных/edge устройств.
- MobileNet v1: depthwise separable convolution везде; параметры ~K² меньше
- MobileNet v2: **inverted residual bottleneck** — сначала расширяем каналы (expansion), потом depthwise, потом сжимаем; linear bottleneck (без активации на сжатии — лучше для маленьких размерностей). Skip connection между «тонкими» концами.
- MobileNet v3: + Squeeze-and-Excitation (SE) каналы-attention, h-swish, NAS-найденная топология.

**EfficientNet** (Tan, 2019). Compound scaling — масштабируем три измерения одновременно:
- depth (L) = α^φ
- width (C) = β^φ
- resolution (H) = γ^φ
с α·β²·γ² ≈ 2 (сохраняет FLOPs пропорционально 2^φ). φ — единый коэффициент масштабирования (B0, B1, …, B7).
Базовая ячейка — MBConv (inverted residual из MobileNetV2 + SE).

**Trade-off**: при фиксированных FLOPs compound scaling даёт лучшую точность, чем тюнинг одного измерения.

**ConvNeXt** (Liu, 2022). «Что если CNN взять все приёмы трансформеров?»
- Большое ядро 7×7 depthwise conv (большой receptive field — как self-attention)
- Inverted bottleneck (как MobileNet v2)
- LayerNorm вместо BN
- GELU вместо ReLU
- Меньше активаций/норм
- Patch-style downsampling в начале

Результат: чистая CNN, но конкурирует со Swin Transformer на ImageNet/COCO.

**Trade-off архитектур:** MobileNet/EfficientNet оптимизированы по latency/accuracy на мобильных; ResNet/ConvNeXt — по точности; параметры vs FLOPs — не одно и то же (depthwise conv мало FLOPs, но memory-bound на GPU).

---

## Билет 17. Transfer learning в компьютерном зрении

**Идея.** Backbone, обученный на большом датасете (ImageNet, JFT), уже выучил общие визуальные признаки. Дешевле адаптировать его к своей задаче, чем учить с нуля.

**Сценарий 1: Feature extractor.**
- Замораживаем все слои backbone (`requires_grad=False`)
- Меняем только последний классификатор на свой
- Обучаем только head
Когда: маленький датасет, похожий на ImageNet.

**Сценарий 2: Fine-tuning.**
- Заменяем head
- Размораживаем backbone (целиком или последние N слоёв)
- Учим с **маленьким** LR (1e-4 или меньше) на backbone и большим (1e-3) на head
Когда: датасет средний-большой и/или достаточно отличается.

**Layer-wise learning rate (discriminative LR).** Нижние слои (общие признаки: края, текстуры) — маленький LR; верхние слои (специфичны для исходного датасета) — больший LR. Идея ULMFit, перешла в CV. Современный стандарт для fine-tune BERT/ViT.

**Freezing strategies:**
- Frozen → train head → unfreeze gradually (gradual unfreezing)
- Постоянное замораживание BN-статистик (иногда нужно при маленьком батче, чтобы статистики не «сдрейфовали»)

**Когда NOT работает:**
- Целевой домен сильно отличается (медицинские снимки, спутниковые) — но часто всё ещё лучше начинать с ImageNet
- Очень мало данных + сильно отличающийся домен → переучивать с нуля или искать pretrained на близком домене

**Альтернативы pretraining:**
- Self-supervised (SimCLR, MoCo, DINO, MAE) — pretrain без меток на больших корпусах изображений
- Multimodal (CLIP) — image-text contrastive

---

## Что часто спрашивают дополнительно

- Почему receptive field важен; как его увеличить (depth, stride, dilation, pool)
- Почему AlexNet «выстрелил» — три вещи (GPU, ReLU, augmentation/dropout)
- Какой output size после Conv с параметрами p, s, k, d (формула наизусть)
- Параметры одного слоя Conv (умей считать)
- Что такое global average pooling и почему лучше Flatten+FC
- Почему ResNet решает не только vanishing — он позволяет учиться identity, что улучшает loss landscape
- Trade-off параметры vs FLOPs vs latency

---

## Self-check

1. Напиши формулу выходного размера Conv-слоя с padding, stride, dilation.
2. Сколько параметров в Conv 5×5 со 128 входными и 256 выходными каналами?
3. Сравни обычную 3×3 conv и depthwise separable 3×3 по числу параметров для C_in=C_out=64.
4. Что такое 1×1 свёртка и зачем она нужна в Inception/ResNet bottleneck.
5. Опиши structure residual block (basic и bottleneck).
6. Почему до ResNet глубокие сети учились хуже мелких? В чём ключевая идея решения.
7. Что такое compound scaling в EfficientNet?
8. Чем ConvNeXt отличается от ResNet (5 ключевых отличий)?
9. Опиши схему transfer learning fine-tuning с layer-wise LR.
10. Когда BatchNorm плох и чем заменяют?
