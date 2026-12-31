"""Only public GitHub information goes into the committed snapshot."""
import json
import os
import re
import time
from collections import Counter
from datetime import date
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PIL import Image

API = "https://api.github.com"
QUERY = """
query Calendar($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def fetch(url, body=None):
    headers = {"User-Agent": "monochrome-profile/1.0"}
    if url.startswith(API + "/") and os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    if body:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=json.dumps(body).encode() if body else None, headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return response.read()
        except (URLError, TimeoutError) as exc:
            if attempt == 2 or isinstance(exc, HTTPError) and exc.code < 500:
                raise
            time.sleep(2 ** attempt)


def pack_calendar(days):
    days = sorted(days)
    if len(days) < 350 or (date.fromisoformat(days[-1][0]) - date.fromisoformat(days[0][0])).days + 1 != len(days):
        raise ValueError("Incomplete GitHub contribution calendar; keeping existing snapshot.")
    return {"start": days[0][0], "end": days[-1][0],
            "active": {day: [count, level] for day, count, level in days if count}}


def html_calendar(html):
    # Public, token-free fallback. Join each tooltip to its actual cell ID.
    labels = dict(re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>\s*([\d,]+)\s+contribution', html))
    days = []
    for tag in re.findall(r'<td\b[^>]*data-date="[^"]+"[^>]*>', html):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        level = int(attrs["data-level"])
        count = int(labels[attrs["id"]].replace(",", "")) if level else 0
        days.append((attrs["data-date"], count, level))
    return pack_calendar(days)


def calendar(login):
    if os.getenv("GITHUB_TOKEN"):
        try:
            result = json.loads(fetch(API + "/graphql", {"query": QUERY, "variables": {"login": login}}))
            weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            return pack_calendar([(d["date"], d["contributionCount"], LEVELS.index(d["contributionLevel"]))
                                  for week in weeks for d in week["contributionDays"]])
        except (URLError, TimeoutError, KeyError, TypeError, ValueError):
            print("GraphQL unavailable, using the public contribution calendar.")
    return html_calendar(fetch(f"https://github.com/users/{login}/contributions").decode())


def assemble(user, repos, languages, contributions):
    login = user["login"]
    # Cache the public candidates in recency order so local reordering works offline.
    projects = [r for r in repos if not r.get("private") and not r["fork"]
                and r.get("visibility", "public") == "public"
                and r["name"].casefold() != login.casefold()]
    projects.sort(key=lambda r: r["name"].casefold())
    projects.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return dict(login=login, name=user["name"] or login, bio=user["bio"] or "",
                joined=user["created_at"][:10], repos=user["public_repos"],
                followers=user["followers"], following=user["following"],
                projects=[r["name"] for r in projects], languages=languages, calendar=contributions)


def refresh(login, options):
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}", login):
        raise ValueError("Invalid GitHub username")
    user = json.loads(fetch(f"{API}/users/{login}"))
    repos = []
    page = 1
    while True:
        batch = json.loads(fetch(f"{API}/users/{login}/repos?type=owner&per_page=100&page={page}"))
        repos.extend(r for r in batch if not r["private"])
        if len(batch) < 100:
            break
        page += 1
    excluded = {r.lower() for r in options["exclude"]} | {login.lower()}
    languages = Counter()
    for repo in repos:
        if repo["name"].lower() in excluded or (repo["fork"] and not options["include_forks"]):
            continue
        if not options.get("include_private") and repo["language"]:
            languages.update(json.loads(fetch(f"{API}/repos/{login}/{repo['name']}/languages")))
    avatar = fetch(user["avatar_url"])
    with Image.open(BytesIO(avatar)) as im:
        im.thumbnail((640, 640))
        buffer = BytesIO()
        im.convert("RGBA").save(buffer, format="PNG")
    return assemble(user, repos, dict(languages.most_common()), calendar(login)), buffer.getvalue()
