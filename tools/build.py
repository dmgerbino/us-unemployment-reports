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
    rows.append(f'<li><a href="{p.name}">{html.escape(label or p.stem)}</a><span>{html.escape(headline)}</span></li>')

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
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Unemployment Ladder: all monthly reports</title>
{archive_block}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;800&display=swap">
<style>
:root{{color-scheme:light;--bg:#f7f8fa;--ink:#18212e;--muted:#5a6676;--rule:#dde2ea;--accent:#1a4480}}
@media (prefers-color-scheme: dark){{:root{{--bg:#000;--ink:#e6eaf0;--muted:#9aa6b6;--rule:#263040;--accent:#7fa8e0;color-scheme:dark}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Public Sans",system-ui,sans-serif;padding:32px 16px 64px}}
main{{max-width:820px;margin:0 auto;display:flex;flex-direction:column;gap:20px}}
h1{{font-size:clamp(2rem,5vw,2.6rem);font-weight:800;margin:0;line-height:1.15}}
ul{{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}}
li{{display:flex;flex-direction:column;gap:2px;padding:14px 0;border-bottom:1px solid var(--rule)}}
li a{{color:var(--accent);font-weight:600}} li span{{color:var(--muted)}}
</style></head><body><main>
<h1>The Unemployment Ladder: all monthly reports</h1>
<p>Each report explains the six BLS unemployment measures (U-1 to U-6), the month's headline numbers and story, and how earlier numbers were revised. <a href="index.html">Latest report</a></p>
<ul>
{chr(10).join(rows)}
</ul>
</main></body></html>
"""
(root / "archive.html").write_text(archive, encoding="utf-8")
print(f"index.html <- {latest.name}; archive lists {len(months)} report(s)")
