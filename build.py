#!/usr/bin/env python3
"""Build every page of the site from content/*.html and data/*.json.

    python3 build.py

- content/<page>.html holds each page's text. {{placeholders}} in it are
  filled from the data files (recent posts, Work lists, ...).
- data/writing.json, data/talks.json and data/publications.json list every
  post, talk, paper and book.
  Current-year items are shown first; older ones go into a collapsible
  Archive at the bottom of Writing and Talks.
- Header, footer and <head> are shared, so they live only here.

Data fields
  writing: date "YYYY-MM", title, url, source, tag (see TAGS)
  talks:   date "YYYY-MM", kind (see KINDS), title, url ("" if none), note
  publications: date "YYYY-MM", kind (see PUB_KINDS), title, url, note
  optional on both:
    work: one of the Work-page areas (tpu, agents, science, 3p) to list it there
    work_title / work_url: label and link to use on the Work page instead
  optional on talks:
    home: false to keep it out of "Recent talks" on Home
"""
import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent
YEAR = datetime.date.today().year

PAGES = [("index.html", "Home"), ("work.html", "Work"), ("writing.html", "Writing"),
         ("talks.html", "Talks"), ("publications.html", "Publications"), ("about.html", "About"),
         ("search.html", "Search")]
TAGS = {"tpu": "TPU", "agents": "Agentic Infra", "science": "AI for science", "3p": "3P models", "other": "Others"}
KINDS = {"video": "Videos", "podcast": "Podcasts", "course": "Courses", "other": "Others"}
PUB_KINDS = {"paper": "Papers", "book": "Books"}
AREAS = ("tpu", "agents", "science", "3p")
SOCIAL = [  # (label, url, 24x24 icon path); same order in footer and on Home
    ("X", "https://x.com/ivnardini",
     "M18.9 1.2h3.7l-8 9.1L24 22.8h-7.4l-5.8-7.6-6.6 7.6H.5l8.6-9.8L0 1.2h7.6l5.2 6.9 6.1-6.9zm-1.3 19.4h2L6.5 3.3H4.3l13.3 17.3z"),
    ("LinkedIn", "https://www.linkedin.com/in/ivan-nardini/",
     "M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"),
    ("GitHub", "https://github.com/inardini",
     "M12 .3a12 12 0 0 0-3.8 23.4c.6.1.8-.3.8-.6v-2c-3.3.7-4-1.6-4-1.6-.6-1.4-1.4-1.8-1.4-1.8-1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 0-.8.4-1.3.7-1.6-2.7-.3-5.5-1.3-5.5-6 0-1.2.5-2.3 1.3-3.1-.2-.4-.6-1.6 0-3.2 0 0 1-.3 3.4 1.2a11.5 11.5 0 0 1 6 0c2.3-1.5 3.3-1.2 3.3-1.2.6 1.6.2 2.8.1 3.2.8.8 1.3 1.9 1.3 3.2 0 4.6-2.8 5.6-5.5 5.9.5.4.9 1.1.9 2.2v3.3c0 .3.1.7.8.6A12 12 0 0 0 12 .3"),
    ("Medium", "https://medium.com/@ivnardini",
     "M13.5 12a6.75 6.75 0 1 1-13.5 0 6.75 6.75 0 0 1 13.5 0zm7.4 0c0 3.5-1.5 6.4-3.4 6.4s-3.4-2.9-3.4-6.4 1.5-6.4 3.4-6.4 3.4 2.9 3.4 6.4zM24 12c0 3.2-.5 5.7-1.2 5.7s-1.2-2.5-1.2-5.7.5-5.7 1.2-5.7S24 8.8 24 12z"),
    ("Substack", "https://inardini.substack.com/",
     "M22.54 8.25H1.46V5.42h21.08v2.83zM1.46 10.8V24L12 18.11 22.54 24V10.8H1.46zM22.54 0H1.46v2.84h21.08V0z"),
]


def esc(s):
    return html.escape(s, quote=True)


def month(d):
    return datetime.date(int(d[:4]), int(d[5:7]), 1).strftime("%b %Y")


# ---------------------------------------------------------------- data

