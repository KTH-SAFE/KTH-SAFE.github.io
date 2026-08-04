/*
 * Renders the People and Projects sections of the SAFE group page from
 * data/people.json and data/projects.json — the only two files you edit
 * to keep the page current.
 *
 * Icon paths: Font Awesome Free 6 (CC BY 4.0, fontawesome.com/license/free).
 */
(function () {
  "use strict";

  var ORG = "https://github.com/KTH-SAFE/";

  /* Each project may carry "visibility":
       "public"  (default) — shown with its repository link
       "soon"              — shown, but with no repository link and a badge,
                             for work that is announced before the code is out
       "hidden"            — not shown at all
     Open the page with ?preview=1 to see hidden entries too, marked as such,
     so you can check how something will look before making it public. */
  var PREVIEW = /(^|[?&])preview=1(&|$)/.test(location.search);

  function visibilityOf(p) { return (p.visibility || "public").toLowerCase(); }

  var ICONS = {
    web: '<svg viewBox="0 0 512 512"><path d="M352 256c0 22.2-1.2 43.6-3.3 64H163.3c-2.2-20.4-3.3-41.8-3.3-64s1.2-43.6 3.3-64H348.7c2.2 20.4 3.3 41.8 3.3 64zm28.8-64H503.9c5.3 20.5 8.1 41.9 8.1 64s-2.8 43.5-8.1 64H380.8c2.1-20.6 3.2-42 3.2-64s-1.1-43.4-3.2-64zm112.6-32H376.7c-10-63.9-29.8-117.4-55.3-151.6c78.3 20.7 142 77.5 171.9 151.6zm-149.1 0H167.7c6.1-36.4 15.5-68.6 27-94.7c10.5-23.6 22.2-40.7 33.5-51.5C239.4 3.2 248.7 0 256 0s16.6 3.2 27.8 13.8c11.3 10.8 23 27.9 33.5 51.5c11.6 26 20.9 58.2 27 94.7zm-209 0H18.6C48.6 85.9 112.2 29.1 190.6 8.4C165.1 42.6 145.3 96.1 135.3 160zM8.1 192H131.2c-2.1 20.6-3.2 42-3.2 64s1.1 43.4 3.2 64H8.1C2.8 299.5 0 278.1 0 256s2.8-43.5 8.1-64zM194.7 446.6c-11.6-26-20.9-58.2-27-94.6H344.3c-6.1 36.4-15.5 68.6-27 94.6c-10.5 23.6-22.2 40.7-33.5 51.5C272.6 508.8 263.3 512 256 512s-16.6-3.2-27.8-13.8c-11.3-10.8-23-27.9-33.5-51.5zM135.3 352c10 63.9 29.8 117.4 55.3 151.6C112.2 482.9 48.6 426.1 18.6 352H135.3zm358.1 0c-30 74.1-93.6 130.9-171.9 151.6c25.5-34.2 45.2-87.7 55.3-151.6H493.4z"/></svg>',
    scholar: '<svg viewBox="0 0 640 512"><path d="M623.1 136.9L522.4 194.5c4.4 12.4 6.8 25.8 6.8 39.7 0 .6 0 1.2 0 1.8l100.3-57.4c8.5-4.9 13.7-13.9 13.7-23.7s-5.2-18.8-13.7-23.7L338.6 4.7c-11.5-6.6-25.7-6.6-37.2 0L13.7 169.3C5.2 174.2 0 183.2 0 193s5.2 18.8 13.7 23.7l288 164.7c11.5 6.6 25.7 6.6 37.2 0l71.6-41c-15.4-2.4-30-7.4-43.3-14.6l-47 26.9L48.4 193 320 37.6l271.6 155.3-45.9 26.2c9.7 8.8 17.6 19.6 23.2 31.7l54.2-31zM160 448c0 8.8 7.2 16 16 16H464c8.8 0 16-7.2 16-16V317.4l-48-27.5V416H208V289.9l-48 27.5V448z"/></svg>',
    github: '<svg viewBox="0 0 496 512"><path d="M165.9 397.4c0 2-2.3 3.6-5.2 3.6-3.3.3-5.6-1.3-5.6-3.6 0-2 2.3-3.6 5.2-3.6 3-.3 5.6 1.3 5.6 3.6zm-31.1-4.5c-.7 2 1.3 4.3 4.3 4.9 2.6 1 5.6 0 6.2-2s-1.3-4.3-4.3-5.2c-2.6-.7-5.5.3-6.2 2.3zm44.2-1.7c-2.9.7-4.9 2.6-4.6 4.9.3 2 2.9 3.3 5.9 2.6 2.9-.7 4.9-2.6 4.6-4.6-.3-1.9-3-3.2-5.9-2.9zM244.8 8C106.1 8 0 113.3 0 252c0 110.9 69.8 205.8 169.5 239.2 12.8 2.3 17.3-5.6 17.3-12.1 0-6.2-.3-40.4-.3-61.4 0 0-70 15-84.7-29.8 0 0-11.4-29.1-27.8-36.6 0 0-22.9-15.7 1.6-15.4 0 0 24.9 2 38.6 25.8 21.9 38.6 58.6 27.5 72.9 20.9 2.3-16 8.8-27.1 16-33.7-55.9-6.2-112.3-14.3-112.3-110.5 0-27.5 7.6-41.3 23.6-58.9-2.6-6.5-11.1-33.3 2.6-67.9 20.9-6.5 69 27 69 27 20-5.6 41.5-8.5 62.8-8.5s42.8 2.9 62.8 8.5c0 0 48.1-33.6 69-27 13.7 34.7 5.2 61.4 2.6 67.9 16 17.7 25.8 31.5 25.8 58.9 0 96.5-58.9 104.2-114.8 110.5 9.2 7.9 17 22.9 17 46.4 0 33.7-.3 75.4-.3 83.6 0 6.5 4.6 14.4 17.3 12.1C428.2 457.8 496 362.9 496 252 496 113.3 383.5 8 244.8 8z"/></svg>',
    email: '<svg viewBox="0 0 512 512"><path d="M48 64C21.5 64 0 85.5 0 112c0 15.1 7.1 29.3 19.2 38.4L236.8 313.6c11.4 8.5 27 8.5 38.4 0L492.8 150.4c12.1-9.1 19.2-23.3 19.2-38.4c0-26.5-21.5-48-48-48H48zM0 176V384c0 35.3 28.7 64 64 64H448c35.3 0 64-28.7 64-64V176L294.4 339.2c-22.8 17.1-54 17.1-76.8 0L0 176z"/></svg>',
    orcid: '<svg viewBox="0 0 24 24"><path d="M12 1.5A10.5 10.5 0 1 0 22.5 12 10.51 10.51 0 0 0 12 1.5Zm0 2a8.5 8.5 0 1 1-8.5 8.5A8.51 8.51 0 0 1 12 3.5Z"/><path d="M8.25 8.6h1.6v7.2h-1.6zM9.05 6.3a1.05 1.05 0 1 1-1.05 1.05A1.05 1.05 0 0 1 9.05 6.3Zm2.6 2.3h3.05a3.6 3.6 0 0 1 0 7.2H11.65Zm1.6 1.5v4.2h1.4a2.1 2.1 0 0 0 0-4.2Z"/></svg>',
    linkedin: '<svg viewBox="0 0 448 512"><path d="M100.28 448H7.4V148.9h92.88zM53.79 108.1C24.09 108.1 0 83.5 0 53.8a53.79 53.79 0 0 1 107.58 0c0 29.7-24.1 54.3-53.79 54.3zM447.9 448h-92.68V302.4c0-34.7-.7-79.2-48.29-79.2-48.29 0-55.69 37.7-55.69 76.7V448h-92.78V148.9h89.08v40.8h1.3c12.4-23.5 42.69-48.3 87.88-48.3 94 0 111.28 61.9 111.28 142.3V448z"/></svg>',
    repo: '<svg viewBox="0 0 496 512"><path d="M165.9 397.4c0 2-2.3 3.6-5.2 3.6-3.3.3-5.6-1.3-5.6-3.6 0-2 2.3-3.6 5.2-3.6 3-.3 5.6 1.3 5.6 3.6zm-31.1-4.5c-.7 2 1.3 4.3 4.3 4.9 2.6 1 5.6 0 6.2-2s-1.3-4.3-4.3-5.2c-2.6-.7-5.5.3-6.2 2.3zm44.2-1.7c-2.9.7-4.9 2.6-4.6 4.9.3 2 2.9 3.3 5.9 2.6 2.9-.7 4.9-2.6 4.6-4.6-.3-1.9-3-3.2-5.9-2.9zM244.8 8C106.1 8 0 113.3 0 252c0 110.9 69.8 205.8 169.5 239.2 12.8 2.3 17.3-5.6 17.3-12.1 0-6.2-.3-40.4-.3-61.4 0 0-70 15-84.7-29.8 0 0-11.4-29.1-27.8-36.6 0 0-22.9-15.7 1.6-15.4 0 0 24.9 2 38.6 25.8 21.9 38.6 58.6 27.5 72.9 20.9 2.3-16 8.8-27.1 16-33.7-55.9-6.2-112.3-14.3-112.3-110.5 0-27.5 7.6-41.3 23.6-58.9-2.6-6.5-11.1-33.3 2.6-67.9 20.9-6.5 69 27 69 27 20-5.6 41.5-8.5 62.8-8.5s42.8 2.9 62.8 8.5c0 0 48.1-33.6 69-27 13.7 34.7 5.2 61.4 2.6 67.9 16 17.7 25.8 31.5 25.8 58.9 0 96.5-58.9 104.2-114.8 110.5 9.2 7.9 17 22.9 17 46.4 0 33.7-.3 75.4-.3 83.6 0 6.5 4.6 14.4 17.3 12.1C428.2 457.8 496 362.9 496 252 496 113.3 383.5 8 244.8 8z"/></svg>'
  };

  var ROLE_LABELS = {
    pi: "Group leader", postdoc: "Postdoc", engineer: "Research Engineer",
    phd: "PhD Student", cosupervised: "Co-supervised PhD Student"
  };

  var GROUPS = [
    { role: "pi", heading: null },
    { role: "postdoc", heading: "Postdocs" },
    { role: "engineer", heading: "Research Engineers" },
    { role: "phd", heading: "PhD Students" },
    { role: "cosupervised", heading: "Co-supervised PhD Students" }
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function initials(name) {
    return name.split(/\s+/).filter(Boolean).slice(0, 2)
      .map(function (w) { return w[0]; }).join("").toUpperCase();
  }

  function personLinks(links) {
    if (!links) return "";
    var order = ["web", "scholar", "orcid", "github", "linkedin", "email"];
    var out = order.filter(function (k) { return links[k]; }).map(function (k) {
      var href = k === "email" ? "mailto:" + links[k]
        : (/^[a-z][a-z0-9+.-]*:/i.test(links[k]) ? links[k] : "https://" + links[k]);
      return '<a class="p-link" href="' + esc(href) + '" title="' + k +
        '"' + (k === "email" ? "" : ' target="_blank" rel="noopener"') + ">" +
        ICONS[k] + "</a>";
    });
    return out.length ? '<div class="p-links">' + out.join("") + "</div>" : "";
  }

  function personCard(p, lead) {
    var avatar = p.photo
      ? '<img class="p-photo" src="' + esc(p.photo) + '" alt="">'
      : '<span class="p-photo p-initials" aria-hidden="true">' + esc(initials(p.name)) + "</span>";
    return '<article class="person' + (lead ? " person-lead" : "") + '">' +
      avatar +
      '<div class="p-body">' +
        '<h4 class="p-name">' + esc(p.name) + "</h4>" +
        '<p class="p-title">' + esc(p.title) + "</p>" +
        (p.topic ? '<p class="p-topic">' + esc(p.topic) + "</p>" : "") +
        personLinks(p.links) +
      "</div></article>";
  }

  function renderPeople(data, container) {
    var people = data.people || [];
    var html = GROUPS.map(function (g) {
      var members = people.filter(function (p) {
        return (p.role || "").toLowerCase() === g.role && !p.alumni;
      });
      if (!members.length) return "";
      var lead = g.role === "pi";
      return (g.heading ? '<h3 class="people-heading">' + g.heading +
                          ' <span class="count">' + members.length + "</span></h3>" : "") +
        '<div class="people-grid' + (lead ? " people-grid-lead" : "") + '">' +
        members.map(function (p) { return personCard(p, lead); }).join("") + "</div>";
    }).join("");

    var alumni = people.filter(function (p) { return p.alumni; });
    if (alumni.length) {
      html += '<h3 class="people-heading">Alumni <span class="count">' + alumni.length +
        "</span></h3><ul class=\"alumni-list\">" +
        alumni.map(function (p) {
          var role = p.title || ROLE_LABELS[(p.role || "").toLowerCase()] || "";
          return '<li class="alum">' +
            '<span class="alum-main">' +
              '<span class="alum-name">' + esc(p.name) + "</span>" +
              (role ? '<span class="alum-role">' + esc(role) + "</span>" : "") +
              (p.topic ? '<span class="alum-topic">' + esc(p.topic) + "</span>" : "") +
            "</span>" + personLinks(p.links) + "</li>";
        }).join("") + "</ul>";
    }
    container.innerHTML = html;
  }

  function projectCard(p) {
    var url = p.repo && /^https?:/.test(p.repo) ? p.repo : ORG + p.repo;
    var vis = visibilityOf(p);
    var linkRepo = vis === "public";      // never link a repository that is not public
    var tags = (p.tags || []).map(function (t) {
      return '<span class="tag">' + esc(t) + "</span>";
    }).join("");
    var flag = vis === "soon" ? '<span class="vis-badge">Coming soon</span>'
             : vis === "hidden" ? '<span class="vis-badge vis-hidden">Hidden</span>' : "";
    var heading = linkRepo
      ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(p.name) + "</a>"
      : (p.homepage ? '<a href="' + esc(p.homepage) + '" target="_blank" rel="noopener">' +
                      esc(p.name) + "</a>" : esc(p.name));
    return '<article class="project' + (vis !== "public" ? " project-" + vis : "") + '">' +
          '<div class="proj-head">' +
            "<h4>" + heading + "</h4>" +
            (flag || (p.language ? '<span class="lang">' + esc(p.language) + "</span>" : "")) +
          "</div>" +
          (p.tagline ? '<p class="proj-tagline">' + esc(p.tagline) + "</p>" : "") +
          (p.description ? '<p class="proj-desc">' + esc(p.description) + "</p>" : "") +
          (tags ? '<div class="tags">' + tags + "</div>" : "") +
          '<div class="proj-links">' +
            (linkRepo ? '<a class="plink" href="' + esc(url) + '" target="_blank" rel="noopener">' +
              ICONS.repo + " Repository</a>" : "") +
            (p.homepage ? '<a class="plink" href="' + esc(p.homepage) +
              '" target="_blank" rel="noopener">' + ICONS.web + " Website</a>" : "") +
          "</div>" +
          "</article>";
  }

  function renderProjects(data, container) {
    var list = (data.projects || []).filter(function (p) {
      return PREVIEW || visibilityOf(p) !== "hidden";
    });
    container.innerHTML = (PREVIEW ? '<p class="preview-flag">Preview mode: hidden ' +
        'projects are shown. Remove ?preview=1 to see the public page.</p>' : "") +
      '<div class="project-grid">' + list.map(projectCard).join("") + "</div>";
  }

  function load(url, target, render) {
    if (!target) return;
    var inline = window["__INLINE_" + target.id.toUpperCase().replace(/-/g, "_") + "__"];
    if (inline) { render(inline, target); return; }
    fetch(url)
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (d) { render(d, target); })
      .catch(function (err) {
        target.innerHTML = '<p class="no-results">Could not load ' + esc(url) +
          " (" + esc(err.message) + ").</p>";
      });
  }

  window.Group = {
    personCard: personCard,
    projectCard: projectCard,
    renderPeople: renderPeople,
    renderProjects: renderProjects
  };

  document.addEventListener("DOMContentLoaded", function () {
    load("data/people.json", document.getElementById("people-list"), renderPeople);
    load("data/projects.json", document.getElementById("projects-list"), renderProjects);
  });
})();
