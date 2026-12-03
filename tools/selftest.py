#!/usr/bin/env python3
"""Automated checks for the SAFE group site. Run from the repo root:

    python3 tools/selftest.py

Serves the site on a scratch port and drives a headless Chromium over it:

  * index.html and the editor render with no JavaScript console errors
  * the page shows every person, project and publication in the data files
  * people.json / projects.json are valid and structurally sound
  * the editor's add / edit / reorder / delete / publish paths are exercised
    against a stubbed GitHub API, checking the JSON it would commit

Nothing here touches GitHub or the network. Exit status is non-zero on failure.
"""

import json
import http.server
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "news.html", "tools/editor.html"]
# must match data-limit on index.html's #news-list
NEWS_LIMIT = 5
ROLES = {"pi", "postdoc", "engineer", "phd", "cosupervised"}

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail else ""))
    return ok


def find_chromium():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    cache = Path.home() / ".cache/ms-playwright"
    if cache.is_dir():
        for pattern in ("chromium_headless_shell-*/chrome-linux/headless_shell",
                        "chromium-*/chrome-linux/chrome"):
            hits = sorted(cache.glob(pattern))
            if hits:
                return str(hits[-1])
    for exe in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        found = shutil.which(exe)
        if found:
            return found
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass


def serve():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    httpd = socketserver.TCPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def render(chrome, url):
    p = subprocess.run(
        [chrome, "--headless", "--disable-gpu", "--no-sandbox",
         "--virtual-time-budget=8000", "--enable-logging=stderr", "--dump-dom", url],
        capture_output=True, text=True, timeout=120)
    console = [l for l in p.stderr.splitlines()
               if "CONSOLE" in l and "vaapi" not in l and "GPU" not in l]
    return p.stdout, console


