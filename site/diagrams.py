"""SVG-диаграммы для сайта подготовки. Все inline, без зависимостей."""

# Общие стили
COLORS = {
    'bg': '#1e293b',
    'card': '#334155',
    'primary': '#6366f1',
    'accent': '#10b981',
    'warn': '#f59e0b',
    'danger': '#ef4444',
    'text': '#f1f5f9',
    'muted': '#94a3b8',
}


def _wrap(svg_inner, viewbox, title=''):
    return f'''<figure class="diagram">
<svg viewBox="{viewbox}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
{svg_inner}
</svg>
<figcaption>{title}</figcaption>
</figure>'''


def diagram_nn_composition():
    """Нейросеть как композиция слоёв."""
    layers = [
        ('x', '#64748b', 'Input'),
        ('L₁', '#6366f1', 'Linear'),
        ('σ', '#10b981', 'Activation'),
        ('L₂', '#6366f1', 'Linear'),
        ('σ', '#10b981', 'Activation'),
        ('L₃', '#6366f1', 'Linear'),
        ('ŷ', '#f59e0b', 'Output'),
    ]
    inner = ''
    x_pos = 40
    for i, (label, color, sub) in enumerate(layers):
        cx = x_pos + i * 100
        inner += f'''<rect x="{cx-30}" y="60" width="60" height="60" rx="8" fill="{color}" opacity="0.9"/>
<text x="{cx}" y="95" text-anchor="middle" fill="white" font-size="22" font-weight="bold">{label}</text>
<text x="{cx}" y="145" text-anchor="middle" fill="#94a3b8" font-size="11">{sub}</text>'''
        if i < len(layers) - 1:
            arrow_start = cx + 30
            arrow_end = cx + 70
            inner += f'<line x1="{arrow_start}" y1="90" x2="{arrow_end}" y2="90" stroke="#94a3b8" stroke-width="2" marker-end="url(#arr)"/>'
    inner = '''<defs><marker id="arr" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>''' + inner
    inner += '<text x="380" y="30" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">f(x) = L₃ ∘ σ ∘ L₂ ∘ σ ∘ L₁(x)</text>'
    return _wrap(inner, '0 0 760 170', 'Нейросеть как композиция линейных слоёв и нелинейностей')


def diagram_backprop():
    """Forward / backward через вычислительный граф."""
    inner = '''<defs>
<marker id="arrFwd" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#10b981"/></marker>
<marker id="arrBwd" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#ef4444"/></marker>
</defs>
<text x="320" y="25" text-anchor="middle" fill="#f1f5f9" font-size="13" font-weight="bold">Computational graph: forward → ; backward ←</text>'''
    nodes = [(70, 'x'), (200, 'h = Wx'), (340, 'a = σ(h)'), (470, 'ŷ = Va'), (600, 'L')]
    for x, label in nodes:
        inner += f'''<rect x="{x-50}" y="60" width="100" height="50" rx="8" fill="#334155" stroke="#6366f1" stroke-width="2"/>
<text x="{x}" y="92" text-anchor="middle" fill="#f1f5f9" font-size="14" font-family="monospace">{label}</text>'''
    # Forward arrows (above)
    for i in range(4):
        x1 = nodes[i][0] + 50
        x2 = nodes[i+1][0] - 50
        inner += f'<line x1="{x1}" y1="80" x2="{x2}" y2="80" stroke="#10b981" stroke-width="2.5" marker-end="url(#arrFwd)"/>'
    # Backward arrows (below)
    for i in range(4):
        x1 = nodes[i+1][0] - 50
        x2 = nodes[i][0] + 50
        inner += f'<line x1="{x1}" y1="100" x2="{x2}" y2="100" stroke="#ef4444" stroke-width="2.5" stroke-dasharray="5,3" marker-end="url(#arrBwd)"/>'
    inner += '''<text x="100" y="155" fill="#10b981" font-size="12">Forward: считаем активации</text>
<text x="380" y="155" fill="#ef4444" font-size="12">Backward: ∂L/∂x через chain rule</text>'''
    return _wrap(inner, '0 0 680 175', 'Backpropagation: forward + reverse-mode autodiff')


