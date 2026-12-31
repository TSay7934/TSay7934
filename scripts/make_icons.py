"""Optional rebuild tool. Requires fonttools and the matching Nerd Fonts release."""
import gzip
import json
from pathlib import Path
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont


def convert(font_path, index_path):
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    index = json.loads(Path(index_path).read_bytes())
    metadata = index.pop("METADATA")
    paths, names = {}, {}
    for name, item in sorted(index.items()):
        code = item["code"].lower()
        if code not in paths:
            glyph = glyphs[cmap[int(code, 16)]]
            bounds = BoundsPen(glyphs)
            glyph.draw(bounds)
            if not bounds.bounds:
                continue
            x0, y0, x1, y1 = bounds.bounds
            size = max(x1-x0, y1-y0)
            if size <= 0:
                continue
            factor = 1024 / size
            pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
            glyph.draw(TransformPen(pen, (factor, 0, 0, -factor,
                                        512-factor*(x0+x1)/2, 512+factor*(y0+y1)/2)))
            paths[code] = pen.getCommands()
        names[name] = code
    data = dict(version=metadata["version"], names=names, paths=paths)
    path = Path(__file__).resolve().parents[1]/"data"/"nerd-icons.json.gz"
    path.write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))
    print(len(names), "names,", len(paths), "outlines,", path.stat().st_size, "bytes")


if __name__ == "__main__":
    convert(*sys.argv[1:])
