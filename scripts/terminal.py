"""Render full previews and independently linkable GitHub README rows."""
import re
import unicodedata
from html import escape
from urllib.parse import quote

import calendar_svg
import stack
from art import draw_logo

ICONS = {
    "stack": "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
    "external": "M5 19 19 5M6 5h13v13",
    "terminal": "M4 5l7 7-7 7M13 19h8",
    "user": "M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2",
    "calendar": "M3 5h18v16H3zM3 10h18M7 3v4M17 3v4M7 14h2M13 14h2M7 17h2",
    "repo": "M5 4a2 2 0 0 1 2-2h12v16H7a2 2 0 0 0 0 4h12M5 4v16M10 2v8l2-2 2 2V2",
    "box": "M12 2 2.7 7v10L12 22l9.3-5V7zM3 7l9 5 9-5M12 12v10M7 5l9.5 5",
    "code": "M7 6l-6 6 6 6m10 0 6-6-6-6M14 3l-4 18",
    "pin": "M20 10q0 5-8 12-8-7-8-12a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "star": "M12 2l3.1 6.5 7.1 1-5.1 5 .9 7-6-3.4-6 3.4.9-7-5.1-5 7.1-1z",
    "cpu": "M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
    "snake": "M22 6h-3M5 19h12a2.5 2.5 0 1 0 0-5H7a4.5 4.5 0 0 1 0-9h5M12 7h3a2 2 0 0 0 0-4h-3z",
    "branch": "M6 3v13m3 3a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M18 9q0 7-9 8",
    "file": "M5 2h9l5 5v15H5zM14 2v6h5M8 13h8M8 17h6",
    "chevron": "M8 4l8 8-8 8",
}


def units(text):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def fit(text, limit):
    if units(text) <= limit:
        return text
    while text and units(text) > limit-1:
        text = text[:-1]
    return text + "…"


