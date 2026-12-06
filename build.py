#!/usr/bin/env python3
"""Build the news-image-20261205 acct2 front page (1024x1024, deterministic).

Saturday 5 December 2026: 31 verified world stories, 13 drawn scenes,
economy-led by the Bitcoin flash crash to $41,541. Drawn with Pillow only;
no network, no randomness — two runs produce byte-identical PNGs.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from land import CONTINENTS, project, visible_polygons

W, H = 1024, 1024
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)      # page cream
CARD = (255, 255, 255)       # card white
INK = (24, 24, 24)           # headline ink
BODY = (52, 52, 48)          # body text
GREY = (118, 114, 106)       # source lines
LINE = (214, 208, 194)       # card borders
NAVY = (19, 36, 74)          # masthead
NAVY_LT = (38, 60, 112)      # masthead lighter
GOLD = (201, 162, 39)        # masthead rule / accents
RED = (188, 34, 28)          # status chips, number badges
GREEN = (28, 110, 60)        # confirmed green
SEA = (205, 221, 231)        # map ocean (light, like the other panels)
LAND = (199, 185, 143)       # map land tan
LAND_OUT = (148, 132, 94)    # map land outline
GRID = (172, 186, 196)       # map graticule
SKY_DARK = (16, 26, 48)      # night scenes
SKY_DUSK = (232, 178, 90)    # dusk band

# ---------------------------------------------------------------- fonts
NOTO_DIR = "/usr/share/fonts/truetype/noto"
DEJAVU_DIR = "/usr/share/fonts/truetype/dejavu"


def _pick(names):
    """First existing font file from the candidate list."""
    for path in names:
        if os.path.exists(path):
            return path
    return None


SERIF_B = _pick([os.path.join(NOTO_DIR, "NotoSerif-Bold.ttf"),
                 os.path.join(DEJAVU_DIR, "DejaVuSerif-Bold.ttf")])
SERIF = _pick([os.path.join(NOTO_DIR, "NotoSerif-Regular.ttf"),
               os.path.join(DEJAVU_DIR, "DejaVuSerif.ttf")])
# Display serif (top 1-2-3 DNA): very heavy newspaper face for the
# masthead and headlines — white "Saturday" + gold date, black headlines.
DISPLAY = _pick([os.path.join(NOTO_DIR, "NotoSerifDisplay-Black.ttf"),
                 os.path.join(NOTO_DIR, "NotoSerif-Black.ttf"),
                 os.path.join(NOTO_DIR, "NotoSerif-Bold.ttf"),
                 os.path.join(DEJAVU_DIR, "DejaVuSerif-Bold.ttf")])
DISPLAY_B = _pick([os.path.join(NOTO_DIR, "NotoSerifDisplay-Bold.ttf"),
                   os.path.join(NOTO_DIR, "NotoSerif-Bold.ttf"),
                   os.path.join(DEJAVU_DIR, "DejaVuSerif-Bold.ttf")])
SANS = _pick([os.path.join(NOTO_DIR, "NotoSans-Regular.ttf"),
              os.path.join(DEJAVU_DIR, "DejaVuSans.ttf")])
SANS_B = _pick([os.path.join(NOTO_DIR, "NotoSans-Bold.ttf"),
                os.path.join(DEJAVU_DIR, "DejaVuSans-Bold.ttf")])

_FONT_CACHE = {}


def font(path, size):
    key = (path, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size)
    return _FONT_CACHE[key]


def wrap_text(d, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines (never empty)."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if not cur or d.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def shrink_to_fit(d, text, path, size, max_w, floor=7):
    """Largest font size <= size that fits the text on one line."""
    sz = size
    while sz > floor and d.textlength(text, font=font(path, sz)) > max_w:
        sz -= 1
    return font(path, sz)


def headline_lines(d, text, path, size, max_w, max_lines=2):
    """Wrap a headline to at most max_lines, never leaving a lone short
    word on the last line: shrink one point, else rebalance the break."""
    sz = size
    while sz > 8:
        fnt = font(path, sz)
        lines = wrap_text(d, text, fnt, max_w)
        if len(lines) <= max_lines:
            break
        sz -= 1
    else:
        fnt = font(path, 8)
        lines = wrap_text(d, text, fnt, max_w)
    lines = lines[:max_lines]
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[1]) <= 8:
        if sz > 8:
            f2 = font(path, sz - 1)
            alt = wrap_text(d, text, f2, max_w)[:max_lines]
            if len(alt) == 1 or (len(alt) == 2 and len(alt[1].split()) > 1):
                return f2, alt
        first = lines[0].split()
        if len(first) > 1:
            moved = first[-1] + " " + lines[1]
            if d.textlength(moved, font=fnt) <= max_w:
                return fnt, [" ".join(first[:-1]), moved]
    return fnt, lines


def draw_tracked(d, cx, baseline_y, text, fnt, fill, tracking=4):
    """Draw text letter by letter, centred on cx, anchored on the
    baseline — letters never touch, whatever the font's kerning."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    x = cx - total / 2.0
    for ch, wch in zip(text, widths):
        d.text((x, baseline_y), ch, font=fnt, fill=fill, anchor="ls")
        x += wch + tracking
    return total


def tracked_width(d, text, fnt, tracking=4):
    return sum(d.textlength(ch, font=fnt) for ch in text) + tracking * max(0, len(text) - 1)