def diagram_convolution():
    """Свёртка: kernel слайдится по входу."""
    inner = ''
    # Input grid 6x6
    for i in range(6):
        for j in range(6):
            highlight = (1 <= i <= 3 and 1 <= j <= 3)
            fill = '#6366f1' if highlight else '#475569'
            opacity = 0.9 if highlight else 0.4
            inner += f'<rect x="{20 + j*30}" y="{20 + i*30}" width="28" height="28" fill="{fill}" opacity="{opacity}" rx="3"/>'
    # Kernel overlay (dashed)
    inner += '<rect x="48" y="48" width="88" height="88" fill="none" stroke="#f59e0b" stroke-width="3" stroke-dasharray="5,3" rx="3"/>'
    inner += '<text x="115" y="220" text-anchor="middle" fill="#94a3b8" font-size="13">Input (H×W) с 3×3 окном</text>'
    # Arrow
    inner += '<line x1="225" y1="100" x2="290" y2="100" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrConv)"/>'
    inner += '<text x="257" y="92" text-anchor="middle" fill="#f1f5f9" font-size="11">⊛ kernel</text>'
    inner += '''<defs><marker id="arrConv" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>'''
    # Output single cell highlighted
    inner += '<rect x="320" y="80" width="60" height="60" fill="#10b981" rx="6"/>'
    inner += '<text x="350" y="115" text-anchor="middle" fill="white" font-size="20" font-weight="bold">y</text>'
    inner += '<text x="350" y="160" text-anchor="middle" fill="#94a3b8" font-size="12">y[i,j] = Σ x·k</text>'
    inner += '<text x="350" y="220" text-anchor="middle" fill="#94a3b8" font-size="13">Output</text>'
    # Formula
    inner += '<text x="450" y="40" fill="#f1f5f9" font-size="13" font-weight="bold">Свёртка</text>'
    inner += '<text x="450" y="65" fill="#94a3b8" font-size="12">• локальность (3×3 окно)</text>'
    inner += '<text x="450" y="85" fill="#94a3b8" font-size="12">• разделение весов (один kernel)</text>'
    inner += '<text x="450" y="105" fill="#94a3b8" font-size="12">• padding, stride, dilation</text>'
    inner += '<text x="450" y="135" fill="#f1f5f9" font-size="11" font-family="monospace">y[i,j] = Σ_a Σ_b x[i+a,j+b] · k[a,b]</text>'
    return _wrap(inner, '0 0 760 245', 'Операция свёртки: kernel слайдится по входу с разделением весов')


def diagram_resnet():
    """Residual block: y = F(x) + x."""
    inner = '''<defs>
<marker id="arrRes" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker>
</defs>'''
    # Input
    inner += '<text x="80" y="35" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">x</text>'
    inner += '<circle cx="80" cy="55" r="6" fill="#6366f1"/>'
    # Main path: Conv → BN → ReLU → Conv → BN
    blocks = [
        (80, 100, 'Conv 3×3'),
        (80, 145, 'BatchNorm'),
        (80, 190, 'ReLU'),
        (80, 235, 'Conv 3×3'),
        (80, 280, 'BatchNorm'),
    ]
    for cx, cy, label in blocks:
        inner += f'<rect x="{cx-55}" y="{cy-15}" width="110" height="30" rx="6" fill="#334155" stroke="#6366f1"/>'
        inner += f'<text x="{cx}" y="{cy+5}" text-anchor="middle" fill="#f1f5f9" font-size="12">{label}</text>'
    # Arrows on main path
    arrow_ys = [55, 85, 130, 175, 220, 265]
    for i in range(len(arrow_ys) - 1):
        inner += f'<line x1="80" y1="{arrow_ys[i]+5}" x2="80" y2="{arrow_ys[i+1]+5}" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrRes)"/>'
    # Skip connection
    inner += '<path d="M 80 55 Q 220 55, 220 305 L 110 305" stroke="#10b981" stroke-width="3" fill="none" marker-end="url(#arrSkip)"/>'
    inner += '''<defs><marker id="arrSkip" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#10b981"/></marker></defs>'''
    inner += '<text x="240" y="180" fill="#10b981" font-size="12" font-weight="bold">skip</text>'
    inner += '<text x="240" y="195" fill="#10b981" font-size="11">connection</text>'
    # + node
    inner += '<circle cx="80" cy="305" r="14" fill="#f59e0b"/>'
    inner += '<text x="80" y="310" text-anchor="middle" fill="white" font-size="18" font-weight="bold">+</text>'
    inner += '<text x="80" y="345" text-anchor="middle" fill="#f1f5f9" font-size="13" font-weight="bold">y = F(x) + x</text>'
    # ReLU after
    inner += '<line x1="80" y1="319" x2="80" y2="360" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrRes)"/>'
    # Description
    inner += '<text x="350" y="50" fill="#f1f5f9" font-size="14" font-weight="bold">ResNet residual block</text>'
    inner += '<text x="350" y="80" fill="#94a3b8" font-size="12">Учим F(x) = H(x) − x</text>'
    inner += '<text x="350" y="100" fill="#94a3b8" font-size="12">вместо самого H(x).</text>'
    inner += '<text x="350" y="135" fill="#94a3b8" font-size="12">Identity F=0 ≡ skip — легко выучить.</text>'
    inner += '<text x="350" y="175" fill="#94a3b8" font-size="12">Skip-connection даёт addictive путь</text>'
    inner += '<text x="350" y="195" fill="#94a3b8" font-size="12">для градиента → нет vanishing →</text>'
    inner += '<text x="350" y="215" fill="#94a3b8" font-size="12">сети 50, 101, 152, 200+ слоёв.</text>'
    inner += '<text x="350" y="255" fill="#f59e0b" font-size="12">Bottleneck (ResNet-50+):</text>'
    inner += '<text x="350" y="275" fill="#94a3b8" font-size="11" font-family="monospace">1×1 → 3×3 → 1×1</text>'
    return _wrap(inner, '0 0 660 380', 'ResNet residual block со skip connection')


