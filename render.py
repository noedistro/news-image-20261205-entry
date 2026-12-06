#!/usr/bin/env python3
"""Renderer for the news-image-20261205 entry (v2).

Draws one 1024x1024 front page summing up Saturday 5 December
2026: navy masthead with a three-line audit box, six Saturday
numbers at 32px with superscript story refs, a UTC timeline,
3 lead panels (100px scene bands, 38.2% of card height) and
10 medium panels (64px bands, 35.4%), each with a region badge
pill, numbered circle and status chip overlaid on the scene,
a world map with region-coloured pins beside a navy ALSO panel
of 18 further stories, a red DATE CHECK bar naming 12 stories
left out on purpose, and a sources/legend footer. Reko Diq
carries the final Saturday-night result (8 hostages dead,
1,000+ evacuated), verified against AP and Al Jazeera.

Runs only on the build machine (Pillow). The grader runs main.ts,
which copies the committed entry.png. Everything here is
deterministic: no clock, no randomness, no network. Output is a
256-colour palette PNG without dithering.
"""
import io
import math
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
FONT_MIN = 12
FS = {
    "date": 44, "sub": 13, "audit": 12, "audit1": 16, "kicker": 12,
    "strip_title": 12, "strip_num": 32, "strip_label": 12,
    "timeline": 12,
    "lead_head": 30, "lead_facts": 14, "why": 12.5,
    "med_head": 19, "med_facts": 12.5,
    "label": 12, "chip": 12, "src": 12, "badge": 12,
    "also": 12, "also_title": 12, "map_title": 12,
    "pin": 12, "date_check": 12, "footer": 12,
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
GOLD_TXT = (240, 192, 64)      # masthead/ALSO gold on navy
SUBC = (198, 210, 224)         # masthead subheading on navy
PEG_DIM = (185, 196, 214)      # ALSO chip+peg text on navy
ALSO_BG = NAVY
ALSO_SEP = (53, 64, 81)
DATE_TITLE_COLOR = CREAM       # gold on red fails contrast; cream only
MAP_SEA = (210, 226, 238)
LAND_C = (196, 214, 178)
LAND_EDGE = (120, 146, 110)

# One hue per region, shared by kicker text, badge pill, number
# circle and map pin; tints are the same hues lightened for the
# navy ALSO panel. Every pair measures >= 4.5:1 (test-locked).
REGION_COLORS = {
    "EUROPE": (36, 86, 166), "SOUTH ASIA": (179, 84, 14),
    "NORTH AMERICA": (15, 118, 110), "MIDDLE EAST": (155, 34, 38),
    "AFRICA": (30, 122, 52), "EAST ASIA": (109, 40, 168),
    "SOUTHEAST ASIA": (14, 116, 144), "SOUTH AMERICA": (162, 28, 91),
    "CARIBBEAN": (138, 109, 0), "OCEANIA": (77, 91, 143),
    "GLOBAL": (55, 65, 81),
}
REGION_TINTS = {
    "EUROPE": (135, 162, 206), "SOUTH ASIA": (213, 161, 122),
    "NORTH AMERICA": (123, 180, 175), "MIDDLE EAST": (200, 133, 136),
    "AFRICA": (131, 182, 143), "EAST ASIA": (175, 137, 207),
    "SOUTHEAST ASIA": (122, 179, 194), "SOUTH AMERICA": (204, 130, 165),
    "CARIBBEAN": (191, 175, 115), "OCEANIA": (157, 165, 193),
    "GLOBAL": (145, 150, 159),
}
CHIP_COLORS = {"CONFIRMED": (30, 122, 52), "REPORTED": (36, 86, 166),
               "CLAIM": (179, 84, 14), "OFFICIAL": (109, 40, 168)}
CHIP_TINTS = {"CONFIRMED": (131, 182, 143), "REPORTED": (135, 162, 206),
              "CLAIM": (213, 161, 122), "OFFICIAL": (175, 137, 207)}
CHIP_SHORT = {"CONFIRMED": "CONF", "REPORTED": "REP",
              "CLAIM": "CLAIM", "OFFICIAL": "OFF"}
PEG_SHORT = {"TODAY": "SAT", "UPDATE": "UPD", "AHEAD": "AHEAD"}

SCENE_H_LEAD = 100
SCENE_H_MED = 64
PIN_R = 9
DOT_R = 4

LAYOUT = {
    "masthead_y": 0, "masthead_h": 74,
    "strip_y": 76, "strip_h": 74,
    "timeline_y": 152, "timeline_h": 20,
    "leads_y": 174, "lead_h": 262,
    "med_y1": 438, "med_y2": 621, "med_h": 181,
    "bottom_y": 803, "bottom_h": 160,
    "date_y": 964, "date_h": 30,
    "footer_y": 995, "footer_h": 29,
    "gaps": [2, 2, 2, 2, 2, 1, 1, 1], "gap_total": 13,
    "margin": 2, "lead_w": 336, "gutter_lead": 6,
    "med_w": 202, "gutter_med": 2.5,
    "lead_text_w": 328, "med_text_w": 194,
    "map_w": 300, "map_h": 160,
    "also_x": 310, "also_col_w": 350, "also_text_w": 350,
    "also_title_h": 19, "also_pitch": 15,
}

# Text draw-y offsets inside a card, measured with real ink boxes
# (PLAN-v2 section 15.3): line gaps >= 1.0px, block gaps >= 1.5px.
LEAD_OFF = {"kicker": 98, "head": 107, "head_pitch": 32,
            "facts": 176.5, "facts_pitch": 16, "why": 225.5,
            "divider": 244, "src": 242.5}
MED_OFF = {"kicker": 62, "head": 71, "head_pitch": 21.5,
           "facts": 116, "facts_pitch": 14.5,
           "divider": 163.5, "src": 162}
# Strip offsets relative to the strip tier (section 15.5). The
# superscript sits at +11, not +7: at +7 its ink (rows 10-19)
# collides with the strip title row ink (rows 4-13) in cells 0
# and 5; at +11 the superscript ink starts at row 14, still
# above the number ink top (row 18), so it reads as a raised ref.
STRIP_OFF = {"title": 1, "num": 6, "sup": 11, "caption": 43,
             "outlet": 56, "sep_top": 16, "sep_bot": 70}
# Scene overlay geometry (section 14-P2, scene heights from 15.6):
# badge pill top-left, number circle top-right, chip pill at the
# scene band's bottom-right. chip_dy is relative to scene bottom.
OVERLAY = {"badge_x": 4, "badge_y": 4, "badge_h": 16, "badge_r": 8,
           "num_dx": -15, "num_y": 15, "num_r": 11,
           "chip_dy": -20, "chip_h": 16, "chip_r": 8, "pad": 6}

MASTHEAD_KICKER = ("ONE DAY OF WORLD NEWS · EVERY STORY DATED SATURDAY "
                   "5 DECEMBER 2026 · TIMES IN UTC")
MASTHEAD_DATE = "SATURDAY 5 DECEMBER 2026"
DATE_SEGMENTS = [("SATURDAY ", CREAM), ("5 DECEMBER", GOLD_TXT),
                 (" 2026", CREAM)]
MASTHEAD_SUB = ("Russian strikes kill 12 · Reko Diq siege ends, "
                "8 hostages dead · Hasan executed · Gambia votes")
AUDIT_LINES = ["31 STORIES · 10 REGIONS",
               "ALL DATED SAT 5 DEC 2026",
               "27 ON 2+ SOURCES · 12 DATE-CHECKS"]
STRIP_TITLE = "SATURDAY IN NUMBERS"
STRIP_RIGHT = "EVERY FIGURE SOURCED"
ALSO_TITLE = "ALSO ON SATURDAY 5 DECEMBER"
MAP_TITLE = "WHERE IT HAPPENED · PINS 1-13"
DATE_TITLE = "DATE CHECK - left out, not 5 Dec:"
FOOTER1 = ("Every story above names its source. Compiled after Saturday "
           "5 Dec 2026 had ended everywhere on Earth. Badges show each "
           "card's key figure.")
FOOTER2 = ("Chips: CONFIRMED verified · REPORTED one outlet · CLAIM "
           "unverified · OFFICIAL official · SAT Sat 5 Dec · UPD Sat "
           "update, origin shown · AHEAD scheduled ahead")

# Six Saturday figures, each also printed on its own card:
# (value, caption, outlet, story ref shown as a superscript).
STRIP = [
    ("12", "killed in Ukraine", "Reuters 2026", 1),
    ("8", "hostages dead, Reko Diq", "AP 2026", 2),
    ("1,146,474", "Gambia voters", "Reuters/IEC 2026", 5),
    ("19:17", "UTC Hasan execution", "AP 2026", 3),
    ("26", "tunnel fire dead", "Xinhua/CCTV 2026", 6),
    ("12", "Gaza camps flooded", "Al Jazeera 2026", 12),
]

TIMELINE = [
    ("04:56", "Fujairah tanker", 7),
    ("08:00", "Gambia polls", 5),
    ("10:43", "Reko Diq reported", 2),
    ("14:53", "Ukraine update", 1),
    ("19:17", "Hasan executed", 3),
    ("23:59", "S. Sudan close", 25),
]

# 13 drawn panels. Text locked and measured to fit: headlines
# exactly 2 lines, facts at most 3 lines, sources 1 line. The
# kicker prints region + topic in the region colour; every
# panel carries a badge pill with its key figure.
PANELS = [
    {"n": 1, "region": "EUROPE", "topic": "WAR", "scene": "kaniv",
     "badge": "12 KILLED",
     "head": "12 killed as Russia hits Kaniv dam",
     "facts": "Sat: all 25 cruise missiles downed, 123 drones mostly stopped; ballistic strikes hit Kyiv and Kaniv dam, closing its river road. 12 dead.",
     "why": "Why it matters: dam road is the only river crossing.",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 2, "region": "SOUTH ASIA", "topic": "SECURITY", "scene": "rekodiq",
     "badge": "8 HOSTAGES DEAD",
     "head": "Mine siege ends: 8 hostages dead",
     "facts": "Fri night to Sat night: 8 hostages dead (3 foreign); 7 gunmen, 1 soldier dead; 1,000+ evacuated. BLF claimed; officials blame BLA-linked group.",
     "why": "Why it matters: 3 of the dead were foreign miners.",
     "src": "AP/Al Jazeera 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 3, "region": "NORTH AMERICA", "topic": "JUSTICE", "scene": "hasan",
     "badge": "1ST SINCE 1961",
     "head": "Hasan executed by firing squad",
     "facts": "Sat 13:17 CST, Fort Hood: first US military execution since 1961; first firing squad since 1945. 13 riflemen; appeal denied just before.",
     "why": "Why it matters: Hasan killed 13 soldiers here in 2009.",
     "src": "AP 2026 · TODAY 19:17 UTC", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 4, "region": "MIDDLE EAST", "topic": "GULF WAR", "scene": "riyadh",
     "badge": "INTERCEPTED",
     "head": "Riyadh missile intercepted",
     "facts": "Early Sat: Houthi missile toward Riyadh destroyed; pier hit, none hurt. Coalition vowed response.",
     "why": "",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 5, "region": "AFRICA", "topic": "ELECTION", "scene": "gambia",
     "badge": "MARBLE VOTE",
     "head": "Gambia votes with marbles",
     "facts": "Sat: 1,146,474 voters pick from 7 candidates; Barrow seeks 3rd term. Votes: marbles in drums.",
     "why": "",
     "src": "Reuters/IEC 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 6, "region": "EAST ASIA", "topic": "DISASTER", "scene": "tunnel",
     "badge": "26 DEAD",
     "head": "Tunnel fire toll reaches 26",
     "facts": "Fri 23:50: truck fire trapped 58 vehicles. Sat toll: 26 dead, 10 in hospital, 5 detained.",
     "why": "",
     "src": "Xinhua/CCTV 2026 · UPDATE Fri", "chip": "CONFIRMED", "peg": "UPDATE"},
    {"n": 7, "region": "MIDDLE EAST", "topic": "SHIPPING", "scene": "tanker",
     "badge": "33 SAFE",
     "head": "Tanker ablaze off Fujairah",
     "facts": "Sat 04:56 UTC: Desh Viraat hit; fire out, 33 crew safe. 3rd Sat incident unknown; Fri: 3 hurt.",
     "why": "",
     "src": "UKMTO/Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 8, "region": "SOUTHEAST ASIA", "topic": "SEA", "scene": "watercannon",
     "badge": "80 YARDS",
     "head": "Water cannon fired at Philippine vessel",
     "facts": "Sat: CCG-4304 sprayed Teresa Magbanua; none hurt. Manila: unlawful. Beijing: warned.",
     "why": "",
     "src": "Reuters/PNA 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 9, "region": "SOUTH AMERICA", "topic": "POLITICS", "scene": "machado",
     "badge": "LEADER UNHURT",
     "head": "Stones thrown at Machado convoy",
     "facts": "Sat: stones, bottles hit Machado convoy; none hurt. First public threat since October return.",
     "why": "",
     "src": "Reuters 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 10, "region": "EUROPE", "topic": "WAR", "scene": "mi6",
     "badge": "UK ESTIMATE",
     "head": "MI6: 600,000 Russian dead",
     "facts": "Sat, Doha: MI6: Russian deaths over 600,000, casualties over 1.6m. UK estimate, unverified.",
     "why": "",
     "src": "AP 2026 · TODAY", "chip": "OFFICIAL", "peg": "TODAY"},
    {"n": 11, "region": "EUROPE", "topic": "FOOTBALL", "scene": "chelsea",
     "badge": "3-0",
     "head": "Chelsea 3-0 Liverpool; City held",
     "facts": "Sat: Chelsea 3-0 vs 10-man Liverpool; City held 1-1; Man Utd 3-1 Coventry; Villa 3-3 Palace.",
     "why": "",
     "src": "AP 2026 · TODAY", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 12, "region": "MIDDLE EAST", "topic": "HUMANITARIAN", "scene": "gaza",
     "badge": "12 CAMPS",
     "head": "Floods hit 12 Gaza camps",
     "facts": "Sat: floods hit 12 camps, 4,000+ affected; aid urged. WHO Fri: 570 meningitis suspects in total.",
     "why": "",
     "src": "Al Jazeera/WHO 2026 · UPDATE", "chip": "REPORTED", "peg": "UPDATE"},
    {"n": 13, "region": "CARIBBEAN", "topic": "ENVIRONMENT", "scene": "turtles",
     "badge": "150 LITRES",
     "head": "Cuba's turtles left unguarded",
     "facts": "Sat report: patrol boats fuel-less; 150 litres in Oct for 5,630 km of coast; no nets seized this year.",
     "why": "",
     "src": "Reuters 2026 · TODAY", "chip": "REPORTED", "peg": "TODAY"},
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
     "head": "Havana leaflets, pilot named", "outlet": "AFP",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Fri"},
    {"n": 23, "code": "EUR", "region": "EUROPE", "scene": "sarov",
     "head": "Sarov blast, Ukraine denies", "outlet": "AP/AJP",
     "chip": "REPORTED", "peg": "UPDATE", "suffix": "Thu"},
    {"n": 24, "code": "GLO", "region": "GLOBAL", "scene": "chess",
     "head": "Nakamura wins Brawl, 203", "outlet": "Chess.com",
     "chip": "CONFIRMED", "peg": "TODAY", "suffix": ""},
    {"n": 25, "code": "AFR", "region": "AFRICA", "scene": "ssudan",
     "head": "S. Sudan rolls close 23:59", "outlet": "NEC",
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


def also_peg(a):
    """Chip+peg text printed after the ALSO headline, e.g. REP UPD Fri."""
    peg = PEG_SHORT[a["peg"]]
    if a["suffix"]:
        peg = peg + " " + a["suffix"]
    return f"{CHIP_SHORT[a['chip']]} {peg}"


def also_line(a):
    return (f"{a['n']} {a['code']} {a['head']} · {a['outlet']} · "
            f"{also_peg(a)}")


# 12 stories deliberately left out: not Saturday 5 Dec 2026.
DATE_ITEMS = [
    "Bolton Fri",
    "Holiday pardon Wed",
    "Tunisia boat Fri",
    "Tuam Fri",
    "Gukesh G9 Fri",
    "Siegel Fri",
    "Brazil GDP Wed",
    "Mercosur Thu-Fri",
    "FAA Nov",
    "CELAC Fri",
    "Modi visit Fri",
    "Papua 1 Dec",
]

# Map pins on the 300x160 map: story -> (pin x, pin y, geo x, geo y).
# Solver-verified: numbered centres >= 18px apart, all points
# >= 8px, offsets <= 11.8px; a leader dot marks the true point
# wherever the Euclidean offset exceeds 4px.
PINS = {
    1: (176, 30, 175.5, 30.1), 2: (212, 53, 201.5, 54.4),
    3: (68, 52, 68.5, 52.0), 4: (182, 65, 188.9, 59.7),
    5: (136, 73, 136.2, 72.9), 6: (250, 54, 250.2, 56.5),
    7: (200, 67, 196.9, 59.1), 8: (249, 72, 248.8, 68.1),
    9: (93, 78, 92.3, 78.2), 10: (194, 50, 192.9, 58.9),
    11: (148, 28, 149.9, 27.9), 12: (176, 48, 178.6, 51.7),
    13: (78, 68, 80.7, 61.7), 14: (197, 58, 197.1, 57.5),
    15: (208, 64, 197.5, 58.7), 16: (155, 32, 153.6, 28.6),
    17: (161, 26, 159.7, 27.1), 18: (295, 137, 296.4, 137.4),
    19: (87, 35, 86.9, 35.1), 20: (237, 47, 236.7, 47.4),
    21: (80, 43, 85.8, 42.8), 22: (82, 61, 81.3, 61.5),
    23: (186, 24, 186.1, 23.8), 24: (125, 59, 125.0, 59.3),
    25: (176, 83, 176.3, 83.1), 26: (239, 76, 238.9, 76.1),
    27: (88, 43, 85.8, 42.8), 28: (217, 81, 216.6, 80.7),
    29: (276, 129, 276.0, 129.1), 30: (154, 22, 153.6, 27.1),
    31: (86, 51, 85.8, 42.8),
}


def pin_color(n):
    """Region colour of story n's map pin or dot."""
    for p in PANELS:
        if p["n"] == n:
            return REGION_COLORS[p["region"]]
    for a in ALSO:
        if a["n"] == n:
            return REGION_COLORS[a["region"]]
    raise KeyError(n)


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
    smoke(d, x + w * 0.44, y + h * 0.20, h * 0.22)
    # missile silhouette clear of the badge pill, drone clear of
    # the number circle
    poly(d, [(x + w * 0.402, y + h * 0.09), (x + w * 0.512, y + h * 0.05),
             (x + w * 0.521, y + h * 0.11), (x + w * 0.411, y + h * 0.15)], INK)
    circ(d, x + w * 0.881, y + h * 0.12, h * 0.06, INK)
    thick(d, [(x + w * 0.83, y + h * 0.12), (x + w * 0.93, y + h * 0.12)], INK, 3)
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
    circ(d, x + w * 0.881, y + h * 0.15, h * 0.11, GOLD)  # low sun
    # tents and a drill tower at 65% of band height
    for i, fx in enumerate((0.06, 0.20)):
        tx = x + w * fx
        poly(d, [(tx, gy), (tx + w * 0.06, gy - h * 0.30), (tx + w * 0.12, gy)],
             (240, 236, 220) if i == 0 else (220, 214, 196))
    tx = x + w * 0.42
    poly(d, [(tx, gy), (tx + w * 0.05, gy - h * 0.65), (tx + w * 0.10, gy)], INK)
    thick(d, [(tx + w * 0.02, gy - h * 0.36), (tx + w * 0.08, gy - h * 0.36)], INK, 3)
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
    # base building silhouette behind the riflemen, with a roof
    # band and chunky windows so it reads as a base block
    rect(d, x + w * 0.64, y + h * 0.36, w * 0.34, h * 0.46, (180, 190, 205))
    rect(d, x + w * 0.63, y + h * 0.32, w * 0.36, h * 0.05, (140, 152, 172))
    # flag at half mast: tall pole clear of the badge pill, flag
    # 55x22px hung well below the pole top so half-mast reads
    fx = x + w * 0.387
    rect(d, fx, y + h * 0.06, w * 0.015, h * 0.76, INK)
    circ(d, fx + w * 0.0075, y + h * 0.055, h * 0.035, GOLD)
    rect(d, fx + w * 0.015, y + h * 0.30, w * 0.164, h * 0.22, RED)
    rect(d, fx + w * 0.015, y + h * 0.30, w * 0.065, h * 0.11, NAVY)
    # empty chair and execution post, chunky dark brown
    brown = (86, 58, 36)
    cx = x + w * 0.592
    rect(d, cx, gy - h * 0.38, w * 0.016, h * 0.38, brown)  # chair back
    rect(d, cx, gy - h * 0.20, w * 0.065, h * 0.05, brown)  # seat 22px
    rect(d, cx + w * 0.049, gy - h * 0.15, w * 0.016, h * 0.15, brown)
    rect(d, x + w * 0.690, gy - h * 0.42, w * 0.018, h * 0.42, brown)
    rect(d, x + w * 0.682, gy - h * 0.42, w * 0.036, h * 0.05, brown)
    # line of seven riflemen: dark silhouettes 38px tall with
    # 4px gaps so each man stays separate; each rifle barrel
    # protrudes up-left past the silhouette toward the chair,
    # visible against the pale building. Bodies and rifles stay
    # above the chip pill, only feet pass behind it
    for i in range(7):
        px = x + w * (0.738 + i * 0.0387)
        rect(d, px - w * 0.014, gy - h * 0.14, w * 0.011, h * 0.14, INK)
        rect(d, px + w * 0.003, gy - h * 0.14, w * 0.011, h * 0.14, INK)
        rect(d, px - w * 0.0135, gy - h * 0.30, w * 0.027, h * 0.17, INK)
        circ(d, px, gy - h * 0.335, h * 0.045, INK)
        thick(d, [(px + w * 0.006, gy - h * 0.21),
                  (px - w * 0.027, gy - h * 0.37)], INK, 4)


def scene_riyadh(d, x, y, w, h):
    rect(d, x, y, w, h, NAVY)
    # triangular tower with a sphere near the top
    poly(d, [(x + w * 0.421, y + h), (x + w * 0.520, y + h * 0.074),
             (x + w * 0.619, y + h)], (210, 218, 230))
    circ(d, x + w * 0.520, y + h * 0.315, h * 0.09, GOLD)
    # missile trail stopped by an intercept burst
    thick(d, [(x + w * 0.04, y + h * 0.89), (x + w * 0.302, y + h * 0.556)], (240, 200, 120), 4)
    bx, by = x + w * 0.302, y + h * 0.556
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-0.7, -0.7), (0.7, 0.7)):
        thick(d, [(bx, by), (bx + dx * h * 0.19, by + dy * h * 0.19)], GOLD, 3)
    circ(d, bx, by, h * 0.08, CARD)
    # city blocks
    for i, fx in enumerate((0.04, 0.14, 0.24)):
        top = 0.62 + i * 0.06
        rect(d, x + w * fx, y + h * top, w * 0.07, h * (1 - top), (40, 56, 84))


def scene_gambia(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, (214, 196, 160), 0.84)
    # big candidate drum with a marble dropping in
    dx = x + w * 0.401
    d.rounded_rectangle([dx, y + h * 0.39, dx + w * 0.257, gy], radius=4, fill=GREEN)
    rect(d, dx + w * 0.06, y + h * 0.39, w * 0.14, h * 0.07, INK)
    circ(d, x + w * 0.530, y + h * 0.167, h * 0.09, GOLD, outline=INK, width=2)
    thick(d, [(x + w * 0.530, y + h * 0.02), (x + w * 0.530, y + h * 0.08)], INK, 3)
    # queue of voters
    for i in range(3):
        person(d, x + w * (0.08 + i * 0.07), gy, h * 0.42, INK)
    # flag stripes, clear of the number circle
    fx = x + w * 0.718
    rect(d, fx, y + h * 0.11, w * 0.012, h * 0.73, INK)
    for i, c in enumerate((RED, NAVY, GREEN)):
        rect(d, fx + w * 0.012, y + h * (0.11 + i * 0.095), w * 0.129, h * 0.085, c)


def scene_tunnel(d, x, y, w, h):
    rect(d, x, y, w, h, (120, 130, 140))
    gy = y + h * 0.86
    rect(d, x, gy, w, h * 0.14, (70, 74, 82))
    # tunnel mouth
    tx = x + w * 0.302
    d.pieslice([tx, y + h * 0.06, tx + w * 0.396, y + h * 0.86], 180, 360, fill=(30, 30, 38))
    rect(d, tx, y + h * 0.46, w * 0.396, h * 0.40, (30, 30, 38))
    # burning truck inside, smoke pouring out
    rect(d, tx + w * 0.10, gy - h * 0.24, w * 0.18, h * 0.18, (200, 200, 205))
    flame(d, tx + w * 0.19, gy - h * 0.22, h * 0.30)
    smoke(d, tx + w * 0.20, y + h * 0.22, h * 0.22)
    # queued cars on the left; road markings only on the right,
    # where the chip pill sits
    for i, fx in enumerate((0.030, 0.168)):
        rect(d, x + w * fx, gy - h * 0.14, w * 0.119, h * 0.11, BLUE if i == 0 else RED)
        circ(d, x + w * fx + w * 0.03, gy - h * 0.02, h * 0.04, INK)
        circ(d, x + w * fx + w * 0.09, gy - h * 0.02, h * 0.04, INK)
    for i in range(3):
        rect(d, x + w * (0.74 + i * 0.08), gy + h * 0.05, w * 0.04, h * 0.04, CARD)


def scene_tanker(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.66
    rect(d, x, wy, w, h * 0.34, SEA)
    # big tanker, fire at the stern
    rect(d, x + w * 0.079, wy - h * 0.26, w * 0.619, h * 0.26, (60, 66, 78))
    rect(d, x + w * 0.198, wy - h * 0.44, w * 0.119, h * 0.18, CARD)
    rect(d, x + w * 0.30, wy - h * 0.34, w * 0.30, h * 0.08, (90, 98, 112))
    flame(d, x + w * 0.658, wy - h * 0.24, h * 0.34)
    smoke(d, x + w * 0.698, y + h * 0.185, h * 0.24)
    # lifeboat on the left, coast on the right
    poly(d, [(x + w * 0.040, wy + h * 0.10), (x + w * 0.198, wy + h * 0.10),
             (x + w * 0.170, wy + h * 0.20), (x + w * 0.070, wy + h * 0.20)], ORANGE)
    poly(d, [(x + w * 0.90, wy), (x + w, wy - h * 0.18), (x + w, wy)], SAND)


def scene_watercannon(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.70
    rect(d, x, wy, w, h * 0.30, SEA)
    # white coast-guard ship left, grey ship right
    rect(d, x + w * 0.04, wy - h * 0.24, w * 0.30, h * 0.24, CARD)
    rect(d, x + w * 0.10, wy - h * 0.40, w * 0.12, h * 0.16, CARD)
    rect(d, x + w * 0.639, wy - h * 0.24, w * 0.302, h * 0.24, (120, 128, 140))
    rect(d, x + w * 0.743, wy - h * 0.40, w * 0.119, h * 0.16, (120, 128, 140))
    # big water arc between them, starting clear of the badge
    pts = []
    for i in range(9):
        t = i / 8
        px = x + w * (0.376 + 0.302 * t)
        py = wy - h * 0.36 - h * 0.30 * (1 - (2 * t - 1) ** 2)
        pts.append((px, py))
    thick(d, pts, (90, 170, 230), 5)
    circ(d, x + w * 0.678, wy - h * 0.34, h * 0.10, (90, 170, 230))


def scene_machado(d, x, y, w, h):
    gy = sky_ground(d, x, y, w, h, SKY, (170, 170, 175), 0.84)
    # church tower behind, clear of the number circle
    tx = x + w * 0.762
    rect(d, tx, y + h * 0.18, w * 0.089, h * 0.66, (236, 226, 205))
    poly(d, [(tx - w * 0.01, y + h * 0.18), (tx + w * 0.045, y + h * 0.04),
             (tx + w * 0.10, y + h * 0.18)], RED)
    # convoy of SUVs
    for i, fx in enumerate((0.059, 0.342)):
        rect(d, x + w * fx, gy - h * 0.26, w * 0.218, h * 0.20, (40, 44, 56))
        rect(d, x + w * fx + w * 0.05, gy - h * 0.38, w * 0.12, h * 0.12, (40, 44, 56))
        circ(d, x + w * fx + w * 0.05, gy - h * 0.04, h * 0.055, INK)
        circ(d, x + w * fx + w * 0.17, gy - h * 0.04, h * 0.055, INK)
    # three big stones in the air, person ducking between SUVs
    for fx, fy in ((0.342, 0.519), (0.480, 0.481), (0.599, 0.593)):
        circ(d, x + w * fx, y + h * fy, h * 0.08, (100, 100, 105))
    person(d, x + w * 0.297, gy, h * 0.30, RED)


def scene_mi6(d, x, y, w, h):
    rect(d, x, y, w, h, (226, 232, 240))
    # big briefing screen: gold Ukraine map and the 600k figure
    rect(d, x + w * 0.059, y + h * 0.407, w * 0.436, h * 0.519, NAVY)
    poly(d, [(x + w * 0.089, y + h * 0.60), (x + w * 0.15, y + h * 0.52),
             (x + w * 0.22, y + h * 0.56), (x + w * 0.257, y + h * 0.70),
             (x + w * 0.17, y + h * 0.80), (x + w * 0.089, y + h * 0.75)], GOLD_TXT)
    d.text((x + w * 0.277, y + h * 0.556), "600k",
           font=font(SANS_B, 16), fill=GOLD_TXT)
    # five big helmets fading out to the right
    for i, shade in enumerate((60, 105, 150, 195, 220)):
        hx = x + w * (0.584 + i * 0.077)
        d.pieslice([hx, y + h * 0.407, hx + w * 0.09, y + h * 0.630], 180, 360,
                   fill=(shade, shade, min(255, shade + 15)))
        rect(d, hx, y + h * 0.60, w * 0.09, h * 0.05,
             (shade, shade, min(255, shade + 15)))


def scene_chelsea(d, x, y, w, h):
    rect(d, x, y, w, h, GREEN)
    rect(d, x, y + h * 0.78, w, h * 0.22, (38, 105, 64))
    # goal and ball
    gx = x + w * 0.644
    rect(d, gx, y + h * 0.222, w * 0.223, h * 0.482, CARD)
    rect(d, gx + w * 0.02, y + h * 0.26, w * 0.18, h * 0.42, GREEN)
    circ(d, x + w * 0.757, y + h * 0.444, h * 0.09, CARD, outline=INK, width=2)
    # blue player striking
    person(d, x + w * 0.302, y + h * 0.87, h * 0.556, (24, 60, 160))
    thick(d, [(x + w * 0.32, y + h * 0.62), (x + w * 0.46, y + h * 0.52)], (24, 60, 160), 4)
    # scoreboard below the badge pill
    rect(d, x + w * 0.040, y + h * 0.444, w * 0.302, h * 0.334, INK)
    d.text((x + w * 0.069, y + h * 0.50), "3-0", font=font(SANS_B, 16), fill=GOLD_TXT)
    # red card
    rect(d, x + w * 0.520, y + h * 0.111, w * 0.05, h * 0.20, RED)


def scene_gaza(d, x, y, w, h):
    rect(d, x, y, w, h, (200, 208, 216))
    wy = y + h * 0.58
    rect(d, x, wy, w, h * 0.42, (140, 108, 72))  # flood water
    # row of tents standing in the water, peaks below the badge
    for i in range(3):
        tx = x + w * (0.05 + i * 0.24)
        poly(d, [(tx, wy + h * 0.06), (tx + w * 0.10, y + h * 0.37),
                 (tx + w * 0.20, wy + h * 0.06)], (240, 236, 224))
    # family lifting a mattress clear, left of the number circle
    rect(d, x + w * 0.708, y + h * 0.315, w * 0.158, h * 0.11, BLUE)
    person(d, x + w * 0.733, wy + h * 0.16, h * 0.36, INK)
    person(d, x + w * 0.832, wy + h * 0.16, h * 0.36, RED)


def scene_turtles(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + h * 0.55
    rect(d, x, wy, w, h * 0.45, SEA)
    # patrol boat stuck at the dock, empty cans beside it
    rect(d, x + w * 0.040, wy - h * 0.06, w * 0.302, h * 0.08, (110, 84, 60))
    poly(d, [(x + w * 0.08, wy - h * 0.06), (x + w * 0.30, wy - h * 0.06),
             (x + w * 0.26, wy + h * 0.08), (x + w * 0.12, wy + h * 0.08)], (70, 96, 120))
    for i in range(2):
        rect(d, x + w * (0.381 + i * 0.04), y + h * 0.389, w * 0.035, h * 0.167, GOLD)
    # big green turtle swimming away, body clear of the chip pill
    tx, ty = x + w * 0.579, y + h * 0.519
    d.ellipse([tx - w * 0.109, ty - h * 0.11, tx + w * 0.109, ty + h * 0.11], fill=GREEN)
    circ(d, tx + w * 0.129, ty, h * 0.07, GREEN)
    poly(d, [(tx - w * 0.05, ty + h * 0.09), (tx - w * 0.12, ty + h * 0.15),
             (tx + w * 0.02, ty + h * 0.12)], GREEN)
    poly(d, [(tx + w * 0.05, ty + h * 0.09), (tx + w * 0.12, ty + h * 0.15),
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
    d.text((12, 0), MASTHEAD_KICKER, font=font(SANS_SB, FS["kicker"]),
           fill=CREAM)
    # Date in three segments: cream, gold day-month, cream year.
    seg_f = font(SERIF_B, FS["date"])
    sx = 12
    for seg, color in DATE_SEGMENTS:
        d.text((sx, 8), seg, font=seg_f, fill=color)
        sx += d.textlength(seg, font=seg_f)
    d.text((12, 53), MASTHEAD_SUB, font=font(SANS, FS["sub"]), fill=SUBC)
    # Audit box: gold rule, 16px headline line, two 12px lines.
    d.rectangle([728, 16, 1012, 72], outline=GOLD_TXT, width=1)
    d.text((736, 19), AUDIT_LINES[0], font=font(SANS_B, FS["audit1"]),
           fill=CREAM)
    d.text((736, 42), AUDIT_LINES[1], font=font(SANS_SB, FS["audit"]),
           fill=GOLD_TXT)
    d.text((736, 56), AUDIT_LINES[2], font=font(SANS_SB, FS["audit"]),
           fill=CREAM)


def draw_strip(d):
    L = LAYOUT
    y = L["strip_y"]
    S = STRIP_OFF
    rect(d, 0, y, W, L["strip_h"], CARD)
    rect(d, 0, y, W, 2, RED)
    rect(d, 0, y + L["strip_h"] - 2, W, 2, RED)
    d.text((12, y + S["title"]), STRIP_TITLE,
           font=font(SANS_B, FS["strip_title"]), fill=INK)
    rf = font(SANS_SB, FS["strip_title"])
    d.text((1012 - d.textlength(STRIP_RIGHT, font=rf), y + S["title"]),
           STRIP_RIGHT, font=rf, fill=INK)
    cell = W / 6
    nf = font(SANS_B, FS["strip_num"])
    sf = font(SANS_B, FS["strip_label"])
    lf = font(SANS, FS["strip_label"])
    for i, (value, caption, outlet, ref) in enumerate(STRIP):
        cx = i * cell
        if i:
            thick(d, [(cx, y + S["sep_top"]), (cx, y + S["sep_bot"])], BORDER, 1)
        # Number plus superscript ref, centred as one group.
        vw = d.textlength(value, font=nf)
        sw = d.textlength(str(ref), font=sf)
        gx = cx + (cell - (vw + 2 + sw)) / 2
        d.text((gx, y + S["num"]), value, font=nf, fill=INK)
        d.text((gx + vw + 2, y + S["sup"]), str(ref), font=sf, fill=RED)
        for text, off, color in ((caption, S["caption"], INK),
                                 (outlet, S["outlet"], (72, 72, 84))):
            lw = d.textlength(text, font=lf)
            d.text((cx + (cell - lw) / 2, y + off), text, font=lf, fill=color)


def draw_timeline(d):
    L = LAYOUT
    y = L["timeline_y"]
    tf = font(SANS_SB, FS["timeline"])
    d.text((12, y), "UTC", font=font(SANS_B, FS["timeline"]), fill=RED)
    label = " · ".join(f"{t} {name} ({n})" for t, name, n in TIMELINE)
    d.text((48, y), label, font=tf, fill=INK)
    ly = y + 17
    thick(d, [(48, ly), (1012, ly)], GREY, 2)
    for t, _name, _n in TIMELINE:
        hh, mm = int(t[:2]), int(t[3:])
        tx = 48 + (hh * 60 + mm) / 1440 * (1012 - 48)
        circ(d, tx, ly, 2, RED)


def draw_overlay(d, p, x, y, w, sh):
    """Badge pill, number circle and chip pill over the scene."""
    O = OVERLAY
    region_c = REGION_COLORS[p["region"]]
    bf = font(SANS_B, FS["badge"])
    bw = d.textlength(p["badge"], font=bf) + 2 * O["pad"]
    bx, by = x + O["badge_x"], y + O["badge_y"]
    d.rounded_rectangle([bx, by, bx + bw, by + O["badge_h"]],
                        radius=O["badge_r"], fill=region_c)
    d.text((bx + O["pad"], by + 1), p["badge"], font=bf, fill=CARD)
    cx, cy = x + w + O["num_dx"], y + O["num_y"]
    circ(d, cx, cy, O["num_r"], region_c, outline=CARD, width=2)
    nf = font(SANS_B, FS["pin"])
    d.text((cx - d.textlength(str(p["n"]), font=nf) / 2, cy - 7),
           str(p["n"]), font=nf, fill=CARD)
    cf = font(SANS_B, FS["chip"])
    cw = d.textlength(p["chip"], font=cf) + 2 * O["pad"]
    x1 = x + w - 4
    cy0 = y + sh + O["chip_dy"]
    d.rounded_rectangle([x1 - cw, cy0, x1, cy0 + O["chip_h"]],
                        radius=O["chip_r"], fill=CHIP_COLORS[p["chip"]],
                        outline=CARD, width=1)
    d.text((x1 - cw + O["pad"], cy0 + 1), p["chip"], font=cf, fill=CARD)


def draw_panel(d, p, x, y, w, h, lead):
    rect(d, x, y, w, h, CARD)
    sh = SCENE_H_LEAD if lead else SCENE_H_MED
    SCENES[p["scene"]](d, x, y, w, sh)
    draw_overlay(d, p, x, y, w, sh)
    O = LEAD_OFF if lead else MED_OFF
    text_w = LAYOUT["lead_text_w"] if lead else LAYOUT["med_text_w"]
    tx = x + 4
    region_c = REGION_COLORS[p["region"]]
    kicker = p["region"] + " · " + p["topic"]
    d.text((tx, y + O["kicker"]), kicker,
           font=font(SANS_B, FS["label"]), fill=region_c)
    hf = font(SERIF_B, FS["lead_head"] if lead else FS["med_head"])
    for i, ln in enumerate(wrap(d, p["head"], hf, text_w)):
        d.text((tx, y + O["head"] + i * O["head_pitch"]), ln, font=hf, fill=INK)
    ff = font(SANS, FS["lead_facts"] if lead else FS["med_facts"])
    for i, ln in enumerate(wrap(d, p["facts"], ff, text_w)):
        d.text((tx, y + O["facts"] + i * O["facts_pitch"]), ln, font=ff, fill=INK)
    if lead and p["why"]:
        # Region bar at the left of the WHY line, text indented.
        rect(d, tx, y + O["why"] + 4, 3, 13, region_c)
        d.text((tx + 6, y + O["why"]), p["why"],
               font=font(SANS_I, FS["why"]), fill=(70, 72, 84))
    thick(d, [(tx, y + O["divider"]), (x + w - 4, y + O["divider"])], BORDER, 1)
    d.text((tx, y + O["src"]), p["src"],
           font=font(SANS_SB, FS["src"]), fill=INK)
    d.rectangle([x, y, x + w, y + h], outline=BORDER, width=1)


# Continents on the 300x160 equirectangular map, verified so
# every story's true point sits on its expected land, sea or
# shore (PLAN-v2 section 14-P4).
LAND = [
    [(6, 20), (26, 10), (52, 12), (70, 20), (84, 26), (92, 34), (90, 44),
     (82, 52), (76, 60), (80, 66), (72, 68), (62, 62), (52, 60), (44, 58),
     (34, 50), (24, 46), (14, 38), (8, 30)],
    [(116, 3), (132, 2), (136, 10), (128, 18), (118, 14)],
    [(44, 58), (56, 58), (62, 66), (54, 70), (46, 64)],
    [(64, 82), (80, 74), (94, 76), (98, 88), (94, 102), (86, 122),
     (78, 140), (70, 120), (64, 98)],
    [(129, 63), (146, 54), (164, 58), (172, 66), (179, 71), (180, 80),
     (174, 92), (166, 102), (156, 120), (146, 102), (134, 84), (130, 72)],
    [(168, 104), (174, 106), (172, 118), (167, 114)],
    [(150, 24), (156, 19), (172, 25), (168, 37), (152, 41), (148, 34)],
    [(136, 36), (146, 34), (148, 42), (138, 43)],
    [(170, 23), (208, 15), (246, 19), (266, 32), (262, 46), (254, 58),
     (240, 62), (226, 70), (214, 62), (202, 58), (199, 51), (188, 55),
     (180, 50), (182, 42), (174, 33)],
    [(184, 50), (192, 51), (195, 60), (196, 66), (186, 60)],
    [(203, 56), (217, 56), (211, 76), (205, 66)],
    [(230, 70), (244, 68), (252, 80), (238, 88), (230, 80)],
    [(246, 100), (270, 96), (281, 108), (278, 124), (272, 132),
     (258, 126), (250, 118)],
]
# Island blocks (x, y, w, h) in land colour: Britain, Ireland,
# Japan, Indonesia, New Zealand, Cuba, Sri Lanka.
ISLANDS = [(144, 20, 6, 8), (139, 23, 3, 4),
           (257, 37, 3, 3), (261, 33, 3, 3), (265, 29, 3, 3),
           (231, 87, 4, 3), (241, 91, 4, 3), (251, 89, 4, 3),
           (292, 128, 7, 11), (287, 137, 6, 6),
           (80, 60, 4, 3), (84, 61, 4, 3), (214, 78, 5, 5)]


def draw_map(d, x, y):
    L = LAYOUT
    rect(d, x, y, L["map_w"], L["map_h"], MAP_SEA)
    for pts in LAND:
        poly(d, [(x + px, y + py) for px, py in pts], LAND_C)
        d.polygon([(x + px, y + py) for px, py in pts],
                  outline=LAND_EDGE, width=1)
    for ix, iy, iw, ih in ISLANDS:
        rect(d, x + ix, y + iy, iw, ih, LAND_C)
    for n, (px, py, gx, gy) in PINS.items():
        if math.hypot(px - gx, py - gy) > 4:
            thick(d, [(x + gx, y + gy), (x + px, y + py)], GREY, 1)
            circ(d, x + gx, y + gy, 1.8, INK)
        if n <= 13:
            circ(d, x + px, y + py, PIN_R, pin_color(n),
                 outline=CARD, width=2)
            f = font(SANS_B, FS["pin"])
            tw = d.textlength(str(n), font=f)
            d.text((x + px - tw / 2, y + py - 7), str(n), font=f, fill=CARD)
        else:
            circ(d, x + px, y + py, DOT_R, pin_color(n),
                 outline=CREAM, width=1)
    rect(d, x, y + 144, L["map_w"], 16, NAVY)
    d.text((x + 6, y + 146), MAP_TITLE,
           font=font(SANS_B, FS["map_title"]), fill=CREAM)
    rf = font(SANS_SB, FS["map_title"])
    right = "dots = 14-31"
    d.text((x + 294 - d.textlength(right, font=rf), y + 146), right,
           font=rf, fill=CREAM)


def draw_also(d, x, y):
    L = LAYOUT
    rect(d, x, y, 712, L["bottom_h"], ALSO_BG)
    d.text((x, y + 2), ALSO_TITLE,
           font=font(SANS_B, FS["also_title"]), fill=GOLD_TXT)
    rf = font(SANS_SB, FS["also_title"])
    right = "18 MORE · ALL SOURCED"
    d.text((1022 - d.textlength(right, font=rf), y + 2), right,
           font=rf, fill=CREAM)
    rect(d, x, y + 17, 712, 2, GOLD_TXT)
    nf = font(SANS_B, FS["also"])
    hf = font(SANS, FS["also"])
    cols = [ALSO[:9], ALSO[9:]]
    for ci, col in enumerate(cols):
        cx = x + ci * 362
        for ri, a in enumerate(col):
            ry = y + L["also_title_h"] + ri * L["also_pitch"]
            d.text((cx, ry), str(a["n"]), font=nf, fill=GOLD_TXT)
            d.text((cx + 17, ry), a["code"], font=nf,
                   fill=REGION_TINTS[a["region"]])
            d.text((cx + 48, ry), a["head"], font=hf, fill=CREAM)
            head_w = d.textlength(a["head"], font=hf)
            dot_x = cx + 48 + head_w + 10
            circ(d, dot_x, ry + 7, 3, CHIP_TINTS[a["chip"]])
            d.text((dot_x + 6, ry), also_peg(a), font=hf, fill=PEG_DIM)
            ow = d.textlength(a["outlet"], font=hf)
            d.text((cx + 350 - ow, ry), a["outlet"], font=hf, fill=CREAM)
        for sep_y in (61, 106):
            thick(d, [(cx, y + sep_y), (cx + 350, y + sep_y)], ALSO_SEP, 1)


def wrap_date_check(d, width):
    """Wrap the DATE CHECK line mixing Bold title + SemiBold items.

    Returns lines as lists of (word, font) so the drawing keeps
    the title bold while items stay semibold, measured as drawn.
    """
    bold = font(SANS_B, FS["date_check"])
    semi = font(SANS_SB, FS["date_check"])
    words = [(w, bold) for w in DATE_TITLE.split()]
    words += [(w, semi) for w in " · ".join(DATE_ITEMS).split()]
    lines, cur, cur_w = [], [], 0
    space_w = d.textlength(" ", font=semi)
    for word, fnt in words:
        ww = d.textlength(word, font=fnt)
        add = ww if not cur else cur_w + space_w + ww
        if cur and add > width:
            lines.append(cur)
            cur, cur_w = [(word, fnt)], ww
        else:
            cur.append((word, fnt))
            cur_w = add
    if cur:
        lines.append(cur)
    return lines


def draw_date_check(d):
    L = LAYOUT
    y = L["date_y"]
    rect(d, 0, y, W, L["date_h"], RED)
    semi = font(SANS_SB, FS["date_check"])
    space_w = d.textlength(" ", font=semi)
    for i, line in enumerate(wrap_date_check(d, 1000)):
        cx = 12
        for word, fnt in line:
            d.text((cx, y + i * 13.5), word, font=fnt, fill=DATE_TITLE_COLOR)
            cx += d.textlength(word, font=fnt) + space_w


def draw_footer(d):
    L = LAYOUT
    y = L["footer_y"]
    d.text((12, y), FOOTER1, font=font(SANS, FS["footer"]), fill=INK)
    d.text((12, y + 12.5), FOOTER2, font=font(SANS, FS["footer"]),
           fill=(72, 72, 84))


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
