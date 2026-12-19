#!/usr/bin/env python3
"""Rebuild the site from the monthly reports and the change record.

What it does, every run:
- copies the newest YYYY-MM.html to index.html and lists every report in archive.html
- draws each month's missing share image (og/YYYY-MM.png) and writes the share tags
  (Open Graph, X card, canonical, description) into every page
- keeps the public change log: adds an entry to changes.json for any new monthly
  report, writes changes.html (every change to the site, newest first) and fills
  each report's "What changed on this page" list from the same record
- puts the footer links (latest report, all reports, changes) on every page

Run from the repo root:
  python3 tools/build.py                              rebuild (draws missing images)
  python3 tools/build.py --images                     also redraw every share image
  python3 tools/build.py --log "What changed." --kind design [--page 2026-11]
                                                      add a dated entry, then rebuild
  python3 tools/build.py --no-log                     rebuild without the log check,
                                                      only for changes readers can't see

The build stops if a report page or a build script changed since the last commit
and no entry was added to the change log, so no change goes unlisted.
"""
import argparse, datetime, html, json, pathlib, re, subprocess, sys
from zoneinfo import ZoneInfo

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
import og  # noqa: E402

BASE = "https://dmgerbino.github.io/us-unemployment-reports/"
REPO = "https://github.com/dmgerbino/us-unemployment-reports"
SITE = "The Unemployment Ladder"
START, END = "<!-- share:start -->", "<!-- share:end -->"
LOG_START, LOG_END = "<!-- changes:start -->", "<!-- changes:end -->"
NAV_START, NAV_END = "<!-- footnav:start -->", "<!-- footnav:end -->"
KINDS = {
    "report": "New report", "revision": "BLS revision", "correction": "Correction",
    "fix": "Fix", "design": "Design", "typography": "Typography", "wording": "Wording",
    "site": "Site",
}
GENERATED = {"index.html", "archive.html", "changes.html", "changes.json"}
e = lambda v: html.escape(v, quote=True)

ap = argparse.ArgumentParser(description="Rebuild The Unemployment Ladder site.")
ap.add_argument("--images", action="store_true", help="redraw every share image")
ap.add_argument("--log", metavar="TEXT", help="add a change-log entry dated today (Eastern time)")
ap.add_argument("--kind", choices=sorted(KINDS), default="design", help="kind of change for --log")
ap.add_argument("--page", metavar="YYYY-MM", help="report the --log entry is about, if one")
ap.add_argument("--date", metavar="YYYY-MM-DD", help="date for --log (default: today, Eastern time)")
ap.add_argument("--no-log", action="store_true", help="skip the check for a change-log entry")
args = ap.parse_args()
today = datetime.datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def share_block(url, title, desc, image, alt, kind):
    tags = [
        f'<link rel="canonical" href="{e(url)}">',
        f'<meta name="description" content="{e(desc)}">',
        f'<meta property="og:type" content="{kind}">',
        f'<meta property="og:site_name" content="{SITE}">',
        '<meta property="og:locale" content="en_US">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:image" content="{e(image)}">',
        '<meta property="og:image:type" content="image/png">',
        f'<meta property="og:image:width" content="{og.W}">',
        f'<meta property="og:image:height" content="{og.H}">',
        f'<meta property="og:image:alt" content="{e(alt)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:creator" content="@dmgerbino">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{e(image)}">',
        f'<meta name="twitter:image:alt" content="{e(alt)}">',
    ]
    return START + "\n" + "\n".join(tags) + "\n" + END


def between(text, start, end, inner, fallback=None):
    """Replace what sits between two markers; if they're missing, call fallback."""
    if start in text:
        return re.sub(re.escape(start) + ".*?" + re.escape(end),
                      lambda m: start + inner + end, text, flags=re.S)
    return fallback(text) if fallback else text


def put_share(text, block):
    if START in text:
        return re.sub(re.escape(START) + ".*?" + re.escape(END), lambda m: block, text, flags=re.S)
    return re.sub(r"(</title>\n?)", lambda m: m.group(1) + block + "\n", text, count=1)


