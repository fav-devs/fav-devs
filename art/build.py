"""Draws the pictures in the README from the portfolio's own letters, colours and stack list.

    pip install fonttools brotli
    python3 art/build.py <path to a checkout of fav-devs/favdevs>

Text is drawn as outlines, because GitHub does not load fonts inside images.
"""
import json, math, re, sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SITE, OUT = Path(sys.argv[1]), Path(__file__).parent
LAB = SITE / 'src/lab'
r = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')

COLOR = {a or b: (bg, ink) for a, b, bg, ink in re.findall(r"^  (?:'([\w-]+)'|(\w+)): \{ bg: '(#\w+)', ink: '(#\w+)' \}", (LAB / 'colors.ts').read_text(), re.M)}
ICONS = json.loads((LAB / 'shared/icons.json').read_text())
NAME = {'sociona': 'Sociona', 'clevaly': 'Clevaly', 'stencil': 'Stencil', 'glyph': 'Glyph', 'kovr-platform': 'KOVR', 'pocket-monitor': 'Pocket Monitor', 'social-loop': 'SocialLoop', 'sortie': 'Sortie', 'kovrpay': 'KovrPay', 'lo-cal': 'Lo-cal', 'favdevs': 'This portfolio', 'home-edge': 'Home-Edge', 'able2': 'AbleLED', 'portos': 'PortOS', 'proompter': 'Proompter', 'macbuild': 'macbuild', 'less': 'Less', 'parley': 'Parley', 'omni-lab': 'Omni Lab', 'sondr': 'Sondr', 'wsm': 'WSM', 'cuecard': 'Cuecard', 'iphone-link': 'iPhone Link'}

FONTS = {}
def text(s, x, y, size, weight=700, anchor='start'):
    """A line of Gabarito as one path, and its width."""
    if weight not in FONTS:
        f = instantiateVariableFont(TTFont(LAB / 'fonts/gabarito.woff2'), {'wght': weight})
        FONTS[weight] = (f, f.getGlyphSet(), f.getBestCmap())
    f, glyphs, cmap = FONTS[weight]
    k = size / f['head'].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    width = sum(glyphs[n].width for n in names) * k
    x -= {'start': 0, 'middle': width / 2, 'end': width}[anchor]
    pen = SVGPathPen(glyphs, ntos=lambda v: r(v))
    for n in names:
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyphs[n].width * k
    return pen.getCommands(), width


# 1. The zoom: every world is a name, and the next one waits inside a letter of it ----------------

W, H = 1200, 400
HOLD, ZOOM, STEPS = 1.7, 1.5, 22
G = json.loads((LAB / 'inside/glyphs.json').read_text())
CAP = G['asc']
WORLDS = [('Favour', '#ffffff', '#0c0c0d')] + [(NAME[s], *COLOR[s]) for s in ('sociona', 'clevaly', 'glyph', 'sondr', 'kovr-platform', 'parley')]

def scaled(d, x, y, s):
    out, i = [], 0
    for t in re.findall(r'[A-Za-z]|-?[\d.]+', d):
        if t.isalpha():
            assert t in 'MLQCZ', t
            out.append(t); i = 0
        else:
            out.append(r(float(t) * s + (x if i % 2 == 0 else y))); i += 1
    return re.sub(r' ?([A-Z]) ?', r'\1', ' '.join(out))

def outline(d):
    """Points along a closed path of lines and quadratic curves."""
    pts, cur = [], (0, 0)
    for c, a in re.findall(r'([MLQ])([^A-Z]*)', d):
        v = [float(n) for n in re.findall(r'-?[\d.]+', a)]
        p = list(zip(v[::2], v[1::2]))
        if c == 'Q':
            for t in (i / 12 for i in range(1, 13)):
                pts.append(tuple((1 - t) ** 2 * cur[k] + 2 * t * (1 - t) * p[0][k] + t * t * p[1][k] for k in (0, 1)))
        else:
            pts.append(p[0])
        cur = p[-1]
    return pts

def world(name, bg, ink):
    track = -0.035
    wide = sum(G['g'][c]['a'] + track for c in name) - track
    low = 0.21 if any(c in 'gpqy' for c in name) else 0
    s = min(W * 0.93 / wide, H * 0.8 / (CAP + low))
    x, y = (W - wide * s) / 2, (H + (CAP - low) * s) / 2
    d, holes = '', []
    for c in name:
        g = G['g'][c]
        d += scaled(g['p'], x, y, s)
        holes += [(h['r'], scaled(h['p'], x, y, s), x + h['x'] * s, y + h['y'] * s) for h in g['h']]
        x += (g['a'] + track) * s
    _, hole, cx, cy = max(holes)
    # the largest screen that fits in the hole
    f = min(max(abs(px - cx) / (W / 2), abs(py - cy) / (H / 2)) for px, py in outline(hole)) * 0.97
    px, py = (cx - f * W / 2) / (1 - f), (cy - f * H / 2) / (1 - f)
    big = f'M{-3 * W} {-9 * H}H{4 * W}V{10 * H}H{-3 * W}Z'
    return dict(bg=bg, ink=ink, d=d, hole=hole, big=big, f=f, p=(px, py))