def diagram_unet():
    """U-Net: encoder-decoder со skip connections."""
    inner = '''<defs>
<marker id="arrU" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker>
<marker id="arrSkipU" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#10b981"/></marker>
</defs>'''
    # Encoder + Decoder levels (4 levels)
    levels = [
        # (enc_x, enc_y, dec_x, dec_y, label_size, color)
        (60, 60, 540, 60, '224×224', '#6366f1'),
        (140, 130, 460, 130, '112×112', '#6366f1'),
        (220, 200, 380, 200, '56×56', '#6366f1'),
        (300, 270, 300, 270, '28×28', '#f59e0b'),
    ]
    # Encoder rects (left, narrowing)
    enc_widths = [60, 50, 42, 36]
    enc_heights = [120, 90, 65, 40]
    for i, (ex, ey, _, _, lbl, color) in enumerate(levels[:-1]):
        w = enc_widths[i]
        h = enc_heights[i]
        inner += f'<rect x="{ex}" y="{ey}" width="{w}" height="{h}" rx="4" fill="{color}" opacity="0.85"/>'
        inner += f'<text x="{ex + w//2}" y="{ey - 8}" text-anchor="middle" fill="#f1f5f9" font-size="11">{lbl}</text>'
    # Bottleneck
    inner += '<rect x="300" y="290" width="60" height="35" rx="4" fill="#f59e0b" opacity="0.9"/>'
    inner += '<text x="330" y="282" text-anchor="middle" fill="#f1f5f9" font-size="11">28×28 (bottleneck)</text>'
    # Decoder rects (right, widening, mirrored)
    dec_widths = [36, 42, 50, 60]
    dec_heights = [40, 65, 90, 120]
    dec_positions = [(380, 270), (440, 200), (500, 130), (560, 60)]
    dec_labels = ['28×28', '56×56', '112×112', '224×224']
    dec_colors = ['#f59e0b', '#10b981', '#10b981', '#10b981']
    for i, (dx, dy) in enumerate(dec_positions):
        w = dec_widths[i]
        h = dec_heights[i]
        inner += f'<rect x="{dx}" y="{dy}" width="{w}" height="{h}" rx="4" fill="{dec_colors[i]}" opacity="0.85"/>'
        inner += f'<text x="{dx + w//2}" y="{dy - 8}" text-anchor="middle" fill="#f1f5f9" font-size="11">{dec_labels[i]}</text>'
    # Down arrows (encoder)
    for i in range(3):
        ex1, ey1 = levels[i][0] + enc_widths[i]//2, levels[i][1] + enc_heights[i] + 5
        ex2, ey2 = levels[i+1][0] + enc_widths[i+1]//2 if i+1 < 3 else 330, levels[i+1][1] - 5
        inner += f'<line x1="{ex1}" y1="{ey1}" x2="{ex2}" y2="{ey2}" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrU)"/>'
    inner += f'<line x1="{220 + 42//2}" y1="{200 + 65 + 5}" x2="{330}" y2="{285}" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrU)"/>'
    # Up arrows (decoder)
    for i in range(3):
        dx1, dy1 = dec_positions[i][0] + dec_widths[i]//2, dec_positions[i][1] - 8
        dx2, dy2 = dec_positions[i+1][0] + dec_widths[i+1]//2, dec_positions[i+1][1] + dec_heights[i+1] + 8
        inner += f'<line x1="{dx1}" y1="{dy1}" x2="{dx2}" y2="{dy2}" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrU)"/>'
    # Skip connections (concat)
    skip_pairs = [
        (60 + 60, 60 + 60, 560, 120),
        (140 + 50, 130 + 45, 500, 175),
        (220 + 42, 200 + 32, 440, 232),
    ]
    for x1, y1, x2, y2 in skip_pairs:
        inner += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#10b981" stroke-width="2.5" stroke-dasharray="6,3" marker-end="url(#arrSkipU)"/>'
    # Labels
    inner += '<text x="120" y="350" fill="#6366f1" font-size="13" font-weight="bold">Encoder</text>'
    inner += '<text x="100" y="368" fill="#94a3b8" font-size="11">conv + downsample</text>'
    inner += '<text x="540" y="350" fill="#10b981" font-size="13" font-weight="bold">Decoder</text>'
    inner += '<text x="520" y="368" fill="#94a3b8" font-size="11">upsample + conv</text>'
    inner += '<text x="280" y="385" fill="#10b981" font-size="12">— — Skip connections (concat)</text>'
    return _wrap(inner, '0 0 660 400', 'U-Net: симметричный encoder-decoder со skip connections')


def diagram_rnn():
    """RNN unrolled."""
    inner = '''<defs>
<marker id="arrR" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker>
</defs>'''
    inner += '<text x="320" y="30" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">RNN unrolled во времени</text>'
    # 4 timesteps
    for t in range(4):
        cx = 100 + t * 150
        # Hidden state cell
        inner += f'<rect x="{cx-40}" y="120" width="80" height="50" rx="8" fill="#334155" stroke="#6366f1" stroke-width="2"/>'
        inner += f'<text x="{cx}" y="152" text-anchor="middle" fill="#f1f5f9" font-size="14" font-family="monospace">h_{t+1}</text>'
        # Input below
        inner += f'<text x="{cx}" y="225" text-anchor="middle" fill="#94a3b8" font-size="14" font-family="monospace">x_{t+1}</text>'
        # Output above
        inner += f'<text x="{cx}" y="90" text-anchor="middle" fill="#94a3b8" font-size="14" font-family="monospace">y_{t+1}</text>'
        # Arrow input → cell
        inner += f'<line x1="{cx}" y1="215" x2="{cx}" y2="175" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrR)"/>'
        # Arrow cell → output
        inner += f'<line x1="{cx}" y1="120" x2="{cx}" y2="100" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrR)"/>'
        # Arrow to next cell
        if t < 3:
            inner += f'<line x1="{cx+40}" y1="145" x2="{cx+110}" y2="145" stroke="#10b981" stroke-width="2.5" marker-end="url(#arrR)"/>'
    inner += '<text x="160" y="135" fill="#10b981" font-size="11">hidden state →</text>'
    # Init state
    inner += '<text x="35" y="148" text-anchor="middle" fill="#94a3b8" font-size="13" font-family="monospace">h_0</text>'
    inner += '<line x1="50" y1="145" x2="60" y2="145" stroke="#10b981" stroke-width="2" marker-end="url(#arrR)"/>'
    inner += '<text x="320" y="265" text-anchor="middle" fill="#94a3b8" font-size="12">h_t = tanh(W_h · h_{t-1} + W_x · x_t + b),  выход y_t = W_y · h_t</text>'
    return _wrap(inner, '0 0 720 285', 'Recurrent Neural Network развёрнутая во времени')


