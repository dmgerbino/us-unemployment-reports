#!/usr/bin/env python3
"""Draw the 1200x630 share image for one monthly report.

Usage:  python3 tools/og.py 2026-11.html   ->  og/2026-11.png
Reads the month label, headline, check date, the U-1..U-6 values and the
headline stats from the report's HTML, so nothing is typed twice.
The bottom 100 px stay empty because X draws the site name there.
"""
import pathlib, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
W, H, SAFE = 1200, 630, 100          # SAFE = empty band at the bottom
BG, INK, MUTED, RULE = "#f7f8fa", "#18212e", "#5a6676", "#dde2ea"
ACCENT, SOFT, DOWN, UP = "#1a4480", "#e3ebf6", "#2b6b47", "#a3381f"


def sans(size, weight):
    f = ImageFont.truetype(str(FONTS / "PublicSans[wght].ttf"), size)
    f.set_variation_by_axes([weight])
    return f


def mono(size, bold=False):
    name = "IBMPlexMono-SemiBold.ttf" if bold else "IBMPlexMono-Regular.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


def text_of(html, pattern):
    m = re.search(pattern, html, re.S)
    if not m:
        raise SystemExit(f"Not found in report: {pattern}")
    return re.sub(r"<[^>]+>", "", m.group(1)).strip()


def read_report(path):
    t = path.read_text(encoding="utf-8")
    data = {
        "label": text_of(t, r'<span class="eyebrow">Employment Situation · (.*?) data</span>'),
        "headline": text_of(t, r'<h2 id="topline">(.*?)</h2>'),
        "checked": text_of(t, r'Checked against BLS tables on ([A-Z][a-z]+ \d{1,2}, \d{4})'),
        "u": [],
        "stats": {},
    }
    for k, vals in re.findall(r'\{k:"(U-\d)".*?v:\[([^\]]+)\]', t):
        v = [float(x) for x in vals.split(",")]
        data["u"].append((k, v[-1], v[-2]))
    for label, value, sign, rest in re.findall(
            r'\{label:"([^"]+)",value:"([^"]+)",subs:\[\["([^"]*)","[^"]*","([^"]*)"\]', t):
        data["stats"][label] = (value, (sign + rest).strip())
    return data


def wrap(draw, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def render(report_path):
    d = read_report(report_path)
    img = Image.new("RGB", (W, H), BG)
    g = ImageDraw.Draw(img)
    x0, x1 = 64, W - 64

    # Eyebrow, title, headline
    g.text((x0, 50), f"EMPLOYMENT SITUATION · {d['label'].upper()} DATA",
           font=mono(21, True), fill=ACCENT)
    g.text((x0, 84), "The Unemployment Ladder", font=sans(62, 800), fill=INK)
    hf = sans(30, 600)
    lines = wrap(g, d["headline"], hf, x1 - x0)[:2]
    for i, line in enumerate(lines):
        g.text((x0, 170 + i * 40), line, font=hf, fill=MUTED)
    g.rectangle([x0, 262, x1, 264], fill=INK)

    # Three headline numbers on the left
    picks = [("Unemployment rate (U-3)", "Official rate"),
             ("Broadest rate (U-6)", "Broadest rate"),
             ("Payroll jobs added", "Payroll jobs")]
    col = 182
    for i, (key, short) in enumerate(picks):
        value, change = d["stats"].get(key, ("", ""))
        x = x0 + i * col
        g.text((x, 288), short.upper(), font=mono(17, True), fill=MUTED)
        g.text((x, 314), value, font=mono(54, True), fill=INK)
        if key == "Payroll jobs added":
            change = "first estimate"
        color = DOWN if change.startswith("−") else UP if change.startswith("+") else MUTED
        g.text((x, 386), change.replace(" (", "\n("), font=mono(17), fill=color, spacing=4)

    # Mini ladder on the right
    lx, lw = 650, x1 - 650
    g.text((lx, 288), "U-1 TO U-6, PERCENT", font=mono(17, True), fill=MUTED)
    top, step, bar_h = 318, 30, 16
    vmax = 10.0
    track_x, track_w = lx + 64, lw - 64 - 66
    for i, (k, v, _prev) in enumerate(d["u"]):
        y = top + i * step
        g.text((lx, y - 2), k, font=mono(18, True), fill=INK)
        g.rectangle([track_x, y + 2, track_x + track_w, y + 2 + bar_h], fill=SOFT)
        w = round(track_w * v / vmax)
        if i < 2:   # U-1 and U-2 are slices of U-3, drawn as outlines like on the page
            g.rectangle([track_x, y + 2, track_x + w, y + 2 + bar_h], outline=ACCENT, width=2)
        else:
            g.rectangle([track_x, y + 2, track_x + w, y + 2 + bar_h], fill=ACCENT)
        vt = f"{v:.1f}%"
        g.text((x1 - g.textlength(vt, font=mono(18, True)), y - 2), vt, font=mono(18, True), fill=INK)

    # Source line, kept above the empty band
    g.rectangle([x0, 500, x1, 501], fill=RULE)
    g.text((x0, 506), f"Source: U.S. Bureau of Labor Statistics · Published {d['checked']}",
           font=mono(17), fill=MUTED)
    assert 506 + 22 <= H - SAFE, "text reaches into the empty band"

    out = ROOT / "og" / (report_path.stem + ".png")
    out.parent.mkdir(exist_ok=True)
    img.save(out, optimize=True)
    return out, d


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        out, _ = render((ROOT / arg) if not arg.startswith("/") else pathlib.Path(arg))
        print(out)