def mix(a, b, t):
    rgb = [round((1-t)*int(a[i:i+2], 16) + t*int(b[i:i+2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{x:02x}" for x in rgb)


def select_projects(profile, data):
    """Resolve configured names against public candidates, preserving priority."""
    requested = profile.get("projects", [])
    if not isinstance(requested, list) or not all(isinstance(v, str) for v in requested):
        raise ValueError("profile.projects must be a list of repository names")
    available = data.get("projects", [data.get("project", "")])
    public = {name.casefold(): name for name in available if name}
    selected = []
    for raw in requested or available:
        name = public.get(raw.strip().casefold())
        if name and name not in selected:
            selected.append(name)
            if len(selected) == 3:
                break
    return selected


class Terminal:
    def __init__(self, config, data, mobile):
        self.cfg, self.data, self.mobile = config, data, mobile
        self.w, self.pad = (464, 24) if mobile else (960, 40)
        theme = config["theme"]
        self.theme = theme
        self.bg, self.panel, self.border, self.fg, self.muted, self.accent, self.levels = (
            theme[k] for k in ("background", "panel", "border", "text", "muted", "accent", "levels"))
        fonts = config["fonts"]
        latin = fonts["latin"]
        chinese = fonts["chinese"]
        self.regular = escape(f"{latin}, {chinese}, monospace")
        self.chinese = escape(f"{chinese}, {latin}, sans-serif")
        self.mono = escape(f"{fonts['mono']}, {chinese}, monospace")
        self.parts, self.css = [], []
        self.add = self.parts.append
        self.facts = {k: str(v) for k, v in data.items() if k not in ("calendar", "languages")}
        self.facts["theme"] = theme["name"]
        self.projects = select_projects(config["profile"], data)
        self.facts["projects"] = ", ".join(self.projects)
        self.facts["project"] = self.projects[0] if self.projects else ""
        self.stack = stack.resolve(config["profile"].get("stack", stack.DEFAULT))
        self.facts["stack"] = " · ".join(name for name, _ in self.stack)
        self.links = []
        self.slices = {}

    def expand(self, value):
        return " ".join(re.sub(r"\{(\w+)\}", lambda m: self.facts[m[1]], value).split())

    def label(self, x, y, value, size=18, color=None, *, weight=400, end=False, center=False, span=None, mono=False):
        extra = ' text-anchor="end"' if end else ' text-anchor="middle"' if center else ""
        if span:
            extra += f' textLength="{span:.2f}" lengthAdjust="spacingAndGlyphs"'
        if mono:
            extra += f' font-family="{self.mono}"'
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or self.fg}" '
                 f'font-weight="{weight}" xml:space="preserve"{extra}>{escape(str(value))}</text>')

    def rect(self, x, y, w, h, color, r=0):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{color}"/>')

    def icon(self, key, x, y, size, color=None, weight=1.85):
        self.add(f'<path transform="translate({x-size/2} {y-size/2}) scale({size/24:.4f})" '
                 f'd="{ICONS[key]}" fill="none" stroke="{color or self.accent}" stroke-width="{weight}" '
                 'stroke-linecap="round" stroke-linejoin="round"/>')

    def rule(self, y):
        self.rect(self.pad, y, self.w-2*self.pad, 1, self.border)

    def header(self):
        self.rect(0, 0, self.w, 52, self.panel)
        self.rect(0, 51, self.w, 1, self.border)
        for i in range(3):
            self.add(f'<circle cx="{24+i*19}" cy="26" r="5.8" fill="{mix(self.fg,self.border,i*.4)}"/>')
        self.icon("terminal", self.w/2-48, 26, 19, self.muted, 2.2)
        self.label(self.w/2-30, 31, "~/profile", 16, self.fg)
        if self.theme["moons"]:
            for i in range(-2, 3):
                self.add(f'<g transform="translate({self.w-72+i*22} 26) scale({1 if i<0 else -1} 1)">')
                self.add(f'<circle r="6.4" fill="{self.fg if not i else self.border}"/>')
                if i:
                    inner = "A4 6.4 0 0 0 0-6.4" if abs(i)==2 else "A2 6.4 0 0 1 0-6.4"
                    self.add(f'<path d="M0-6.4A6.4 6.4 0 0 1 0 6.4{inner}" fill="{self.fg}"/>')
                self.add("</g>")

    def artwork(self, cx, cy, image, lines):
        cfg = self.cfg["art"]
        start = len(self.parts)
        self.add(f'<g transform="translate({cx} {cy}) scale({.93 if self.mobile else 1})">')
        if cfg["orbit"]:
            self.add(f'<g fill="none" stroke="{mix(self.border,self.muted,.33)}" transform="rotate(-9)">'
                     '<ellipse rx="207" ry="106"/>'
                     '<ellipse rx="216" ry="115" stroke-dasharray="2 7" opacity=".68"/>'
                     '</g>')
            for x, y, r in [(-182,-64,5),(-115,-105,3.3),(-62,-79,6.2),(184,67,4.6),
                            (111,-61,6.5),(139,92,8),(42,107,3.4),(183,-101,4),(-202,19,3),(-174,110,3),(-109,63,5.5)]:
                self.add(f'<path transform="translate({x} {y}) scale({r})" fill="{self.fg}" '
                         'd="M0-1Q.07-.09.86 0Q.07.09 0 1Q-.07.09-.86 0Q-.07-.09 0-1Z"/>')
            for x, y in [(-138,-78),(-95,-91),(-44,-99),(61,-79),(89,-70),(145,-44),(166,45),(102,99),(-198,-44),
                         (-184,-37),(-153,80),(-131,49),(-83,75),(-91,114),(161,79),(10,-115),(199,40),(38,86)]:
                self.add(f'<circle cx="{x}" cy="{y}" r="1.25" fill="{self.muted}"/>')
            self.add(f'<g transform="rotate(-9)" fill="{self.accent}">'
                     '<circle cx="136.5" cy="-79.68" r="6.6"/>'
                     '<circle cx="-169" cy="71.62" r="3.5"/></g>')
        dx, dy = float(cfg.get("offset_x", 0)), float(cfg.get("offset_y", 0))
        self.add(f'<g class="glow" transform="translate({dx} {dy})">')
        self.add(draw_logo(image, lines, cfg, self.accent, 296 if cfg["orbit"] else 388, 202))
        self.add("</g></g>")
        self.art_parts = self.parts[start:]
        self.art_bottom = cy + 128
        self.css.append("@keyframes breathe{from{opacity:.82}to{opacity:1}}.glow{animation:breathe 3s ease-in-out infinite alternate}")

    def hero(self, image, lines):
        p = self.pad
        self.icon("chevron", p+8, 93, 23, self.accent, 3.7)
        self.label(p+29, 100, "fastfetch", 22, weight=700)
        rows = []
        config_rows = self.cfg["profile"]["rows"]
        x = p if self.mobile else 514
        longest = max((units(name) for _, name, template in config_rows if self.expand(template)), default=0)
        val_x = x + max(132, min(177, 54+11*longest))
        for key, name, template in config_rows:
            if template == "{projects}":
                for i, project in enumerate(self.projects):
                    url = f'https://github.com/{quote(self.data["login"], safe="")}/{quote(project, safe="")}'
                    rows.append((key if not i else None, name if not i else "", project, url))
            elif template == "{stack}":
                for i, line in enumerate(stack.lines(self.stack, self.w-p-val_x, units, fit)):
                    rows.append((key if not i else None, name if not i else "", line, None))
            elif value := self.expand(template):
                rows.append((key, name, value, None))
        h = 106 + sum(36 if url else 34 for _, _, _, url in rows)
        if self.mobile:
            self.artwork(self.w/2, 234, image, lines)
            x, top, bottom = p, 375, 375+h
        else:
            x, top, bottom = 514, 126+max(0, 242-h)/2, 126+max(242, h)
            self.artwork(249, (bottom+124)/2, image, lines)
        length = self.w - x - p
        login = self.data["login"]
        fs = min(34, (length-99) / (.61*len(login)))
        self.label(x, top+28, login, round(fs, 2), self.accent, weight=700, span=fs*.605*len(login))
        self.label(x+fs*.605*len(login)+3, top+28, "@github", 22, self.muted)
        self.rect(x, top+45, length, 1, self.border)
        y0 = int(top + 54)
        for key, name, value, url in rows:
            height = 36 if url else 34
            y = y0 + height//2 + 7
            start = len(self.parts)
            if key:
                self.icon(key, x+10, y-6, 20, self.fg)
                self.label(x+34, y, fit(name, (val_x-x-40)/11), 18, self.muted, mono=True)
            if isinstance(value, list):
                stack.draw(self, value, val_x, y)
                y0 += height
                continue
            text = fit(value, (self.w-p-val_x-(24 if url else 0))/11.5)
            if url:
                self.add(f'<a href="{escape(url)}" data-top="{y0}" data-height="{height}">')
            self.label(val_x, y, text, 19, mono=True)
            if url:
                self.icon("external", val_x + units(text)*11 + 12, y-6, 15, self.muted, 2.2)
                self.add("</a>")
                self.links.append((value, url, y0, height, start, len(self.parts)))
            y0 += height
        for j in range(8):
            c = mix(self.levels[0], self.fg, j / 7) if j < 7 else self.accent
            self.rect(x+j*38, top+h-18, 34, 16, c, 2)
        return bottom

    def typing(self, y):
        cfg = self.cfg["typing"]
        lines = [self.expand(line) for line in cfg["lines"] if self.expand(line)]
        if not lines:
            return y+20
        fs = 19 if self.mobile else 21
        y += 42
        self.icon("chevron", self.pad+8, y-7, 23, self.accent, 3.7)
        self.label(self.pad+29, y, "echo", fs, self.muted)
        x = self.pad + 29 + fs*3
        t, hold, erase = (cfg[k+"_seconds"] for k in ("type", "hold", "erase"))
        # Keep the vintage cursor on the baseline like a lower half block.
        cw, chgt, top = {
            "vintage": (round(.62*fs), round(.44*fs), -round(.30*fs)),
            "block": (round(.55*fs), fs, 4-fs),
            "bar": (2, fs, 4-fs),
        }[cfg.get("cursor", "vintage")]
        period = t + hold + erase + .45
        total = len(lines)*period
        for i, line in enumerate(lines):
            line = '"' + fit(line, int((self.w-self.pad-x-18) / (.56*fs))-2) + '"'
            # Give CJK glyphs two cells. Toggle entire glyphs rather than sliding
            # a rectangular clip through proportional punctuation and Hanzi.
            delay = i*period - total - t - .25
            args = f'{total:.4f}s step-end {delay:.4f}s infinite'
            self.css.append(f'@keyframes show{i}{{0%{{opacity:1}}{100*period/total:.5f}%,100%{{opacity:0}}}}')
            self.add(f'<g transform="translate({x} {y})" opacity="{0 if i else 1}" '
                     f'style="animation:show{i} {args}">')
            glyphs = []
            for ch in line:
                if unicodedata.combining(ch) and glyphs:
                    glyphs[-1] += ch
                else:
                    glyphs.append(ch)
            cursor = {0: 0}
            width = 0
            for k, ch in enumerate(glyphs):
                a = 100*t*(k+1)/len(glyphs)/total
                b = 100*(t+hold+erase*(len(glyphs)-k)/len(glyphs))/total
                name = f'glyph{i}_{k}'
                self.css.append(f'@keyframes {name}{{0%{{opacity:0}}{a:.5f}%{{opacity:1}}{b:.5f}%{{opacity:0}}}}')
                family = self.chinese if units(ch) == 2 else self.regular
                self.add(f'<text x="{width:.2f}" y="0" font-family="{family}" font-size="{fs}" fill="{self.fg}" '
                         f'style="animation:{name} {args}">{escape(ch)}</text>')
                cursor[b] = width
                width += (.57 * fs if units(ch)==1 else fs)
                cursor[a] = width
            moves = "".join(f"{time:.5f}%{{transform:translateX({pos:.2f}px)}}" for time,pos in sorted(cursor.items()))
            self.css.append(f"@keyframes move{i}{{{moves}100%{{transform:translateX(0)}}}}")
            self.add(f'<g transform="translate({width:.2f} 0)" style="animation:move{i} {args}">'
                     f'<rect class="cursor" x="3" y="{top}" width="{cw}" height="{chgt}" fill="{self.accent}"/></g></g>')
        self.css.append("@keyframes blink{50%{opacity:0}}.cursor{animation:blink 1.12s step-end infinite}")
        return y+34

    def languages(self, y):
        cfg, p = self.cfg["languages"], self.pad
        langs = sorted(((n,b) for n,b in self.data["languages"].items() if b and n not in cfg["ignore"]),
                       key=lambda kv: -kv[1])
        total = sum(b for n,b in langs)
        limit = cfg["limit"]
        if len(langs) > limit:
            langs = langs[:limit-1] + [("Other", sum(v for _,v in langs[limit-1:]))]
        self.rule(y)
        y += 44
        self.icon("code", p+12, y-7, 24, weight=2)
        self.label(p+36, y, "Most Used Languages", 20 if self.mobile else 22, weight=700)
        span = self.w-2*p
        if not langs:
            if self.mobile:
                y += 29
                self.label(p, y, "No public language data yet", 16, self.muted)
            else:
                self.label(self.w-p, y-1, "No public language data yet", 16, self.muted, end=True)
        else:
            n = len(langs)
            cols = min(n, 2 if self.mobile else 3)
            x = p
            for i, (name, size) in enumerate(langs):
                color = mix(self.fg, self.levels[1], i/max(1, n-1)) if i else self.accent
                width = (span - (n-1)*3)*size/total
                self.rect(x, y+24, width, 12, color, 2)
                x += width+3
                u, v = p+(i%cols)*span/cols, y+70+i//cols*32
                self.rect(u, v-12, 11, 11, color, 2)
                self.label(u+21, v, fit(name, 11 if self.mobile else 16), 16 if self.mobile else 18)
                self.label(u+span/cols-(12 if self.mobile else 24), v, f"{size/total:.1%}", 15 if self.mobile else 17, self.muted, end=True)
            return v+32
        ticks = 50 if self.mobile else 100
        for j in range(ticks):
            self.rect(p+j*span/ticks, y+23, span/ticks-2, 12, self.levels[0], 1)
        return y+68

    def footer(self, y):
        self.rect(0, y, self.w, 44, self.panel)
        self.add(f'<path fill="{self.accent}" d="M0 {y}h104l16 22-16 22H0z"/>')
        self.icon("branch", 28, y+22, 20, self.bg, 2.3)
        self.label(48, y+28, "main", 17, self.bg, weight=700, mono=True)
        self.icon("file", 144, y+22, 17, self.muted)
        self.label(162, y+28, "README.md", 16, mono=True)
        self.label(self.w-24, y+28, "UTF-8   100%" if self.mobile else "UTF-8    LF    Markdown    100%", 15, self.muted, end=True, mono=True)
        return y+44

    def render(self, image, lines):
        self.header()
        y = self.hero(image, lines)
        y = self.typing(y)
        y = self.languages(y)
        self.rule(y)
        y = calendar_svg.render(self, y+45, self.data["calendar"], self.cfg["snake"])
        h = self.footer(round(y))
        stop = "*{animation:none!important}"
        self.css.append("@media(prefers-reduced-motion:reduce){"+stop+"}" if self.theme["animation"] else stop)
        full = self.frame(0, h, h, self.parts)
        # SVG in an <img> cannot receive pointer events. A matched pair of
        # desktop/mobile images lets each row have a real HTML anchor.
        if self.links:
            first, last = self.links[0], self.links[-1]
            self.slices["top"] = self.frame(0, first[2], h, self.parts[:first[4]])
            for i, (name, url, y0, height, a, b) in enumerate(self.links):
                art = self.art_parts if y0 < self.art_bottom else []
                self.slices[f"project-{i}"] = self.frame(y0, height, h, art + self.parts[a:b])
            bottom = last[2] + last[3]
            art = self.art_parts if bottom < self.art_bottom else []
            self.slices["bottom"] = self.frame(bottom, h-bottom, h, art + self.parts[last[5]:])
        return full

    def frame(self, y, height, h, parts):
        title = escape(self.data["login"] + " / fastfetch")
        styles = self.css if y+height == h else [self.css[0], self.css[-1]]
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 {y} {self.w} {height}" width="{self.w}" height="{height}" '
                f'preserveAspectRatio="none" role="img">\n'
                f'<title>{title}</title>\n<style>{"".join(styles)}</style>\n'
                f'<clipPath id="window"><rect x=".5" y=".5" width="{self.w-1}" height="{h-1}" rx="17"/></clipPath>\n'
                f'<g clip-path="url(#window)" text-rendering="geometricPrecision" font-family="{self.regular}">'
                f'<rect width="{self.w}" height="{h}" fill="{self.bg}"/>\n' + "\n".join(parts) +
                f'\n</g><rect x=".5" y=".5" width="{self.w-1}" height="{h-1}" rx="17" fill="none" stroke="{self.border}"/></svg>\n')