def diagram_lstm():
    """LSTM cell internals."""
    inner = ''
    # Outer cell box
    inner += '<rect x="40" y="40" width="640" height="280" rx="12" fill="#1e293b" stroke="#6366f1" stroke-width="2"/>'
    inner += '<text x="360" y="35" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">LSTM cell</text>'
    # Inputs
    inner += '<text x="25" y="115" text-anchor="middle" fill="#94a3b8" font-size="13" font-family="monospace">c_{t-1}</text>'
    inner += '<text x="25" y="265" text-anchor="middle" fill="#94a3b8" font-size="13" font-family="monospace">h_{t-1}</text>'
    inner += '<text x="220" y="345" text-anchor="middle" fill="#94a3b8" font-size="13" font-family="monospace">x_t</text>'
    # Outputs
    inner += '<text x="695" y="115" text-anchor="middle" fill="#10b981" font-size="13" font-family="monospace">c_t</text>'
    inner += '<text x="695" y="265" text-anchor="middle" fill="#10b981" font-size="13" font-family="monospace">h_t</text>'
    # Cell state line (top)
    inner += '<line x1="40" y1="115" x2="680" y2="115" stroke="#10b981" stroke-width="3"/>'
    # 4 gates: f, i, g, o
    gates = [
        (140, 'σ', 'f_t', '#ef4444', 'forget'),
        (260, 'σ', 'i_t', '#6366f1', 'input'),
        (340, 'tanh', 'g_t', '#10b981', 'candidate'),
        (480, 'σ', 'o_t', '#f59e0b', 'output'),
    ]
    for cx, op, label, color, name in gates:
        inner += f'<circle cx="{cx}" cy="200" r="22" fill="{color}" opacity="0.85"/>'
        inner += f'<text x="{cx}" y="206" text-anchor="middle" fill="white" font-size="12" font-weight="bold">{op}</text>'
        inner += f'<text x="{cx}" y="245" text-anchor="middle" fill="#f1f5f9" font-size="12" font-family="monospace">{label}</text>'
        inner += f'<text x="{cx}" y="262" text-anchor="middle" fill="#94a3b8" font-size="10">{name}</text>'
    # Multiplication node for forget
    inner += '<circle cx="180" cy="115" r="9" fill="#334155" stroke="#ef4444" stroke-width="2"/>'
    inner += '<text x="180" y="119" text-anchor="middle" fill="white" font-size="12">×</text>'
    inner += '<line x1="140" y1="178" x2="175" y2="120" stroke="#ef4444" stroke-width="1.5"/>'
    # + node (i*g into c)
    inner += '<circle cx="320" cy="115" r="9" fill="#334155" stroke="#6366f1" stroke-width="2"/>'
    inner += '<text x="320" y="119" text-anchor="middle" fill="white" font-size="12">+</text>'
    # i and g into + node
    inner += '<line x1="260" y1="178" x2="315" y2="120" stroke="#6366f1" stroke-width="1.5"/>'
    inner += '<line x1="340" y1="178" x2="320" y2="124" stroke="#10b981" stroke-width="1.5"/>'
    # Output computation
    inner += '<circle cx="540" cy="200" r="9" fill="#334155" stroke="#f59e0b" stroke-width="2"/>'
    inner += '<text x="540" y="204" text-anchor="middle" fill="white" font-size="12">×</text>'
    inner += '<line x1="500" y1="200" x2="535" y2="200" stroke="#f59e0b" stroke-width="1.5"/>'
    inner += '<rect x="510" y="135" width="60" height="22" rx="4" fill="#334155" stroke="#10b981"/>'
    inner += '<text x="540" y="150" text-anchor="middle" fill="#f1f5f9" font-size="11">tanh(c_t)</text>'
    inner += '<line x1="540" y1="157" x2="540" y2="191" stroke="#10b981" stroke-width="1.5"/>'
    # h_t output line
    inner += '<line x1="540" y1="209" x2="540" y2="260" stroke="#10b981" stroke-width="2"/>'
    inner += '<line x1="540" y1="260" x2="680" y2="260" stroke="#10b981" stroke-width="2.5"/>'
    # Input arrows to gates
    inner += '<line x1="40" y1="265" x2="135" y2="265" stroke="#94a3b8" stroke-width="2"/>'
    inner += '<line x1="220" y1="335" x2="220" y2="285" stroke="#94a3b8" stroke-width="2"/>'
    # Formula at bottom
    inner += '<text x="360" y="305" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="monospace">c_t = f_t ⊙ c_{t-1} + i_t ⊙ g_t  |  h_t = o_t ⊙ tanh(c_t)</text>'
    return _wrap(inner, '0 0 720 360', 'LSTM cell: forget / input / candidate / output gates')