EDITOR_TEST_JS = r"""
<div id="test-results" style="display:none"></div>
<script>
(function () {
  var out = [];
  function t(name, ok, detail) { out.push({name: name, ok: !!ok, detail: detail || ""}); }

  var PEOPLE = {people: [
    {name: "Ada Lovelace", role: "pi", title: "Professor", topic: "x", photo: "", links: {}},
    {name: "Ondřej Lengál", role: "postdoc", title: "Postdoc", topic: "y", photo: "", links: {}},
    {name: "Zoe Third", role: "phd", title: "PhD Student", topic: "z", photo: "", links: {}}
  ]};
  var PROJECTS = {projects: [
    {name: "ToolA", repo: "ToolA", tagline: "a", description: "d", language: "C++", tags: ["x"]},
    {name: "ToolB", repo: "ToolB", tagline: "b", description: "d", language: "Rust", tags: []}
  ]};
  var NEWS = {news: [
    {text: "older post about a paper", timestamp: "2025-03-01T10:00:00Z", image: "", linkedin: ""},
    {text: "newer post about hiring", timestamp: "2026-01-15T10:00:00Z", image: "", linkedin: ""}
  ]};
  var BIB = "% header\n\n@InProceedings{old24,\n\tauthor = {Robert Künnemann},\n\ttitle = {Old Paper},\n\tyear = {2024}\n}\n\n@Article{other23,\n\tauthor = {Someone Else},\n\ttitle = {Other Paper},\n\tyear = {2023}\n}\n";
  var puts = [];

  function b64(s){var b=new TextEncoder().encode(s),o="";for(var i=0;i<b.length;i++)o+=String.fromCharCode(b[i]);return btoa(o);}
  function unb64(x){var s=atob(x),b=new Uint8Array(s.length);for(var i=0;i<s.length;i++)b[i]=s.charCodeAt(i);return new TextDecoder().decode(b);}

  window.fetch = function (url, opts) {
    opts = opts || {};
    var body = {};
    if (opts.method === "PUT") {
      puts.push({url: url, body: JSON.parse(opts.body)});
      body = {content: {sha: "new"}, commit: {html_url: "https://example.invalid/c/1"}};
    } else if (url.indexOf("people.json") !== -1) body = {content: b64(JSON.stringify(PEOPLE, null, 4)), sha: "sha-people"};
    else if (url.indexOf("projects.json") !== -1) body = {content: b64(JSON.stringify(PROJECTS, null, 4)), sha: "sha-proj"};
    else if (url.indexOf("news.json") !== -1) body = {content: b64(JSON.stringify(NEWS, null, 4)), sha: "sha-news"};
    else if (url.indexOf("biblio.bib") !== -1) body = {content: b64(BIB), sha: "sha-bib"};
    return Promise.resolve({ok: true, status: 200, json: function () { return Promise.resolve(body); }});
  };

  function $(id) { return document.getElementById(id); }
  function fire(el, ev) { el.dispatchEvent(new Event(ev, {bubbles: true})); }
  window.confirm = function () { return true; };          // auto-accept the delete prompt

  var E = window.EditorInternals;
  t("base64 round-trip keeps non-ASCII intact",
    E.b64decode(E.b64encode("Künnemann — Lengál")) === "Künnemann — Lengál");

  $("gh-token").value = "test-token";
  $("gh-branch").value = "editor-test";
  $("gh-dry").checked = false;
  fire($("gh-dry"), "change");
  $("gh-connect").click();

  setTimeout(function () {
    t("connect loads people, projects and publications",
      /Connected to/.test($("gh-status").textContent), $("gh-status").textContent.slice(0, 70));
    t("people rows render", $("people-rows").querySelectorAll(".row").length === 3,
      $("people-rows").querySelectorAll(".row").length + " rows");
    t("project rows render", $("projects-rows").querySelectorAll(".row").length === 2);

    // ---- add a person ----
    $("p-name").value = "New Postdoc";
    $("p-role").value = "postdoc";
    $("p-title").value = "Postdoctoral Researcher";
    $("p-topic").value = "leakage contracts";
    $("p-github").value = "https://github.com/example";
    fire($("p-name"), "input");
    t("person preview renders the card", /New Postdoc/.test($("person-preview").textContent));
    $("person-apply").click();
    t("adding a person appends a row", $("people-rows").querySelectorAll(".row").length === 4);
    t("publish button enables once the list is dirty", !$("people-publish").disabled);

    // ---- edit person #1 (the PI) ----
    $("people-rows").querySelector('[data-act="edit"][data-i="0"]').click();
    t("edit loads the entry into the form", $("p-name").value === "Ada Lovelace", $("p-name").value);
    $("p-title").value = "Assistant Professor";
    fire($("p-title"), "input");
    $("person-apply").click();

    // ---- reorder: move the newly added person (last) up one slot ----
    // list is [Ada, Ondrej, Zoe, New Postdoc] -> [Ada, Ondrej, New Postdoc, Zoe]
    $("people-rows").querySelector('[data-act="up"][data-i="3"]').click();

    // ---- delete Zoe, who the reorder pushed to the last slot ----
    var before = $("people-rows").querySelectorAll(".row").length;
    $("people-rows").querySelector('[data-act="del"][data-i="3"]').click();
    t("delete removes a row", $("people-rows").querySelectorAll(".row").length === before - 1);

    $("people-publish").click();
    setTimeout(function () {
      var put = puts.filter(function (p) { return p.url.indexOf("people.json") !== -1; })[0];
      t("publishing people issues one PUT", !!put);
      if (put) {
        t("commit targets the chosen branch", put.body.branch === "editor-test", put.body.branch);
        t("commit sends the current sha", put.body.sha === "sha-people", put.body.sha);
        var parsed = null, ok = true;
        try { parsed = JSON.parse(unb64(put.body.content)); } catch (e) { ok = false; }
        t("written people.json is valid JSON", ok);
        if (parsed) {
          var names = parsed.people.map(function (p) { return p.name; });
          t("the new person is present", names.indexOf("New Postdoc") !== -1, names.join(", "));
          t("the edit was kept", parsed.people[0].title === "Assistant Professor", parsed.people[0].title);
          t("reorder moved the new person up", names[2] === "New Postdoc", names.join(", "));
          t("the deleted person is gone", names.indexOf("Zoe Third") === -1);
          t("accents survived the write", names.indexOf("Ondřej Lengál") !== -1);
          t("every entry still has name and role",
            parsed.people.every(function (p) { return p.name && p.role; }));
        }
      }

      // ---- projects ----
      $("j-name").value = "NewTool";
      $("j-repo").value = "NewTool";
      $("j-tagline").value = "does things";
      $("j-language").value = "Rust";
      $("j-tags").value = "one, two ,three";
      fire($("j-name"), "input");
      t("project preview renders the card", /NewTool/.test($("project-preview").textContent));
      $("project-apply").click();
      $("projects-publish").click();

      setTimeout(function () {
        var pput = puts.filter(function (p) { return p.url.indexOf("projects.json") !== -1; })[0];
        t("publishing projects issues one PUT", !!pput);
        if (pput) {
          var pj = null;
          try { pj = JSON.parse(unb64(pput.body.content)); } catch (e) {}
          t("written projects.json is valid JSON", !!pj);
          if (pj) {
            t("project count grew by one", pj.projects.length === 3, "now " + pj.projects.length);
            var last = pj.projects[pj.projects.length - 1];
            t("tags were split and trimmed",
              JSON.stringify(last.tags) === '["one","two","three"]', JSON.stringify(last.tags));
            t("existing projects preserved", pj.projects[0].name === "ToolA");
          }
        }

        // ---- news: add, edit, delete via the picker ----
        var psel = $("post-select");
        function postOptions() { return psel.querySelectorAll("optgroup option").length; }
        t("news picker lists every post", postOptions() === 2, postOptions() + " options");

        psel.value = "1"; fire(psel, "change");
        t("selecting a post loads its text", /newer post/.test($("n-text").value),
          $("n-text").value.slice(0, 22));
        t("selecting a post loads its date", $("n-date").value.indexOf("2026-01-15") === 0,
          $("n-date").value);
        $("n-text").value = "newer post, corrected";
        $("n-kind").value = "hiring";
        fire($("n-text"), "input");
        t("news preview renders", /newer post, corrected/.test($("news-preview-box").textContent));
        $("post-apply").click();
        t("editing a post does not add a second copy", postOptions() === 2);

        psel.value = "0"; fire(psel, "change");
        $("post-delete").click();
        t("deleting removes the post from the picker", postOptions() === 1);

        $("n-text").value = "a brand new announcement";
        fire($("n-text"), "input");
        $("post-apply").click();
        t("adding puts a post back in the picker", postOptions() === 2);

        $("posts-publish").click();

        // ---- visibility flag + saving to a file without GitHub ----
        $("j-name").value = "VisTool"; $("j-repo").value = "VisTool";
        $("j-visibility").value = "hidden";
        fire($("j-name"), "input");
        $("project-apply").click();
        var vt = E.state.projects.projects.filter(function (p) { return p.name === "VisTool"; })[0];
        t("the visibility dropdown is stored on the project", vt && vt.visibility === "hidden",
          vt ? vt.visibility : "not added");
        t("editing an existing project keeps its visibility", (function () {
          $("projects-rows").querySelector('[data-act="edit"][data-i="0"]').click();
          var was = $("j-visibility").value;
          $("project-apply").click();
          return E.state.projects.projects[0].visibility === was;
        })());
        t("save-to-file is enabled without a GitHub connection", !$("projects-save").disabled);

        var nput = puts.filter(function (p) { return p.url.indexOf("news.json") !== -1; })[0];
        t("publishing news issues one PUT", !!nput);
        if (nput) {
          var narr = null;
          try { narr = JSON.parse(unb64(nput.body.content)).news; } catch (e) {}
          t("written news.json is valid JSON", !!narr);
          if (narr) {
            var texts = narr.map(function (p) { return p.text; }).join(" | ");
            t("news count is right", narr.length === 2, "now " + narr.length);
            t("the news edit was kept", /newer post, corrected/.test(texts), texts);
            t("the deleted post is gone", !/older post/.test(texts));
            t("the new post is present", /brand new announcement/.test(texts));
            var ed = narr.filter(function (p) { return /corrected/.test(p.text); })[0];
            t("editing a post does not shift its timestamp",
              ed.timestamp === "2026-01-15T10:00:00Z", ed.timestamp);
          }
        }

        // ---- publications: pick from the dropdown, edit, delete, add ----
        var sel = $("bib-select");
        function pubOptions() { return sel.querySelectorAll("optgroup option").length; }

        t("picker lists every publication", pubOptions() === 2, pubOptions() + " options");
        t("picker groups them by year", sel.querySelectorAll("optgroup").length === 2,
          sel.querySelectorAll("optgroup").length + " groups");
        t("picker offers a new-publication choice", sel.options[0].value === "");

        sel.value = "0"; fire(sel, "change");
        t("selecting a paper loads its BibTeX", /old24/.test($("bib-input").value),
          $("bib-input").value.slice(0, 30));
        t("delete is enabled once a paper is selected", !$("bib-delete").disabled);
        $("bib-input").value = $("bib-input").value.replace("Old Paper", "Old Paper, Revised");
        fire($("bib-input"), "input");
        $("bib-apply").click();
        t("editing does not add a second copy", pubOptions() === 2, pubOptions() + " options");
        t("the picker resets to new after applying", sel.value === "");
        t("delete is disabled again with nothing selected", $("bib-delete").disabled);

        sel.value = "1"; fire(sel, "change");
        $("bib-delete").click();
        t("deleting removes it from the picker", pubOptions() === 1, pubOptions() + " options");

        $("bib-input").value = '@InProceedings{new26,\n\tauthor = {A. Person},\n\ttitle = {A New Paper},\n\tyear = {2026}\n}';
        $("x-url").value = "paper/new.pdf";
        fire($("bib-input"), "input");
        t("publication preview renders", /A New Paper/.test($("pub-preview").textContent));
        $("bib-apply").click();
        t("adding puts it back in the picker", pubOptions() === 2, pubOptions() + " options");

        $("bib-publish").click();

        setTimeout(function () {
          var bput = puts.filter(function (p) { return p.url.indexOf("biblio.bib") !== -1; })[0];
          t("publishing publications issues one PUT", !!bput);
          if (bput) {
            var written = unb64(bput.body.content);
            t("the edited title was kept", /Old Paper, Revised/.test(written));
            t("the deleted entry is gone", !/other23/.test(written));
            t("the added entry is present", /new26/.test(written));
            t("new entry sits above the old one",
              written.indexOf("new26") < written.indexOf("old24"));
            t("header comment kept", /^% header/.test(written));
            t("optional field merged in", /paper\/new\.pdf/.test(written));
            t("accents survived the write", /Künnemann/.test(written));
            var n = 0;
            try { n = BibTeX.parse(written).length; } catch (e) {}
            t("result parses as two valid entries", n === 2, "parsed " + n);
          }

          // ---- dry run must not write ----
          var n = puts.length;
          $("gh-dry").checked = true;
          fire($("gh-dry"), "change");
          $("j-name").value = "DryTool"; fire($("j-name"), "input");
          $("project-apply").click();
          $("projects-publish").click();
          setTimeout(function () {
            t("dry run does not commit anything", puts.length === n,
              (puts.length - n) + " unexpected writes");
            t("dry run says so", /Dry run/i.test($("projects-status").textContent));
            document.getElementById("test-results").textContent = JSON.stringify(out);
          }, 250);
        }, 250);
      }, 250);
    }, 250);
  }, 400);
})();
</script>
"""