def about(p, k):
    return k, p[0] * (1 - k), p[1] * (1 - k)

def inside(a, b):
    return a[0] * b[0], a[1] + a[0] * b[1], a[2] + a[0] * b[2]

def zoom():
    ws = [world(*w) for w in WORLDS]
    n = len(ws)
    total = n * (HOLD + ZOOM)
    css = lambda m: f'translate({m[1]:.3f}px,{m[2]:.3f}px) scale({m[0]:.6g})'
    style, body = [], []
    # the last two are the first two again, so the end is the beginning
    for i in reversed(range(n + 2)):
        w = ws[i % n]
        frames = []
        for step in range(max(0, i - 2), min(i, n - 1) + 1):
            for j in range(STEPS + 1):
                t = j / STEPS
                e = t * t * (3 - 2 * t)
                a = ws[step]
                m = about(a['p'], (1 / a['f']) ** e)
                for deeper in range(step, i):
                    m = inside(m, about(ws[deeper % n]['p'], ws[deeper % n]['f']))
                at = (step * (HOLD + ZOOM) + HOLD + t * ZOOM) / total * 100
                if j == 0:
                    frames.append(((step * (HOLD + ZOOM)) / total * 100, m))
                frames.append((at, m))
        first, last = frames[0][0], frames[-1][0]
        k = []
        if first > 0:
            k.append(f'0%,{first - .002:.3f}%{{opacity:0;transform:{css(frames[0][1])}}}')
        for q, (at, m) in enumerate(frames):
            k.append(f'{at:.3f}%{{opacity:1;transform:{css(m)}}}')
        if last < 99.99:
            k.append(f'{last + .002:.3f}%,to{{opacity:0;transform:{css(frames[-1][1])}}}')
        still = f'opacity:1;transform:{css(frames[0][1])}' if i < 3 else 'opacity:0'
        style.append(f'@keyframes w{i}{{{"".join(k)}}}#w{i}{{{still};animation:w{i} {total:.2f}s linear infinite}}')
        body.append(f'<g id="w{i}"><path fill="{w["bg"]}" fill-rule="evenodd" d="{w["big"]}{w["hole"]}"/><path fill="{w["ink"]}" d="{w["d"]}"/></g>')
    style.append('@media (prefers-reduced-motion:reduce){g{animation:none!important}}')
    names = ', '.join(w[0] for w in WORLDS[1:])
    (OUT / 'zoom.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Favour. A slow zoom through the letters into {names}, and back.">'
        f'<style>{"".join(style)}</style><clipPath id="c"><rect width="{W}" height="{H}" rx="26"/></clipPath><g clip-path="url(#c)">{"".join(body)}</g></svg>\n')


# 2. The keyboard: one picture per key, so each can be a link --------------------------------------

ROWS = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']
KEYS = {'w': 'wsm', 'e': 'pocket-monitor', 'r': 'sortie', 't': 'favdevs', 'y': 'portos', 'u': 'cuecard', 'i': 'iphone-link', 'o': 'omni-lab', 'p': 'parley', 'a': 'able2', 's': 'sociona', 'd': 'sondr', 'g': 'glyph', 'h': 'home-edge', 'j': 'lo-cal', 'k': 'kovr-platform', 'l': 'less', 'x': 'social-loop', 'c': 'clevaly', 'v': 'kovrpay', 'b': 'proompter', 'n': 'stencil', 'm': 'macbuild'}
OWN = {'f': 'Favour', 'q': 'Ask my AI'}
WIDE = [('instagram', 'Instagram', '#b02068'), ('youtube', 'YouTube', '#c4001d'), ('tiktok', 'TikTok', '#17181b'), ('x', 'X', '#17181b'), ('linkedin', 'LinkedIn', '#0a55a0'), ('contact', 'Say hello', '#ffc21a')]

def cap(w, bg, ink, inner, label, delay=None):
    move = '' if delay is None else (
        '<style>.k{animation:k 9s %.2fs infinite}@keyframes k{0%%,1.6%%,4%%,to{transform:none}2.4%%{transform:translateY(7px)}}'
        '@media (prefers-reduced-motion:reduce){.k{animation:none}}</style>' % delay)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 104" width="{w}" height="104" role="img" aria-label="{label}">{move}'
            f'<rect x="3" y="10" width="{w - 6}" height="91" rx="17" fill="{bg}"/><rect x="3" y="10" width="{w - 6}" height="91" rx="17" fill="#000" fill-opacity=".3"/>'
            f'<g class="k"><rect x="3" y="3" width="{w - 6}" height="86" rx="17" fill="{bg}" stroke="#808080" stroke-opacity=".4" stroke-width="1.5"/>{inner}</g></svg>\n')