def number_badge(d, cx, cy, num, r=9, bg=RED, fg=(255, 255, 255)):
    """Red numbered dot used on scene images and on the map."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg,
              outline=(255, 255, 255), width=1)
    fnt = font(SANS_B, 10 if r >= 9 else 8)
    d.text((cx, cy), str(num), font=fnt, fill=fg, anchor="mm")


def chip(d, x, y, text, fnt, bg, fg=(255, 255, 255), pad_x=6, pad_y=3):
    """Status chip (CONFIRMED / CLAIM / ...); returns its width."""
    w = d.textlength(text, font=fnt) + pad_x * 2
    h = fnt.size + pad_y * 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=bg)
    d.text((x + pad_x, y + pad_y), text, font=fnt, fill=fg)
    return w


STATUS_BG = {"CONFIRMED": GREEN, "OFFICIAL": NAVY_LT, "REPORTED": (120, 90, 20),
             "CLAIM": RED}

# Kicker colours per scene (top 1-2-3 DNA: small-caps sans-bold kicker,
# coloured by story — red war, green confirmed vote/sport, purple
# diplomacy/space, amber markets, navy official).
KICK_COLOR = {1: RED, 2: (150, 90, 0), 3: NAVY_LT, 4: (110, 60, 140),
              5: RED, 6: GREEN, 7: (0, 110, 110), 8: RED,
              9: (110, 60, 140), 10: RED, 11: (150, 90, 0), 12: GREEN,
              13: NAVY_LT}

# ---------------------------------------------------------------- data
# 13 drawn scenes. "paint" names a scene painter defined below.
# Headlines and decks are written for this page; facts follow RESEARCH.md.
SCENES = [
    dict(n=1, kind="hero", paint="kyiv", kick="UKRAINE · WAR",
         head="Russian strike knocks out Kyiv power, hits Kaniv dam",
         deck="At least 12 killed as missiles hit Kyiv and the Kaniv hydro dam "
              "on the Dnipro; 25 cruise missiles and 123 drones shot down.",
         why="Biggest strike on Ukraine's power grid that day; a Dnipro dam "
             "becomes a target.",
         src="Reuters", status="CONFIRMED", lon=30.52, lat=50.45),
    dict(n=2, kind="hero", paint="bitcoin", kick="MARKETS · CRYPTO",
         head="Bitcoin flash-crashes to $41,541 in five minutes",
         deck="$45,500 to $41,541 at 07:05 Beijing time; $3.79 billion "
              "liquidated in 24 hours — the lowest since January 2024.",
         why="The day's sharpest market crash — no top entry shows it as a scene.",
         src="Reuters / CoinGlass", status="CONFIRMED", lon=None, lat=None),
    dict(n=3, kind="hero", paint="forthood", kick="UNITED STATES · JUSTICE",
         head="US executes Nidal Hasan, first military execution since 1961",
         deck="Declared dead 13:17 CT (19:17 UTC); first US firing squad since "
              "WWII. Hasan killed 13 in the 2009 Fort Hood shooting.",
         why="Ends 17 years of legal process; the first in 65 years.",
         src="CNN / AP", status="OFFICIAL", lon=-97.78, lat=31.13),
    dict(n=4, kind="medium", paint="rekodiq", kick="PAKISTAN · MINING",
         head="Reko Diq siege ends, 8 hostages dead",
         deck="Balochistan mine siege ends: 8 hostages killed — 1 Australian, "
              "2 South African, 5 Pakistani. 7 attackers and 1 soldier dead; "
              "1,000+ evacuated.",
         src="AP / Reuters", status="CONFIRMED", lon=62.90, lat=29.10),
    dict(n=5, kind="medium", paint="hormuz", kick="IRAN · GULF",
         head="IRGC claims 5 tankers hit in the Gulf",
         deck="Iran's IRGC claims five tankers hit; UKMTO confirms three ships "
              "struck, and a separate tanker was hit off Fujairah. AP could "
              "not verify the five-tanker claim.",
         src="AP / UKMTO", status="CLAIM", lon=56.27, lat=26.55),
    dict(n=6, kind="medium", paint="gambia", kick="THE GAMBIA · ELECTION",
         head="Gambia votes as Barrow seeks a third term",
         deck="Polls 08:00–17:00 GMT; 7 candidates; 1,146,474 registered "
              "voters cast marbles into drums in the marble-ballot system.",
         src="AP", status="OFFICIAL", lon=-16.58, lat=13.45),
    dict(n=7, kind="medium", paint="gaza", kick="GAZA · AID",
         head="Floods swamp 12 Gaza camps as meningitis surges",
         deck="Twelve refugee camps flooded, 4,000+ people affected; WHO counts "
              "570 meningitis cases since mid-October, 3 deaths.",
         src="Reuters / WHO", status="CONFIRMED", lon=34.47, lat=31.50),
    dict(n=8, kind="medium", paint="sudan", kick="SUDAN · WAR",
         head="Drone strike kills 25 in a wedding convoy",
         deck="A drone hits a truck carrying a family home from a wedding in "
              "Kilo 50, Al-Dabab, West Kordofan: 25 killed, 27 wounded. "
              "First reported Saturday.",
         src="Sudan War Monitor", status="REPORTED", lon=28.50, lat=12.00),
    dict(n=9, kind="small", paint="tianwen", kick="CHINA · SPACE",
         head="China takes its first asteroid samples",
         deck="Tianwen-2 samples quasi-satellite Kamoʻoalewa at 03:59 UTC.",
         src="CNSA", status="OFFICIAL", lon=None, lat=None),
    dict(n=10, kind="small", paint="machado", kick="VENEZUELA · POLITICS",
         head="Machado convoy stoned in Guanare",
         deck="María Corina Machado's convoy is pelted with stones and "
              "bottles; no one is hurt.",
         src="Reuters", status="REPORTED", lon=-69.75, lat=9.03),
    dict(n=11, kind="small", paint="uganda", kick="UGANDA · ROADS",
         head="Bus-taxi crash kills 10 in Kassanda",
         deck="Ten killed and six in critical condition in a bus-taxi collision "
              "at 09:50 on Saturday.",
         src="Pearl Times", status="REPORTED", lon=31.82, lat=0.53),
    dict(n=12, kind="small", paint="chelsea", kick="ENGLAND · FOOTBALL",
         head="Chelsea thrash Liverpool 3–0",
         deck="Caicedo 17', Barcola sent off 60', Emegha 82', Estevão 87' "
              "at Stamford Bridge.",
         src="Match report", status="CONFIRMED", lon=-0.19, lat=51.48),
    dict(n=13, kind="small", paint="hadjar", kick="UAE · FORMULA 1",
         head="Hadjar takes maiden F1 pole, 1:23.956",
         deck="Isack Hadjar fastest in Q1, Q2 and Q3; +0.117 over Antonelli.",
         src="F1 / FIA", status="OFFICIAL", lon=54.60, lat=24.47),
]

# 18 also-on stories: (number, one-line text, source). Facts per RESEARCH.md.
ALSO_ON = [
    (14, "Ebola, DRC — 12,515 cases / 6,166 deaths, CFR 49.3%", "Africa CDC"),
    (15, "Plateau, Nigeria — “50+” killed in five villages, Barkin Ladi", "AFP"),
    (16, "Fujian tunnel fire — 26 dead; first reported Saturday", "Xinhua"),
    (17, "Saudi / Houthi — missile to Riyadh intercepted; Farasan pier hit", "Reuters"),
    (18, "Doha Forum opens — ~6,750 participants, 126 nations", "AP"),
    (19, "SpiceJet halts flights — all scheduled flights suspended 5–10 Dec", "Reuters"),
    (20, "Bolivia diesel strike — strike enters day 6; army deployed", "Infobae"),
    (21, "Zaporizhzhia power restored — 9th IAEA ceasefire holds", "IAEA"),
    (22, "Nauru HIV-test rule — mandatory tests for Fiji arrivals", "AFP"),
    (23, "Afghanistan landslide — home hit in Kunar: 3 killed, 2 wounded", "Xinhua"),
    (24, "Lebanon: Hezbollah vows campaign — 80+ security hurt in protests", "Reuters"),
    (25, "Gaza diplomacy — stabilisation force “in 30–60 days”", "AP"),
    (26, "Vatican: Concert with the Poor — 8,000 attend, incl. 3,000 poor", "Vatican"),
    (27, "Bethlehem tree lit — Manger Square tree lit Saturday night", "AP"),
    (28, "Swim world records — Marchand 3:52.23, Douglass 22.65", "Reuters"),
    (29, "Greece tax portal offline — myAADE down ~3 hours after cyberattack", "BBC"),
    (30, "Iran: war with US “volatile” — said at the Doha Forum", "AP"),
    (31, "Hamas: ready to cooperate — wants Gaza admin body sped up", "Al Manassa"),
]

# Also-on map pins (lon, lat) for stories 14-31 that have a place.
ALSO_PINS = {
    14: (29.98, 0.70), 15: (8.90, 9.53), 16: (120.20, 27.33),
    17: (46.68, 24.71), 18: (51.53, 25.29), 19: (77.21, 28.61),
    20: (-68.15, -16.50), 21: (34.58, 47.51), 22: (166.92, -0.52),
    23: (71.15, 34.85), 24: (35.50, 33.89), 25: (34.47, 31.50),
    26: (12.45, 41.90), 27: (35.20, 31.71), 28: (116.39, 39.99),
    29: (23.73, 37.98), 30: (51.39, 35.69), 31: (34.47, 31.50),
}

UTC_EVENTS = [
    ("03:59", "Tianwen-2 samples asteroid"),
    ("07:05", "Bitcoin crashes to $41,541"),
    ("08:00", "Gambia polls open"),
    ("09:50", "Uganda bus crash"),
    ("17:30", "Vatican concert"),
    ("19:17", "Fort Hood execution"),
]

NUMBERS = [
    ("31", "STORIES"), ("13", "SCENES"), ("6", "REGIONS"),
    ("$41,541", "BITCOIN LOW"), ("12,515", "EBOLA CASES"),
]

REGION_INDEX = ("EUROPE 5  ·  AFRICA 5  ·  ASIA 15  ·  AMERICAS 3  ·  OCEANIA 1",
                "MARKETS 1  ·  SPACE 1  —  31 STORIES TOTAL")

DATE_CHECK = ("DATE CHECK — NOT 5 DEC, LEFT OUT:  Sydney heatwave (peaked Fri 4 Dec)  ·  "
              "Myanmar monks’ march (Fri 4 Dec)  ·  Bitcoin below $50k (Fri 4 Dec)  ·  "
              "Hamas chief killed (Sun 6 Dec)")

FOOTER = ("A record, not a forecast — Saturday 5 December 2026  ·  Sources: Reuters / AP / AFP / "
          "Xinhua / CNSA / Africa CDC / IAEA / F1 / WHO / Vatican / BBC")

# ---------------------------------------------------------------- painters
# Each painter draws one scene inside the box (x, y, w, h). All vector
# shapes are drawn by hand for this page; nothing is pasted in.


def paint_kyiv(d, x, y, w, h):
    """Kyiv at night: dark sky, golden church domes, the Kaniv dam."""
    d.rectangle([x, y, x + w, y + h], fill=SKY_DARK)
    for sx, sy in [(x + 30, y + 18), (x + 90, y + 12), (x + 200, y + 22),
                   (x + 260, y + 14), (x + 300, y + 26)]:
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(255, 255, 220))
    # golden onion domes of a Kyiv church, left
    bx, by = x + 18, y + h - 58
    d.rectangle([bx, by + 18, bx + 74, by + 58], fill=(235, 220, 180))
    for dx, dw in [(8, 16), (30, 20), (54, 14)]:
        cx = bx + dx
        d.ellipse([cx - dw // 2, by - 6, cx + dw // 2, by + 20], fill=GOLD)
        d.rectangle([cx - 1, by - 14, cx + 1, by - 4], fill=GOLD)
    d.rectangle([bx + 8, by + 30, bx + 20, by + 58], fill=(60, 50, 30))
    # Kaniv dam across the Dnipro, right: concrete wall + spillway water
    dx0, dy0 = x + 130, y + h - 46
    d.rectangle([dx0, dy0, x + w - 12, dy0 + 26], fill=(150, 150, 148))
    for i in range(5):
        gx = dx0 + 8 + i * 34
        d.rectangle([gx, dy0 + 26, gx + 12, y + h - 4], fill=(120, 170, 210))
    d.rectangle([dx0, dy0 + 26, x + w - 12, y + h], fill=(24, 70, 120))
    # sparks over the dam wall
    for sx, sy, r in [(dx0 + 40, dy0 - 8, 3), (dx0 + 90, dy0 - 14, 4),
                      (dx0 + 140, dy0 - 6, 3)]:
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 190, 60))
        d.line([sx - 8, sy, sx + 8, sy], fill=(255, 210, 90), width=1)
        d.line([sx, sy - 8, sx, sy + 8], fill=(255, 210, 90), width=1)
    # broken power line
    d.line([x + 120, y + 26, x + 190, y + 44, x + 250, y + 34],
           fill=(200, 200, 200), width=2)
    d.line([x + 190, y + 44, x + 196, y + 62], fill=(200, 200, 200), width=1)
    # lit windows on the dam wall + searchlight beam from the church
    for wx in range(dx0 + 10, x + w - 16, 22):
        d.rectangle([wx, dy0 + 6, wx + 8, dy0 + 12], fill=(255, 220, 120))
    d.polygon([(bx + 20, by + 58), (bx + 90, y + 6), (bx + 104, y + 6),
               (bx + 34, by + 58)], fill=(255, 240, 170))
    # missile trail arcing across the night sky
    d.arc([x + 150, y - 6, x + 300, y + 30], start=200, end=330,
          fill=(255, 160, 60), width=2)
    d.ellipse([x + 288, y + 12, x + 294, y + 18], fill=(255, 190, 60))


def paint_bitcoin(d, x, y, w, h):
    """Flash crash: dark chart, red candles falling, big ₿ coin."""
    d.rectangle([x, y, x + w, y + h], fill=(18, 22, 34))
    # grid
    for gy in range(4):
        gyv = y + 14 + gy * (h - 28) // 3
        d.line([x + 10, gyv, x + w - 10, gyv], fill=(48, 56, 74), width=1)
    # candles: high plateau then a cliff
    candles = [(0.30, 0.34), (0.28, 0.33), (0.31, 0.36), (0.30, 0.35),
               (0.34, 0.52), (0.52, 0.72), (0.70, 0.84), (0.80, 0.88)]
    cw = (w - 110) // len(candles)
    for i, (top, bot) in enumerate(candles):
        cx0 = x + 12 + i * cw
        d.line([cx0 + cw // 2, y + int(top * h), cx0 + cw // 2,
                y + int(bot * h)], fill=RED, width=2)
        ry0 = y + int(top * h) + 4
        ry1 = max(y + int(bot * h) - 4, ry0 + 1)
        d.rectangle([cx0 + 2, ry0, cx0 + cw - 2, ry1], fill=RED)
    # dashed support line at the old level
    for dx in range(x + 12, x + w - 96, 12):
        d.line([dx, y + int(0.34 * h), dx + 7, y + int(0.34 * h)],
               fill=(200, 200, 200), width=1)
    d.text((x + 14, y + int(0.34 * h) - 14), "$45,500",
           font=font(SANS_B, 10), fill=(220, 220, 220))
    # big coin, right, with the crash low printed under it
    ccx, ccy, cr = x + w - 52, y + 52, 34
    d.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=(247, 147, 26),
              outline=(255, 210, 120), width=2)
    d.text((ccx, ccy), "₿", font=font(SANS_B, 34), fill=(255, 255, 255),
           anchor="mm")
    d.text((x + 14, y + h - 26), "$41,541",
           font=font(SANS_B, 22), fill=(255, 90, 70))
    d.text((x + 132, y + h - 20), "-$3.79B liquidated",
           font=font(SANS, 11), fill=(200, 200, 200))
    # red down arrow at the cliff edge
    ax, ay = x + 12 + 4 * cw + cw // 2, y + int(0.52 * h) - 22
    d.line([ax, ay, ax, ay + 12], fill=(255, 90, 70), width=3)
    d.polygon([(ax - 5, ay + 8), (ax + 5, ay + 8), (ax, ay + 16)],
              fill=(255, 90, 70))


def paint_forthood(d, x, y, w, h):
    """Fort Hood: courthouse, flag at half-mast, 13:17 clock."""
    d.rectangle([x, y, x + w, y + h], fill=(226, 216, 196))
    # sky band
    d.rectangle([x, y, x + w, y + 46], fill=(150, 180, 215))
    # flag pole + flag at half-mast
    px = x + w - 34
    d.line([px, y + 8, px, y + h - 20], fill=(60, 60, 60), width=3)
    d.polygon([(px, y + 26), (px + 26, y + 31), (px, y + 38)],
              fill=(188, 34, 28))
    d.polygon([(px, y + 38), (px + 20, y + 42), (px, y + 46)],
              fill=(255, 255, 255))
    # courthouse with columns — heights are capped so the whole building
    # stays inside the 112px hero image (it used to run to y+130 and
    # paint over the kicker below the picture)
    bx, by = x + 16, y + 52
    d.polygon([(bx + 10, by), (bx + 118, by), (bx + 138, by + 22),
               (bx - 10, by + 22)], fill=(120, 110, 96))
    d.rectangle([bx - 6, by + 22, bx + 134, by + 26], fill=(96, 88, 76))
    for i in range(5):
        cx0 = bx + 8 + i * 26
        d.rectangle([cx0, by + 26, cx0 + 10, by + 56], fill=(245, 240, 225))
    d.rectangle([bx - 6, by + 56, bx + 134, by + 60], fill=(96, 88, 76))
    d.rectangle([bx + 52, by + 40, bx + 76, by + 60], fill=(70, 60, 48))
    # clock showing 13:17
    ccx, ccy, cr = x + 52, y + 26, 15
    d.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=(255, 255, 255),
              outline=INK, width=2)
    d.line([ccx, ccy, ccx, ccy - 9], fill=INK, width=2)
    d.line([ccx, ccy, ccx + 7, ccy + 3], fill=INK, width=2)
    d.text((x + 74, y + 18), "13:17 CT", font=font(SANS_B, 11), fill=INK)
    # stars on the red part of the flag + courthouse windows
    for sx, sy in [(px + 6, y + 30), (px + 12, y + 32), (px + 6, y + 35)]:
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(255, 255, 255))
    for i in range(5):
        wx0 = bx + 8 + i * 26
        d.rectangle([wx0 + 2, by + 34, wx0 + 8, by + 46], fill=(70, 60, 48))


def paint_rekodiq(d, x, y, w, h):
    """Reko Diq mine: desert, ore piles, conveyor, haul truck."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 214, 170))
    d.ellipse([x + w - 34, y + 12, x + w - 6, y + 40], fill=(255, 214, 120))
    # distant hills
    d.polygon([(x, y + 52), (x + 60, y + 28), (x + 120, y + 52)],
              fill=(205, 170, 120))
    d.polygon([(x + 90, y + 52), (x + 150, y + 24), (x + w, y + 52)],
              fill=(196, 160, 112))
    # ore piles
    for ox, ow, oh in [(14, 46, 26), (58, 54, 32), (112, 44, 22)]:
        d.polygon([(x + ox, y + h - 22), (x + ox + ow // 2, y + h - 22 - oh),
                   (x + ox + ow, y + h - 22)], fill=(150, 110, 70))
    # conveyor belt
    d.line([x + 10, y + h - 30, x + w - 60, y + 58], fill=(80, 70, 60),
           width=5)
    d.line([x + 10, y + h - 30, x + w - 60, y + 58], fill=(160, 140, 110),
           width=2)
    # haul truck
    tx, ty = x + w - 66, y + h - 40
    d.rectangle([tx, ty, tx + 52, ty + 18], fill=(200, 90, 30))
    d.rectangle([tx + 34, ty - 12, tx + 52, ty], fill=(200, 90, 30))
    d.rectangle([tx + 37, ty - 9, tx + 49, ty - 2], fill=(180, 220, 240))
    for wx in (tx + 10, tx + 38):
        d.ellipse([wx, ty + 18, wx + 12, ty + 30], fill=(30, 30, 30))
    # dust puffs
    for dx, dy, r in [(x + 30, y + h - 34, 5), (x + 48, y + h - 40, 4),
                      (x + 66, y + h - 32, 5)]:
        d.ellipse([dx - r, dy - r, dx + r, dy + r], fill=(220, 196, 150))
    # mine headframe: small A-frame tower on the left hill
    fx0 = x + 6
    d.line([fx0, y + 48, fx0 + 12, y + 10], fill=(60, 50, 40), width=3)
    d.line([fx0 + 24, y + 48, fx0 + 12, y + 10], fill=(60, 50, 40),
           width=3)
    d.line([fx0 + 4, y + 32, fx0 + 20, y + 32], fill=(60, 50, 40), width=2)
    d.ellipse([fx0 + 7, y + 5, fx0 + 17, y + 15], fill=(40, 40, 40))


def paint_hormuz(d, x, y, w, h):
    """Strait of Hormuz: tanker with containers, patrol boat, oil rig."""
    d.rectangle([x, y, x + w, y + h], fill=(28, 90, 130))
    d.rectangle([x, y, x + w, y + 30], fill=(150, 190, 220))
    d.ellipse([x + w - 36, y + 8, x + w - 8, y + 30], fill=(255, 220, 120))
    # tanker hull
    hx, hy = x + 14, y + h - 52
    d.rectangle([hx, hy, hx + 150, hy + 22], fill=(120, 30, 26))
    d.rectangle([hx + 150, hy - 16, hx + 168, hy + 22], fill=(200, 200, 200))
    # containers on deck
    for i, col in enumerate([(40, 120, 180), (220, 140, 60), (40, 160, 90),
                             (200, 90, 40)]):
        d.rectangle([hx + 6 + i * 34, hy - 34, hx + 36 + i * 34, hy - 4],
                    fill=col, outline=(255, 255, 255), width=1)
    # bridge tower with windows
    d.rectangle([hx + 152, hy - 34, hx + 166, hy - 16], fill=(90, 90, 90))
    for wy in (hy - 30, hy - 24):
        d.rectangle([hx + 154, wy, hx + 164, wy + 4], fill=(180, 220, 240))
    # wake
    for i in range(4):
        d.arc([hx - 4 + i * 8, hy + 24, hx + 26 + i * 8, hy + 38],
              start=200, end=340, fill=(255, 255, 255), width=2)
    # oil rig on the horizon
    rx = x + w - 46
    d.line([rx, y + 44, rx, y + 66], fill=(40, 40, 40), width=3)
    d.line([rx - 14, y + 66, rx + 14, y + 66], fill=(40, 40, 40), width=3)
    d.rectangle([rx - 10, y + 38, rx + 10, y + 46], fill=(40, 40, 40))
    # small patrol boat
    bx = x + 20
    d.polygon([(bx, y + 58), (bx + 34, y + 58), (bx + 28, y + 66),
               (bx + 6, y + 66)], fill=(240, 240, 240))
    # more wave arcs under the hull + birds + flag on the bridge tower
    for i in range(3):
        d.arc([hx + 40 + i * 30, hy + 26, hx + 70 + i * 30, hy + 40],
              start=200, end=340, fill=(255, 255, 255), width=2)
    for bx2, by2 in [(x + 60, y + 12), (x + 80, y + 18)]:
        d.arc([bx2 - 5, by2 - 3, bx2 + 5, by2 + 3], start=200, end=340,
              fill=(60, 60, 60), width=1)
    # small red pennant on the bridge tower top
    d.polygon([(hx + 159, hy - 34), (hx + 171, hy - 31), (hx + 159, hy - 28)],
              fill=RED)


def paint_gambia(d, x, y, w, h):
    """Gambia votes: ballot box and the marble-ballot system."""
    d.rectangle([x, y, x + w, y + h], fill=(222, 232, 214))
    # sun + ground
    d.ellipse([x + w - 30, y + 8, x + w - 6, y + 32], fill=(255, 214, 120))
    d.rectangle([x, y + h - 26, x + w, y + h], fill=(150, 120, 80))
    # ballot box with a slot and a flag stripe
    bx, by = x + w // 2 - 34, y + 26
    d.rectangle([bx, by, bx + 68, by + 52], fill=(34, 110, 60))
    d.rectangle([bx, by, bx + 68, by + 12], fill=(22, 80, 44))
    d.rectangle([bx + 18, by + 4, bx + 50, by + 8], fill=(20, 20, 20))
    d.rectangle([bx, by + 52, bx + 68, by + 58], fill=(188, 34, 28))
    d.text((bx + 34, by + 34), "VOTE", font=font(SANS_B, 13),
           fill=(255, 255, 255), anchor="mm")
    # marbles resting on the ground beside the box
    gy = y + h - 14
    for mx, mc in [(bx - 18, (206, 34, 44)), (bx + 76, (24, 60, 150)),
                   (bx + 92, (24, 120, 60))]:
        if 0 <= mx - x and mx + 12 <= x + w:
            d.ellipse([mx, gy, mx + 12, gy + 12], fill=mc,
                      outline=(255, 255, 255), width=1)
    # a hand dropping a marble into the slot
    d.ellipse([bx + 34, by - 12, bx + 46, by], fill=(206, 34, 44),
              outline=(255, 255, 255), width=1)
    # marble drums behind the box: the marble-ballot system itself
    for dx, dc in [(bx - 52, (206, 34, 44)), (bx + 96, (24, 60, 150)),
                   (bx + 118, (24, 120, 60))]:
        if 0 <= dx - x and dx + 20 <= x + w:
            d.rectangle([dx, by + 18, dx + 20, by + 52], fill=(90, 90, 90))
            d.ellipse([dx - 1, by + 12, dx + 21, by + 22], fill=dc)


def paint_gaza(d, x, y, w, h):
    """Gaza floods: tents in standing water under rain."""
    d.rectangle([x, y, x + w, y + h], fill=(120, 140, 160))
    # rain streaks
    for i in range(14):
        rx = x + 8 + (i * 37) % (w - 16)
        ry = y + 6 + (i * 23) % (h // 2)
        d.line([rx, ry, rx - 4, ry + 12], fill=(220, 230, 240), width=1)
    # standing water
    d.rectangle([x, y + h - 30, x + w, y + h], fill=(40, 90, 130))
    for i in range(5):
        wx = x + 16 + i * 36
        d.arc([wx, y + h - 26, wx + 26, y + h - 16], start=0, end=180,
              fill=(180, 220, 240), width=1)
    # tents, one tilted in the flood
    for tx, tilt in [(x + 16, 0), (x + 78, 6), (x + 138, -4)]:
        ty = y + h - 62 + tilt
        d.polygon([(tx, ty + 32), (tx + 26, ty), (tx + 52, ty + 32)],
                  fill=(240, 230, 200), outline=(120, 100, 70), width=1)
        d.line([tx + 26, ty, tx + 26, ty + 32], fill=(120, 100, 70), width=1)
    # clinic cross sign
    d.rectangle([x + w - 30, y + 10, x + w - 10, y + 30], fill=(255, 255, 255))
    d.rectangle([x + w - 24, y + 14, x + w - 16, y + 26], fill=RED)
    d.rectangle([x + w - 28, y + 18, x + w - 12, y + 22], fill=RED)
    # grey rain clouds + one more tent in the back row
    for cx, cy in [(x + 30, y + 8), (x + 110, y + 6)]:
        d.ellipse([cx - 16, cy - 4, cx + 16, cy + 6], fill=(90, 105, 120))
    tx, ty = x + 108, y + h - 70
    d.polygon([(tx, ty + 24), (tx + 20, ty), (tx + 40, ty + 24)],
              fill=(225, 215, 185), outline=(120, 100, 70), width=1)


def paint_sudan(d, x, y, w, h):
    """West Kordofan: desert road, truck, dust, drone overhead."""
    d.rectangle([x, y, x + w, y + h], fill=(240, 214, 160))
    d.ellipse([x + w - 30, y + 10, x + w - 8, y + 32], fill=(255, 216, 130))
    # drone silhouette high in the sky
    dx, dy = x + w // 2, y + 16
    d.ellipse([dx - 12, dy - 3, dx + 12, dy + 3], fill=(50, 50, 50))
    d.ellipse([dx - 20, dy - 6, dx - 8, dy - 2], fill=(80, 80, 80))
    d.ellipse([dx + 8, dy - 6, dx + 20, dy - 2], fill=(80, 80, 80))
    # road
    d.polygon([(x, y + h), (x + 40, y + 52), (x + w - 60, y + 52),
               (x + w, y + h)], fill=(170, 140, 100))
    d.line([x + w // 2 - 10, y + 56, x + w // 2 + 30, y + h - 6],
           fill=(240, 230, 200), width=2)
    # truck on the road
    tx, ty = x + w // 2 - 44, y + h - 52
    d.rectangle([tx, ty, tx + 56, ty + 20], fill=(150, 90, 50))
    d.rectangle([tx + 40, ty - 12, tx + 56, ty], fill=(150, 90, 50))
    d.rectangle([tx + 43, ty - 9, tx + 53, ty - 2], fill=(180, 220, 240))
    for wx in (tx + 8, tx + 40):
        d.ellipse([wx, ty + 20, wx + 12, ty + 32], fill=(30, 30, 30))
    # dust cloud behind the truck
    for px, py, r in [(tx - 8, ty + 8, 6), (tx - 20, ty + 14, 5),
                      (tx - 30, ty + 6, 4)]:
        d.ellipse([px - r, py - r, px + r, py + r], fill=(228, 200, 150))
    # acacia tree
    d.line([x + 18, y + 40, x + 18, y + 66], fill=(90, 60, 30), width=3)
    d.ellipse([x + 4, y + 30, x + 34, y + 44], fill=(90, 130, 60))
    # birds + a second truck far down the road
    for bx2, by2 in [(x + 70, y + 12), (x + 92, y + 18), (x + 112, y + 10)]:
        d.arc([bx2 - 4, by2 - 2, bx2 + 4, by2 + 2], start=200, end=340,
              fill=(60, 60, 60), width=1)
    tx2, ty2 = x + w - 30, y + 62
    d.rectangle([tx2, ty2, tx2 + 22, ty2 + 8], fill=(120, 80, 50))
    d.ellipse([tx2 + 4, ty2 + 8, tx2 + 9, ty2 + 12], fill=(30, 30, 30))
    d.ellipse([tx2 + 14, ty2 + 8, tx2 + 19, ty2 + 12], fill=(30, 30, 30))


def paint_tianwen(d, x, y, w, h):
    """Space, fitted to the box: asteroid, small probe, small Earth."""
    d.rectangle([x, y, x + w, y + h], fill=(8, 10, 26))
    for sx, sy in [(x + 14, y + 8), (x + 52, y + 14), (x + 150, y + 8),
                   (x + 178, y + 20), (x + 28, y + 30), (x + 118, y + 34)]:
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(255, 255, 255))
    # asteroid with craters
    ax, ay, ar = x + w // 2 - 4, y + h // 2 + 8, 17
    d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=(150, 140, 125),
              outline=(200, 190, 170), width=1)
    for cx, cy, cr in [(ax - 6, ay - 4, 4), (ax + 6, ay + 4, 5),
                       (ax + 1, ay - 9, 3)]:
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(120, 110, 95))
    # small probe above the asteroid with a sampling arm
    px, py = ax + 2, ay - ar - 9
    d.rectangle([px - 8, py - 4, px + 8, py + 4], fill=(200, 200, 200))
    d.rectangle([px - 18, py - 2, px - 8, py + 2], fill=(40, 90, 180))
    d.rectangle([px + 8, py - 2, px + 18, py + 2], fill=(40, 90, 180))
    d.line([px, py + 4, px + 1, ay - ar + 1], fill=(220, 220, 220), width=1)
    # small Earth in the corner, with cloud swirls
    ex, ey, er = x + w - 16, y + h - 10, 8
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(40, 110, 200))
    d.ellipse([ex - 4, ey - 5, ex + 1, ey - 1], fill=(60, 160, 90))
    d.ellipse([ex - 1, ey + 1, ex + 5, ey + 5], fill=(60, 160, 90))
    d.arc([ex - 6, ey - 3, ex + 6, ey + 1], start=200, end=340,
          fill=(255, 255, 255), width=1)
    d.arc([ex - 5, ey + 2, ex + 5, ey + 6], start=20, end=160,
          fill=(255, 255, 255), width=1)
    # a second, smaller asteroid drifting in
    ax2, ay2, ar2 = x + 16, y + h - 18, 5
    d.ellipse([ax2 - ar2, ay2 - ar2, ax2 + ar2, ay2 + ar2],
              fill=(130, 120, 105))


