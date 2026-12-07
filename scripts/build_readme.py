#!/usr/bin/env python3
"""Rebuilds the progress and solutions tables in README.md.

The LeetCode sync extension pushes every accepted problem into its own folder,
named <number>-<slug>, holding the solution and a README.md with the problem
statement. This script reads those folders and writes the tables between the
markers in the main README. The pattern comes from a "Pattern:" line in the
solution's own note, else from the problem's first LeetCode topic (looked up
once and cached in scripts/topics.json).
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
CACHE = ROOT / "scripts" / "topics.json"
START, END = "<!-- index:start -->", "<!-- index:end -->"
FOLDER = re.compile(r"^(\d+)-([a-z0-9-]+)$")
LANGS = {".java": "Java", ".py": "Python", ".cpp": "C++", ".c": "C", ".js": "JavaScript",
         ".ts": "TypeScript", ".go": "Go", ".kt": "Kotlin", ".sql": "SQL", ".sh": "Bash"}
ORDER = {"Easy": 0, "Medium": 1, "Hard": 2}
# LeetCode lists generic tags (Array, String) first; these name the technique.
GENERIC = {"Array", "String", "Hash Table", "Math", "Matrix", "Simulation", "Counting",
           "Sorting", "Enumeration", "Prefix Sum", "Bit Manipulation", "Recursion"}


def topics(slug, cache):
    if slug not in cache:
        query = {"query": "query q($s:String!){question(titleSlug:$s){topicTags{name}}}",
                 "variables": {"s": slug}}
        req = urllib.request.Request(
            "https://leetcode.com/graphql", data=json.dumps(query).encode(),
            headers={"Content-Type": "application/json", "Referer": "https://leetcode.com",
                     "User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                tags = json.load(resp)["data"]["question"]["topicTags"]
            cache[slug] = [t["name"] for t in tags]
        except Exception as exc:  # offline or blocked: group as Other this time
            print(f"topics for {slug}: {exc}", file=sys.stderr)
            return []
    return cache[slug]


def problem(folder, cache):
    number, slug = FOLDER.match(folder.name).groups()
    title, difficulty = slug.replace("-", " ").title(), ""
    statement = folder / "README.md"
    if statement.exists():
        text = statement.read_text(encoding="utf-8", errors="replace")
        if m := re.search(r"<h2><a href=\"[^\"]*\">(.*?)</a></h2>", text):
            title = re.sub(r"^\d+\.\s*", "", m.group(1)).strip()
        if m := re.search(r"Difficulty-(Easy|Medium|Hard)", text):
            difficulty = m.group(1)
    solutions = sorted(p for p in folder.iterdir() if p.suffix in LANGS)
    pattern = ""
    for path in solutions:
        if m := re.search(r"Pattern\s*:\s*([^\n*]+)", path.read_text(encoding="utf-8", errors="replace")):
            pattern = m.group(1).strip().rstrip("*/ ").strip()
            break
    if not pattern or pattern.startswith("<"):
        tags = topics(slug, cache)
        pattern = next((t for t in tags if t not in GENERIC), tags[0] if tags else "Other")
    return {"number": int(number), "slug": slug, "title": title, "difficulty": difficulty,
            "pattern": pattern, "solutions": solutions}


def render(problems):
    lines = []
    counts = {}
    for p in problems:
        c = counts.setdefault(p["pattern"], [0, 0, 0, 0])
        c[3] += 1
        if p["difficulty"] in ORDER:
            c[ORDER[p["difficulty"]]] += 1
    by_diff = [sum(1 for p in problems if p["difficulty"] == d) for d in ORDER]
    lines.append(f"**{len(problems)} solved**: {by_diff[0]} Easy · {by_diff[1]} Medium · {by_diff[2]} Hard\n")
    if problems:
        lines += ["| Pattern | Easy | Medium | Hard | Total |", "|---|:---:|:---:|:---:|:---:|"]
        for name, c in sorted(counts.items(), key=lambda kv: (-kv[1][3], kv[0])):
            lines.append(f"| {name} | {c[0]} | {c[1]} | {c[2]} | {c[3]} |")
        lines += ["", "| # | Problem | Difficulty | Pattern | Solution |", "|---:|---|---|---|---|"]
        for p in sorted(problems, key=lambda p: p["number"]):
            sols = ", ".join(f"[{LANGS[s.suffix]}]({s.relative_to(ROOT).as_posix()})" for s in p["solutions"])
            lines.append(f"| {p['number']} | [{p['title']}](https://leetcode.com/problems/{p['slug']}/) "
                         f"| {p['difficulty']} | {p['pattern']} | {sols} |")
    else:
        lines.append("Nothing synced yet. The first accepted submission will show up here.")
    return "\n".join(lines)


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    folders = [d for d in ROOT.iterdir() if d.is_dir() and FOLDER.match(d.name)]
    problems = [problem(d, cache) for d in folders]
    CACHE.write_text(json.dumps(dict(sorted(cache.items())), indent=1) + "\n")
    text = README.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    tail = rest.split(END, 1)[1]
    README.write_text(f"{head}{START}\n{render(problems)}\n{END}{tail}", encoding="utf-8")


if __name__ == "__main__":
    main()