def diagram_attention():
    """Scaled dot-product attention: Q, K, V → scores → softmax → ×V → output."""
    inner = ''
    # Arrow marker
    inner += ('<defs><marker id="arrA" markerWidth="10" markerHeight="10" '
              'refX="9" refY="3" orient="auto">'
              '<path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>')
    # Q / K / V stack on the left
    qkv = [
        (70,  'Q', '#6366f1', 'Query'),
        (150, 'K', '#10b981', 'Key'),
        (230, 'V', '#f59e0b', 'Value'),
    ]
    for cy, label, color, name in qkv:
        inner += (f'<rect x="20" y="{cy-25}" width="80" height="50" rx="8" '
                  f'fill="{color}" opacity="0.92"/>')
        inner += (f'<text x="60" y="{cy+1}" text-anchor="middle" fill="white" '
                  f'font-size="22" font-weight="700">{label}</text>')
        inner += (f'<text x="60" y="{cy+18}" text-anchor="middle" fill="white" '
                  f'font-size="10" opacity="0.85">{name}</text>')
    # Step 1: scores = Q·Kᵀ / √d_k
    inner += '<text x="240" y="35" fill="#cbd5e1" font-size="12" font-weight="600">Step 1</text>'
    inner += ('<rect x="230" y="45" width="170" height="80" rx="8" '
              'fill="#1e293b" stroke="#475569" stroke-width="1.5"/>')
    inner += ('<text x="315" y="78" text-anchor="middle" fill="#f1f5f9" '
              'font-size="14" font-family="ui-monospace,monospace">Q · Kᵀ / √d_k</text>')
    inner += ('<text x="315" y="100" text-anchor="middle" fill="#94a3b8" '
              'font-size="12">scores  (T×T)</text>')
    # Step 2: softmax
    inner += '<text x="450" y="35" fill="#cbd5e1" font-size="12" font-weight="600">Step 2</text>'
    inner += ('<rect x="430" y="45" width="140" height="80" rx="8" '
              'fill="#1e293b" stroke="#6366f1" stroke-width="1.5"/>')
    inner += ('<text x="500" y="78" text-anchor="middle" fill="#f1f5f9" '
              'font-size="14" font-weight="600">softmax</text>')
    inner += ('<text x="500" y="100" text-anchor="middle" fill="#94a3b8" '
              'font-size="12">attention  (T×T)</text>')
    # Step 3: × V → output
    inner += '<text x="615" y="35" fill="#cbd5e1" font-size="12" font-weight="600">Step 3</text>'
    inner += ('<rect x="600" y="45" width="140" height="80" rx="8" '
              'fill="#10b981" opacity="0.88"/>')
    inner += ('<text x="670" y="80" text-anchor="middle" fill="white" '
              'font-size="15" font-weight="700">× V → output</text>')
    inner += ('<text x="670" y="100" text-anchor="middle" fill="white" '
              'font-size="12" opacity="0.9">T × d_v</text>')
    # Arrows: Q→scores, K→scores
    inner += ('<line x1="100" y1="70" x2="228" y2="80" stroke="#6366f1" '
              'stroke-width="2" marker-end="url(#arrA)"/>')
    inner += ('<line x1="100" y1="150" x2="228" y2="92" stroke="#10b981" '
              'stroke-width="2" marker-end="url(#arrA)"/>')
    # scores → softmax
    inner += ('<line x1="400" y1="85" x2="428" y2="85" stroke="#94a3b8" '
              'stroke-width="2" marker-end="url(#arrA)"/>')
    # softmax → output (top arrow)
    inner += ('<line x1="570" y1="85" x2="598" y2="85" stroke="#94a3b8" '
              'stroke-width="2" marker-end="url(#arrA)"/>')
    # V → output (curved arrow that goes under)
    inner += ('<path d="M 100 230 C 350 230 500 200 670 130" '
              'stroke="#f59e0b" stroke-width="2" fill="none" '
              'stroke-dasharray="4,4" marker-end="url(#arrA)"/>')
    return _wrap(inner, '0 0 760 260',
                 'Scaled dot-product attention: Q·Kᵀ → softmax → ×V')