def paint_machado(d, x, y, w, h):
    """Guanare, fitted to the box: convoy on a road, stones flying."""
    d.rectangle([x, y, x + w, y + h], fill=(214, 228, 200))
    d.ellipse([x + 12, y + 6, x + 32, y + 22], fill=(255, 220, 120))
    # hills
    d.polygon([(x, y + 26), (x + 60, y + 12), (x + 120, y + 26)],
              fill=(140, 170, 110))
    d.polygon([(x + 96, y + 26), (x + 140, y + 14), (x + w, y + 26)],
              fill=(130, 160, 105))
    # road
    d.rectangle([x, y + 28, x + w, y + h], fill=(120, 120, 118))
    d.line([x, y + 42, x + w, y + 42], fill=(255, 255, 255), width=1)
    # two convoy cars
    for cx in (x + 12, x + 96):
        d.rectangle([cx, y + 32, cx + 56, y + 44], fill=(30, 80, 160))
        d.rectangle([cx + 10, y + 26, cx + 42, y + 32], fill=(30, 80, 160))
        d.rectangle([cx + 14, y + 27, cx + 38, y + 31], fill=(180, 220, 240))
        d.ellipse([cx + 8, y + 44, cx + 18, y + 50], fill=(20, 20, 20))
        d.ellipse([cx + 36, y + 44, cx + 46, y + 50], fill=(20, 20, 20))
    # stones in the air
    for sx, sy in [(x + 158, y + 10), (x + 172, y + 20), (x + 146, y + 22)]:
        d.polygon([(sx, sy - 3), (sx + 3, sy), (sx, sy + 3), (sx - 3, sy)],
                  fill=(90, 80, 70))
    # dust behind the cars
    for dx, dy, r in [(x + 10, y + 52, 4), (x + 22, y + 54, 3)]:
        d.ellipse([dx - r, dy - r, dx + r, dy + r], fill=(200, 195, 180))
    # roadside crowd with flags watching the convoy
    for px, pc in [(x + 168, (200, 60, 40)), (x + 180, (40, 90, 160))]:
        d.ellipse([px - 3, y + 8, px + 3, y + 14], fill=(90, 60, 40))
        d.rectangle([px - 3, y + 14, px + 3, y + 24], fill=pc)
    d.line([x + 168, y + 14, x + 168, y + 4], fill=(60, 60, 60), width=1)
    d.polygon([(x + 168, y + 4), (x + 178, y + 7), (x + 168, y + 10)],
              fill=(255, 200, 0))