def month_share(p, url):
    d = og.read_report(p)
    st = d["stats"]
    u3, u6 = st["Unemployment rate (U-3)"][0], st["Broadest rate (U-6)"][0]
    pay = st["Payroll jobs added"][0]
    title = f"{SITE}: {d['label']}"
    desc = (f"{d['headline']}. A plain-language guide to the {d['label']} U.S. jobs report "
            f"and the six unemployment measures, U-1 to U-6.")
    alt = (f"{SITE}, {d['label']}: official unemployment rate {u3}, broadest rate {u6}, "
           f"payroll jobs {pay} (first estimate), and a bar chart of U-1 to U-6.")
    return share_block(url, title, desc, BASE + "og/" + p.stem + ".png", alt, "article"), d


def pick(text, pattern):
    m = re.search(pattern, text, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""


def day(iso, long=False):
    d = datetime.date.fromisoformat(iso)
    return d.strftime(f"%{'B' if long else 'b'} {d.day}, %Y")


def git(*a):
    try:
        return subprocess.run(["git", "-c", f"safe.directory={root}", *a], cwd=root,
                              capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


# ---------- change record ----------
changes_path = root / "changes.json"
changes = json.loads(changes_path.read_text(encoding="utf-8")) if changes_path.exists() else []
before = json.dumps(changes)

months = sorted(root.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].html"))
if not months:
    raise SystemExit("No YYYY-MM.html reports found.")
stems = {p.stem for p in months}


def add(entry):
    changes.insert(0, {k: v for k, v in entry.items() if v})


if args.log:
    if args.page and args.page not in stems:
        raise SystemExit(f"--page {args.page}: there is no {args.page}.html")
    add({"date": args.date or today, "kind": args.kind, "page": args.page, "text": args.log.strip()})

# A new monthly report gets its entry automatically.
for p in months:
    if not any(c.get("kind") == "report" and c.get("page") == p.stem for c in changes):
        d = og.read_report(p)
        add({"date": today, "kind": "report", "page": p.stem,
             "text": f"Published the {d['label'] or p.stem} report, from the BLS jobs report "
                     f"released {d['released'] or 'this month'}."})
        print("logged new report", p.name)

for c in changes:
    if c.get("kind") not in KINDS:
        raise SystemExit(f"changes.json: unknown kind {c.get('kind')!r} (use one of {', '.join(KINDS)})")
    datetime.date.fromisoformat(c["date"])

# Refuse to rebuild over unlisted changes to what readers see.
status = git("status", "--porcelain")
if status is not None and not args.no_log:
    touched = [ln[3:].strip() for ln in status.splitlines()]
    visible = [f for f in touched if f not in GENERATED and not f.startswith("og/")
               and (re.fullmatch(r"\d{4}-\d{2}\.html", f) or f.startswith("tools/") and f.endswith(".py"))]
    committed = git("show", "HEAD:changes.json")
    unchanged = committed is not None and json.loads(committed or "[]") == changes
    if visible and unchanged:
        raise SystemExit(
            "These changed since the last commit but the change log has no new entry:\n  "
            + "\n  ".join(visible)
            + '\nAdd one with:  python3 tools/build.py --log "What changed, in plain words." --kind design'
            + "\n(or pass --no-log if readers can't see the change)")

changes.sort(key=lambda c: c["date"], reverse=True)  # stable: same-day entries keep their order
if json.dumps(changes) != before or not changes_path.exists():
    changes_path.write_text(json.dumps(changes, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------- shared pieces ----------
labels = {p.stem: pick(p.read_text(encoding="utf-8"),
                       r'<span class="eyebrow">Employment Situation · (.*?) data</span>') or p.stem
          for p in months}
NAV = ('<nav class="footnav" aria-label="Site"><a href="index.html">Latest report</a>'
       '<a href="archive.html">All monthly reports</a><a href="changes.html">Changes</a></nav>')
footnav = NAV_START + NAV + NAV_END


def put_nav(text):
    return between(text, NAV_START, NAV_END, NAV,
                   lambda t: t.replace("</footer>", footnav + "\n</footer>", 1))


def page_log(stem):
    rows = [f'\n    <li><time datetime="{c["date"]}">{day(c["date"])}</time><span>{e(c["text"])}</span></li>'
            for c in changes if c.get("page") == stem]
    return "".join(rows) + "\n  "


# ---------- monthly pages, index ----------
for p in months:
    if args.images or not (root / "og" / (p.stem + ".png")).exists():
        print("drew", og.render(p)[0].relative_to(root))
    block, _ = month_share(p, BASE + p.name)
    t = put_share(p.read_text(encoding="utf-8"), block)
    t = put_nav(between(t, LOG_START, LOG_END, page_log(p.stem)))
    p.write_text(t, encoding="utf-8")

latest = months[-1]
latest_block, latest_d = month_share(latest, BASE)
(root / "index.html").write_text(put_share(latest.read_text(encoding="utf-8"), latest_block),
                                 encoding="utf-8")
latest_img = BASE + "og/" + latest.stem + ".png"
latest_alt = (f"{SITE}, latest edition ({latest_d['label']}): headline unemployment numbers "
              f"and a bar chart of U-1 to U-6.")

# ---------- archive.html and changes.html share one shell ----------
SHELL_CSS = """
/* @dmgerbino design system. Dark is the default; light applies only when the reader picks it. */
:root{font-size:16px;color-scheme:dark;--bg:#000000;--surface:#0D0D0D;--ink:#F0EDEA;--muted:#888580;--rule:#1F1F1F;--accent:#5B9BD5;--mark:#FF6B52;--toggle-track:#1F1F1F;--knob:#F0EDEA}
:root[data-theme="light"]{color-scheme:light;--bg:#F7F6F3;--surface:#FFFFFF;--ink:#1A1918;--muted:#5C5750;--rule:#E2DFD8;--accent:#2C4A6E;--mark:#C8412D;--toggle-track:#E2DFD8;--knob:#FFFFFF}
*{box-sizing:border-box;min-width:0}
html{background:var(--bg)}
body{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.5 "IBM Plex Sans",-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
main{max-width:46rem;margin:0 auto;padding:24px max(16px,env(safe-area-inset-right,0px)) 64px max(16px,env(safe-area-inset-left,0px));display:flex;flex-direction:column;gap:16px}
:focus-visible{outline:3px solid var(--mark);outline-offset:2px}
.top{display:flex;justify-content:flex-end;align-items:center;gap:8px;font-size:.875rem;color:var(--muted)}
.toggle{position:relative;display:inline-block;width:52px;height:28px;cursor:pointer;flex:none}
.toggle input{position:absolute;opacity:0;width:100%;height:100%;margin:0;cursor:pointer}
.toggle-track{position:absolute;inset:0;border-radius:14px;background:var(--toggle-track);border:1px solid var(--rule)}
.toggle-track::after{content:'';position:absolute;top:2px;left:2px;width:22px;height:22px;border-radius:50%;background:var(--knob);border:1px solid var(--rule);transition:transform .28s cubic-bezier(.34,1.56,.64,1)}
.toggle input:checked+.toggle-track::after{transform:translateX(24px)}
.toggle input:focus-visible+.toggle-track{outline:3px solid var(--mark);outline-offset:2px}
@media (prefers-reduced-motion:reduce){.toggle-track::after{transition:none}}
h1{font-family:"IBM Plex Serif",Georgia,serif;font-weight:600;font-size:1.953rem;line-height:1.2;margin:0;text-wrap:balance}
h2{font-family:"IBM Plex Serif",Georgia,serif;font-weight:600;font-size:1.25rem;line-height:1.3;margin:16px 0 8px}
p{margin:0;color:var(--muted);max-width:60ch}
a{color:var(--accent);text-decoration:underline;text-underline-offset:2px}
.reports{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}
.reports li a{display:flex;flex-direction:column;gap:2px;background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--accent);border-radius:12px;padding:12px 16px;color:inherit;text-decoration:none}
.reports li a:hover{border-color:var(--accent)}
.reports .nm{font-weight:600;color:var(--accent);text-decoration:underline;text-underline-offset:2px}
.reports .hl{line-height:1.4}
.log{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.log li{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:12px 16px;display:flex;flex-direction:column;gap:8px}
.log .kind{align-self:flex-start;font-size:.75rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
.log .txt{margin:0;color:var(--ink);line-height:1.5;max-width:none}
.log .meta{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:.875rem;color:var(--muted)}
footer{border-top:1px solid var(--rule);margin-top:32px;padding-top:24px;font-size:.875rem;color:var(--muted)}
.footnav{display:flex;flex-wrap:wrap;gap:8px 24px}
"""
THEME_HEAD = '<script>(function(){var t=null;try{t=localStorage.getItem("ul-theme")}catch(e){}document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark")})()</script>'
THEME_TAIL = """<script>(function(){var r=document.documentElement,c=document.getElementById("theme-toggle"),l=document.getElementById("theme-label");
function set(d){r.setAttribute("data-theme",d?"dark":"light");c.checked=d;c.setAttribute("aria-checked",String(d));l.textContent=d?"Dark mode":"Light mode"}
set(r.getAttribute("data-theme")!=="light");
c.addEventListener("change",function(){set(c.checked);try{localStorage.setItem("ul-theme",c.checked?"dark":"light")}catch(e){}})})()</script>"""
TOGGLE = ('<div class="top"><span id="theme-label" aria-live="polite">Dark mode</span><label class="toggle" '
          'for="theme-toggle"><input type="checkbox" id="theme-toggle" role="switch" aria-label="Dark mode" '
          'aria-checked="true" checked><span class="toggle-track"></span></label></div>')


def shell(title, block, body):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
{block}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Serif:wght@600&display=swap">
{THEME_HEAD}
<style>{SHELL_CSS}</style></head><body><main>
{TOGGLE}
{body}
<footer>{footnav}</footer>
</main>
{THEME_TAIL}
</body></html>
"""


rows = [f'<li><a href="{p.name}"><span class="nm">{e(labels[p.stem])}</span>'
        f'<span class="hl">{e(pick(p.read_text(encoding="utf-8"), r"<h2 id=.topline.>(.*?)</h2>"))}</span></a></li>'
        for p in reversed(months)]
archive_block = share_block(
    BASE + "archive.html", f"{SITE}: all monthly reports",
    "Every monthly edition of The Unemployment Ladder, a plain-language guide to the U.S. jobs "
    "report and the six unemployment measures, U-1 to U-6.", latest_img, latest_alt, "website")
(root / "archive.html").write_text(shell(f"{SITE}: all monthly reports", archive_block, f"""<h1>The Unemployment Ladder: all monthly reports</h1>
<p>Each report explains the six BLS unemployment measures (U-1 to U-6), the month's headline numbers and story, and how earlier numbers were revised. <a href="index.html">Latest report</a></p>
<ul class="reports">
{chr(10).join(rows)}
</ul>"""), encoding="utf-8")

groups, sections = {}, []
for c in changes:
    groups.setdefault(c["date"], []).append(c)
for d, items in groups.items():
    lis = []
    for c in items:
        meta = []
        if c.get("page") in labels:
            meta.append(f'<a href="{c["page"]}.html">{e(labels[c["page"]])} report</a>')
        if c.get("commit"):
            meta.append(f'<a href="{REPO}/commit/{e(c["commit"])}">See the code change</a>')
        lis.append(f'<li><span class="kind">{KINDS[c["kind"]]}</span><p class="txt">{e(c["text"])}</p>'
                   + (f'<span class="meta">{"".join(f"<span>{m}</span>" for m in meta)}</span>' if meta else "")
                   + "</li>")
    sections.append(f'<section aria-labelledby="d{d}"><h2 id="d{d}"><time datetime="{d}">{day(d, True)}</time></h2>\n'
                    f'<ul class="log">\n' + "\n".join(lis) + "\n</ul></section>")
first = day(min(groups), True) if groups else ""
changes_block = share_block(
    BASE + "changes.html", f"Changes to {SITE}",
    f"Every change to {SITE}, newest first: new monthly reports, BLS revisions, and design, "
    "wording and typography fixes.", latest_img, latest_alt, "website")
(root / "changes.html").write_text(shell(f"Changes to {SITE}", changes_block, f"""<h1>Changes to The Unemployment Ladder</h1>
<p>Every change to this site is listed here, newest first, so you can see what changed and when. That includes each new monthly report, corrections when the Bureau of Labor Statistics revises its numbers, and fixes to design, wording and typography, however small. The full history of the code is on <a href="{REPO}/commits/main">GitHub</a>.</p>
<p>{len(changes)} change{'s' if len(changes) != 1 else ''} since {first}.</p>
{chr(10).join(sections)}"""), encoding="utf-8")

print(f"index.html <- {latest.name}; archive lists {len(months)} report(s); "
      f"changes.html lists {len(changes)} change(s)")
