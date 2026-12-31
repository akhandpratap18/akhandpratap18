import json, os, re, urllib.request
USER = "akhandpratap18"

def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={"Accept": "application/vnd.github+json"})
    if os.getenv("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req) as r:
        return json.load(r)

prs, page = [], 1
while True:
    data = api(f"/search/issues?q=author:{USER}+type:pr+is:public+-user:{USER}&per_page=100&page={page}")
    prs += data["items"]
    if len(data["items"]) < 100:
        break
    page += 1

owners = {}
for p in prs:
    merged = bool(p["pull_request"].get("merged_at"))
    if not merged and p["state"] != "open":
        continue  # skip closed, unmerged PRs
    owner, repo = p["repository_url"].split("/repos/")[1].split("/")
    owners.setdefault(owner, []).append((repo, p["number"], p["html_url"], merged))

kinds = {o: api(f"/users/{o}")["type"] for o in owners}

def table(kind):
    rows = ["| Owner | Merged | Open |", "|---|---|---|"]
    found = sorted((o for o in owners if kinds[o] == kind), key=lambda o: (-sum(x[3] for x in owners[o]), o.lower()))
    for o in found:
        cell = lambda m: " ".join(f"[{r}#{n}]({u})" for r, n, u, x in sorted(owners[o]) if x == m) or "–"
        rows.append(f"| **[{o}](https://github.com/{o})** | {cell(True)} | {cell(False)} |")
    return "\n".join(rows)

total = sum(x[3] for v in owners.values() for x in v)
block = (f"**{total} merged pull requests** in public repositories I don't own.\n\n"
         f"#### Organizations\n\n{table('Organization')}\n\n#### Community projects\n\n{table('User')}")

text = open("README.md", encoding="utf-8").read()
text = re.sub(r"(<!-- OSS:START -->).*?(<!-- OSS:END -->)", lambda m: f"{m[1]}\n{block}\n{m[2]}", text, flags=re.S)
open("README.md", "w", encoding="utf-8").write(text)