def keys():
    for ch in ''.join(ROWS):
        slug = KEYS.get(ch)
        bg, ink = COLOR[slug] if slug else ('#ffffff', '#17181b')
        name = NAME[slug] if slug else OWN.get(ch, '')
        d, _ = text(ch.upper(), 14, 42, 40, 800)
        lines = name.split(' ') if name.count(' ') == 1 and len(name) > 9 else [name] if name else []
        if ch == 'q': lines = ['Ask', 'my AI']
        size = min([17.0] + [17 * 76 / text(l, 0, 0, 17)[1] for l in lines])
        for i, l in enumerate(lines):
            d += text(l, 14, 77 - (len(lines) - 1 - i) * 16, size)[0]
        order = 'favour'.find(ch)
        (OUT / f'keys/{ch}.svg').write_text(cap(100, bg, ink, f'<path fill="{ink}" d="{d}"/>', name or ch.upper(), 1 + order * .22 if order >= 0 else None))
    for key, name, bg in WIDE:
        ink = '#17181b' if key == 'contact' else '#ffffff'
        x, inner = 18, ''
        if key in ICONS:
            box, svg = ICONS[key][:2]
            side = float(box.split()[2])
            inner, x = f'<g fill="{ink}" transform="translate(18 34) scale({r(24 / side)})">{svg}</g>', 50
        size = min(24, 24 * (166 - x - 14) / text(name, 0, 0, 24)[1])
        inner += f'<path fill="{ink}" d="{text(name, x, 54, size)[0]}"/>'
        (OUT / f'keys/{"x-social" if key == "x" else key}.svg').write_text(cap(166, bg, ink, inner, name))


# 3. What the projects have in common ---------------------------------------------------------------

def light(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]

def common():
    block = (LAB / 'shared/builtWith.ts').read_text().split('= {', 1)[1].split('\n}', 1)[0]
    tech = {(a or b): re.findall(r"'([\w-]+)'", v) for a, b, v in re.findall(r"^  (?:'([^']+)'|(\w+)): \[([^\]]*)\]", block, re.M)}
    left, right = list(tech), list(NAME)
    mean = lambda v: sum(v) / len(v)
    for _ in range(12):
        y = {t: i / len(left) for i, t in enumerate(left)}
        right.sort(key=lambda s: mean([y[t] for t in tech if s in tech[t]]))
        z = {s: i / len(right) for i, s in enumerate(right)}
        left.sort(key=lambda t: mean([z[s] for s in tech[t]]))
    w, h, top = 1000, 660, 16
    ly = lambda i: top + (h - 2 * top) * (i + .5) / len(left)
    ry = lambda i: top + (h - 2 * top) * (i + .5) / len(right)
    for mode, page, ink in (('light', '#ffffff', '#17181b'), ('dark', '#0d1117', '#f0f3f6')):
        def seen(s):
            c = lambda a: (max(light(a), light(page)) + .05) / (min(light(a), light(page)) + .05)
            return next((a for a in COLOR[s] if c(a) > 1.9), ink)
        lines, words, pills = [], '', []
        start, end = {}, {}
        for i, t in enumerate(left):
            d, wide = text(t, 0, ly(i) + 7, 21)
            n, more = text(str(len(tech[t])), wide + 9, ly(i) + 7, 15, 500)
            words += d + n
            start[t] = wide + 9 + more + 10
        for i, s in enumerate(right):
            bg, fg = COLOR[s]
            d, wide = text(NAME[s], w - 12, ry(i) + 5.5, 16, 700, 'end')
            end[s] = w - wide - 24
            pills.append(f'<rect x="{r(end[s])}" y="{r(ry(i) - 12)}" width="{r(wide + 23)}" height="24" rx="12" fill="{bg}" stroke="#808080" stroke-opacity=".45"/><path fill="{fg}" d="{d}"/>')
        for j, s in enumerate(right):
            d = ''.join(f'M{r(start[t])} {r(ly(i))}C{r(w * .5)} {r(ly(i))} {r(w * .5)} {r(ry(j))} {r(end[s])} {r(ry(j))}' for i, t in enumerate(left) if s in tech[t])
            lines.append(f'<path stroke="{seen(s)}" d="{d}"/>')
        label = 'Lines from each tool to the projects built with it. ' + ', '.join(f'{t} {len(v)}' for t, v in tech.items())
        (OUT / f'common-{mode}.svg').write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<g fill="none" stroke-width="1.7" stroke-opacity=".72">{"".join(lines)}</g><path fill="{ink}" d="{words}"/>{"".join(pills)}</svg>\n')

zoom()
keys()
common()
for f in sorted(OUT.glob('*.svg')):
    print(f.name, f.stat().st_size // 1024, 'KB')
print('keys', sum(f.stat().st_size for f in OUT.glob('keys/*.svg')) // 1024, 'KB')