def run_editor_test(chrome, base):
    src = (ROOT / "tools/editor.html").read_text()
    tmp = ROOT / "tools/_selftest_editor.html"
    tmp.write_text(src.replace("</body>", EDITOR_TEST_JS + "</body>"))
    try:
        dom, _ = render(chrome, f"{base}/tools/_selftest_editor.html")
        return dom
    finally:
        tmp.unlink(missing_ok=True)


def parse_editor_results(dom):
    m = re.search(r'<div id="test-results"[^>]*>(.*?)</div>', dom, re.S)
    if not m or not m.group(1).strip():
        return [("editor self-test ran", False, "no results produced")]
    try:
        return [(d["name"], d["ok"], d.get("detail", ""))
                for d in json.loads(re.sub(r"&quot;", '"', m.group(1)).strip())]
    except Exception as exc:
        return [("editor self-test results parse", False, str(exc))]


def main():
    chrome = find_chromium()
    if not chrome:
        print("No Chromium found. Install one, or set CHROME=/path/to/chrome.")
        return 2
    print(f"Using browser: {chrome}\n")

    httpd, port = serve()
    base = f"http://127.0.0.1:{port}"
    try:
        print("Data files")
        people = json.loads((ROOT / "data/people.json").read_text())["people"]
        projects = json.loads((ROOT / "data/projects.json").read_text())["projects"]
        news = json.loads((ROOT / "data/news.json").read_text())["news"]
        bib = (ROOT / "biblio.bib").read_text()
        n_pubs = len(re.findall(r"^@", bib, re.M))
        check("people.json parses", True, f"{len(people)} people")
        check("projects.json parses", True, f"{len(projects)} projects")
        check("biblio.bib has entries", n_pubs > 0, f"{n_pubs} entries")
        # a relative url in the bibliography must exist in this repository,
        # otherwise the PDF link 404s for visitors
        rel = [u for u in re.findall(r"[Uu]rl\s*=\s*\{([^}]*)\}", bib)
               if not u.startswith("http")]
        missing = [u for u in rel if not (ROOT / u).is_file()]
        check("every local paper link has its file",
              not missing, f"missing: {missing}" if missing else f"{len(rel)} local PDFs")

        bad_roles = sorted({p.get("role") for p in people} - ROLES)
        check("every person has a known role", not bad_roles, f"unknown: {bad_roles}" if bad_roles else "")
        check("every person has a name", all(p.get("name") for p in people))
        check("every project has a name and repo",
              all(p.get("name") and p.get("repo") for p in projects))

        print("\nPages")
        doms = {}
        for page in PAGES:
            dom, console = render(chrome, f"{base}/{page}")
            doms[page] = dom
            check(f"{page} renders without console errors", not console,
                  console[0][:120] if console else "")

        idx = doms["index.html"]
        active = [p for p in people if not p.get("alumni")]
        past = [p for p in people if p.get("alumni")]
        check("index.html shows every current member as a card",
              idx.count('<article class="person') == len(active),
              f"{idx.count(chr(60) + 'article class=' + chr(34) + 'person')} cards vs {len(active)} active")
        check("index.html lists every alumnus",
              idx.count('<li class="alum"') == len(past),
              f"{idx.count(chr(60) + 'li class=' + chr(34) + 'alum' + chr(34))} vs {len(past)} alumni")
        for a in past:
            check(f"alumnus \"{a['name']}\" appears in the Alumni list", a["name"] in idx)
        check("no scheme-less link is emitted as a relative URL",
              'href="FaezehNasrabadi' not in idx and 'href="www.' not in idx)
        visible = [p for p in projects if (p.get("visibility") or "public").lower() != "hidden"]
        hidden = [p for p in projects if (p.get("visibility") or "public").lower() == "hidden"]
        cards = idx.count('<article class="project')
        check("index.html shows every non-hidden project",
              cards == len(visible),
              f"{cards} cards vs {len(visible)} visible, {len(hidden)} hidden")
        for p in hidden:
            check(f"hidden project \"{p['name']}\" is not on the public page",
                  f">{p['name']}<" not in idx)
        for p in projects:
            vis = (p.get("visibility") or "public").lower()
            if vis != "public" and not p["repo"].startswith("http"):
                check(f"non-public project \"{p['name']}\" does not link its repository",
                      f'github.com/KTH-SAFE/{p["repo"]}"' not in idx)
        check("index.html shows every publication",
              idx.count('class="pub"') == n_pubs,
              f"{idx.count(chr(34) + 'pub' + chr(34))} shown vs {n_pubs}")
        CARD = '<article class="news-card">'
        on_index, on_archive = idx.count(CARD), doms["news.html"].count(CARD)
        newest = sorted(news, key=lambda x: x["timestamp"], reverse=True)[:NEWS_LIMIT]
        check("index.html caps the news list",
              on_index == min(NEWS_LIMIT, len(news)),
              str(on_index) + " shown, cap " + str(NEWS_LIMIT) + ", " + str(len(news)) + " posts")
        check("index.html keeps the newest posts",
              all((p.get("title") or "") in idx for p in newest))
        check("news.html shows the whole archive",
              on_archive == len(news),
              str(on_archive) + " shown vs " + str(len(news)) + " posts")
        check("index.html links to the news archive", 'href="news.html"' in idx)
        check("the organisation logo is used", 'img/logo.png' in idx)

        print("\nEditor (GitHub API stubbed — no network, no commits)")
        for name, ok, detail in parse_editor_results(run_editor_test(chrome, base)):
            check(name, ok, detail)
    finally:
        httpd.shutdown()

    failed = [r for r in results if not r[1]]
    print("\n" + "=" * 60)
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("\nFailed:")
        for name, _, detail in failed:
            print(f"  - {name} {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