def diagram_transformer_block():
    """Transformer encoder block."""
    inner = ''
    inner += '''<defs><marker id="arrT" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>'''
    # Outer block
    inner += '<rect x="40" y="40" width="280" height="380" rx="12" fill="#1e293b" stroke="#6366f1" stroke-width="2"/>'
    inner += '<text x="180" y="35" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">Transformer encoder layer</text>'
    # Input
    inner += '<text x="180" y="65" text-anchor="middle" fill="#94a3b8" font-size="12">x (input)</text>'
    # MHA
    inner += '<rect x="80" y="100" width="200" height="50" rx="8" fill="#6366f1" opacity="0.9"/>'
    inner += '<text x="180" y="125" text-anchor="middle" fill="white" font-size="13" font-weight="bold">Multi-Head Attention</text>'
    inner += '<text x="180" y="142" text-anchor="middle" fill="white" font-size="11" opacity="0.85">h heads, scaled dot-product</text>'
    # Add & Norm 1
    inner += '<rect x="100" y="175" width="160" height="35" rx="6" fill="#10b981" opacity="0.85"/>'
    inner += '<text x="180" y="197" text-anchor="middle" fill="white" font-size="12" font-weight="bold">Add &amp; LayerNorm</text>'
    # FFN
    inner += '<rect x="80" y="240" width="200" height="50" rx="8" fill="#f59e0b" opacity="0.9"/>'
    inner += '<text x="180" y="265" text-anchor="middle" fill="white" font-size="13" font-weight="bold">Feed-Forward Network</text>'
    inner += '<text x="180" y="282" text-anchor="middle" fill="white" font-size="11" opacity="0.85">d → 4d → d, GELU/ReLU</text>'
    # Add & Norm 2
    inner += '<rect x="100" y="315" width="160" height="35" rx="6" fill="#10b981" opacity="0.85"/>'
    inner += '<text x="180" y="337" text-anchor="middle" fill="white" font-size="12" font-weight="bold">Add &amp; LayerNorm</text>'
    # Output
    inner += '<text x="180" y="395" text-anchor="middle" fill="#94a3b8" font-size="12">y (to next layer)</text>'
    # Arrows
    for y1, y2 in [(75, 95), (150, 175), (210, 240), (290, 315), (350, 388)]:
        inner += f'<line x1="180" y1="{y1}" x2="180" y2="{y2}" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrT)"/>'
    # Skip connections (residual)
    inner += '<path d="M 60 75 L 60 192 L 95 192" stroke="#10b981" stroke-width="2" stroke-dasharray="5,3" fill="none" marker-end="url(#arrT)"/>'
    inner += '<path d="M 60 220 L 60 332 L 95 332" stroke="#10b981" stroke-width="2" stroke-dasharray="5,3" fill="none" marker-end="url(#arrT)"/>'
    inner += '<text x="20" y="100" fill="#10b981" font-size="11">skip</text>'
    inner += '<text x="20" y="245" fill="#10b981" font-size="11">skip</text>'
    # Description
    inner += '<text x="370" y="60" fill="#f1f5f9" font-size="14" font-weight="bold">Что внутри</text>'
    inner += '<text x="370" y="90" fill="#94a3b8" font-size="12">• MHA: токены смотрят друг на друга</text>'
    inner += '<text x="370" y="110" fill="#94a3b8" font-size="12">• FFN: per-position нелинейность</text>'
    inner += '<text x="370" y="130" fill="#94a3b8" font-size="12">• Residual: x + sublayer(x)</text>'
    inner += '<text x="370" y="150" fill="#94a3b8" font-size="12">• LayerNorm: стабилизация</text>'
    inner += '<text x="370" y="195" fill="#f59e0b" font-size="12" font-weight="bold">Decoder отличается:</text>'
    inner += '<text x="370" y="215" fill="#94a3b8" font-size="12">• Masked self-attention (causal)</text>'
    inner += '<text x="370" y="235" fill="#94a3b8" font-size="12">• + cross-attention к encoder</text>'
    inner += '<text x="370" y="280" fill="#f1f5f9" font-size="12" font-weight="bold">Pre-LN современнее:</text>'
    inner += '<text x="370" y="300" fill="#94a3b8" font-size="11" font-family="monospace">y = x + sublayer(LN(x))</text>'
    inner += '<text x="370" y="345" fill="#f1f5f9" font-size="12" font-weight="bold">Стэк N=6/12/24/+ слоёв</text>'
    inner += '<text x="370" y="365" fill="#94a3b8" font-size="11">— это и есть весь трансформер.</text>'
    return _wrap(inner, '0 0 680 435', 'Архитектура блока трансформера: MHA + FFN + residual + LayerNorm')


