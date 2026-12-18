#!/usr/bin/env python3
"""Rebuild index.html (copy of the newest monthly report) and archive.html.

Run from the repo root:  python3 tools/build.py
Monthly reports live at the root as YYYY-MM.html.
"""
import html, pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent
months = sorted(p for p in root.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].html"))
if not months:
    raise SystemExit("No YYYY-MM.html reports found.")

def pick(text, pattern):
    m = re.search(pattern, text, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""

rows = []
for p in reversed(months):
    t = p.read_text(encoding="utf-8")
    label = pick(t, r'<span class="eyebrow">Employment Situation · (.*?) data</span>')
    headline = pick(t, r'<h2 id="topline">(.*?)</h2>')
    rows.append(f'<li><a href="{p.name}">{html.escape(label or p.stem)}</a><span>{html.escape(headline)}</span></li>')

latest = months[-1]
(root / "index.html").write_text(latest.read_text(encoding="utf-8"), encoding="utf-8")

archive = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Unemployment Ladder: all monthly reports</title>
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
