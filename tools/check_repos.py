#!/usr/bin/env python3
"""Check data/projects.json against what GitHub actually exposes.

    python3 tools/check_repos.py

For every project it asks GitHub whether the repository exists and is public,
then compares that with the project's `visibility` field:

  * public   + private repo   -> the page links a repository visitors cannot see
  * public   + missing repo   -> the page links a 404
  * hidden/soon + public repo -> ready to be made public whenever you like

Uses the `gh` CLI, so it sees private repositories you have access to — which is
exactly the point: from your own browser those links look fine.

Exit status is non-zero only for the first two, the cases that break the page.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORG = "KTH-SAFE"


def repo_state(repo):
    """Return 'public', 'private', 'missing' or 'external'."""
    if repo.startswith("http"):
        return "external"
    out = subprocess.run(
        ["gh", "api", f"repos/{ORG}/{repo}", "--jq",
         "if .private then \"private\" else \"public\" end"],
        capture_output=True, text=True)
    if out.returncode != 0:
        return "missing"
    return out.stdout.strip() or "missing"


def main():
    data = json.loads((ROOT / "data/projects.json").read_text())
    projects = data["projects"]

    breaks, ready, fine = [], [], []
    print(f"{'project':<18} {'on the page':<12} {'on GitHub':<10}")
    print("-" * 44)
    for p in projects:
        vis = (p.get("visibility") or "public").lower()
        state = repo_state(p["repo"])
        print(f"  {p['name']:<16} {vis:<12} {state:<10}")
        if vis == "public" and state in ("private", "missing"):
            breaks.append((p["name"], state))
        elif vis in ("hidden", "soon") and state == "public":
            ready.append(p["name"])
        else:
            fine.append(p["name"])

    print()
    if breaks:
        print("Broken for visitors — the page links these, but they cannot open them:")
        for name, state in breaks:
            print(f"  - {name}: repository is {state}")
            print(f"    fix: set \"visibility\" to \"soon\" or \"hidden\", or make the repo public")
    if ready:
        print("Now public on GitHub, still held back on the page:")
        for name in ready:
            print(f"  - {name}: set \"visibility\": \"public\" when you are ready")
    if not breaks and not ready:
        print("Everything matches: nothing linked that visitors cannot open.")

    return 1 if breaks else 0


if __name__ == "__main__":
    sys.exit(main())