def diagram_stft():
    """STFT: waveform → spectrogram."""
    inner = ''
    # Waveform on top
    inner += '<text x="120" y="30" text-anchor="middle" fill="#f1f5f9" font-size="13" font-weight="bold">Waveform x(t)</text>'
    points = []
    import math
    for i in range(160):
        x = 30 + i * 1.2
        y = 70 + 25 * math.sin(i * 0.4) * math.exp(-((i-80)/120)**2) + 8 * math.sin(i * 1.2)
        points.append(f'{x},{y}')
    inner += f'<polyline points="{" ".join(points)}" fill="none" stroke="#6366f1" stroke-width="1.5"/>'
    # Window overlays (3 windows shown)
    for k, x0 in enumerate([50, 110, 170]):
        inner += f'<rect x="{x0}" y="45" width="40" height="55" fill="#f59e0b" opacity="0.15" stroke="#f59e0b" stroke-width="1" stroke-dasharray="3,2"/>'
        inner += f'<text x="{x0 + 20}" y="115" text-anchor="middle" fill="#f59e0b" font-size="10">window {k+1}</text>'
    # Arrow down
    inner += '''<defs><marker id="arrS" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>'''
    inner += '<line x1="120" y1="125" x2="120" y2="155" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrS)"/>'
    inner += '<text x="155" y="145" fill="#94a3b8" font-size="11">FFT per window</text>'
    # Spectrogram (mock matrix with color-coded cells)
    inner += '<text x="120" y="175" text-anchor="middle" fill="#f1f5f9" font-size="13" font-weight="bold">Spectrogram |X(τ, ω)|²</text>'
    rows = 8
    cols = 24
    cell_w = 8
    cell_h = 12
    spec_x = 25
    spec_y = 185
    # Generate fake spectrum values
    for r in range(rows):
        for c in range(cols):
            val = math.exp(-((r-4)/3)**2) * (0.5 + 0.5 * math.sin(c * 0.3 + r * 0.7))
            val = max(0, min(1, val))
            # Map to color: dark blue → cyan → green → yellow → red
            if val < 0.25:
                color = f'rgb({int(15 + val*4*30)},{int(20 + val*4*50)},{int(60 + val*4*60)})'
            elif val < 0.5:
                t = (val - 0.25) * 4
                color = f'rgb({int(20)},{int(120 + t*80)},{int(180 - t*60)})'
            elif val < 0.75:
                t = (val - 0.5) * 4
                color = f'rgb({int(40 + t*200)},{int(200 + t*30)},{int(80)})'
            else:
                t = (val - 0.75) * 4
                color = f'rgb({int(240)},{int(200 - t*120)},{int(80 - t*60)})'
            inner += f'<rect x="{spec_x + c*cell_w}" y="{spec_y + r*cell_h}" width="{cell_w}" height="{cell_h}" fill="{color}"/>'
    # Axis labels
    inner += f'<text x="120" y="{spec_y + rows*cell_h + 18}" text-anchor="middle" fill="#94a3b8" font-size="11">time τ →</text>'
    inner += f'<text x="10" y="{spec_y + rows*cell_h//2}" fill="#94a3b8" font-size="11" transform="rotate(-90 10 {spec_y + rows*cell_h//2})">↑ freq ω</text>'
    # Right side description
    inner += '<text x="300" y="40" fill="#f1f5f9" font-size="14" font-weight="bold">STFT</text>'
    inner += '<text x="300" y="65" fill="#94a3b8" font-size="12">DFT в скользящем окне.</text>'
    inner += '<text x="300" y="85" fill="#94a3b8" font-size="12">Параметры:</text>'
    inner += '<text x="310" y="105" fill="#94a3b8" font-size="11">• window size (FFT size)</text>'
    inner += '<text x="310" y="123" fill="#94a3b8" font-size="11">• hop size (шаг окна)</text>'
    inner += '<text x="310" y="141" fill="#94a3b8" font-size="11">• window function (Hann)</text>'
    inner += '<text x="300" y="175" fill="#f59e0b" font-size="13" font-weight="bold">Trade-off Гейзенберга:</text>'
    inner += '<text x="300" y="195" fill="#94a3b8" font-size="11">короткое окно → точное время,</text>'
    inner += '<text x="300" y="213" fill="#94a3b8" font-size="11">но грубая частота.</text>'
    inner += '<text x="300" y="232" fill="#94a3b8" font-size="11">Δt · Δf ≥ const</text>'
    inner += '<text x="300" y="265" fill="#f1f5f9" font-size="12" font-weight="bold">Дальше: mel-filterbank + log</text>'
    inner += '<text x="300" y="283" fill="#94a3b8" font-size="11">→ log-mel spectrogram</text>'
    inner += '<text x="300" y="301" fill="#94a3b8" font-size="11">(стандартный вход для ASR/TTS).</text>'
    return _wrap(inner, '0 0 540 320', 'STFT: waveform → спектрограмма через скользящее окно')


def diagram_ctc():
    """CTC alignment example."""
    inner = ''
    inner += '<text x="320" y="30" text-anchor="middle" fill="#f1f5f9" font-size="14" font-weight="bold">CTC: blank-token + collapse → alignment без forced alignment</text>'
    # Frame sequence with predictions
    frames = ['h', 'h', '_', 'e', 'e', 'l', 'l', '_', 'l', 'o', 'o']
    colors = {'_': '#475569', 'h': '#6366f1', 'e': '#10b981', 'l': '#f59e0b', 'o': '#ef4444'}
    for i, c in enumerate(frames):
        x = 60 + i * 50
        col = colors[c]
        inner += f'<rect x="{x}" y="60" width="40" height="40" rx="4" fill="{col}" opacity="0.9"/>'
        inner += f'<text x="{x + 20}" y="86" text-anchor="middle" fill="white" font-size="18" font-weight="bold">{c if c != "_" else "—"}</text>'
        inner += f'<text x="{x + 20}" y="120" text-anchor="middle" fill="#94a3b8" font-size="10">t={i+1}</text>'
    # Step 2: collapse repeats
    inner += '<text x="60" y="160" fill="#f1f5f9" font-size="12" font-weight="bold">Step 1. Collapse повторов внутри группы:</text>'
    inner += '<text x="60" y="185" fill="#94a3b8" font-size="13" font-family="monospace">h h _ e e l l _ l o o  →  h _ e l _ l o</text>'
    # Step 3: remove blanks
    inner += '<text x="60" y="220" fill="#f1f5f9" font-size="12" font-weight="bold">Step 2. Удалить blank (_):</text>'
    inner += '<text x="60" y="245" fill="#94a3b8" font-size="13" font-family="monospace">h _ e l _ l o  →  </text>'
    inner += '<text x="245" y="245" fill="#10b981" font-size="14" font-family="monospace" font-weight="bold">"hello"</text>'
    # Explanation
    inner += '<text x="60" y="285" fill="#f1f5f9" font-size="12" font-weight="bold">Зачем blank между двумя L?</text>'
    inner += '<text x="60" y="305" fill="#94a3b8" font-size="11">Чтобы сохранить двойную L в "hello", между ними должен быть blank.</text>'
    inner += '<text x="60" y="323" fill="#94a3b8" font-size="11">Иначе collapse повторов слил бы их в одну L.</text>'
    inner += '<text x="60" y="355" fill="#f59e0b" font-size="12" font-weight="bold">CTC loss = − log Σ_π P(π | x), где π — все валидные выравнивания.</text>'
    inner += '<text x="60" y="373" fill="#94a3b8" font-size="11">Сумма экспоненциально многих путей считается forward-backward DP за O(T · L).</text>'
    return _wrap(inner, '0 0 680 395', 'CTC alignment: blank-token, collapse и сумма по выравниваниям')


