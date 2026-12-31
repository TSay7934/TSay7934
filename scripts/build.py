"""Run python scripts/build.py to render from the local public snapshot."""
import argparse
from html import escape
import os
import json
import re
import tomllib
from pathlib import Path
from xml.etree import ElementTree

from art import prepare, braille
from public_data import refresh
from language_shares import combined_shares, percentages
from terminal import Terminal

ROOT = Path(__file__).resolve().parents[1]


def validate(cfg):
    t = cfg["theme"]
    colors = [t[k] for k in ("background","panel","border","text","muted","accent")] + t["levels"]
    if len(t["levels"]) != 5 or not all(re.fullmatch(r"#[0-9a-fA-F]{6}", v) for v in colors):
        raise ValueError("Use #RRGGBB theme colors and exactly five levels.")
    for section, key, lo, hi in [
        ("art", "columns", 16, 96), ("art", "pixel_width", 16, 128),
        ("art", "contrast", .1, 5), ("snake", "length", 5, 22),
        ("snake", "steps_per_second", 1, 40), ("languages", "limit", 2, 12),
        ("typing", "type_seconds", .1, 60), ("typing", "erase_seconds", .1, 60),
        ("typing", "hold_seconds", .3, 120)
    ]:
        if not lo <= cfg[section][key] <= hi:
            raise ValueError(f"{section}.{key} should be between {lo} and {hi}")


START, END = "<!-- terminal:start -->", "<!-- terminal:end -->"


def readme(terminal):
    # Keep hand-written content outside the generated region.
    text = (ROOT/"README.md").read_text(encoding="utf8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("Restore the terminal:start and terminal:end markers in README.md")
    html = []

    def picture(key, alt, url=None):
        desktop = f"readme/{key}.svg" if key else "profile.svg"
        mobile = f"readme/{key}-mobile.svg" if key else "mobile.svg"
        img = (f'<picture><source media="(max-width: 600px)" srcset="./assets/{mobile}">'
               f'<img align="top" width="100%" src="./assets/{desktop}" alt="{escape(alt)}"></picture>')
        if url:
            img = f'<a href="{escape(url)}">{img}</a>'
        html.append(f"<div>{img}</div>")

    title = terminal.data["login"] + " · fastfetch"
    if terminal.links:
        picture("top", title)
        for i, (name, url, *_) in enumerate(terminal.links):
            picture(f"project-{i}", name, url)
        picture("bottom", "Most Used Languages · Contribution Snake")
    else:
        picture("", title + " · Most Used Languages · Contribution Snake")
    return (text.split(START)[0] + START + "\n\n" + "\n".join(html)
            + "\n\n" + END + text.split(END)[1]).encode()


def build(cfg, data, avatar):
    if cfg["profile"]["username"].lower() != data["login"].lower():
        raise ValueError("Username changed; run python scripts/build.py --refresh")
    art = cfg["art"]
    if art["source"] != "github":
        path = (ROOT / art["source"]).resolve()
        if not path.is_relative_to(ROOT) or path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise ValueError("Choose a PNG, JPEG or WebP in this repository")
        avatar = path.read_bytes()
    im = prepare(avatar, art)
    lines = braille(im, art)
    files = {"assets/braille.txt": ("\n".join(lines)+"\n").encode()}
    for mobile, name in [(False, "profile"), (True, "mobile")]:
        terminal = Terminal(cfg, data, mobile)
        svg = terminal.render(im, lines)
        if not mobile:
            files["README.md"] = readme(terminal)
        for key, part in terminal.slices.items():
            ElementTree.fromstring(part)
            suffix = "-mobile" if mobile else ""
            files[f"assets/readme/{key}{suffix}.svg"] = part.encode()
        ElementTree.fromstring(svg)
        files[f"assets/{name}.svg"] = svg.encode()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Update GitHub data before rendering")
    parser.add_argument("--refresh-languages", action="store_true", help="Update combined language shares only")
    args = parser.parse_args()
    cfg = tomllib.loads((ROOT/"profile.toml").read_text(encoding="utf-8-sig"))
    validate(cfg)
    options = cfg["languages"]
    login = cfg["profile"]["username"]
    snapshot = json.loads((ROOT/"data/public.json").read_bytes())
    if args.refresh:
        data, avatar = refresh(login, options)
    else:
        data, avatar = snapshot.copy(), (ROOT/"data/avatar.png").read_bytes()
    if options.get("include_private"):
        token = os.getenv("PROFILE_LANG_TOKEN")
        if args.refresh_languages or (args.refresh and token):
            data["languages"] = combined_shares(login, options, token)
        elif snapshot["login"].lower() == login.lower() and snapshot.get("language_scope") == "combined":
            data["languages"] = snapshot["languages"]
            if args.refresh:
                print("Keeping last combined language percentages (no separate language token).")
        else:
            raise ValueError("Initialize combined statistics with --refresh-languages.")
        data["language_scope"] = "combined"
    elif args.refresh_languages:
        raise ValueError("Use --refresh for public-only mode.")
    elif args.refresh:
        data["languages"] = percentages(data["languages"])
        data["language_scope"] = "public"
    elif data.get("language_scope") == "combined":
        raise ValueError("Run --refresh to replace combined statistics with public data.")
    files = build(cfg, data, avatar)
    if args.refresh:
        files["data/avatar.png"] = avatar
    if args.refresh or args.refresh_languages:
        files["data/public.json"] = (json.dumps(data, ensure_ascii=False, indent=2)+"\n").encode()
    for name, content in files.items():
        path = ROOT/name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
        print(f"{name}  {len(content):,} bytes")
    for old in (ROOT/"assets/readme").glob("*.svg"):
        if re.fullmatch(r"(top|bottom|project-[0-2])(-mobile)?\.svg", old.name):
            if old.relative_to(ROOT).as_posix() not in files:
                old.unlink()


if __name__ == "__main__":
    main()
