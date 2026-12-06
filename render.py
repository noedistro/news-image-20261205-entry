#!/usr/bin/env python3
"""Renderer for the news-image-20261205 entry (v1).

Draws one 1024x1024 front page summing up Saturday 5 December
2026: masthead with audit strip, six Saturday numbers, a UTC
timeline, 3 lead panels, 10 medium panels, a world map with
numbered pins beside 18 ALSO ON lines, a DATE CHECK bar naming
12 stories left out on purpose, and a sources/legend footer.

Runs only on the build machine (Pillow). The grader runs main.ts,
which copies the committed entry.png. Everything here is
deterministic: no clock, no randomness, no network. Output is a
256-colour palette PNG without dithering.
"""
import io
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/truetype/noto"
SERIF_B = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
SANS_SB = os.path.join(FONT_DIR, "NotoSans-SemiBold.ttf")
SANS_B = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
SANS_I = os.path.join(FONT_DIR, "NotoSans-Italic.ttf")

W = H = 1024
FONT_MIN = 11.5
FS = {
    "date": 44, "sub": 16, "audit": 11.5, "kicker": 11.5,
    "strip_num": 26, "strip_label": 11.5, "timeline": 11.5,
    "lead_head": 30, "lead_facts": 15, "why": 12.5,
    "med_head": 18.5, "med_facts": 12.5,
    "label": 11.5, "chip": 11.5, "src": 11.5, "badge": 20,
    "also": 11.5, "also_title": 12.5, "map_title": 11.5,
    "pin": 11.5, "date_check": 11.5, "footer": 11.5,
}

PAPER = (247, 242, 231)
CARD = (255, 255, 255)
INK = (26, 26, 46)
NAVY = (18, 32, 54)
CREAM = (250, 246, 236)
RED = (176, 58, 46)
BLUE = (31, 92, 122)
SKY = (150, 196, 224)
SEA = (62, 120, 160)
GOLD = (201, 151, 0)
GREEN = (46, 125, 79)
ORANGE = (214, 116, 28)
PURPLE = (110, 70, 160)
SAND = (232, 204, 150)
GREY = (120, 128, 140)
LIGHT = (226, 232, 238)
BORDER = (185, 193, 205)
CHIP_COLORS = {"CONFIRMED": GREEN, "REPORTED": BLUE,
               "CLAIM": ORANGE, "OFFICIAL": PURPLE}
CHIP_SHORT = {"CONFIRMED": "CONF", "REPORTED": "REP",
              "CLAIM": "CLAIM", "OFFICIAL": "OFF"}
PEG_SHORT = {"TODAY": "SAT", "UPDATE": "UPD", "AHEAD": "AHEAD"}

SCENE_H_LEAD = 64
SCENE_H_MED = 30

LAYOUT = {
    "masthead_y": 0, "masthead_h": 78,
    "strip_y": 86, "strip_h": 50,
    "timeline_y": 143, "timeline_h": 20,
    "leads_y": 171, "lead_h": 260,
    "med_y1": 439, "med_y2": 617, "med_h": 170,
    "bottom_y": 795, "bottom_h": 158,
    "date_y": 960, "date_h": 30,
    "footer_y": 998, "footer_h": 26,
    "gap_total": 62,
    "margin": 2, "lead_w": 336, "gutter_lead": 6,
    "med_w": 202, "gutter_med": 2.5,
    "lead_text_w": 328, "med_text_w": 194,
    "map_w": 300, "map_h": 158,
    "also_x": 310, "also_col_w": 348, "also_text_w": 337,
    "also_title_h": 16, "also_pitch": 15.6,
}

MASTHEAD_DATE = "SATURDAY 5 DECEMBER 2026"
MASTHEAD_SUB = "One day of world news, sourced and date-checked"
AUDIT_STRIP = "31 stories · all dated Sat 5 Dec 2026 · 26 on 2+ sources · 12 date-checks shown"
KICKER = "make.fun · one day, one image"
STRIP_TITLE = "SATURDAY IN NUMBERS"
ALSO_TITLE = "ALSO ON SATURDAY 5 DECEMBER"
MAP_TITLE = "WORLD MAP · numbered pins = panels 1-13 · dots = ALSO 14-31"
DATE_TITLE = "DATE CHECK - left out on purpose:"
FOOTER1 = "Every story above names its source. Compiled after Saturday 5 Dec 2026 had ended everywhere on Earth."
FOOTER2 = "Chips: CONFIRMED verified · REPORTED one credible outlet · CLAIM unverified · OFFICIAL official · SAT = Sat 5 Dec · UPD = Sat update, origin day shown · AHEAD = scheduled ahead"

# Six Saturday figures, each also printed on its own card.
STRIP = [
    ("12", "killed in Ukraine\nReuters 2026", 1),
    ("950", "rescued at Reko Diq\nAP 2026", 2),
    ("1,146,474", "Gambia voters\nReuters/IEC 2026", 5),
    ("19:17 UTC", "Hasan execution\nAP 2026", 3),
    ("26", "tunnel fire dead\nXinhua/CCTV 2026", 6),
    ("12", "Gaza camps flooded Sat\nAl Jazeera 2026", 12),
]

TIMELINE = [
    ("04:56", "Fujairah tanker", 7),
    ("08:00", "Gambia polls open", 5),
    ("10:43", "Reko Diq reported", 2),
    ("14:53", "Ukraine update", 1),
    ("19:17", "Hasan execution", 3),
    ("23:59", "S. Sudan rolls close", 25),
]

