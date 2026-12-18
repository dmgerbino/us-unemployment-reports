#!/usr/bin/env python3
"""Rebuild index.html (copy of the newest monthly report) and archive.html,
draw each month's share image (og/YYYY-MM.png) and write the share tags
(Open Graph, X card, canonical, description) into every page.

Run from the repo root:  python3 tools/build.py            (draws missing images)
                         python3 tools/build.py --images   (redraws every image)
Monthly reports live at the root as YYYY-MM.html.
"""
import html, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
import og  # noqa: E402

BASE = "https://dmgerbino.github.io/us-unemployment-reports/"
SITE = "The Unemployment Ladder"
START, END = "<!-- share:start -->", "<!-- share:end -->"


def share_block(url, title, desc, image, alt, kind):
    e = lambda v: html.escape(v, quote=True)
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
months = sorted(p for p in root.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].html"))
if not months:
    raise SystemExit("No YYYY-MM.html reports found.")

def pick(text, pattern):
    m = re.search(pattern, text, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""

redraw = "--images" in sys.argv
for p in months:
    if redraw or not (root / "og" / (p.stem + ".png")).exists():
        print("drew", og.render(p)[0].relative_to(root))
    block, _ = month_share(p, BASE + p.name)
    p.write_text(put_share(p.read_text(encoding="utf-8"), block), encoding="utf-8")

rows = []
for p in reversed(months):
    t = p.read_text(encoding="utf-8")
    label = pick(t, r'<span class="eyebrow">Employment Situation · (.*?) data</span>')
    headline = pick(t, r'<h2 id="topline">(.*?)</h2>')
    rows.append(f'<li><a href="{p.name}"><span class="nm">{html.escape(label or p.stem)}</span><span class="hl">{html.escape(headline)}</span></a></li>')

latest = months[-1]
latest_block, latest_d = month_share(latest, BASE)
(root / "index.html").write_text(put_share(latest.read_text(encoding="utf-8"), latest_block),
                                 encoding="utf-8")
archive_block = share_block(
    BASE + "archive.html", f"{SITE}: all monthly reports",
    "Every monthly edition of The Unemployment Ladder, a plain-language guide to the U.S. jobs "
    "report and the six unemployment measures, U-1 to U-6.",
    BASE + "og/" + latest.stem + ".png",
    f"{SITE}, latest edition ({latest_d['label']}): headline unemployment numbers and a bar chart of U-1 to U-6.",
    "website")

archive = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>The Unemployment Ladder: all monthly reports</title>
{archive_block}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Serif:wght@600&display=swap">
<script>(function(){{var t=null;try{{t=localStorage.getItem("ul-theme")}}catch(e){{}}document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark")}})()</script>
<style>
/* @dmgerbino design system. Dark is the default; light applies only when the reader picks it. */
:root{{font-size:16px;color-scheme:dark;--bg:#000000;--surface:#0D0D0D;--ink:#F0EDEA;--muted:#888580;--rule:#1F1F1F;--accent:#5B9BD5;--mark:#FF6B52;--toggle-track:#1F1F1F;--knob:#F0EDEA}}
:root[data-theme="light"]{{color-scheme:light;--bg:#F7F6F3;--surface:#FFFFFF;--ink:#1A1918;--muted:#5C5750;--rule:#E2DFD8;--accent:#2C4A6E;--mark:#C8412D;--toggle-track:#E2DFD8;--knob:#FFFFFF}}
*{{box-sizing:border-box}}
html{{background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.5 "IBM Plex Sans",-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}}
main{{max-width:46rem;margin:0 auto;padding:24px max(16px,env(safe-area-inset-right,0px)) 64px max(16px,env(safe-area-inset-left,0px));display:flex;flex-direction:column;gap:16px}}
:focus-visible{{outline:3px solid var(--mark);outline-offset:2px}}
.top{{display:flex;justify-content:flex-end;align-items:center;gap:8px;font-size:.875rem;color:var(--muted)}}
.toggle{{position:relative;display:inline-block;width:52px;height:28px;cursor:pointer;flex:none}}
.toggle input{{position:absolute;opacity:0;width:100%;height:100%;margin:0;cursor:pointer}}
.toggle-track{{position:absolute;inset:0;border-radius:14px;background:var(--toggle-track);border:1px solid var(--rule)}}
.toggle-track::after{{content:'';position:absolute;top:2px;left:2px;width:22px;height:22px;border-radius:50%;background:var(--knob);border:1px solid var(--rule);transition:transform .28s cubic-bezier(.34,1.56,.64,1)}}
.toggle input:checked+.toggle-track::after{{transform:translateX(24px)}}
.toggle input:focus-visible+.toggle-track{{outline:3px solid var(--mark);outline-offset:2px}}
@media (prefers-reduced-motion:reduce){{.toggle-track::after{{transition:none}}}}
h1{{font-family:"IBM Plex Serif",Georgia,serif;font-weight:600;font-size:1.953rem;line-height:1.2;margin:0;text-wrap:balance}}
p{{margin:0;color:var(--muted);max-width:60ch}}
a{{color:var(--accent);text-decoration:underline;text-underline-offset:2px}}
ul{{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}}
li a{{display:flex;flex-direction:column;gap:2px;background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--accent);border-radius:12px;padding:12px 16px;color:inherit;text-decoration:none}}
li a:hover{{border-color:var(--accent)}}
li .nm{{font-weight:600;color:var(--accent);text-decoration:underline;text-underline-offset:2px}}
li .hl{{line-height:1.4}}
</style></head><body><main>
<div class="top"><span id="theme-label" aria-live="polite">Dark mode</span><label class="toggle" for="theme-toggle"><input type="checkbox" id="theme-toggle" role="switch" aria-label="Dark mode" aria-checked="true" checked><span class="toggle-track"></span></label></div>
<h1>The Unemployment Ladder: all monthly reports</h1>
<p>Each report explains the six BLS unemployment measures (U-1 to U-6), the month's headline numbers and story, and how earlier numbers were revised. <a href="index.html">Latest report</a></p>
<ul>
{chr(10).join(rows)}
</ul>
</main>
<script>(function(){{var r=document.documentElement,c=document.getElementById("theme-toggle"),l=document.getElementById("theme-label");
function set(d){{r.setAttribute("data-theme",d?"dark":"light");c.checked=d;c.setAttribute("aria-checked",String(d));l.textContent=d?"Dark mode":"Light mode"}}
set(r.getAttribute("data-theme")!=="light");
c.addEventListener("change",function(){{set(c.checked);try{{localStorage.setItem("ul-theme",c.checked?"dark":"light")}}catch(e){{}}}})}})()</script>
</body></html>
"""
(root / "archive.html").write_text(archive, encoding="utf-8")
print(f"index.html <- {latest.name}; archive lists {len(months)} report(s)")
