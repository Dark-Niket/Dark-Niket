"""Refresh the live sections of the profile README from the GitHub API.

Updates three marker-delimited blocks:
  CAPTURE  - one-line live readout (repo count, latest push, refresh time)
  REPOS    - the 5 most recently pushed public repositories
  LANGS    - language distribution across public repositories
"""
import collections
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

USER = "Dark-Niket"
REPO_LIMIT = 5
EXCLUDE = {USER}  # profile README repo
MARKERS = ("CAPTURE", "REPOS", "LANGS")


def api(url: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_repos():
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += batch
        if len(batch) < 100:
            # own, public work only: no forks, no private repos, no profile repo
            return [r for r in repos
                    if not r["fork"] and not r["private"] and r["name"] not in EXCLUDE]
        page += 1


def clean(text, limit=96):
    text = " ".join((text or "").split())
    if not text:
        return "_no description yet_"
    if len(text) > limit:
        text = text[: limit - 3].rsplit(" ", 1)[0] + "..."
    return html.escape(text).replace("|", "\\|")


def age(pushed_at: str, now: datetime) -> str:
    try:
        then = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    except ValueError:
        return ""
    days = max(0, (now - then).days)
    if days == 0:
        return "today"
    if days == 1:
        return "1d ago"
    if days < 14:
        return f"{days}d ago"
    if days < 60:
        return f"{days // 7}w ago"
    return f"{days // 30}mo ago"


def capture_summary(repos, now):
    dated = [r for r in repos if r.get("pushed_at")]
    latest = max(dated, key=lambda r: r["pushed_at"]) if dated else None
    parts = [f"**{len(repos)} tracked repos**"]
    if latest:
        parts.append(f"latest push `{latest['pushed_at'][:10]}` ({clean(latest['name'], 40)})")
    parts.append(f"refreshed {now.strftime('%Y-%m-%d %H:%M UTC')}")
    return "<sub>Live readout · " + " · ".join(parts) + " · auto-refreshed every 30 min</sub>"


def repo_table(repos, now):
    rows = ["| CH | Repository | What it does | Lang | ★ | Last push |",
            "|:--:|:--|:--|:--|:--:|:--:|"]
    latest = sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:REPO_LIMIT]
    for ch, r in enumerate(latest, 1):
        pushed = r.get("pushed_at") or ""
        fresh = " `NEW`" if age(pushed, now) in ("today", "1d ago", "2d ago", "3d ago", "4d ago", "5d ago", "6d ago") else ""
        rows.append(
            f"| CH{ch} | [**{html.escape(r['name'])}**]({r['html_url']}){fresh} "
            f"| {clean(r.get('description'))} "
            f"| {r.get('language') or '—'} | {r.get('stargazers_count', 0)} "
            f"| {pushed[:10] or '—'} <sub>({age(pushed, now)})</sub> |"
        )
    while len(latest) < REPO_LIMIT:
        ch = len(latest) + 1
        rows.append(f"| CH{ch} | *channel idle* | — | — | — | — |")
        latest.append(None)
    return "\n".join(rows)


def spectrum(repos):
    count = collections.Counter(r["language"] for r in repos if r.get("language"))
    total = sum(count.values()) or 1
    lines = []
    for lang, n in count.most_common(6):
        bars = "█" * max(1, round(24 * n / total))
        pct = round(100 * n / total)
        lines.append(f"{lang:<12} {bars:<24} {n:>2} repo{'s' if n > 1 else ' '}  {pct:>3}%")
    return "```text\n" + "\n".join(lines) + "\n```"


def replace(doc, tag, body):
    pattern = rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)"
    doc, n = re.subn(pattern, lambda m: f"{m[1]}\n{body}\n{m[2]}", doc, flags=re.S)
    if n != 1:
        raise SystemExit(f"Marker {tag} missing or duplicated in README.md")
    return doc


def main():
    repos = fetch_repos()
    now = datetime.now(timezone.utc)
    with open("README.md", encoding="utf-8") as f:
        doc = f.read()
    doc = replace(doc, "CAPTURE", capture_summary(repos, now))
    doc = replace(doc, "REPOS", repo_table(repos, now))
    doc = replace(doc, "LANGS", spectrum(repos))
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"Refreshed {len(repos)} repos; top {REPO_LIMIT}: "
          + ", ".join(r["name"] for r in sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:REPO_LIMIT]))


if __name__ == "__main__":
    main()