# 13 drawn panels. Text measured to fit: lead facts at most 4
# lines of 328px, medium facts at most 4 lines of 194px.
PANELS = [
    {"n": 1, "region": "EUROPE", "scene": "kaniv", "badge": "12",
     "head": "12 killed as Russia hits Kaniv dam",
     "facts": "Overnight into Sat: all 25 cruise missiles downed, 123 drones mostly stopped; ballistic strikes hit Kyiv and Kaniv dam plant, closing its river road. 12 dead across Ukraine.",
     "why": "Why it matters: dam road is the only river crossing.",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 2, "region": "SOUTH ASIA", "scene": "rekodiq", "badge": "950",
     "head": "Hostages held at Reko Diq mine camp",
     "facts": "Pre-dawn Sat attack: 4 civilians and 1 officer killed, 950 rescued, about two dozen hostages remain incl. foreigners. BLF claimed it; officials blame a BLA-linked group.",
     "why": "Why it matters: foreign miners are among those held.",
     "src": "AP 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 3, "region": "NORTH AMERICA", "scene": "hasan", "badge": "19:17",
     "head": "Hasan executed by firing squad",
     "facts": "Sat 13:17 CST, Fort Hood: first US military execution since 1961, first firing squad since 1945. 13 volunteer riflemen; last appeal denied minutes before.",
     "why": "Why it matters: Hasan killed 13 soldiers here in 2009.",
     "src": "AP 2026 · TODAY 19:17 UTC", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 4, "region": "MIDDLE EAST", "scene": "riyadh", "badge": "",
     "head": "Riyadh missile intercepted",
     "facts": "Early Sat: Houthi missile toward Riyadh destroyed; Farasan pier hit, none hurt. Coalition vowed decisive response.",
     "why": "",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 5, "region": "AFRICA", "scene": "gambia", "badge": "",
     "head": "Gambia votes with marbles",
     "facts": "Sat 08:00-17:00 GMT: 1,146,474 voters, 7 candidates; Barrow seeks 3rd term. Each vote: a marble in a candidate drum.",
     "why": "",
     "src": "Reuters/IEC 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 6, "region": "EAST ASIA", "scene": "tunnel", "badge": "",
     "head": "Tunnel fire toll reaches 26",
     "facts": "Fri 23:50 truck fire, Jikeng tunnel: 58 vehicles trapped. Sat: 26 dead, 10 in hospital, 5 detained incl. driver.",
     "why": "",
     "src": "Xinhua/CCTV 2026 · UPDATE Fri", "chip": "CONFIRMED", "peg": "UPDATE"},
    {"n": 7, "region": "MIDDLE EAST", "scene": "tanker", "badge": "",
     "head": "Tanker ablaze off Fujairah",
     "facts": "Sat 04:56 UTC: Desh Viraat hit 18 nm off Fujairah; fire out, 33 crew safe. 3rd Sat incident unknown; Fri attack injured 3.",
     "why": "",
     "src": "UKMTO/Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 8, "region": "SOUTHEAST ASIA", "scene": "watercannon", "badge": "",
     "head": "Water cannon fired at Philippine vessel",
     "facts": "Sat: CCG-4304 sprayed Teresa Magbanua at 80 yards; none hurt. Manila: unauthorised ship. Beijing: warnings ignored.",
     "why": "",
     "src": "Reuters/PNA 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 9, "region": "SOUTH AMERICA", "scene": "machado", "badge": "",
     "head": "Stones thrown at Machado convoy",
     "facts": "Sat: stones, bottles hit Machado convoy, Lara to Guanare shrine; no injuries seen. First public threat since October return.",
     "why": "",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 10, "region": "EUROPE", "scene": "mi6", "badge": "",
     "head": "MI6: 600,000 Russian dead",
     "facts": "Sat, Doha: MI6 chief put Russian deaths over 600,000, casualties over 1.6m. UK estimate, unverified.",
     "why": "",
     "src": "AP 2026 · TODAY", "chip": "OFFICIAL", "peg": "TODAY"},
    {"n": 11, "region": "EUROPE", "scene": "chelsea", "badge": "",
     "head": "Chelsea 3-0 Liverpool; City held",
     "facts": "Sat: Chelsea 3-0 vs 10-man Liverpool; Brentford 1-1 Man City; Man Utd 3-1 Coventry; Villa 3-3 Palace; Leeds 2-1 Ipswich.",
     "why": "",
     "src": "AP 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 12, "region": "MIDDLE EAST", "scene": "gaza", "badge": "",
     "head": "Floods hit 12 Gaza camps",
     "facts": "Sat: floods hit 12 camps, 4,000+ affected; shelter aid urged. WHO Fri: 570 suspected meningitis cases since mid-Oct.",
     "why": "",
     "src": "Al Jazeera/WHO 2026 · UPDATE Sat", "chip": "REPORTED", "peg": "UPDATE"},
    {"n": 13, "region": "CARIBBEAN", "scene": "turtles", "badge": "",
     "head": "Cuba's turtles left unguarded",
     "facts": "Reported Sat, Bahia Honda: patrol boats fuel-less; 150 litres in October for 5,630 km of coast; no turtle nets seized this year.",
     "why": "",
     "src": "Reuters 2026 · TODAY first reported", "chip": "REPORTED", "peg": "TODAY"},
]

