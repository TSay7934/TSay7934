"""Aggregate language bytes in memory. Persist only percentages, never repository metadata."""
from collections import Counter
import json
from urllib.request import Request, urlopen

QUERY = """
query LanguageShares($cursor:String, $fork:Boolean) {
  viewer {
    login
    repositories(first:100, after:$cursor, ownerAffiliations:[OWNER], isFork:$fork) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name isPrivate
        languages(first:100, orderBy:{field:SIZE, direction:DESC}) {
          pageInfo { hasNextPage }
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def percentages(totals):
    """Round to 0.01 percentage points while keeping the sum exactly 100%."""
    total = sum(totals.values())
    if not total:
        return {}
    names = sorted(totals, key=lambda name: (-totals[name], name))
    ticks = {name: 10000*totals[name]//total for name in names}
    priority = sorted(names, key=lambda name: -(10000*totals[name] % total))
    for name in priority[:10000 - sum(ticks.values())]:
        ticks[name] += 1
    return {name: ticks[name]/100 for name in names if ticks[name]}


def combined_shares(login, options, token):
    if not token:
        raise ValueError("Set PROFILE_LANG_TOKEN to refresh combined language percentages.")
    excluded = {name.lower() for name in options["exclude"]} | {login.lower()}
    totals = Counter()
    cursor = None
    private_visible = False
    while True:
        variables = {"cursor": cursor, "fork": None if options["include_forks"] else False}
        req = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": QUERY, "variables": variables}).encode(),
                      headers={"User-Agent": "profile-languages", "Content-Type": "application/json",
                               "Authorization": "Bearer " + token})
        with urlopen(req, timeout=45) as response:
            result = json.load(response)
        if result.get("errors"):
            raise ValueError("Incomplete GitHub language data. Keeping the previous snapshot.")
        viewer = result["data"]["viewer"]
        if viewer["login"].lower() != login.lower():
            raise ValueError("Language access must belong to the configured account.")
        batch = viewer["repositories"]
        for repo in batch["nodes"]:
            if repo["name"].lower() in excluded:
                continue
            private_visible |= repo["isPrivate"]
            langs = repo["languages"]
            if langs["pageInfo"]["hasNextPage"]:
                raise ValueError("Incomplete language list. Keeping the previous snapshot.")
            for item in langs["edges"]:
                totals[item["node"]["name"]] += item["size"]
        if not batch["pageInfo"]["hasNextPage"]:
            break
        cursor = batch["pageInfo"]["endCursor"]
    if not private_visible or not totals:
        raise ValueError("No eligible private repositories or language data visible. Check access.")
    return percentages(totals)
