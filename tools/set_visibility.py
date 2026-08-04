#!/usr/bin/env python3
"""Show or change a project's visibility on the public page.

    python3 tools/set_visibility.py                       # show the current state
    python3 tools/set_visibility.py llvm-opt-verif public
    python3 tools/set_visibility.py ectopass hidden

Values:
    public   shown, with a link to the repository
    soon     shown, but with no repository link and a "Coming soon" badge
    hidden   left off the page entirely

Setting a project to `public` while its repository is still private is refused,
because that is exactly the mistake that puts a 404 on the page for visitors —
pass --force if you are about to flip the repository on GitHub anyway.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/projects.json"
ORG = "KTH-SAFE"
VALUES = ("public", "soon", "hidden")


def github_state(repo):
    """'public', 'private', 'missing', 'external' or 'unknown' if gh is unavailable."""
    if repo.startswith("http"):
        return "external"
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{ORG}/{repo}", "--jq",
             'if .private then "private" else "public" end'],
            capture_output=True, text=True, timeout=20)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "unknown"
    return (out.stdout.strip() or "missing") if out.returncode == 0 else "missing"


def show(projects):
    print(f"{'project':<18} {'repo':<18} {'page':<9} github")
    print("-" * 55)
    for p in projects:
        vis = (p.get("visibility") or "public").lower()
        print(f"  {p['name']:<16} {p['repo']:<18} {vis:<9} {github_state(p['repo'])}")
    print("\nTo change one:  python3 tools/set_visibility.py <project> <public|soon|hidden>")


def main():
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv[1:]

    data = json.loads(DATA.read_text())
    projects = data["projects"]

    if not args:
        show(projects)
        return 0
    if len(args) != 2:
        print(__doc__)
        return 2

    which, value = args[0], args[1].lower()
    if value not in VALUES:
        print(f"'{value}' is not one of: {', '.join(VALUES)}")
        return 2

    matches = [p for p in projects
               if which.lower() in (p["name"].lower(), p["repo"].lower())]
    if not matches:
        print(f"No project called '{which}'. Known: " +
              ", ".join(p["repo"] for p in projects))
        return 2
    project = matches[0]

    if value == "public":
        state = github_state(project["repo"])
        if state in ("private", "missing") and not force:
            print(f"Refusing: {project['repo']} is {state} on GitHub, so a link to it "
                  f"would 404 for visitors.")
            print("Make the repository public first, or pass --force if you are about to.")
            return 1

    was = (project.get("visibility") or "public").lower()
    project["visibility"] = value
    DATA.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n")
    print(f"{project['name']}: {was} -> {value}")
    if value == "public":
        print("It will appear with its repository link the next time the page loads.")
    elif value == "soon":
        print("It will appear without a repository link, badged 'Coming soon'.")
    else:
        print("It will not appear on the page. See it with index.html?preview=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
