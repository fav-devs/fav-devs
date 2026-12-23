"""Text as outlines, because GitHub does not load fonts inside images."""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).parent
r = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')

FONTS = {}
def text(s, x, y, size, weight=700, anchor='start'):
    """A line of Gabarito as one path, and its width."""
    if weight not in FONTS:
        f = instantiateVariableFont(TTFont(HERE / 'fonts/gabarito.woff2'), {'wght': weight})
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
