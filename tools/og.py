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
# @dmgerbino share-card style: pure black, Inter, brand blue, coral only when the headline rate rose.
BG, INK, MUTED, BLUE, CORAL = "#000000", "#F0EDEA", "#A39F99", "#5B9BD5", "#FF6B52"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def inter(size, weight="Regular"):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), size)


def short_date(long):
    """'December 18, 2026' -> 'Dec 18, 2026'"""
    m, rest = long.split(" ", 1)
    return m[:3] + " " + rest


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
        "released": text_of(t, r'released [A-Z][a-z]+, ([A-Z][a-z]+ \d{1,2}, \d{4})'),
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


def change_words(change):
    """'−0.1 vs Oct (4.1%)' -> 'down from 4.1% in Oct'"""
    m = re.match(r"([−+]?)([\d.]+) vs (\w+) \(([^)]+)\)", change)
    if not m:
        return change
    sign, amount, month, before = m.groups()
    if float(amount) == 0:
        return f"unchanged from {month}"
    return f"{'down' if sign == '−' else 'up'} from {before} in {month}"


def right(g, x, y, text, font, fill):
    g.text((x - g.textlength(text, font=font), y), text, font=font, fill=fill)


def render(report_path):
    d = read_report(report_path)
    st = d["stats"]
    u3, u3chg = st["Unemployment rate (U-3)"]
    # The headline rate is coral only when it rose (worse for workers); blue when it fell or held.
    HEAD = CORAL if u3chg.startswith("+") else BLUE
    img = Image.new("RGB", (W, H), BG)
    g = ImageDraw.Draw(img)
    x0, x1 = 64, W - 64

    # Title and the month line
    g.text((x0, 40), "The Unemployment Ladder", font=inter(60, "Bold"), fill=INK)
    month = d["label"]
    f32 = inter(32)
    g.text((x0, 118), month, font=f32, fill=BLUE)
    g.text((x0 + g.textlength(month, font=f32), 118),
           f" · U.S. jobs report, released {short_date(d['released'])}", font=f32, fill=MUTED)

    # U-1 to U-6 ladder: blue bars; the U-3 bar takes the headline color
    top, step, bar_h = 190, 32, 18
    lab_w = 64
    track_x, track_w = x0 + lab_w, 640
    vmax = 10.0
    f22, f22b = inter(22, "SemiBold"), inter(22, "SemiBold")
    for i, (k, v, _prev) in enumerate(d["u"]):
        y = top + i * step
        g.text((x0, y - 4), k, font=f22, fill=MUTED)
        w = max(2, round(track_w * v / vmax))
        color = HEAD if k == "U-3" else BLUE
        box = [track_x, y, track_x + w, y + bar_h]
        if i < 2:   # U-1 and U-2 are slices of U-3, drawn as outlines like on the page
            g.rectangle(box, outline=color, width=2)
        else:
            g.rectangle(box, fill=color)
        g.text((track_x + w + 12, y - 4), f"{v:.1f}%", font=f22b, fill=HEAD if k == "U-3" else INK)

    # The one number that matters, top right
    right(g, x1, 168, u3, inter(104, "Bold"), HEAD)
    fm = inter(26)
    for i, line in enumerate(wrap(g, f"Official rate, {change_words(u3chg)}", fm, 300)[:3]):
        right(g, x1, 300 + i * 34, line, fm, MUTED)

    # Bottom row: two more numbers, then the date
    y = 404
    for i, (key, label) in enumerate([("Broadest rate (U-6)", "Broadest rate (U-6)"),
                                     ("Payroll jobs added", "Payroll jobs, first est.")]):
        x = x0 + i * 340
        g.text((x, y), label, font=inter(26), fill=MUTED)
        g.text((x, y + 34), st[key][0], font=inter(60, "Bold"), fill=INK)
    right(g, x1, 434, "Source: U.S. Bureau of Labor Statistics", inter(22), MUTED)
    right(g, x1, 466, f"Published {short_date(d['checked'])}", inter(28, "Bold"), INK)
    assert y + 34 + 72 <= H - SAFE, "text reaches into the empty band"

    out = ROOT / "og" / (report_path.stem + ".png")
    out.parent.mkdir(exist_ok=True)
    img.save(out, optimize=True)
    return out, d

if __name__ == "__main__":
    for arg in sys.argv[1:]:
        out, _ = render((ROOT / arg) if not arg.startswith("/") else pathlib.Path(arg))
        print(out)