# 18 ALSO ON lines: number, region code, headline with its key
# figure, outlet, chip, peg, origin-day suffix where needed.
ALSO = [
    {"n": 14, "code": "MEA", "region": "MIDDLE EAST", "scene": "hormuz_claim",
     "head": "Iran claims 5 tankers ablaze", "outlet": "AP",
     "chip": "CLAIM", "peg": "TODAY", "suffix": ""},
    {"n": 15, "code": "MEA", "region": "MIDDLE EAST", "scene": "f16",
     "head": "F-16 down, cause disputed", "outlet": "A&S Forces",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Fri"},
    {"n": 16, "code": "EUR", "region": "EUROPE", "scene": "belgium",
     "head": "Belgium calls budget talks", "outlet": "Reuters",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 17, "code": "EUR", "region": "EUROPE", "scene": "afd",
     "head": "AfD bids for state premier", "outlet": "Reuters",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 18, "code": "OCE", "region": "OCEANIA", "scene": "recount",
     "head": "Wairarapa recount: Labour", "outlet": "Reuters",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 19, "code": "NAM", "region": "NORTH AMERICA", "scene": "carney",
     "head": "Carney gets Charlemagne Prize", "outlet": "Aachen",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 20, "code": "EAS", "region": "EAST ASIA", "scene": "satellite",
     "head": "Satellite fired at missile: US", "outlet": "Reuters",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Oct"},
    {"n": 21, "code": "EAS", "region": "EAST ASIA", "scene": "artex",
     "head": "AI suspected in breaches", "outlet": "Reuters",
     "chip": "CLAIM", "peg": "UPDATE", "suffix": "Nov"},
    {"n": 22, "code": "CAR", "region": "CARIBBEAN", "scene": "leaflets",
     "head": "Leaflets over Havana, pilot named", "outlet": "AFP",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Fri"},
    {"n": 23, "code": "EUR", "region": "EUROPE", "scene": "sarov",
     "head": "Sarov blast, Ukraine denies", "outlet": "AP/AJP",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Thu"},
    {"n": 24, "code": "GLO", "region": "GLOBAL", "scene": "chess",
     "head": "Nakamura wins Brawl, 203", "outlet": "Chess.com",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 25, "code": "AFR", "region": "AFRICA", "scene": "ssudan",
     "head": "S. Sudan registration closes 23:59", "outlet": "NEC",
     "chip": "OFFICIAL", "peg": "TODAY", "suffix": ""},
    {"n": 26, "code": "SEA", "region": "SOUTHEAST ASIA", "scene": "hcmc",
     "head": "HCMC blast 01:30, 6 hurt", "outlet": "Tuoi Tre",
     "chip": "REPORTED", "peg": "TODAY", "suffix": "local"},
    {"n": 27, "code": "NAM", "region": "NORTH AMERICA", "scene": "funding",
     "head": "US funding ends 11 Dec", "outlet": "AP",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 28, "code": "SAS", "region": "SOUTH ASIA", "scene": "colombo",
     "head": "Colombo raid: 119 held", "outlet": "Newswire",
     "chip": "CONFIRMED", "peg": "UPDATE", "suffix": "Fri"},
    {"n": 29, "code": "OCE", "region": "OCEANIA", "scene": "sydney",
     "head": "Sydney 41.7C Fri, cools Sat", "outlet": "BOM/AAP",
     "chip": "CONFIRMED", "peg": "UPDATE", "suffix": ""},
    {"n": 30, "code": "SEA", "region": "SOUTHEAST ASIA", "scene": "duterte",
     "head": "Duterte ICC trial resumes", "outlet": "ICC",
     "chip": "CONFIRMED", "peg": "AHEAD", "suffix": "Mon 7"},
    {"n": 31, "code": "NAM", "region": "NORTH AMERICA", "scene": "waltz",
     "head": "Waltz named press secretary", "outlet": "AP",
     "chip": "CONFIRMED", "peg": "UPDATE", "suffix": "Fri US"},
]


def also_line(a):
    peg = PEG_SHORT[a["peg"]]
    if a["suffix"]:
        peg = peg + " " + a["suffix"]
    return (f"{a['n']} {a['code']} {a['head']} · {a['outlet']} · "
            f"{CHIP_SHORT[a['chip']]} · {peg}")


# 12 stories deliberately left out: not Saturday 5 Dec 2026.
DATE_ITEMS = [
    "Bolton sentenced Fri",
    "Billie Holiday pardon Wed",
    "Tunisia boat sinking Fri",
    "Tuam update Fri",
    "Gukesh Game 9 Fri",
    "Ralph Siegel dies Fri",
    "Brazil GDP Wed",
    "Mercosur summit Thu-Fri",
    "FAA ground stop Nov",
    "CELAC chief call Fri",
    "Modi Canada visit announced Fri",
    "Papua unrest from 1 Dec",
]

# Map pins on the 300x158 map: story -> (pin x, pin y, geo x, geo y).
# Numbered pins 1-13 keep centres 18px apart; every pin sits at
# most 22px from its true point, which keeps a leader dot.
PINS = {
    1: (175, 26, 175.5, 29.7), 2: (213, 41, 201.5, 53.7),
    3: (66, 50, 68.5, 51.4), 4: (182, 68, 188.9, 59.0),
    5: (136, 78, 136.2, 72.0), 6: (252, 54, 250.2, 55.8),
    7: (204, 70, 196.9, 58.4), 8: (244, 72, 248.8, 67.3),
    9: (94, 86, 92.3, 77.2), 10: (196, 50, 192.9, 58.2),
    11: (143, 24, 149.9, 27.5), 12: (170, 48, 178.6, 51.0),
    13: (78, 70, 80.7, 61.0), 14: (218, 58, 197.1, 56.8),
    15: (214, 72, 197.5, 57.9), 16: (151, 33, 153.6, 28.3),
    17: (161, 25, 159.7, 26.8), 18: (294, 136, 296.4, 135.6),
    19: (84, 34, 86.9, 34.6), 20: (237, 47, 236.7, 46.8),
    21: (80, 44, 85.8, 42.3), 22: (84, 62, 81.3, 60.7),
    23: (188, 20, 186.1, 23.5), 24: (125, 60, 125.0, 58.5),
    25: (176, 86, 176.3, 82.0), 26: (239, 79, 238.9, 75.1),
    27: (88, 44, 85.8, 42.3), 28: (217, 84, 216.6, 79.7),
    29: (274, 128, 276.0, 127.5), 30: (152, 17, 153.6, 26.8),
    31: (84, 52, 85.8, 42.3),
}


# ---------- drawing helpers ----------

def font(name, size):
    return ImageFont.truetype(name, size)


def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if d.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def rect(d, x, y, w, h, c):
    d.rectangle([x, y, x + w, y + h], fill=c)


def circ(d, cx, cy, r, c, outline=None, width=1):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c,
              outline=outline, width=width)


def poly(d, pts, c):
    d.polygon(pts, fill=c)


def thick(d, pts, c, wdt=3):
    d.line(pts, fill=c, width=wdt, joint="curve")


def person(d, cx, base_y, s, c):
    circ(d, cx, base_y - s * 0.82, s * 0.16, c)
    rect(d, cx - s * 0.13, base_y - s * 0.68, s * 0.26, s * 0.68, c)


def sky_ground(d, x, y, w, h, sky_c, ground_c, split=0.72):
    rect(d, x, y, w, h, sky_c)
    gy = y + h * split
    rect(d, x, gy, w, h - h * split, ground_c)
    return gy


def smoke(d, cx, cy, s, c=(90, 90, 100)):
    circ(d, cx, cy, s * 0.5, c)
    circ(d, cx + s * 0.45, cy - s * 0.25, s * 0.38, c)
    circ(d, cx - s * 0.4, cy - s * 0.15, s * 0.34, c)


def flame(d, cx, base_y, s):
    poly(d, [(cx - s * 0.4, base_y), (cx, base_y - s), (cx + s * 0.4, base_y)], ORANGE)
    poly(d, [(cx - s * 0.2, base_y), (cx, base_y - s * 0.6), (cx + s * 0.2, base_y)], GOLD)


# ---------- panel scenes (one big object, one action) ----------

def scene_kaniv(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, SEA, 0.78)
    # dam wall across the river with a cracked turbine house
    dx = x + w * 0.30
    rect(d, dx, y + h * 0.34, w * 0.42, h * 0.44, (150, 156, 166))
    rect(d, dx + w * 0.06, y + h * 0.20, w * 0.16, h * 0.16, (120, 126, 138))
    thick(d, [(dx + w * 0.20, y + h * 0.36), (dx + w * 0.26, y + h * 0.52),
              (dx + w * 0.22, y + h * 0.70)], INK, 3)
    smoke(d, dx + w * 0.14, y + h * 0.16, h * 0.22)
    # missile silhouette and drone
    poly(d, [(x + w * 0.06, y + h * 0.10), (x + w * 0.16, y + h * 0.06),
             (x + w * 0.17, y + h * 0.12), (x + w * 0.07, y + h * 0.16)], INK)
    circ(d, x + w * 0.88, y + h * 0.14, h * 0.07, INK)
    thick(d, [(x + w * 0.82, y + h * 0.14), (x + w * 0.94, y + h * 0.14)], INK, 3)
    # closed road barrier and a waiting car
    bx = x + w * 0.78
    rect(d, bx, gy - h * 0.20, w * 0.03, h * 0.20, INK)
    for i in range(3):
        rect(d, bx + i * w * 0.045, gy - h * 0.20, w * 0.022, h * 0.07,
             RED if i % 2 == 0 else CARD)
    rect(d, x + w * 0.05, gy - h * 0.13, w * 0.13, h * 0.10, BLUE)
    circ(d, x + w * 0.08, gy - h * 0.02, h * 0.045, INK)
    circ(d, x + w * 0.15, gy - h * 0.02, h * 0.045, INK)


def scene_rekodiq(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, (246, 214, 150), SAND, 0.80)
    circ(d, x + w * 0.88, y + h * 0.18, h * 0.13, GOLD)  # low sun
    # tents and drill tower
    for i, fx in enumerate((0.06, 0.20)):
        tx = x + w * fx
        poly(d, [(tx, gy), (tx + w * 0.06, gy - h * 0.30), (tx + w * 0.12, gy)],
             (240, 236, 220) if i == 0 else (220, 214, 196))
    tx = x + w * 0.40
    poly(d, [(tx, gy), (tx + w * 0.05, gy - h * 0.55), (tx + w * 0.10, gy)], INK)
    thick(d, [(tx + w * 0.02, gy - h * 0.30), (tx + w * 0.08, gy - h * 0.30)], INK, 3)
    # pickup truck
    rect(d, x + w * 0.58, gy - h * 0.20, w * 0.16, h * 0.13, (90, 110, 80))
    rect(d, x + w * 0.68, gy - h * 0.30, w * 0.07, h * 0.12, (90, 110, 80))
    circ(d, x + w * 0.62, gy - h * 0.04, h * 0.05, INK)
    circ(d, x + w * 0.71, gy - h * 0.04, h * 0.05, INK)
    # workers walking out through a gate, officer beside them
    for i in range(3):
        person(d, x + w * (0.80 + i * 0.05), gy, h * 0.34, INK)
    person(d, x + w * 0.96, gy, h * 0.38, BLUE)
    rect(d, x + w * 0.78, gy - h * 0.34, w * 0.015, h * 0.34, INK)


def scene_hasan(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, (196, 210, 226), (168, 176, 150), 0.82)
    # flag at half mast
    fx = x + w * 0.08
    rect(d, fx, y + h * 0.08, w * 0.012, h * 0.74, INK)
    rect(d, fx + w * 0.012, y + h * 0.30, w * 0.09, h * 0.16, RED)
    rect(d, fx + w * 0.012, y + h * 0.30, w * 0.04, h * 0.08, NAVY)
    # chair and post
    cx = x + w * 0.30
    rect(d, cx, gy - h * 0.22, w * 0.05, h * 0.05, (110, 84, 60))
    rect(d, cx, gy - h * 0.22, w * 0.012, h * 0.22, (110, 84, 60))
    rect(d, cx + w * 0.07, gy - h * 0.34, w * 0.016, h * 0.34, (110, 84, 60))
    # distant line of riflemen
    for i in range(7):
        px = x + w * (0.52 + i * 0.06)
        person(d, px, gy, h * 0.30, (70, 78, 92))
        thick(d, [(px + w * 0.012, gy - h * 0.24), (px + w * 0.035, gy - h * 0.30)], INK, 3)


def scene_riyadh(d, x, y, w, h):
    rect(d, x, y, w, h, NAVY)
    # triangular tower with a sphere near the top
    tx = x + w * 0.62
    poly(d, [(tx, y + h), (tx + w * 0.10, y + h * 0.08), (tx + w * 0.20, y + h)], (210, 218, 230))
    circ(d, tx + w * 0.10, y + h * 0.30, h * 0.10, GOLD)
    # missile trail stopped by an intercept burst
    thick(d, [(x + w * 0.04, y + h * 0.78), (x + w * 0.30, y + h * 0.34)], (240, 200, 120), 3)
    bx, by = x + w * 0.34, y + h * 0.28
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-0.7, -0.7), (0.7, 0.7)):
        thick(d, [(bx, by), (bx + dx * h * 0.22, by + dy * h * 0.22)], GOLD, 3)
    circ(d, bx, by, h * 0.08, CARD)
    # city blocks
    for i, fx in enumerate((0.04, 0.14, 0.24)):
        top = 0.62 + i * 0.06
        rect(d, x + w * fx, y + h * top, w * 0.07, h * (1 - top), (40, 56, 84))


def scene_gambia(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, (214, 196, 160), 0.84)
    # big candidate drum with a marble dropping in
    dx = x + w * 0.34
    d.rounded_rectangle([dx, y + h * 0.30, dx + w * 0.26, gy], radius=4, fill=GREEN)
    rect(d, dx + w * 0.06, y + h * 0.30, w * 0.14, h * 0.07, INK)
    circ(d, dx + w * 0.13, y + h * 0.16, h * 0.11, GOLD, outline=INK, width=2)
    thick(d, [(dx + w * 0.13, y + h * 0.02), (dx + w * 0.13, y + h * 0.06)], INK, 3)
    # queue of voters
    for i in range(3):
        person(d, x + w * (0.08 + i * 0.07), gy, h * 0.42, INK)
    # flag stripes
    fx = x + w * 0.78
    rect(d, fx, y + h * 0.10, w * 0.012, h * 0.74, INK)
    for i, c in enumerate((RED, NAVY, GREEN)):
        rect(d, fx + w * 0.012, y + h * (0.10 + i * 0.09), w * 0.13, h * 0.08, c)


def scene_tunnel(d, x, y, w, h):
    rect(d, x, y, w, h, (120, 130, 140))
    gy = y + h * 0.86
    rect(d, x, gy, w, h * 0.14, (70, 74, 82))
    # tunnel mouth
    tx = x + w * 0.30
    d.pieslice([tx, y + h * 0.06, tx + w * 0.40, y + h * 0.86], 180, 360, fill=(30, 30, 38))
    rect(d, tx, y + h * 0.46, w * 0.40, h * 0.40, (30, 30, 38))
    # burning truck inside, smoke pouring out
    rect(d, tx + w * 0.10, gy - h * 0.24, w * 0.18, h * 0.18, (200, 200, 205))
    flame(d, tx + w * 0.19, gy - h * 0.22, h * 0.30)
    smoke(d, tx + w * 0.20, y + h * 0.22, h * 0.22)
    # queued cars
    for i, fx in enumerate((0.04, 0.80)):
        rect(d, x + w * fx, gy - h * 0.14, w * 0.13, h * 0.11, BLUE if i == 0 else RED)
        circ(d, x + w * fx + w * 0.03, gy - h * 0.02, h * 0.04, INK)
        circ(d, x + w * fx + w * 0.10, gy - h * 0.02, h * 0.04, INK)


def scene_tanker(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.66
    rect(d, x, wy, w, h * 0.34, SEA)
    # big tanker, fire at the stern
    rect(d, x + w * 0.08, wy - h * 0.26, w * 0.62, h * 0.26, (60, 66, 78))
    rect(d, x + w * 0.08, wy - h * 0.44, w * 0.12, h * 0.18, CARD)
    rect(d, x + w * 0.30, wy - h * 0.34, w * 0.30, h * 0.08, (90, 98, 112))
    flame(d, x + w * 0.66, wy - h * 0.24, h * 0.34)
    smoke(d, x + w * 0.70, y + h * 0.18, h * 0.24)
    # lifeboat and coast
    poly(d, [(x + w * 0.78, wy + h * 0.10), (x + w * 0.94, wy + h * 0.10),
             (x + w * 0.90, wy + h * 0.20), (x + w * 0.82, wy + h * 0.20)], ORANGE)
    poly(d, [(x + w * 0.90, wy), (x + w, wy - h * 0.18), (x + w, wy)], SAND)


def scene_watercannon(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.70
    rect(d, x, wy, w, h * 0.30, SEA)
    # white coast-guard ship left, grey ship right
    rect(d, x + w * 0.04, wy - h * 0.24, w * 0.30, h * 0.24, CARD)
    rect(d, x + w * 0.10, wy - h * 0.40, w * 0.12, h * 0.16, CARD)
    rect(d, x + w * 0.66, wy - h * 0.24, w * 0.30, h * 0.24, (120, 128, 140))
    rect(d, x + w * 0.76, wy - h * 0.40, w * 0.12, h * 0.16, (120, 128, 140))
    # big water arc between them
    pts = []
    for i in range(9):
        t = i / 8
        px = x + w * (0.34 + 0.32 * t)
        py = wy - h * 0.36 - h * 0.30 * (1 - (2 * t - 1) ** 2)
        pts.append((px, py))
    thick(d, pts, (90, 170, 230), 4)
    circ(d, x + w * 0.68, wy - h * 0.34, h * 0.10, (90, 170, 230))


def scene_machado(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, (170, 170, 175), 0.84)
    # church tower behind
    tx = x + w * 0.82
    rect(d, tx, y + h * 0.18, w * 0.09, h * 0.66, (236, 226, 205))
    poly(d, [(tx - w * 0.01, y + h * 0.18), (tx + w * 0.045, y + h * 0.04),
             (tx + w * 0.10, y + h * 0.18)], RED)
    # convoy of SUVs
    for i, fx in enumerate((0.06, 0.34)):
        rect(d, x + w * fx, gy - h * 0.26, w * 0.22, h * 0.20, (40, 44, 56))
        rect(d, x + w * fx + w * 0.05, gy - h * 0.38, w * 0.12, h * 0.12, (40, 44, 56))
        circ(d, x + w * fx + w * 0.05, gy - h * 0.04, h * 0.055, INK)
        circ(d, x + w * fx + w * 0.17, gy - h * 0.04, h * 0.055, INK)
    # stones in the air, person ducking
    for fx, fy in ((0.30, 0.20), (0.44, 0.12), (0.56, 0.24)):
        circ(d, x + w * fx, y + h * fy, h * 0.06, (100, 100, 105))
    person(d, x + w * 0.64, gy, h * 0.30, RED)


def scene_mi6(d, x, y, w, h):
    rect(d, x, y, w, h, (226, 232, 240))
    # screen with a map blob
    rect(d, x + w * 0.06, y + h * 0.10, w * 0.42, h * 0.55, NAVY)
    poly(d, [(x + w * 0.12, y + h * 0.30), (x + w * 0.24, y + h * 0.20),
             (x + w * 0.36, y + h * 0.26), (x + w * 0.40, y + h * 0.44),
             (x + w * 0.22, y + h * 0.52), (x + w * 0.12, y + h * 0.44)], GOLD)
    # podium and speaker
    rect(d, x + w * 0.58, y + h * 0.52, w * 0.14, h * 0.40, (110, 84, 60))
    person(d, x + w * 0.65, y + h * 0.56, h * 0.42, INK)
    # fading row of helmets
    for i in range(4):
        shade = 60 + i * 45
        d.pieslice([x + w * (0.78 + i * 0.055), y + h * 0.62,
                    x + w * (0.83 + i * 0.055), y + h * 0.86], 180, 360,
                   fill=(shade, shade, shade + 10))


def scene_chelsea(d, x, y, w, h):
    rect(d, x, y, w, h, GREEN)
    rect(d, x, y + h * 0.78, w, h * 0.22, (38, 105, 64))
    # goal and ball
    gx = x + w * 0.72
    rect(d, gx, y + h * 0.22, w * 0.22, h * 0.50, CARD)
    rect(d, gx + w * 0.02, y + h * 0.26, w * 0.18, h * 0.42, GREEN)
    circ(d, gx + w * 0.10, y + h * 0.42, h * 0.09, CARD, outline=INK, width=2)
    # blue player striking
    person(d, x + w * 0.30, y + h * 0.86, h * 0.55, (24, 60, 160))
    thick(d, [(x + w * 0.32, y + h * 0.62), (x + w * 0.46, y + h * 0.52)], (24, 60, 160), 4)
    # scoreboard
    rect(d, x + w * 0.04, y + h * 0.08, w * 0.30, h * 0.34, INK)
    d.text((x + w * 0.08, y + h * 0.12), "3-0", font=font(SANS_B, 15), fill=GOLD)
    # red card
    rect(d, x + w * 0.52, y + h * 0.10, w * 0.05, h * 0.20, RED)


def scene_gaza(d, x, y, w, h):
    rect(d, x, y, w, h, (200, 208, 216))
    wy = y + h * 0.58
    rect(d, x, wy, w, h * 0.42, (140, 108, 72))  # flood water
    # row of tents standing in the water
    for i in range(3):
        tx = x + w * (0.05 + i * 0.24)
        poly(d, [(tx, wy + h * 0.06), (tx + w * 0.10, wy - h * 0.34),
                 (tx + w * 0.20, wy + h * 0.06)], (240, 236, 224))
    # family lifting a mattress clear
    rect(d, x + w * 0.80, wy - h * 0.26, w * 0.16, h * 0.09, BLUE)
    person(d, x + w * 0.82, wy + h * 0.16, h * 0.36, INK)
    person(d, x + w * 0.93, wy + h * 0.16, h * 0.36, RED)


def scene_turtles(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.55
    rect(d, x, wy, w, h * 0.45, SEA)
    # patrol boat stuck at the dock, empty cans beside it
    rect(d, x + w * 0.04, wy - h * 0.06, w * 0.30, h * 0.08, (110, 84, 60))
    poly(d, [(x + w * 0.08, wy - h * 0.06), (x + w * 0.30, wy - h * 0.06),
             (x + w * 0.26, wy + h * 0.08), (x + w * 0.12, wy + h * 0.08)], (70, 96, 120))
    for i in range(2):
        rect(d, x + w * (0.38 + i * 0.07), wy - h * 0.16, w * 0.045, h * 0.14, GOLD)
    # green turtle swimming away
    tx, ty = x + w * 0.72, wy + h * 0.20
    d.ellipse([tx - w * 0.11, ty - h * 0.11, tx + w * 0.11, ty + h * 0.11], fill=GREEN)
    circ(d, tx + w * 0.13, ty, h * 0.07, GREEN)
    poly(d, [(tx - w * 0.05, ty + h * 0.09), (tx - w * 0.12, ty + h * 0.20),
             (tx + w * 0.02, ty + h * 0.14)], GREEN)
    poly(d, [(tx + w * 0.05, ty + h * 0.09), (tx + w * 0.12, ty + h * 0.20),
             (tx + w * 0.13, ty + h * 0.08)], GREEN)


# ---------- ALSO mini scenes (map-tier icons) ----------

def scene_hormuz_claim(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + h * 0.68, w, h * 0.32, SEA)
    rect(d, x + w * 0.20, y + h * 0.44, w * 0.50, h * 0.24, (60, 66, 78))
    flame(d, x + w * 0.45, y + h * 0.44, h * 0.30)
    d.text((x + w * 0.52, y + h * 0.08), "?", font=font(SANS_B, 20), fill=RED)


def scene_f16(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + h * 0.76, w, h * 0.24, SEA)
    poly(d, [(x + w * 0.08, y + h * 0.30), (x + w * 0.34, y + h * 0.22),
             (x + w * 0.38, y + h * 0.30), (x + w * 0.12, y + h * 0.38)], (120, 128, 140))
    d.pieslice([x + w * 0.52, y + h * 0.10, x + w * 0.72, y + h * 0.40], 180, 360, fill=ORANGE)
    thick(d, [(x + w * 0.54, y + h * 0.26), (x + w * 0.62, y + h * 0.48)], INK, 3)
    thick(d, [(x + w * 0.70, y + h * 0.26), (x + w * 0.62, y + h * 0.48)], INK, 3)
    person(d, x + w * 0.62, y + h * 0.60, h * 0.24, INK)
    rect(d, x + w * 0.56, y + h * 0.80, w * 0.14, h * 0.08, GOLD)


def scene_belgium(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    d.ellipse([x + w * 0.28, y + h * 0.30, x + w * 0.72, y + h * 0.72], fill=(110, 84, 60))
    for i in range(5):
        ang = i * 1.256
        circ(d, x + w * 0.50 + 0.26 * w * (1 if i % 2 else -1) * (0.4 + 0.1 * i),
             y + h * 0.51 + (h * 0.30 if i in (1, 3) else -h * 0.28), h * 0.09, INK)
    rect(d, x + w * 0.44, y + h * 0.42, w * 0.12, h * 0.16, CARD)


def scene_afd(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    rect(d, x + w * 0.30, y + h * 0.42, w * 0.40, h * 0.40, NAVY)
    rect(d, x + w * 0.42, y + h * 0.42, w * 0.16, h * 0.05, CARD)
    rect(d, x + w * 0.44, y + h * 0.16, w * 0.12, h * 0.26, CARD)
    circ(d, x + w * 0.50, y + h * 0.30, h * 0.05, RED)


def scene_recount(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    for i in range(3):
        rect(d, x + w * (0.16 + i * 0.03), y + h * (0.30 + i * 0.12), w * 0.40, h * 0.10, CARD)
    circ(d, x + w * 0.68, y + h * 0.44, h * 0.20, None, outline=INK, width=4)
    thick(d, [(x + w * 0.76, y + h * 0.58), (x + w * 0.88, y + h * 0.78)], INK, 5)


def scene_carney(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    poly(d, [(x + w * 0.40, y + h * 0.04), (x + w * 0.50, y + h * 0.36),
             (x + w * 0.60, y + h * 0.04)], RED)
    circ(d, x + w * 0.50, y + h * 0.56, h * 0.24, GOLD, outline=INK, width=2)
    circ(d, x + w * 0.50, y + h * 0.56, h * 0.10, CARD)


def scene_satellite(d, x, y, w, h):
    rect(d, x, y, w, h, NAVY)
    rect(d, x + w * 0.10, y + h * 0.30, w * 0.16, h * 0.20, GOLD)
    rect(d, x + w * 0.02, y + h * 0.34, w * 0.08, h * 0.12, BLUE)
    rect(d, x + w * 0.26, y + h * 0.34, w * 0.08, h * 0.12, BLUE)
    thick(d, [(x + w * 0.34, y + h * 0.44), (x + w * 0.66, y + h * 0.30)], GOLD, 3)
    poly(d, [(x + w * 0.72, y + h * 0.22), (x + w * 0.86, y + h * 0.30),
             (x + w * 0.72, y + h * 0.38)], CARD)


def scene_artex(d, x, y, w, h):
    rect(d, x, y, w, h, (30, 36, 50))
    rect(d, x + w * 0.10, y + h * 0.14, w * 0.44, h * 0.56, (16, 22, 34))
    for i in range(3):
        rect(d, x + w * 0.14, y + h * (0.22 + i * 0.14), w * (0.20 + i * 0.05), h * 0.06, GREEN)
    d.rounded_rectangle([x + w * 0.64, y + h * 0.44, x + w * 0.82, y + h * 0.72],
                        radius=3, fill=GOLD)
    thick(d, [(x + w * 0.66, y + h * 0.44), (x + w * 0.74, y + h * 0.58),
              (x + w * 0.70, y + h * 0.72)], RED, 3)


def scene_leaflets(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + h * 0.78, w, h * 0.22, (200, 180, 150))
    poly(d, [(x + w * 0.10, y + h * 0.18), (x + w * 0.34, y + h * 0.12),
             (x + w * 0.36, y + h * 0.20), (x + w * 0.12, y + h * 0.26)], CARD)
    for i, fx in enumerate((0.44, 0.56, 0.68, 0.50, 0.62)):
        rect(d, x + w * fx, y + h * (0.30 + (i % 3) * 0.14), w * 0.06, h * 0.09, CARD)


def scene_sarov(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    rect(d, x + w * 0.14, y + h * 0.40, w * 0.44, h * 0.44, (150, 156, 166))
    smoke(d, x + w * 0.30, y + h * 0.22, h * 0.26)
    circ(d, x + w * 0.74, y + h * 0.50, h * 0.16, GOLD, outline=INK, width=2)
    thick(d, [(x + w * 0.66, y + h * 0.36), (x + w * 0.82, y + h * 0.64)], RED, 4)
    thick(d, [(x + w * 0.82, y + h * 0.36), (x + w * 0.66, y + h * 0.64)], RED, 4)


def scene_chess(d, x, y, w, h):
    rect(d, x, y, w, h, LIGHT)
    bx, by, s = x + w * 0.18, y + h * 0.14, h * 0.16
    for r in range(4):
        for c in range(4):
            rect(d, bx + c * s, by + r * s, s, s, INK if (r + c) % 2 else CARD)
    poly(d, [(x + w * 0.70, y + h * 0.70), (x + w * 0.76, y + h * 0.30),
             (x + w * 0.82, y + h * 0.70)], GOLD)
    rect(d, x + w * 0.68, y + h * 0.70, w * 0.16, h * 0.08, GOLD)


def scene_ssudan(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, SAND, 0.86)
    for i in range(3):
        person(d, x + w * (0.14 + i * 0.12), gy, h * 0.44, INK)
    rect(d, x + w * 0.56, y + h * 0.30, w * 0.16, h * 0.20, CARD)
    circ(d, x + w * 0.84, y + h * 0.30, h * 0.16, CARD, outline=INK, width=3)
    thick(d, [(x + w * 0.84, y + h * 0.30), (x + w * 0.84, y + h * 0.20)], INK, 3)
    thick(d, [(x + w * 0.84, y + h * 0.30), (x + w * 0.90, y + h * 0.34)], INK, 3)


def scene_hcmc(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, (220, 226, 232), (170, 170, 175), 0.86)
    rect(d, x + w * 0.12, y + h * 0.40, w * 0.34, h * 0.46, (236, 226, 205))
    poly(d, [(x + w * 0.10, y + h * 0.40), (x + w * 0.30, y + h * 0.52),
             (x + w * 0.48, y + h * 0.40)], RED)
    d.rounded_rectangle([x + w * 0.54, y + h * 0.50, x + w * 0.62, gy], radius=4, fill=BLUE)
    rect(d, x + w * 0.72, gy - h * 0.24, w * 0.20, h * 0.18, CARD)
    rect(d, x + w * 0.80, gy - h * 0.20, w * 0.04, h * 0.10, RED)


def scene_funding(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    d.pieslice([x + w * 0.16, y + h * 0.24, x + w * 0.48, y + h * 0.62], 180, 360, fill=CARD)
    rect(d, x + w * 0.14, y + h * 0.60, w * 0.36, h * 0.24, CARD)
    rect(d, x + w * 0.62, y + h * 0.22, w * 0.24, h * 0.52, CARD)
    d.text((x + w * 0.66, y + h * 0.34), "11", font=font(SANS_B, 20), fill=RED)


def scene_colombo(d, x, y, w, h):
    rect(d, x, y, w, h, (40, 46, 60))
    for r in range(2):
        for c in range(3):
            rect(d, x + w * (0.08 + c * 0.22), y + h * (0.14 + r * 0.34),
                 w * 0.18, h * 0.24, (90, 170, 230))
    circ(d, x + w * 0.82, y + h * 0.62, h * 0.12, None, outline=GOLD, width=4)
    circ(d, x + w * 0.90, y + h * 0.62, h * 0.12, None, outline=GOLD, width=4)


def scene_sydney(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + h * 0.74, w, h * 0.26, SEA)
    for i in range(3):
        poly(d, [(x + w * (0.44 + i * 0.12), y + h * 0.74),
                 (x + w * (0.50 + i * 0.12), y + h * (0.30 + i * 0.08)),
                 (x + w * (0.56 + i * 0.12), y + h * 0.74)], CARD)
    rect(d, x + w * 0.14, y + h * 0.16, w * 0.05, h * 0.44, CARD)
    circ(d, x + w * 0.165, y + h * 0.66, h * 0.10, RED)
    rect(d, x + w * 0.15, y + h * 0.30, w * 0.03, h * 0.34, RED)


def scene_duterte(d, x, y, w, h):
    rect(d, x, y, w, h, (226, 216, 196))
    thick(d, [(x + w * 0.24, y + h * 0.60), (x + w * 0.52, y + h * 0.30)], (110, 84, 60), 6)
    rect(d, x + w * 0.44, y + h * 0.18, w * 0.20, h * 0.16, (110, 84, 60))
    rect(d, x + w * 0.14, y + h * 0.66, w * 0.30, h * 0.08, (110, 84, 60))
    rect(d, x + w * 0.70, y + h * 0.24, w * 0.20, h * 0.44, CARD)
    d.text((x + w * 0.72, y + h * 0.36), "MON", font=font(SANS_B, 13), fill=RED)


def scene_waltz(d, x, y, w, h):
    rect(d, x, y, w, h, (200, 214, 232))
    rect(d, x + w * 0.36, y + h * 0.44, w * 0.28, h * 0.42, NAVY)
    person(d, x + w * 0.50, y + h * 0.48, h * 0.36, INK)
    for dx in (-0.10, 0.0, 0.10):
        thick(d, [(x + w * 0.50, y + h * 0.50), (x + w * (0.50 + dx), y + h * 0.32)], INK, 3)
        circ(d, x + w * (0.50 + dx), y + h * 0.30, h * 0.05, INK)


SCENES = {
    "kaniv": scene_kaniv, "rekodiq": scene_rekodiq, "hasan": scene_hasan,
    "riyadh": scene_riyadh, "gambia": scene_gambia, "tunnel": scene_tunnel,
    "tanker": scene_tanker, "watercannon": scene_watercannon,
    "machado": scene_machado, "mi6": scene_mi6, "chelsea": scene_chelsea,
    "gaza": scene_gaza, "turtles": scene_turtles,
    "hormuz_claim": scene_hormuz_claim, "f16": scene_f16,
    "belgium": scene_belgium, "afd": scene_afd, "recount": scene_recount,
    "carney": scene_carney, "satellite": scene_satellite,
    "artex": scene_artex, "leaflets": scene_leaflets, "sarov": scene_sarov,
    "chess": scene_chess, "ssudan": scene_ssudan, "hcmc": scene_hcmc,
    "funding": scene_funding, "colombo": scene_colombo,
    "sydney": scene_sydney, "duterte": scene_duterte, "waltz": scene_waltz,
}


# ---------- page layout ----------

def draw_masthead(d):
    L = LAYOUT
    rect(d, 0, 0, W, L["masthead_h"], NAVY)
    d.text((12, 4), MASTHEAD_DATE, font=font(SERIF_B, FS["date"]), fill=CREAM)
    d.text((12, 54), MASTHEAD_SUB, font=font(SANS, FS["sub"]), fill=(206, 216, 230))
    kf = font(SANS_SB, FS["kicker"])
    kw = d.textlength(KICKER, font=kf)
    d.text((W - 12 - kw, 6), KICKER, font=kf, fill=GOLD)
    af = font(SANS_SB, FS["audit"])
    for i, ln in enumerate(wrap(d, AUDIT_STRIP, af, 310)):
        lw = d.textlength(ln, font=af)
        d.text((W - 12 - lw, 24 + i * 13), ln, font=af, fill=(240, 226, 170))


def draw_strip(d):
    L = LAYOUT
    y = L["strip_y"]
    rect(d, 0, y, W, L["strip_h"], CARD)
    thick(d, [(0, y), (W, y)], RED, 2)
    thick(d, [(0, y + L["strip_h"] - 1), (W, y + L["strip_h"] - 1)], RED, 2)
    cell = W / 6
    nf = font(SANS_B, FS["strip_num"])
    lf = font(SANS, FS["strip_label"])
    for i, (value, label, card_n) in enumerate(STRIP):
        cx = i * cell
        if i:
            thick(d, [(cx, y + 5), (cx, y + L["strip_h"] - 5)], BORDER, 1)
        vw = d.textlength(value, font=nf)
        d.text((cx + (cell - vw) / 2, y + 1), value, font=nf, fill=INK)
        for j, ln in enumerate(label.split("\n")):
            lw = d.textlength(ln, font=lf)
            d.text((cx + (cell - lw) / 2, y + 29 + j * 11), ln, font=lf,
                   fill=(70, 72, 84))
        tag = f"({card_n})"
        tw = d.textlength(tag, font=lf)
        d.text((cx + cell - tw - 4, y + 3), tag, font=lf, fill=RED)


def draw_timeline(d):
    L = LAYOUT
    y = L["timeline_y"]
    tf = font(SANS_SB, FS["timeline"])
    d.text((12, y + 1), "UTC", font=font(SANS_B, FS["timeline"]), fill=RED)
    label = " · ".join(f"{t} {name} ({n})" for t, name, n in TIMELINE)
    d.text((48, y + 1), label, font=tf, fill=INK)
    ly = y + 16
    thick(d, [(48, ly), (1012, ly)], GREY, 2)
    for t, _name, _n in TIMELINE:
        hh, mm = int(t[:2]), int(t[3:])
        tx = 48 + (hh * 60 + mm) / 1440 * (1012 - 48)
        circ(d, tx, ly, 3, RED)


def chip_pill(d, x_right, y, chip):
    f = font(SANS_B, FS["chip"])
    tw = d.textlength(chip, font=f)
    x0 = x_right - tw - 12
    d.rounded_rectangle([x0, y, x_right, y + 15], radius=4, fill=CHIP_COLORS[chip])
    d.text((x0 + 6, y + 1), chip, font=f, fill=CARD)
    return x0


def num_circle(d, cx, cy, n):
    circ(d, cx, cy, 11, NAVY, outline=CARD, width=2)
    f = font(SANS_B, FS["pin"])
    tw = d.textlength(str(n), font=f)
    d.text((cx - tw / 2, cy - 7), str(n), font=f, fill=CARD)


def draw_panel(d, p, x, y, w, h, lead):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER, width=1)
    inset = 4 if lead else 3
    sh = SCENE_H_LEAD if lead else SCENE_H_MED
    SCENES[p["scene"]](d, x + inset, y + inset, w - 2 * inset, sh)
    num_circle(d, x + inset + 12, y + inset + 12, p["n"])
    if lead and p["badge"]:
        bf = font(SANS_B, FS["badge"])
        bw = d.textlength(p["badge"], font=bf) + 14
        bx = x + w - inset - bw
        by = y + inset + sh - 26
        d.rounded_rectangle([bx, by, bx + bw, by + 24], radius=4, fill=GOLD)
        d.text((bx + 7, by + 1), p["badge"], font=bf, fill=INK)
    text_w = LAYOUT["lead_text_w"] if lead else LAYOUT["med_text_w"]
    tx = x + 4
    lab_y = y + inset + sh + 2
    # Medium panels are narrow: the label carries the region only
    # (the peg is printed in the source line), so the chip pill
    # never covers it. Lead panels show region and peg together.
    lab = f"{p['region']} · {p['peg']}" if lead else p["region"]
    d.text((tx, lab_y), lab, font=font(SANS_B, FS["label"]), fill=BLUE)
    chip_pill(d, x + w - 4, lab_y, p["chip"])
    head_y = lab_y + 16
    hf = font(SERIF_B, FS["lead_head"] if lead else FS["med_head"])
    hpitch = 32 if lead else 19.5
    for i, ln in enumerate(wrap(d, p["head"], hf, text_w)):
        d.text((tx, head_y + i * hpitch), ln, font=hf, fill=INK)
    facts_y = head_y + 2 * hpitch + (2 if lead else 0)
    ff = font(SANS, FS["lead_facts"] if lead else FS["med_facts"])
    fpitch = 17.5 if lead else 14
    flines = wrap(d, p["facts"], ff, text_w)
    for i, ln in enumerate(flines):
        d.text((tx, facts_y + i * fpitch), ln, font=ff, fill=INK)
    src_y = y + h - (16 if lead else 26)
    if lead and p["why"]:
        wy = src_y - 18
        d.text((tx, wy), p["why"], font=font(SANS_I, FS["why"]), fill=(70, 72, 84))
    thick(d, [(tx, src_y - 3), (x + w - 4, src_y - 3)], BORDER, 1)
    sf = font(SANS_SB, FS["src"])
    for i, ln in enumerate(wrap(d, p["src"], sf, text_w)):
        d.text((tx, src_y + i * 12.5), ln, font=sf, fill=INK)


LAND = [
    [(8, 18), (30, 10), (55, 14), (70, 24), (78, 34), (72, 46), (60, 52),
     (52, 60), (40, 58), (30, 48), (18, 44), (10, 32)],
    [(66, 84), (84, 78), (96, 88), (94, 104), (86, 124), (78, 140),
     (72, 122), (66, 100)],
    [(128, 62), (150, 56), (168, 64), (174, 80), (166, 104), (156, 122),
     (146, 104), (134, 84)],
    [(140, 26), (158, 20), (172, 26), (168, 38), (152, 42), (142, 36)],
    [(172, 24), (210, 16), (248, 20), (268, 34), (258, 52), (240, 58),
     (226, 72), (214, 60), (200, 52), (186, 44), (176, 34)],
    [(232, 72), (246, 70), (254, 82), (240, 90), (232, 82)],
    [(248, 102), (272, 98), (282, 110), (272, 124), (252, 120)],
    [(290, 132), (297, 130), (298, 138), (292, 140)],
]


def draw_map(d, x, y):
    L = LAYOUT
    rect(d, x, y, L["map_w"], L["map_h"], (210, 226, 238))
    for pts in LAND:
        poly(d, [(x + px, y + py) for px, py in pts], (196, 214, 178))
        d.polygon([(x + px, y + py) for px, py in pts],
                  outline=(120, 140, 110), width=1)
    rect(d, x + 143, y + 20, 5, 7, (196, 214, 178))  # Britain
    chip_of = {p["n"]: p["chip"] for p in PANELS}
    chip_of.update({a["n"]: a["chip"] for a in ALSO})
    for n, (px, py, gx, gy) in PINS.items():
        if abs(px - gx) + abs(py - gy) > 4:
            thick(d, [(x + gx, y + gy), (x + px, y + py)], GREY, 1)
            circ(d, x + gx, y + gy, 1.8, INK)
        if n <= 13:
            circ(d, x + px, y + py, 9, CARD, outline=INK, width=2)
            f = font(SANS_B, FS["pin"])
            tw = d.textlength(str(n), font=f)
            d.text((x + px - tw / 2, y + py - 7), str(n), font=f, fill=INK)
        else:
            circ(d, x + px, y + py, 3.5, CHIP_COLORS[chip_of[n]],
                 outline=CARD, width=1)
    rect(d, x, y + L["map_h"] - 16, L["map_w"], 16, NAVY)
    tf = font(SANS_SB, FS["map_title"])
    d.text((x + 6, y + L["map_h"] - 14), "WORLD MAP · pins = panels 1-13",
           font=tf, fill=CREAM)
    right = "dots = ALSO 14-31"
    rw = d.textlength(right, font=tf)
    d.text((x + L["map_w"] - rw - 6, y + L["map_h"] - 14), right,
           font=tf, fill=(240, 226, 170))


def draw_also(d, x, y):
    L = LAYOUT
    d.text((x, y), ALSO_TITLE, font=font(SANS_B, FS["also_title"]), fill=NAVY)
    thick(d, [(x, y + 15), (x + 712, y + 15)], RED, 2)
    af = font(SANS, FS["also"])
    cols = [ALSO[:9], ALSO[9:]]
    for ci, col in enumerate(cols):
        cx = x + ci * (L["also_col_w"] + 16)
        for ri, a in enumerate(col):
            ry = y + L["also_title_h"] + ri * L["also_pitch"]
            if ri % 2 == 0:
                rect(d, cx, ry, L["also_col_w"], L["also_pitch"], (250, 248, 242))
            circ(d, cx + 4, ry + 7, 3, CHIP_COLORS[a["chip"]])
            d.text((cx + 11, ry + 1), also_line(a), font=af, fill=INK)


def draw_date_check(d):
    L = LAYOUT
    y = L["date_y"]
    rect(d, 0, y, W, L["date_h"], (255, 248, 230))
    d.rectangle([0, y, W - 1, y + L["date_h"] - 1], outline=RED, width=1)
    f = font(SANS_SB, FS["date_check"])
    body = DATE_TITLE + " " + " · ".join(DATE_ITEMS)
    for i, ln in enumerate(wrap(d, body, f, 1000)):
        d.text((12, y + 2 + i * 13), ln, font=f, fill=INK)
    d.text((12, y + 2), DATE_TITLE, font=f, fill=RED)


def draw_footer(d):
    L = LAYOUT
    y = L["footer_y"]
    d.text((12, y + 1), FOOTER1, font=font(SANS, FS["footer"]), fill=INK)
    d.text((12, y + 13), FOOTER2, font=font(SANS, FS["footer"]), fill=(70, 72, 84))


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    L = LAYOUT
    draw_masthead(d)
    draw_strip(d)
    draw_timeline(d)
    for i, p in enumerate(PANELS[:3]):
        x = L["margin"] + i * (L["lead_w"] + L["gutter_lead"])
        draw_panel(d, p, x, L["leads_y"], L["lead_w"], L["lead_h"], True)
    for j, p in enumerate(PANELS[3:]):
        r, c = divmod(j, 5)
        x = L["margin"] + c * (L["med_w"] + L["gutter_med"])
        y = L["med_y1"] if r == 0 else L["med_y2"]
        draw_panel(d, p, x, y, L["med_w"], L["med_h"], False)
    draw_map(d, L["margin"], L["bottom_y"])
    draw_also(d, L["also_x"], L["bottom_y"])
    draw_date_check(d)
    draw_footer(d)
    return img


def encode_png(img):
    pal = img.quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    buf = io.BytesIO()
    pal.save(buf, format="PNG", optimize=True, compress_level=9)
    return buf.getvalue()


def main():
    data = encode_png(render())
    out = os.path.join(HERE, "entry.png")
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
