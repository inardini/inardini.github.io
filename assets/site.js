// Small enhancements on top of static HTML. Every page works without this file;
// it adds the light/dark toggle, the archive behaviour and search.
(function () {
  var root = document.documentElement;

  // ---- Light/dark toggle (button is in the HTML, hidden until JS runs)
  var SUN = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/></svg>';
  var MOON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/></svg>';
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    var paint = function () {
      var dark = root.dataset.theme !== "light";
      toggle.innerHTML = dark ? SUN : MOON;
      toggle.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      toggle.title = toggle.getAttribute("aria-label");
    };
    toggle.addEventListener("click", function () {
      root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
      try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
      paint();
    });
    paint();
    toggle.hidden = false;
  }

  // ---- Links ending in #archive open the dropdown
  var archive = document.getElementById("archive");
  if (archive && location.hash === "#archive") archive.open = true;

  // ---- Search (static: reads the same data files the pages are built from)
  var input = document.getElementById("search-input");
  if (!input) return;
  var out = document.getElementById("search-results");
  var status = document.getElementById("search-status");
  var KINDS = { video: "Videos", podcast: "Podcasts", course: "Courses", other: "Others" };
  var index = [];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function month(d) {
    return new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, 1).toLocaleString("en-US", { month: "short", year: "numeric" });
  }
  function getJSON(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url + " " + r.status); return r.json(); });
  }

  var PUB_KINDS = { paper: "Papers", book: "Books" };
  Promise.all([getJSON("data/writing.json"), getJSON("data/talks.json"), getJSON("data/publications.json")]).then(function (res) {
    res[2].forEach(function (p) {
      index.push({ date: p.date, title: p.title, href: p.url, where: "Publications · " + PUB_KINDS[p.kind] + " · " + p.note, extra: p.kind });
    });
    res[0].forEach(function (p) {
      index.push({ date: p.date, title: p.title, href: p.url, where: "Writing · " + p.source, extra: p.tag });
    });
    res[1].forEach(function (t) {
      index.push({ date: t.date, title: t.title, href: t.url || "talks.html",
        where: "Talks · " + KINDS[t.kind] + (t.note ? " · " + t.note : ""), extra: t.kind });
    });
    index.forEach(function (it) { it.hay = (it.title + " " + it.where + " " + it.extra + " " + month(it.date)).toLowerCase(); });
    index.sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0; });
    var q0 = new URLSearchParams(location.search).get("q");
    if (q0) input.value = q0;
    run();
    input.addEventListener("input", run);
  }).catch(function () {
    status.innerHTML = 'Search is unavailable right now. Everything is also listed on <a href="writing.html">Writing</a> and <a href="talks.html">Talks</a>.';
  });

  function run() {
    var raw = input.value.trim();
    var terms = raw.toLowerCase().split(/\s+/).filter(Boolean);
    var hits = terms.length ? index.filter(function (it) {
      return terms.every(function (t) { return it.hay.indexOf(t) >= 0; });
    }) : [];
    out.innerHTML = hits.map(function (it) {
      return '<li><span class="d">' + month(it.date) + '</span><span><a href="' + esc(it.href) + '">' + esc(it.title) +
        '</a><span class="where">' + esc(it.where) + "</span></span></li>";
    }).join("");
    status.textContent = !terms.length ? index.length + " posts, talks and publications. Start typing." :
      hits.length + (hits.length === 1 ? " result" : " results") + " for “" + raw + "”";
    var url = new URL(location.href);
    if (terms.length) url.searchParams.set("q", raw); else url.searchParams.delete("q");
    history.replaceState(null, "", url);
  }
})();