def paint_uganda(d, x, y, w, h):
    """Kassanda, fitted to the box: highway, bus and taxi."""
    d.rectangle([x, y, x + w, y + h], fill=(228, 226, 210))
    d.rectangle([x, y, x + w, y + 16], fill=(150, 190, 220))
    # road
    d.rectangle([x, y + 20, x + w, y + h], fill=(110, 110, 108))
    d.line([x, y + 38, x + w, y + 38], fill=(255, 220, 60), width=2)
    # bus
    bx, by = x + 12, y + 22
    d.rounded_rectangle([bx, by, bx + 76, by + 16], radius=3, fill=(220, 60, 40))
    for i in range(4):
        d.rectangle([bx + 7 + i * 16, by + 4, bx + 18 + i * 16, by + 10],
                    fill=(180, 220, 240))
    d.ellipse([bx + 10, by + 16, bx + 20, by + 22], fill=(20, 20, 20))
    d.ellipse([bx + 56, by + 16, bx + 66, by + 22], fill=(20, 20, 20))
    # taxi, angled after the crash
    tx, ty = x + 108, y + 26
    d.rectangle([tx, ty, tx + 48, ty + 13], fill=(240, 200, 30))
    d.rectangle([tx + 28, ty - 7, tx + 44, ty], fill=(240, 200, 30))
    d.rectangle([tx + 31, ty - 5, tx + 41, ty - 1], fill=(180, 220, 240))
    d.ellipse([tx + 7, ty + 13, tx + 16, ty + 19], fill=(20, 20, 20))
    d.ellipse([tx + 33, ty + 13, tx + 42, ty + 19], fill=(20, 20, 20))
    # warning triangle
    d.polygon([(x + w - 20, y + 4), (x + w - 6, y + 18), (x + w - 34, y + 18)],
              fill=(255, 200, 0), outline=INK, width=1)
    d.text((x + w - 20, y + 13), "!", font=font(SANS_B, 9), fill=INK,
           anchor="mm")
    # a distant car on the road, clear of the bus and taxi
    d.rectangle([x + w - 30, y + 26, x + w - 14, y + 32], fill=(40, 80, 160))
    d.ellipse([x + w - 27, y + 32, x + w - 22, y + 35], fill=(20, 20, 20))
    d.ellipse([x + w - 19, y + 32, x + w - 14, y + 35], fill=(20, 20, 20))