def diagram_kd():
    """Knowledge distillation: teacher-student."""
    inner = ''
    inner += '''<defs><marker id="arrKD" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"/></marker></defs>'''
    # Teacher (large)
    inner += '<rect x="50" y="70" width="180" height="120" rx="12" fill="#6366f1" opacity="0.85"/>'
    inner += '<text x="140" y="110" text-anchor="middle" fill="white" font-size="16" font-weight="bold">Teacher</text>'
    inner += '<text x="140" y="135" text-anchor="middle" fill="white" font-size="12" opacity="0.85">large, slow,</text>'
    inner += '<text x="140" y="153" text-anchor="middle" fill="white" font-size="12" opacity="0.85">pretrained, frozen</text>'
    inner += '<text x="140" y="175" text-anchor="middle" fill="white" font-size="11" opacity="0.85">N params</text>'
    # Student (small)
    inner += '<rect x="430" y="95" width="120" height="80" rx="10" fill="#10b981" opacity="0.9"/>'
    inner += '<text x="490" y="125" text-anchor="middle" fill="white" font-size="14" font-weight="bold">Student</text>'
    inner += '<text x="490" y="145" text-anchor="middle" fill="white" font-size="11" opacity="0.85">small, fast</text>'
    inner += '<text x="490" y="160" text-anchor="middle" fill="white" font-size="10" opacity="0.85">n &lt;&lt; N params</text>'
    # Input
    inner += '<text x="20" y="135" fill="#94a3b8" font-size="13" font-family="monospace">x</text>'
    inner += '<line x1="30" y1="130" x2="48" y2="130" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrKD)"/>'
    inner += '<line x1="350" y1="135" x2="428" y2="135" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrKD)"/>'
    inner += '<line x1="20" y1="135" x2="20" y2="220" stroke="#94a3b8" stroke-width="2"/>'
    inner += '<line x1="20" y1="220" x2="428" y2="220" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrKD)"/>'
    # Outputs (soft labels)
    inner += '<rect x="245" y="105" width="100" height="50" rx="6" fill="#334155" stroke="#f59e0b" stroke-width="2"/>'
    inner += '<text x="295" y="125" text-anchor="middle" fill="#f1f5f9" font-size="12">soft labels</text>'
    inner += '<text x="295" y="144" text-anchor="middle" fill="#94a3b8" font-size="11">p_T (temp τ)</text>'
    inner += '<line x1="230" y1="130" x2="245" y2="130" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrKD)"/>'
    # Loss arrows
    inner += '<line x1="345" y1="130" x2="490" y2="195" stroke="#f59e0b" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrKD)"/>'
    inner += '<text x="395" y="170" fill="#f59e0b" font-size="11" font-weight="bold">KL divergence</text>'
    inner += '<text x="395" y="186" fill="#f59e0b" font-size="10">(distillation loss)</text>'
    # Hard CE
    inner += '<rect x="480" y="225" width="120" height="40" rx="6" fill="#334155" stroke="#ef4444" stroke-width="2"/>'
    inner += '<text x="540" y="245" text-anchor="middle" fill="#f1f5f9" font-size="11">y_true (hard)</text>'
    inner += '<line x1="490" y1="220" x2="540" y2="225" stroke="#ef4444" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrKD)"/>'
    # Final
    inner += '<text x="50" y="310" fill="#f1f5f9" font-size="13" font-weight="bold">L = α · CE(y, p_S) + (1−α) · τ² · KL(p_T || p_S)</text>'
    inner += '<text x="50" y="335" fill="#94a3b8" font-size="11">τ² компенсирует масштаб градиентов через softmax с температурой.</text>'
    inner += '<text x="50" y="353" fill="#94a3b8" font-size="11">«Dark knowledge» в soft labels: распределение по непобедившим классам несёт инфу.</text>'
    return _wrap(inner, '0 0 680 380', 'Knowledge Distillation: teacher → soft labels → student')


def all_diagrams():
    return {
        'nn_composition': diagram_nn_composition(),
        'backprop': diagram_backprop(),
        'convolution': diagram_convolution(),
        'resnet': diagram_resnet(),
        'unet': diagram_unet(),
        'rnn': diagram_rnn(),
        'lstm': diagram_lstm(),
        'attention': diagram_attention(),
        'transformer': diagram_transformer_block(),
        'stft': diagram_stft(),
        'ctc': diagram_ctc(),
        'kd': diagram_kd(),
    }


if __name__ == '__main__':
    d = all_diagrams()
    for k, v in d.items():
        print(f'== {k} ({len(v)} chars) ==')
