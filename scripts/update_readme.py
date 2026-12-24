"""Refresh the repo table and language chart in README.md."""
import collections, html, json, os, re, urllib.request

USER = "Dark-Niket"

def fetch_repos():
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner"
        headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
        if os.getenv("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            batch = json.load(r)
        repos += batch
        if len(batch) < 100:
            # own, public work only: no forks, no profile repo
            return [x for x in repos if not x["fork"] and not x["private"] and x["name"] != USER]
        page += 1

def clean(text):
    text = " ".join((text or "No description yet").split())
    if len(text) > 110:
        text = text[:107].rsplit(" ", 1)[0] + "..."
    return html.escape(text).replace("|", "\\|")

def repo_table(repos):
    rows = ["| CH | Repository | What it does | Language | Last push |", "|:--:|:--|:--|:--:|:--:|"]
    latest = sorted(repos, key=lambda r: r["pushed_at"] or "", reverse=True)[:5]
    for i, r in enumerate(latest, 1):
        rows.append(f"| {i} | [**{r['name']}**]({r['html_url']}) | {clean(r['description'])} "
                    f"| {r['language'] or '-'} | {r['pushed_at'][:10]} |")
    return "\n".join(rows)

def spectrum(repos):
    count = collections.Counter(r["language"] for r in repos if r["language"])
    total = sum(count.values()) or 1
    lines = [f"{lang:<12} {'█' * round(24 * n / total):<24} {n} repo{'s' if n > 1 else ''}"
             for lang, n in count.most_common(6)]
    return "```text\n" + "\n".join(lines) + "\n```"

def replace(doc, tag, body):
    pattern = rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)"
    doc, n = re.subn(pattern, lambda m: f"{m[1]}\n{body}\n{m[2]}", doc, flags=re.S)
    if n != 1:
        raise SystemExit(f"Marker {tag} missing or duplicated in README.md")
    return doc

repos = fetch_repos()
with open("README.md", encoding="utf-8") as f:
    doc = f.read()
doc = replace(replace(doc, "REPOS", repo_table(repos)), "LANGS", spectrum(repos))
with open("README.md", "w", encoding="utf-8") as f:
    f.write(doc)