def paint_chelsea(d, x, y, w, h):
    """Stamford Bridge: green pitch, goal, ball, 3–0 board."""
    d.rectangle([x, y, x + w, y + h], fill=(28, 130, 60))
    # mowing stripes
    for i in range(4):
        if i % 2 == 0:
            d.rectangle([x + i * (w // 4), y, x + (i + 1) * (w // 4), y + h],
                        fill=(24, 118, 54))
    # pitch lines
    d.ellipse([x + w // 2 - 26, y + h // 2 - 18, x + w // 2 + 26,
               y + h // 2 + 18], outline=(255, 255, 255), width=2)
    d.line([x + w // 2, y, x + w // 2, y + h], fill=(255, 255, 255), width=2)
    # goal, right
    gx = x + w - 26
    d.rectangle([gx, y + 14, x + w - 6, y + h - 26], outline=(255, 255, 255),
                width=2)
    for i in range(4):
        d.line([gx, y + 20 + i * 12, x + w - 6, y + 20 + i * 12],
               fill=(255, 255, 255), width=1)
    # ball in the net
    d.ellipse([gx + 4, y + h // 2 - 6, gx + 16, y + h // 2 + 6],
              fill=(255, 255, 255), outline=INK, width=1)
    # score board
    d.rectangle([x + 8, y + 6, x + 92, y + 24], fill=(10, 20, 40))
    d.text((x + 50, y + 15), "CHE 3–0 LIV", font=font(SANS_B, 9),
           fill=(255, 255, 255), anchor="mm")
    # players on the pitch + crowd stand along the top
    for px, py, col in [(x + 40, y + 34, (255, 255, 255)),
                        (x + 130, y + 44, (30, 80, 200)),
                        (x + 150, y + 30, (255, 255, 255))]:
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col,
                  outline=INK, width=1)
    d.rectangle([x + 8, y + h - 12, x + w - 8, y + h - 4], fill=(20, 90, 45))
    for i in range(14):
        d.ellipse([x + 12 + i * 12, y + h - 10, x + 17 + i * 12,
                   y + h - 5], fill=(240, 220, 180))


def paint_hadjar(d, x, y, w, h):
    """Abu Dhabi, fitted to the box: F1 car, chequered flag, POLE board."""
    d.rectangle([x, y, x + w, y + h], fill=(24, 32, 58))
    # floodlight glow
    d.ellipse([x + 16, y + 4, x + 48, y + 22], fill=(90, 100, 140))
    # track
    d.rectangle([x, y + h - 12, x + w, y + h], fill=(70, 70, 72))
    d.line([x, y + h - 8, x + w, y + h - 8], fill=(255, 255, 255), width=1)
    # F1 car, fully inside the box
    cx, cy = x + w // 2 - 42, y + h - 32
    d.polygon([(cx, cy + 10), (cx + 84, cy + 10), (cx + 78, cy + 18),
               (cx + 6, cy + 18)], fill=(200, 30, 40))
    d.polygon([(cx + 28, cy + 2), (cx + 52, cy + 2), (cx + 48, cy + 10),
               (cx + 32, cy + 10)], fill=(200, 30, 40))
    d.rectangle([cx + 37, cy + 4, cx + 47, cy + 9], fill=(180, 220, 240))
    d.rectangle([cx - 5, cy, cx + 1, cy + 14], fill=(30, 30, 30))
    for wx in (cx + 14, cx + 64):
        d.ellipse([wx, cy + 16, wx + 12, cy + 26], fill=(15, 15, 15))
    # speed lines
    for i, sy in enumerate([cy + 6, cy + 12, cy + 18]):
        d.line([cx - 12 - i * 5, sy, cx - 26 - i * 5, sy],
               fill=(200, 200, 220), width=2)
    # chequered flag
    fx, fy = x + w - 30, y + 6
    for r in range(3):
        for c in range(4):
            col = (20, 20, 20) if (r + c) % 2 == 0 else (255, 255, 255)
            d.rectangle([fx + c * 5, fy + r * 5, fx + c * 5 + 5,
                         fy + r * 5 + 5], fill=col)
    d.line([fx, fy, fx, fy + 20], fill=(120, 120, 120), width=2)
    # POLE board
    d.rectangle([x + 8, y + 6, x + 96, y + 24], fill=(255, 255, 255))
    d.text((x + 52, y + 15), "POLE 1:23.956", font=font(SANS_B, 9),
           fill=RED, anchor="mm")
    # grandstand with a crowd in the top strip, between board and flag
    d.rectangle([x + 100, y + 8, x + 160, y + 22], fill=(60, 70, 110))
    for i in range(6):
        d.ellipse([x + 104 + i * 9, y + 11, x + 110 + i * 9, y + 18],
                  fill=(240, 220, 180))
    # chequered start line on the track
    for i in range(6):
        col = (255, 255, 255) if i % 2 == 0 else (20, 20, 20)
        d.rectangle([x + 100 + i * 6, y + h - 12, x + 106 + i * 6, y + h - 8],
                    fill=col)


PAINT = {
    "kyiv": paint_kyiv, "bitcoin": paint_bitcoin, "forthood": paint_forthood,
    "rekodiq": paint_rekodiq, "hormuz": paint_hormuz, "gambia": paint_gambia,
    "gaza": paint_gaza, "sudan": paint_sudan, "tianwen": paint_tianwen,
    "machado": paint_machado, "uganda": paint_uganda,
    "chelsea": paint_chelsea, "hadjar": paint_hadjar,
}

# ---------------------------------------------------------------- cards


def _source_line(d, x, y, max_w, src, status):
    """Small source line: 'Reuters · CONFIRMED' in grey + status colour."""
    fnt = font(SANS, 9)
    d.text((x, y), src, font=fnt, fill=GREY)
    sw = d.textlength(src, font=fnt)
    f2 = font(SANS_B, 9)
    d.text((x + sw + 6, y), "· " + status, font=f2,
           fill=STATUS_BG.get(status, GREY))


def hero_card(d, x, y, w, h, s):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=CARD,
                        outline=LINE, width=1)
    img_h = 112
    PAINT[s["paint"]](d, x + 1, y + 1, w - 2, img_h)
    number_badge(d, x + 16, y + 16, s["n"], r=10)
    fnt_chip = font(SANS_B, 9)
    cw = d.textlength(s["status"], font=fnt_chip) + 12
    chip(d, x + w - cw - 8, y + 8, s["status"], fnt_chip,
         STATUS_BG.get(s["status"], GREY))
    cy = y + img_h + 7
    # coloured small-caps kicker (top 1-2-3 DNA)
    d.text((x + 9, cy), s["kick"], font=font(SANS_B, 8),
           fill=KICK_COLOR.get(s["n"], RED))
    cy += 12
    fnt, lines = headline_lines(d, s["head"], DISPLAY, 16, w - 18)
    for ln in lines:
        d.text((x + 9, cy), ln, font=fnt, fill=INK)
        cy += fnt.size + 3
    cy += 1
    # serif deck, like the top entries' newspaper body
    fnt_d = font(SERIF, 10)
    for ln in wrap_text(d, s["deck"], fnt_d, w - 18)[:2]:
        d.text((x + 9, cy), ln, font=fnt_d, fill=BODY)
        cy += 13
    cy += 3
    if cy + 24 <= y + h - 16:
        fnt_w = font(SERIF, 9)
        d.text((x + 9, cy), "WHY IT MATTERS:", font=font(SANS_B, 8), fill=RED)
        cy += 11
        for ln in wrap_text(d, s["why"], fnt_w, w - 18)[:2]:
            if cy + 11 > y + h - 16:
                break
            d.text((x + 9, cy), ln, font=fnt_w, fill=BODY)
            cy += 11
    _source_line(d, x + 9, y + h - 15, w - 18, s["src"], s["status"])


def medium_card(d, x, y, w, h, s):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=CARD,
                        outline=LINE, width=1)
    img_h = 88
    PAINT[s["paint"]](d, x + 1, y + 1, w - 2, img_h)
    number_badge(d, x + 14, y + 14, s["n"], r=9)
    fnt_chip = font(SANS_B, 8)
    cw = d.textlength(s["status"], font=fnt_chip) + 12
    chip(d, x + w - cw - 6, y + 6, s["status"], fnt_chip,
         STATUS_BG.get(s["status"], GREY))
    cy = y + img_h + 6
    d.text((x + 7, cy), s["kick"], font=font(SANS_B, 8),
           fill=KICK_COLOR.get(s["n"], RED))
    cy += 11
    fnt, lines = headline_lines(d, s["head"], DISPLAY, 13, w - 14)
    for ln in lines:
        d.text((x + 7, cy), ln, font=fnt, fill=INK)
        cy += fnt.size + 2
    cy += 1
    fnt_d = font(SERIF, 9)
    for ln in wrap_text(d, s["deck"], fnt_d, w - 14)[:3]:
        if cy + 11 > y + h - 15:
            break
        d.text((x + 7, cy), ln, font=fnt_d, fill=BODY)
        cy += 11
    _source_line(d, x + 7, y + h - 14, w - 14, s["src"], s["status"])


def small_card(d, x, y, w, h, s):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=CARD,
                        outline=LINE, width=1)
    img_h = 58
    PAINT[s["paint"]](d, x + 1, y + 1, w - 2, img_h)
    number_badge(d, x + 13, y + 13, s["n"], r=8)
    cy = y + img_h + 5
    fnt, lines = headline_lines(d, s["head"], DISPLAY, 11, w - 12)
    for ln in lines:
        d.text((x + 6, cy), ln, font=fnt, fill=INK)
        cy += fnt.size + 2
    fnt_d = font(SERIF, 9)
    for ln in wrap_text(d, s["deck"], fnt_d, w - 12)[:2]:
        if cy + 10 > y + h - 13:
            break
        d.text((x + 6, cy), ln, font=fnt_d, fill=BODY)
        cy += 11
    _source_line(d, x + 6, y + h - 13, w - 12, s["src"], s["status"])

# ---------------------------------------------------------------- sections


def draw_masthead(d):
    """Top 1-2-3 masthead DNA: tiny gold caps line on top, then the date
    in very heavy display serif — 'Saturday,' white, '5 December 2026'
    gold — then a one-line ticker of the three biggest stories."""
    d.rectangle([0, 0, W, 74], fill=NAVY)
    fnt_top = font(SANS_B, 8)
    draw_tracked(d, W // 2, 12,
                 "THE WORLD IN ONE DAY  ·  EVERY STORY HAPPENED OR WAS FIRST "
                 "REPORTED ON SAT 5 DEC 2026  ·  TIMES UTC",
                 fnt_top, GOLD, tracking=2)
    # two-colour tracked title: white "Saturday, " + gold date
    size = 42
    while size > 24:
        fnt = font(DISPLAY, size)
        w1 = tracked_width(d, "Saturday, ", fnt, tracking=3)
        w2 = tracked_width(d, "5 December 2026", fnt, tracking=3)
        if w1 + w2 <= 980:
            break
        size -= 1
    total = w1 + w2
    x = W // 2 - total / 2.0
    for ch in "Saturday, ":
        wch = d.textlength(ch, font=fnt)
        d.text((x, 50), ch, font=fnt, fill=(255, 255, 255), anchor="ls")
        x += wch + 3
    for ch in "5 December 2026":
        wch = d.textlength(ch, font=fnt)
        d.text((x, 50), ch, font=fnt, fill=GOLD, anchor="ls")
        x += wch + 3
    sub = ("Russian strikes kill 12 in Ukraine  ·  Bitcoin flash-crashes to "
           "$41,541  ·  Fort Hood gunman executed")
    fnt_s = font(SANS_B, 11)
    draw_tracked(d, W // 2, 68, sub, fnt_s, (255, 255, 255), tracking=2)
    d.rectangle([0, 74, W, 77], fill=GOLD)


def draw_numbers_strip(d, y):
    """Top 1-2-3 numbers strip: big coloured display numbers + small
    grey sans labels, one colour per figure."""
    box_w, gap = 196, 5
    x = 12
    num_col = [RED, (110, 60, 140), GREEN, (170, 90, 0), NAVY]
    for (value, label), col in zip(NUMBERS, num_col):
        d.rounded_rectangle([x, y, x + box_w, y + 24], radius=3, fill=CARD,
                            outline=LINE, width=1)
        fv = font(DISPLAY, 17)
        fl = font(SANS_B, 9)
        vw = d.textlength(value, font=fv)
        lw = d.textlength(label, font=fl)
        total = vw + 6 + lw
        cx = x + (box_w - total) / 2
        d.text((cx, y + 12), value, font=fv, fill=col, anchor="lm")
        d.text((cx + vw + 6, y + 12), label, font=fl, fill=GREY, anchor="lm")
        x += box_w + gap


def draw_utc_strip(d, y):
    """Top-2 style UTC band: navy bar, gold label, event pills in lighter
    navy with gold bold times and white labels."""
    d.rounded_rectangle([12, y, W - 12, y + 22], radius=3, fill=NAVY,
                        outline=LINE, width=1)
    fnt_l = font(SANS_B, 9)
    d.text((22, y + 11), "THE DAY IN UTC", font=fnt_l, fill=GOLD, anchor="lm")
    cx = 22 + d.textlength("THE DAY IN UTC", font=fnt_l) + 16
    fnt_t = font(SANS_B, 9)
    fnt_e = font(SANS, 9)
    dots = [RED, GOLD, GREEN, (110, 60, 140), (0, 140, 140), (200, 90, 0)]
    for (t, label), dot in zip(UTC_EVENTS, dots):
        item_w = (d.textlength(t, font=fnt_t) + 5 +
                  d.textlength(label, font=fnt_e))
        iw = item_w + 22
        d.rounded_rectangle([cx, y + 3, cx + iw, y + 19], radius=3,
                            fill=NAVY_LT, outline=(70, 95, 150), width=1)
        d.ellipse([cx + 7, y + 8, cx + 13, y + 14], fill=dot)
        d.text((cx + 17, y + 11), t, font=fnt_t, fill=GOLD, anchor="lm")
        d.text((cx + 17 + d.textlength(t, font=fnt_t) + 5, y + 11), label,
               font=fnt_e, fill=(255, 255, 255), anchor="lm")
        cx += iw + 8


def draw_map_panel(d, x, y, w, h):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=CARD,
                        outline=LINE, width=1)
    d.text((x + 10, y + 8), "WHERE IT HAPPENED", font=font(SANS_B, 10),
           fill=NAVY)
    mx, my, mw, mh = x + 6, y + 26, w - 12, 142
    d.rectangle([mx, my, mx + mw, my + mh], fill=SEA, outline=INK, width=1)
    # graticule
    for gx in range(-150, 191, 30):
        px, _ = project(gx, 0, mx, my, mw, mh)
        d.line([px, my, px, my + mh], fill=GRID, width=1)
    for gy in range(-45, 85, 30):
        _, py = project(0, gy, mx, my, mw, mh)
        d.line([mx, py, mx + mw, py], fill=GRID, width=1)
    # continents (Antarctica never drawn: no polygon + southern edge -58)
    for poly in visible_polygons():
        pts = [project(lon, lat, mx, my, mw, mh) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_OUT)
    # ocean labels
    fnt_o = font(SANS_B, 8)
    for label, lon, lat in [("ATLANTIC", -30, 8), ("PACIFIC", -135, -8),
                            ("INDIAN", 78, -28)]:
        px, py = project(lon, lat, mx, my, mw, mh)
        d.text((px, py), label, font=fnt_o, fill=(110, 135, 155), anchor="mm")
    # compass rose, top right over open ocean
    ccx, ccy = mx + mw - 22, my + 20
    d.ellipse([ccx - 11, ccy - 11, ccx + 11, ccy + 11],
              outline=(90, 110, 130), width=1)
    d.polygon([(ccx, ccy - 9), (ccx + 3, ccy), (ccx, ccy + 9),
               (ccx - 3, ccy)], fill=(90, 110, 130))
    d.text((ccx, ccy - 15), "N", font=font(SANS_B, 8), fill=(90, 110, 130),
           anchor="mm")
    # numbered pins for every story that has a place; the Middle East
    # cluster is nudged apart so no two badges cover each other
    pins = [(s["n"], s["lon"], s["lat"]) for s in SCENES
            if s["lon"] is not None]
    pins += [(n, lon, lat) for n, (lon, lat) in ALSO_PINS.items()]
    nudge = {1: (0, -4), 4: (7, 2), 5: (9, 4), 7: (0, 0), 13: (-9, -2),
             16: (4, 0), 17: (0, 9), 21: (7, -7), 24: (-9, -9),
             25: (10, 7), 27: (-9, 7), 30: (-7, -7), 31: (-11, -7)}
    for n, lon, lat in pins:
        px, py = project(lon, lat, mx, my, mw, mh)
        dx, dy = nudge.get(n, (0, 0))
        number_badge(d, px + dx, py + dy, n, r=6)
    # region index at the bottom of the panel
    fnt_r = font(SANS, 8)
    d.text((x + 10, y + h - 34), REGION_INDEX[0], font=fnt_r, fill=BODY)
    d.text((x + 10, y + h - 22), REGION_INDEX[1], font=fnt_r, fill=BODY)
    d.text((x + 10, y + h - 11), "◆ 2 BITCOIN — MARKETS    ◆ 9 TIANWEN-2 — SPACE",
           font=font(SANS_B, 8), fill=GREY)


def draw_also_on(d, x, y, w, h):
    """Top 1/3 DNA: dark navy panel, gold title + numbers, white text."""
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=NAVY,
                        outline=LINE, width=1)
    d.text((x + 10, y + 8), "ALSO ON — 18 MORE STORIES",
           font=font(SANS_B, 10), fill=GOLD)
    col_w = (w - 20 - 12) // 2
    row_h = (h - 30) // 9
    for i, (n, text, src) in enumerate(ALSO_ON):
        col = i // 9
        row = i % 9
        cx = x + 10 + col * (col_w + 12)
        cy = y + 28 + row * row_h
        fnt_n = font(SANS_B, 10)
        d.text((cx, cy), str(n), font=fnt_n, fill=GOLD)
        nw = d.textlength(str(n), font=fnt_n)
        full = text + "  (" + src + ")"
        fnt_t = shrink_to_fit(d, full, SANS, 10, col_w - nw - 6, floor=7)
        d.text((cx + nw + 4, cy), full, font=fnt_t, fill=(235, 238, 245))


def draw_datecheck(d, y):
    d.rounded_rectangle([12, y, W - 12, y + 24], radius=3, fill=(250, 238, 232),
                        outline=(220, 170, 150), width=1)
    fnt = shrink_to_fit(d, DATE_CHECK, SANS_B, 10, W - 40, floor=8)
    d.text((W // 2, y + 12), DATE_CHECK, font=fnt, fill=(140, 40, 20),
           anchor="mm")


def draw_footer(d, y):
    fnt = font(SANS, 9)
    d.text((W // 2, y), FOOTER, font=fnt, fill=GREY, anchor="mm")


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_numbers_strip(d, 82)
    draw_utc_strip(d, 110)
    heroes = [s for s in SCENES if s["kind"] == "hero"]
    mediums = [s for s in SCENES if s["kind"] == "medium"]
    smalls = [s for s in SCENES if s["kind"] == "small"]
    hx, hw, gap = 12, 326, 8
    for i, s in enumerate(heroes):
        hero_card(d, hx + i * (hw + gap), 138, hw, 250, s)
    mx, mw, mgap = 12, 196, 6
    for i, s in enumerate(mediums):
        medium_card(d, mx + i * (mw + mgap), 394, mw, 190, s)
    for i, s in enumerate(smalls):
        small_card(d, mx + i * (mw + mgap), 590, mw, 130, s)
    draw_map_panel(d, 12, 726, 340, 218)
    draw_also_on(d, 360, 726, 652, 218)
    draw_datecheck(d, 950)
    draw_footer(d, 988)
    out = os.path.join(HERE, "entry.png")
    img.save(out, "PNG")
    print("wrote", out, img.size)
    return out


if __name__ == "__main__":
    build()