def load(name, required, enum_field, enum):
    path = ROOT / "data" / name
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path}: not valid JSON: {e}")
    problems = []
    for i, it in enumerate(items):
        where = f'{name} #{i + 1} ("{it.get("title", "?")}")'
        missing = [k for k in required if k not in it]
        if missing:
            problems.append(f"{where}: missing {', '.join(missing)}")
            continue
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", it["date"]):
            problems.append(f'{where}: date must look like "2026-07", got "{it["date"]}"')
        if it[enum_field] not in enum:
            problems.append(f'{where}: {enum_field} must be one of {", ".join(enum)}, got "{it[enum_field]}"')
        if it.get("url") and not it["url"].startswith(("https://", "http://")):
            problems.append(f'{where}: url must start with https://, got "{it["url"]}"')
        if it.get("work") and it["work"] not in AREAS:
            problems.append(f'{where}: work must be one of {", ".join(AREAS)}, got "{it["work"]}"')
    if problems:
        sys.exit("Fix these in the data, then run build.py again:\n  " + "\n  ".join(problems))
    return sorted(items, key=lambda it: it["date"], reverse=True)  # stable: keeps file order within a month


# ---------------------------------------------------------------- HTML pieces

def item(date, title, url, note=""):
    link = f'<a href="{esc(url)}">{esc(title)}</a>' if url else esc(title)
    note = f' <span class="note">{esc(note)}</span>' if note else ""
    return f'    <li><span class="d">{month(date)}</span><span>{link}{note}</span></li>'


def ul(lines, id_=None):
    id_ = f' id="{id_}"' if id_ else ""
    return f'  <ul class="plain"{id_}>\n' + "\n".join(lines) + "\n  </ul>"


def post_list(posts, id_=None):
    return ul([item(p["date"], p["title"], p["url"], p["source"]) for p in posts], id_)


def talk_sections(talks, level, podcast_intro):
    """Talks grouped by kind. level 2 on the page itself, 3 inside the archive."""
    attr = "" if level == 2 else ' class="year"'
    out = []
    for kind, label in KINDS.items():
        ts = [t for t in talks if t["kind"] == kind]
        if not ts:
            continue
        out.append(f"  <h{level}{attr}>{label}</h{level}>")
        if kind == "podcast" and podcast_intro:
            out.append('  <p class="muted">I co-host <em>The Agent Factory</em>, '
                       "Google Cloud's video podcast about building agents for production.</p>")
        out.append(ul([item(t["date"], t["title"], t["url"], t["note"]) for t in ts]))
    return "\n\n".join(out)


def posts_by_year(posts):
    years = sorted({p["date"][:4] for p in posts}, reverse=True)
    return "\n".join(f'  <h3 class="year">{y}</h3>\n'
                     f'{post_list([p for p in posts if p["date"][:4] == y])}' for y in years)


def archive(items, what, inner):
    if not items:
        return ""
    years = sorted({it["date"][:4] for it in items})
    span = years[0] if len(years) == 1 else f"{years[0]}–{years[-1]}"
    return (f'  <details class="archive" id="archive">\n'
            f'  <summary>Archive <span class="muted">{len(items)} {what}, {span}</span></summary>\n'
            f"{inner}\n  </details>")


def nothing_yet(what):
    return f'  <p class="muted">Nothing yet in {YEAR}. Older {what} are in the archive below.</p>'


def social_icons():
    links = "\n".join(f'      <a href="{u}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{p}"/></svg>{n}</a>'
                      for n, u, p in SOCIAL)
    return f'    <div class="social">\n{links}\n    </div>'


def header(current):
    nav = "".join(f'<a href="{f}"' + (' aria-current="page"' if f == current else "") + f">{n}</a>" for f, n in PAGES)
    return ('<header class="site"><div class="wrap"><a class="name" href="index.html">Ivan Nardini</a>'
            f'<nav>{nav}<button class="theme-toggle" type="button" hidden></button></nav></div></header>')


def footer():
    return '<footer class="site"><div class="wrap">' + "".join(f'<a href="{u}">{n}</a>' for n, u, _ in SOCIAL) + "</div></footer>"


def asset_version():
    """Changes whenever the CSS or JS changes, so browsers fetch the new file."""
    h = hashlib.sha1()
    for f in ("assets/style.css", "assets/site.js"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:8]


