"""Resolve icon names and lay out fastfetch's hand-picked technology stack."""
from functools import lru_cache
from pathlib import Path
import gzip
import json

DEFAULT = [
    {"name": "C++", "icon": "nf-seti-cpp"},
    {"name": "ROS 2", "icon": "local-ros2"},
    {"name": "Python", "icon": "nf-dev-python"},
]


# Monochrome nine-dot ROS 2 mark, in the same 1024-unit box as the font paths.
ROS2 = "".join(f"M{x-58} {y}a58 58 0 1 0 116 0a58 58 0 1 0 -116 0Z"
               for x in (58, 262, 466) for y in (320, 524, 728)) + (
    "M685 265Q767 226 842 226C948 226 1020 283 1020 377"
    "Q1020 455 937 542L776 730H1024V797H680V735L872 520"
    "Q950 438 950 382C950 319 902 289 836 289Q763 289 685 337Z"
)


@lru_cache(maxsize=1)
def catalog():
    archive = Path(__file__).resolve().parents[1]/"data"/"nerd-icons.json.gz"
    data = json.loads(gzip.decompress(archive.read_bytes()))
    data["names"]["local-ros2"] = "ros2"
    data["paths"]["ros2"] = ROS2
    return data


def resolve(value):
    if not isinstance(value, list):
        raise ValueError("profile.stack must be an array")
    result = []
    for entry in value:
        if isinstance(entry, str):
            entry = {"name": entry}
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            raise ValueError("Each stack item needs a name")
        name = entry["name"].strip()
        if not name:
            continue
        index = catalog()["names"]
        key = name.lower().replace(" ", "")
        key = {"c++":"cplusplus", "c#":"csharp"}.get(key, key)
        default = {"ros2": "local-ros2", "cplusplus": "seti-cpp"}.get(key, "dev-" + key)
        if default not in index:
            default = "md-code_tags"
        icon = entry.get("icon", default)
        if not isinstance(icon, str):
            raise ValueError("stack icon must be a Nerd Font name or code point")
        icon = icon.strip().lower().removeprefix("nf-")
        code = index.get(icon, icon.removeprefix("u+").removeprefix("0x"))
        if len(icon) == 1:
            code = format(ord(icon), "x")
        if code not in catalog()["paths"]:
            raise ValueError(f"Unknown Nerd Font icon {icon!r} for {name!r}")
        result.append((name, code))
    return result


def label_offset(code):
    return 29 if code == "ros2" else 24


def lines(items, width, units, fit):
    rows, line, x = [], [], 0
    for i, (name, code) in enumerate(items):
        prefix = label_offset(code) + 1
        text = fit(name, (width-prefix)/10.5)
        size = prefix + units(text)*10.5
        if line and x + size > width:
            rows.append(line)
            line, x = [], 0
        line.append((i, x, text, code))
        x += size + 16
    return rows + ([line] if line else [])


def draw(s, line, x, y):
    for i, dx, name, code in line:
        d = catalog()["paths"][code]
        # The wide nine-dot mark has extra vertical whitespace in its viewBox.
        size = 25 if code == "ros2" else 18
        s.add(f'<path data-stack="{i}" transform="translate({x+dx+9-size/2} {y-6-size/2}) scale({size/1024})" '
              f'fill="{s.accent}" d="{d}"/>')
        s.label(x+dx+label_offset(code), y, name, 17, mono=True)
