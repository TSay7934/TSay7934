"""Turn a local image into a font-independent Braille or pixel wordmark."""
from base64 import b64encode
from io import BytesIO
from PIL import Image, ImageChops, ImageEnhance, ImageOps

# Unicode Braille dot weights, read in raster order, row by row.
BITS = ((1, 8), (2, 16), (4, 32), (64, 128))


def prepare(blob, cfg):
    with Image.open(BytesIO(blob)) as src:
        if src.width * src.height > 32_000_000:
            raise ValueError("Resize artwork to under 32 megapixels first.")
        im = ImageOps.exif_transpose(src).convert("RGBA")
    im.thumbnail((1024, 1024))
    if cfg["trim"]:
        w, h = im.size
        if im.getextrema()[3][0] == 0:
            box = im.getbbox()
        else:
            top = im.getpixel((0, 0))
            diff = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, top[:3]))
            box = diff.convert("L").point(lambda p: 255 if p > 20 else 0).getbbox()
        if box and box[2] - box[0] >= w * 0.1 and box[3] - box[1] >= h * 0.1:
            im = im.crop(box)
    return im


def raster(im, cfg, width, multiple):
    # Fit a wide logotype and a square portrait in the same frame.
    w, h = im.size
    height = max(multiple, round(width * min(h / w, 1.55) / multiple) * multiple)
    width = max(2, round(min(width, height * w / h) / 2) * 2)
    im = im.resize((width, height), Image.Resampling.LANCZOS)
    light = ImageOps.grayscale(im)
    if cfg["invert"]:
        light = ImageOps.invert(light)
    light = Image.composite(light, Image.new("L", im.size), im.getchannel("A"))
    light = ImageOps.autocontrast(light, cutoff=1)
    return ImageEnhance.Contrast(light).enhance(cfg["contrast"])


def braille(im, cfg):
    mono = raster(im, cfg, 2 * cfg["columns"], 4)
    hist = mono.histogram()
    photo = sum(hist[40:216]) > 0.17 * sum(hist)
    dither = cfg["dither"] == "on" or (cfg["dither"] == "auto" and photo)
    data = mono.convert("1", dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    px = data.load()
    lines = []
    for y in range(0, data.height, 4):
        line = ""
        for x in range(0, data.width, 2):
            bits = sum(weight for dy, row in enumerate(BITS) for dx, weight in enumerate(row)
                       if px[x + dx, y + dy])
            line += chr(0x2800 + bits)
        lines.append(line)
    return lines


def draw_logo(im, lines, cfg, ink, wide, tall):
    mode = cfg["mode"]
    if mode == "original":
        buff = BytesIO()
        im.save(buff, format="PNG")
        uri = b64encode(buff.getvalue()).decode("ascii")
        return (f'<image x="{-wide/2}" y="{-tall/2}" width="{wide}" height="{tall}" '
                f'preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{uri}"/>')
    paths = []
    mass = mx = my = 0
    if mode == "braille":
        w, h = len(lines[0]) * 2, len(lines) * 4
        dots = []
        for cy, line in enumerate(lines):
            for cx, c in enumerate(line):
                for dy, row in enumerate(BITS):
                    for dx, bit in enumerate(row):
                        if (ord(c) - 0x2800) & bit:
                            # Round caps draw every dot. No dependency on font coverage.
                            x, y = 2*cx + dx, 4*cy + dy
                            dots.append(f"M{x} {y}h.01")
                            mass += 1
                            mx += x + .5
                            my += y + .5
        paths.append(f'<path d="{"".join(dots)}" fill="none" stroke="{ink}" '
                     'stroke-width=".83" stroke-linecap="round"/>')
    elif mode == "pixel":
        pic = raster(im, cfg, cfg["pixel_width"], 1)
        w, h = pic.size
        levels = [[] for _ in range(8)]
        for y in range(h):
            for x in range(w):
                light = round(7 * pic.getpixel((x, y)) / 255)
                levels[light].append(f"M{x} {y}h.9v.9h-.9z")
                mass += light
                mx += light * (x + .45)
                my += light * (y + .45)
        for i, chunks in enumerate(levels[1:], 1):
            if chunks:
                paths.append(f'<path fill="{ink}" opacity="{i/7:.3f}" d="{"".join(chunks)}"/>')
    else:
        raise ValueError("art.mode must be braille, pixel or original")
    scale = min(wide / w, tall / h)
    offset = 0.5 if mode == "braille" else 0
    # Bound the correction for photographs with large bright areas on one side.
    tx = ty = 0
    if mass and cfg.get("optical_center", True):
        tx = max(-10, min(10, scale * (w/2 - mx/mass)))
        ty = max(-10, min(10, scale * (h/2 - my/mass)))
    return (f'<g transform="translate({tx:.2f} {ty:.2f}) scale({scale:.5f}) translate({offset-w/2} {offset-h/2})">'
            + "".join(paths) + "</g>")