def page(filename, title, description, body, main_class="wrap"):
    v = asset_version()
    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<script>try{{document.documentElement.dataset.theme=localStorage.getItem("theme")==="light"?"light":"dark"}}catch(e){{document.documentElement.dataset.theme="dark"}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css?v={v}">
</head>
<body>
{header(filename)}
<main class="{main_class}">
{body.strip(chr(10))}
</main>
{footer()}
<script src="assets/site.js?v={v}"></script>
</body>
</html>
"""
    (ROOT / filename).write_text(out, encoding="utf-8")


def content_page(filename, fills):
    """content/<filename>: metadata in <!-- key: value --> lines, then the body with {{placeholders}}."""
    src = (ROOT / "content" / filename).read_text(encoding="utf-8")
    meta = dict(re.findall(r"^<!--\s*(\w+):\s*(.*?)\s*-->$", src, flags=re.M))
    body = re.sub(r"^<!--\s*\w+:.*?-->\n", "", src, flags=re.M)
    unknown = sorted(set(re.findall(r"\{\{(\w+)\}\}", body)) - set(fills))
    if unknown:
        sys.exit(f"content/{filename}: unknown placeholder(s): {', '.join(unknown)}")
    body = re.sub(r"\{\{(\w+)\}\}", lambda m: fills[m.group(1)], body)
    page(filename, meta["title"], meta["description"], body, meta.get("main_class", "wrap"))


# ---------------------------------------------------------------- pages

def main():
    writing = load("writing.json", ("date", "title", "url", "source", "tag"), "tag", TAGS)
    talks = load("talks.json", ("date", "kind", "title", "url", "note"), "kind", KINDS)
    pubs = load("publications.json", ("date", "kind", "title", "url", "note"), "kind", PUB_KINDS)
    this_year = lambda it: int(it["date"][:4]) == YEAR
    w_now = [p for p in writing if this_year(p)]
    w_old = [p for p in writing if not this_year(p)]
    t_now = [t for t in talks if this_year(t)]
    t_old = [t for t in talks if not this_year(t)]

    # Writing: current year first, older posts in the archive (same layout as Talks).
    page("writing.html", "Writing · Ivan Nardini", "Posts by Ivan Nardini.", f"""
  <h1>Writing</h1>
  <p>Posts on the Google Developers Blog, the Google Cloud Blog, the Google Developer forums, <a href="https://medium.com/@ivnardini">Medium</a> and <a href="https://inardini.substack.com/">Substack</a>.</p>

{post_list(w_now, "posts") if w_now else nothing_yet("posts")}

{archive(w_old, "posts", posts_by_year(w_old))}
""")

    agent_factory_now = any("Agent Factory" in t["note"] for t in t_now)
    page("talks.html", "Talks · Ivan Nardini", "Videos, podcasts and courses by Ivan Nardini.", f"""
  <h1>Talks</h1>
  <p>To invite me, see my <a href="https://sessionize.com/inardini/">speaker profile</a> or write to me on <a href="https://x.com/ivnardini">X</a> or <a href="https://www.linkedin.com/in/ivan-nardini/">LinkedIn</a>.</p>

{talk_sections(t_now, 2, agent_factory_now) if t_now else nothing_yet("talks")}

{archive(t_old, "talks, podcasts and courses", talk_sections(t_old, 3, not agent_factory_now))}
""")

    # Publications: one section per kind (Papers, Books), shown only when it has entries.
    pub_sections = "\n\n".join(
        f"  <h2>{label}</h2>\n" + ul([item(p["date"], p["title"], p["url"], p["note"]) for p in pubs if p["kind"] == kind])
        for kind, label in PUB_KINDS.items() if any(p["kind"] == kind for p in pubs))
    page("publications.html", "Publications · Ivan Nardini", "Papers and books by Ivan Nardini.", f"""
  <h1>Publications</h1>
  <p>Papers and books I've co-authored.</p>

{pub_sections}
""")

    def work_list(area):
        rows = sorted((it for it in writing + talks if it.get("work") == area), key=lambda it: it["date"], reverse=True)
        return ul([item(it["date"], it.get("work_title", it["title"]), it.get("work_url", it["url"])) for it in rows])

    home_talks = [t for t in talks if t["kind"] != "course" and t.get("home", True)][:3]
    courses = [t for t in talks if t["kind"] == "course"][:2]
    fills = {
        "social_icons": social_icons(),
        "recent_writing": ul([item(p["date"], p["title"], p["url"]) for p in writing[:3]]),
        "recent_talks": ul([item(t["date"], t["title"], t["url"]) for t in home_talks]),
        "teaching": ul([item(t["date"], t["title"], t["url"], t["note"]) for t in courses]),
        **{f"work_{a}": work_list(a) for a in AREAS},
    }
    for f in ("index.html", "work.html", "about.html", "search.html"):
        content_page(f, fills)

    print(f"Built {len(PAGES)} pages. {YEAR}: {len(w_now)} posts, {len(t_now)} talks. "
          f"Archive: {len(w_old)} posts, {len(t_old)} talks. Publications: {len(pubs)}.")


if __name__ == "__main__":
    main()
