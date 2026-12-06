#!/usr/bin/env python3
"""Renderer for the news-image-20261205 entry (v3).

Draws one 1024x1024 front page summing up Saturday 5 December
2026: navy masthead with a three-line audit box, six Saturday
numbers at 32px with superscript story refs, a five-marker UTC
timeline at 13px, 3 lead panels (99px scene bands, 38.4% of
card height) and 10 medium panels (60px bands, 31.9%), each
with exactly one region badge pill plus a numbered circle on
the scene and its status segment on the source line, 8px text
padding, 21px medium headlines and 13px body text at 7:1
contrast or better, a world map with region-coloured pins
beside a navy ALSO panel of 18 further stories, a red DATE
CHECK bar naming 13 stories left out on purpose, and a
sources/legend footer. The grid is purely Saturday events:
Hadjar's first F1 pole at Abu Dhabi (AP + Formula1.com) holds
panel 6, and the Friday Fujian tunnel fire sits in DATE CHECK.
Reko Diq carries the final Saturday-night result (8 hostages
dead, 1,000+ evacuated), verified against AP and Al Jazeera.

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
BODY_MIN = 13
FS = {
    "date": 44, "sub": 13, "audit": 12, "audit1": 16, "kicker": 12,
    "strip_title": 12, "strip_num": 32, "strip_label": 12,
    "timeline": 13,
    "lead_head": 30, "lead_facts": 14, "why": 13,
    "med_head": 21, "med_facts": 13,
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
WHY_COLOR = (38, 38, 56)       # lead WHY text on white, 14.82:1
SRC_DIM = (51, 51, 68)         # strip outlets + footer line 2, 12.37:1
ALSO_BG = NAVY
ALSO_SEP = (53, 64, 81)
DATE_TITLE_COLOR = CREAM       # gold on red fails contrast; cream only
MAP_SEA = (210, 226, 238)
LAND_C = (196, 214, 178)
LAND_EDGE = (120, 146, 110)

# One hue per region, shared by kicker text, badge pill, number
# circle and map pin; tints are the same hues lightened for the
# navy ALSO panel. v3 darkens six regions so every card pair
# (colour text on white, white text on colour) measures >= 7:1
# (lowest CARIBBEAN 7.01:1); tints hold >= 5.5:1 on navy.
REGION_COLORS = {
    "EUROPE": (36, 86, 166), "SOUTH ASIA": (140, 62, 6),
    "NORTH AMERICA": (10, 96, 90), "MIDDLE EAST": (155, 34, 38),
    "AFRICA": (22, 98, 40), "EAST ASIA": (109, 40, 168),
    "SOUTHEAST ASIA": (10, 94, 116), "SOUTH AMERICA": (162, 28, 91),
    "CARIBBEAN": (110, 86, 0), "OCEANIA": (62, 73, 122),
    "GLOBAL": (55, 65, 81),
}
REGION_TINTS = {
    "EUROPE": (135, 162, 206), "SOUTH ASIA": (203, 168, 143),
    "NORTH AMERICA": (145, 183, 181), "MIDDLE EAST": (200, 133, 136),
    "AFRICA": (150, 184, 158), "EAST ASIA": (175, 137, 207),
    "SOUTHEAST ASIA": (145, 183, 192), "SOUTH AMERICA": (204, 130, 165),
    "CARIBBEAN": (190, 179, 140), "OCEANIA": (168, 173, 195),
    # GLOBAL tint lightened 3 steps: the plan table's 5.50:1
    # rounds from 5.497, under the 5.5 floor; this is 5.71:1.
    "GLOBAL": (148, 153, 162),
}
# Chip colours are now source-line text on white, so they take
# the same >= 7:1 darkening; ALSO chip tints stay as v2.
CHIP_COLORS = {"CONFIRMED": (22, 98, 40), "REPORTED": (36, 86, 166),
               "CLAIM": (140, 62, 6), "OFFICIAL": (109, 40, 168)}
CHIP_TINTS = {"CONFIRMED": (131, 182, 143), "REPORTED": (135, 162, 206),
              "CLAIM": (213, 161, 122), "OFFICIAL": (175, 137, 207)}
CHIP_SHORT = {"CONFIRMED": "CONF", "REPORTED": "REP",
              "CLAIM": "CLAIM", "OFFICIAL": "OFF"}
PEG_SHORT = {"TODAY": "SAT", "UPDATE": "UPD", "AHEAD": "AHEAD"}

SCENE_H_LEAD = 99
SCENE_H_MED = 60
PIN_R = 9
DOT_R = 4

# Tier budget v3 (PLAN-v3 8.1): 1015px of tiers + 9px of gaps.
# Masthead, strip, leads and gaps each give 4px so the medium
# cards can grow 181 -> 188 and the timeline 20 -> 22.
LAYOUT = {
    "masthead_y": 0, "masthead_h": 70,
    "strip_y": 71, "strip_h": 70,
    "timeline_y": 142, "timeline_h": 22,
    "leads_y": 165, "lead_h": 258,
    "med_y1": 425, "med_y2": 615, "med_h": 188,
    "bottom_y": 804, "bottom_h": 160,
    "date_y": 965, "date_h": 30,
    "footer_y": 995, "footer_h": 29,
    "gaps": [1, 1, 1, 2, 2, 1, 1, 0], "gap_total": 9,
    "margin": 2, "lead_w": 336, "gutter_lead": 6,
    "med_w": 202, "gutter_med": 2.5,
    "card_pad": 8, "lead_text_w": 320, "med_text_w": 186,
    "map_w": 300, "map_h": 160,
    "also_x": 310, "also_col_w": 350, "also_text_w": 350,
    "also_title_h": 19, "also_pitch": 15,
}

# Text draw-y offsets inside a card, measured with real ink boxes
# including descenders (PLAN-v3 8.2, Sesi B correction): every
# worst-case ink gap between blocks is >= 2px, bottom pad >= 4px.
# Lead offsets vs PLAN-v3 8.2, re-measured on pixel ink: two
# J descenders the plan's boxes missed (kicker "JUSTICE",
# outlet "Al Jazeera", both ink offset 15) make the stack 4px
# shorter than planned. Kicker rises 1px (scene pad 4), head
# and facts pitches tighten to 30/15 - verified zero ink-pixel
# collisions between lines on all three leads, descenders
# passing beside ascenders. Every block join keeps >= 1 clear
# ink row; bottom pad 2 clear rows. The plan's gap numbers
# count inclusive rows, so its "2" is 1 clear row here.
LEAD_OFF = {"kicker": 99, "head": 107, "head_pitch": 30,
            "facts": 176, "facts_pitch": 15, "why": 222,
            "divider": 241, "src": 240}
MED_OFF = {"kicker": 62, "head": 72, "head_pitch": 24,
           "facts": 122, "facts_pitch": 15.5,
           "divider": 171, "src": 170}
# Strip offsets relative to the strip tier (PLAN-v3 8.3, with
# caption/outlet 1-2px higher than planned: pixel-measured ink
# runs 2px deeper than the plan's boxes on descenders - the J
# in Al Jazeera, p in pole lap, g in hostages - so caption 39
# and outlet 52 keep both joins >= 1px and the lowest ink at
# row 67, clear of the bottom rule at 68).
STRIP_OFF = {"title": 1, "num": 3, "sup": 11, "caption": 39,
             "outlet": 52, "sep_top": 16, "sep_bot": 66}
# Scene overlay geometry v3: exactly one pill (the badge,
# top-left) plus the number circle (top-right). The status chip
# no longer overlays the scene; it sits on the source line.
OVERLAY = {"badge_x": 4, "badge_y": 4, "badge_h": 16, "badge_r": 8,
           "num_dx": -15, "num_y": 15, "num_r": 11, "pad": 6}

MASTHEAD_KICKER = ("ONE DAY OF WORLD NEWS · EVERY STORY DATED SATURDAY "
                   "5 DECEMBER 2026 · TIMES IN UTC")
MASTHEAD_DATE = "SATURDAY 5 DECEMBER 2026"
DATE_SEGMENTS = [("SATURDAY ", CREAM), ("5 DECEMBER", GOLD_TXT),
                 (" 2026", CREAM)]
MASTHEAD_SUB = ("Russian strikes kill 12 · Reko Diq siege ends, "
                "8 hostages dead · Hasan executed · Gambia votes")
AUDIT_LINES = ["31 STORIES · 10 REGIONS",
               "ALL DATED SAT 5 DEC 2026",
               "27 ON 2+ SOURCES · 13 DATE-CHECKS"]
STRIP_TITLE = "SATURDAY IN NUMBERS"
STRIP_RIGHT = "EVERY FIGURE SOURCED"
ALSO_TITLE = "ALSO ON SATURDAY 5 DECEMBER"
MAP_TITLE = "WHERE IT HAPPENED · PINS 1-13"
DATE_TITLE = "DATE CHECK - left out, not 5 Dec:"
FOOTER1 = ("Every story above names its source. Compiled after Saturday "
           "5 Dec 2026 had ended everywhere on Earth. Badges show each "
           "card's key figure; status sits on the source line.")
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
    # Lap time from Formula1.com's results table; AP reports the
    # 0.117s margin but not the lap, so both are named (2.3).
    ("1:23.956", "Hadjar pole lap, Abu Dhabi", "AP/Formula1 2026", 6),
    ("12", "Gaza camps flooded", "Al Jazeera 2026", 12),
]

# Five Saturday markers at 13px. 14:00 is Q1 start (18:00 Abu
# Dhabi local); the pole was decided in Q3 after it.
TIMELINE = [
    ("04:56", "Fujairah tanker", 7),
    ("08:00", "Gambia polls", 5),
    ("10:43", "Reko Diq reported", 2),
    ("14:00", "Abu Dhabi qualifying Q1", 6),
    ("19:17", "Hasan executed", 3),
]

# 13 drawn panels, all Saturday events or first Saturday
# reports (PLAN-v3 section 3 audit). Text locked and measured
# to fit 320/186px: headlines exactly 2 lines, facts at most 3
# lines. The kicker prints region + topic in the region
# colour; every panel carries a badge pill with its key
# figure. `src` holds outlet + year only; the status segment
# is built by src_line() from chip + peg (+ src_extra).
PANELS = [
    {"n": 1, "region": "EUROPE", "topic": "WAR", "scene": "kaniv",
     "badge": "12 KILLED",
     "head": "12 killed as Russia hits Kaniv dam",
     "facts": "Sat: all 25 cruise missiles downed, 123 drones mostly stopped; ballistic strikes hit Kyiv and Kaniv dam, closing its river road. 12 dead.",
     "why": "Why it matters: dam road is the only river crossing.",
     "src": "Reuters 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 2, "region": "SOUTH ASIA", "topic": "SECURITY", "scene": "rekodiq",
     "badge": "8 HOSTAGES DEAD",
     "head": "Mine siege ends: 8 hostages dead",
     "facts": "Fri night to Sat night: 8 hostages dead (3 foreign), 7 gunmen, 1 soldier dead; 1,000+ evacuated. BLF claimed; officials: BLA-linked.",
     "why": "Why it matters: 3 of the dead were foreign miners.",
     "src": "AP/Al Jazeera 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 3, "region": "NORTH AMERICA", "topic": "JUSTICE", "scene": "hasan",
     "badge": "1ST SINCE 1961",
     "head": "Hasan executed by firing squad",
     "facts": "Sat 13:17 CST, Fort Hood: first US military execution since 1961; first firing squad since 1945. 13 riflemen; appeal denied just before.",
     "why": "Why it matters: Hasan killed 13 soldiers here in 2009.",
     "src": "AP 2026", "chip": "CONFIRMED", "peg": "TODAY",
     "src_extra": "19:17 UTC"},
    {"n": 4, "region": "MIDDLE EAST", "topic": "GULF WAR", "scene": "riyadh",
     "badge": "INTERCEPTED",
     "head": "Riyadh missile intercepted",
     "facts": "Sat: Houthi missile to Riyadh destroyed; pier hit, none hurt. Coalition vowed response.",
     "why": "",
     "src": "Reuters 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 5, "region": "AFRICA", "topic": "ELECTION", "scene": "gambia",
     "badge": "MARBLE VOTE",
     "head": "Gambia votes with marbles",
     "facts": "Sat: 1,146,474 voters, 7 candidates. Barrow seeks 3rd term; marbles in drums.",
     "why": "",
     "src": "Reuters/IEC 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    # Hadjar's first pole, Abu Dhabi qualifying Saturday 5 Dec:
    # Formula1.com 2026-12-05T15:27:04Z (lap 1:23.956, Q1 14:00
    # UTC) and AP via theScore 2026-12-05T23:40:54Z (0.117s over
    # Antonelli, Russell P3, Verstappen P4). Sunday's race is
    # not claimed anywhere on the card.
    {"n": 6, "region": "MIDDLE EAST", "topic": "FORMULA 1", "scene": "f1",
     "badge": "FIRST POLE",
     "head": "Hadjar takes first F1 pole",
     "facts": "Sat: Red Bull's Hadjar fastest in all sessions; 1:23.956, 0.117s clear of Antonelli.",
     "why": "",
     "src": "AP/Formula1 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 7, "region": "MIDDLE EAST", "topic": "SHIPPING", "scene": "tanker",
     "badge": "33 SAFE",
     "head": "Tanker fire off Fujairah",
     "facts": "Sat 04:56 UTC: Desh Viraat hit; fire out, 33 crew safe. 3rd Sat incident unknown; Fri: 3 hurt.",
     "why": "",
     "src": "UKMTO/Reuters 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 8, "region": "SOUTHEAST ASIA", "topic": "SEA", "scene": "watercannon",
     "badge": "80 YARDS",
     "head": "Water cannon at Philippine ship",
     "facts": "Sat: CCG-4304 sprayed Teresa Magbanua; none hurt. Manila: unlawful. Beijing: warned.",
     "why": "",
     "src": "Reuters/PNA 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 9, "region": "SOUTH AMERICA", "topic": "POLITICS", "scene": "machado",
     "badge": "LEADER UNHURT",
     "head": "Stones thrown at Machado convoy",
     "facts": "Sat: stones hit Machado convoy; none hurt. First threat since October return.",
     "why": "",
     "src": "Reuters 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 10, "region": "EUROPE", "topic": "WAR", "scene": "mi6",
     "badge": "UK ESTIMATE",
     "head": "MI6: 600,000 Russian dead",
     "facts": "Sat, Doha: MI6: 600,000+ dead, 1.6m casualties. UK estimate, unverified.",
     "why": "",
     "src": "AP 2026", "chip": "OFFICIAL", "peg": "TODAY"},
    {"n": 11, "region": "EUROPE", "topic": "FOOTBALL", "scene": "chelsea",
     "badge": "3-0",
     "head": "Chelsea 3-0; City held 1-1",
     # "held" lives in the headline; the body drops it so all
     # four results fit 3 lines at 186px (measured [162,168,178]).
     "facts": "Sat: Chelsea 3-0 vs 10-man Liverpool; City 1-1; Man Utd 3-1 Coventry; Villa 3-3 Palace.",
     "why": "",
     "src": "AP 2026", "chip": "CONFIRMED", "peg": "TODAY"},
    {"n": 12, "region": "MIDDLE EAST", "topic": "FLOODS", "scene": "gaza",
     "badge": "12 CAMPS",
     "head": "Floods hit 12 Gaza camps",
     "facts": "Sat floods: 12 camps, 4,000+ hit; aid urged. WHO Fri: 570 meningitis suspects since Oct.",
     "why": "",
     "src": "Al Jazeera/WHO 2026", "chip": "REPORTED", "peg": "TODAY"},
    # Panel 13 line 1 ink margin is 1px (185/186): text and font
    # are locked; do not reword without a full re-measure.
    {"n": 13, "region": "CARIBBEAN", "topic": "ENVIRONMENT", "scene": "turtles",
     "badge": "150 LITRES",
     "head": "Cuba's turtles left unguarded",
     "facts": "Sat report: boats fuel-less, 150 litres in Oct; no nets seized along 5,630 km coast.",
     "why": "",
     "src": "Reuters 2026", "chip": "REPORTED", "peg": "TODAY"},
]


def src_line(p):
    """Source line parts: (outlet + year, status segment).

    The segment is CHIP·PEG in the chip colour, right-aligned
    on the same baseline as the outlet (PLAN-v3 4.2). Panel 3
    appends its execution time via src_extra.
    """
    seg = CHIP_SHORT[p["chip"]] + "·" + PEG_SHORT[p["peg"]]
    if p.get("src_extra"):
        seg = seg + " " + p["src_extra"]
    return p["src"], seg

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
     "chip": "CONFIRMED", "peg": "UPDATE", "suffix": "Fri"},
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


# 13 stories deliberately left out: not Saturday 5 Dec 2026.
# The Fujian tunnel fire began Fri 4 Dec 23:50; only its toll
# (26) was reported Saturday, so it is named here, not gridded.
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
    "Fujian tunnel Fri, toll Sat",
]

# Map pins on the 300x160 map: story -> (pin x, pin y, geo x, geo y).
# Solver-verified: numbered centres >= 18px apart (closest
# 18.03px, pins 9-13), all points >= 8px, offsets <= 22px; a
# leader dot marks the true point wherever the Euclidean offset
# exceeds 4px. Gulf cluster re-solved for pin 6 (Abu Dhabi,
# geo 195.5, 59.9): pins 2, 7, 10, 12 moved with it.
PINS = {
    1: (176, 30, 175.5, 30.1), 2: (206, 40, 201.5, 54.4),
    3: (68, 52, 68.5, 52.0), 4: (182, 65, 188.9, 59.7),
    5: (136, 73, 136.2, 72.9), 6: (204, 72, 195.5, 59.9),
    7: (216, 58, 196.9, 59.1), 8: (249, 72, 248.8, 68.1),
    9: (93, 78, 92.3, 78.2), 10: (188, 46, 192.9, 58.9),
    11: (148, 28, 149.9, 27.9), 12: (164, 44, 178.6, 51.7),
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


# Scene object contract (PLAN-v3 section 5): the redrawn
# medium scenes promise these object sizes and key-object rects
# (x, y, w, h relative to the 202x60 band). The badge pill is
# drawn after the scene, so every rect must clear the badge
# rect and the number circle, bar the declared corner overlaps
# (Gaza mattress 4px, F1 board 2px). Tests lock this dict.
SCENE_SPEC = {
    "gambia": {"drum_w_frac": 0.40, "marble_r": 7, "booth": True,
               "flag_y0": 30,
               "rects": {"booth": (8, 22, 40, 20),
                         "marble": (105, 6, 14, 14),
                         "flag": (167, 30, 28, 15)}},
    "tanker": {"hull_w_frac": 0.78, "flame_h": 30, "waves": 3,
               "rects": {"superstructure": (28, 22, 30, 26),
                         "flame": (140, 18, 24, 30)}},
    "mi6": {"screen_w_frac": 0.65, "screen_y0": 22, "figure_px": 22,
            "helmets": 3,
            "rects": {"screen": (8, 22, 132, 36),
                      "helmets": (144, 30, 56, 20)}},
    "gaza": {"tents": 2, "rain_lines": 6, "mattress_w_frac": 0.29,
             "rects": {"tent_peaks": (8, 24, 142, 26),
                       "mattress": (122, 14, 58, 10)}},
    "f1": {"car_w_frac": 0.60, "board_text": "P1", "board_px": 18,
           "rects": {"board": (142, 10, 36, 24),
                     "board_text": (150, 14, 22, 18),
                     "car": (14, 22, 126, 38)}},
}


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
    # triangular tower at 85%+ of band height, sphere near top
    poly(d, [(x + 85, y + 60), (x + 105, y + 5), (x + 125, y + 60)],
         (210, 218, 230))
    circ(d, x + 105, y + 20, 6, GOLD)
    # missile trail stopped by an intercept burst, core r12
    thick(d, [(x + 8, y + 53), (x + 64, y + 36)], (240, 200, 120), 4)
    bx, by = x + 64, y + 36
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-0.7, -0.7), (0.7, 0.7)):
        thick(d, [(bx, by), (bx + dx * 16, by + dy * 16)], GOLD, 3)
    circ(d, bx, by, 12, CARD)
    # city blocks
    for i, fx in enumerate((0.04, 0.14, 0.24)):
        top = 0.62 + i * 0.06
        rect(d, x + w * fx, y + h * top, w * 0.07, h * (1 - top), (40, 56, 84))


def scene_gambia(d, x, y, w, h):
    # Voting booth, candidate drum at 40% of band width, a gold
    # marble dropping in, flag low right (PLAN-v3 5.1). The
    # booth starts at y22 so the MARBLE VOTE badge (y4..20)
    # never covers it.
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + 50, w, 10, (214, 196, 160))
    # booth: curtain, partition, voter reaching to the drum
    d.rectangle([x + 8, y + 22, x + 48, y + 42], fill=(240, 236, 220),
                outline=INK, width=2)
    thick(d, [(x + 52, y + 22), (x + 52, y + 50)], INK, 3)
    person(d, x + 28, y + 50, 25, INK)
    thick(d, [(x + 34, y + 34), (x + 58, y + 26)], INK, 3)
    # candidate drum 80px wide with a white candidate label
    d.rounded_rectangle([x + 72, y + 26, x + 152, y + 54], radius=4,
                        fill=(30, 122, 52), outline=INK, width=2)
    rect(d, x + 92, y + 26, 40, 6, INK)
    rect(d, x + 102, y + 38, 20, 8, CARD)
    # flag: pole + three stripes, wholly below y30
    rect(d, x + 164, y + 30, 3, 24, INK)
    for i, c in enumerate(((176, 58, 46), NAVY, (30, 122, 52))):
        rect(d, x + 167, y + 30 + i * 5, 28, 5, c)
    d.rectangle([x + 167, y + 30, x + 195, y + 45], outline=INK, width=1)
    # marble r7 falling into the drum mouth, clear of the badge:
    # ink disc r7 under a gold disc r6.5, so the gold core keeps
    # its area (a 2px outline drawn inside r7 eats the gold).
    thick(d, [(x + 112, y + 2), (x + 112, y + 6)], INK, 3)
    circ(d, x + 112, y + 13, 7, INK)
    circ(d, x + 112, y + 13, 6.5, (240, 192, 64))


def scene_f1(d, x, y, w, h):
    # Night-qualifying F1 car at 60% of band width beside a P1
    # board (PLAN-v3 5.5). Generic car, no team marks: this is
    # our own drawing of a pole lap, not a copied livery.
    rect(d, x, y, w, h, NAVY)
    rect(d, x, y + 42, w, 18, (40, 44, 56))
    # red/white kerb along the bottom, clipped to the band
    kx = 0
    i = 0
    while kx < w:
        rect(d, x + kx, y + 54, min(14, w - kx), 6,
             (176, 58, 46) if i % 2 == 0 else CARD)
        kx += 14
        i += 1
    # floodlights, both clear of the FIRST POLE badge (x4..83)
    for px in (96, 120):
        rect(d, x + px, y + 6, 3, 18, INK)
        rect(d, x + px - 6, y + 2, 12, 5, GOLD_TXT)
    # car body: low nose, cockpit, airbox, rear wing block
    poly(d, [(x + 18, y + 44), (x + 52, y + 38), (x + 86, y + 30),
             (x + 96, y + 24), (x + 104, y + 30), (x + 128, y + 34),
             (x + 128, y + 46), (x + 34, y + 48), (x + 18, y + 46)],
         (210, 215, 225))
    rect(d, x + 128, y + 22, 12, 22, (30, 60, 160))
    thick(d, [(x + 24, y + 42), (x + 124, y + 36)], (176, 58, 46), 4)
    thick(d, [(x + 58, y + 32), (x + 72, y + 24), (x + 86, y + 32)], INK, 4)
    rect(d, x + 14, y + 46, 20, 4, (30, 60, 160))
    for cx in (44, 116):
        circ(d, x + cx, y + 50, 9, INK)
        circ(d, x + cx, y + 50, 3, CARD)
    # P1 board on its pole; text ends x172, clear of the circle
    rect(d, x + 159, y + 34, 3, 14, INK)
    d.rectangle([x + 142, y + 10, x + 178, y + 34], fill=NAVY,
                outline=GOLD_TXT, width=2)
    d.text((x + 150, y + 14), "P1", font=font(SANS_B, 18), fill=GOLD_TXT)


def scene_tanker(d, x, y, w, h):
    # Tanker hull at 78% of band width with a 30px stern fire
    # (PLAN-v3 5.2). Superstructure starts at y22, below the
    # 33 SAFE badge; smoke stays left of the number circle.
    rect(d, x, y, w, h, SKY)
    rect(d, x, y + 40, w, 20, SEA)
    rect(d, x + 10, y + 30, 158, 18, (60, 66, 78))
    poly(d, [(x + 168, y + 30), (x + 182, y + 40), (x + 168, y + 48)],
         (60, 66, 78))
    d.rectangle([x + 28, y + 22, x + 58, y + 48], fill=CARD,
                outline=INK, width=2)
    rect(d, x + 34, y + 26, 18, 6, (90, 98, 112))
    rect(d, x + 64, y + 26, 76, 6, (90, 98, 112))
    flame(d, x + 152, y + 48, 30)
    circ(d, x + 158, y + 14, 7, (90, 90, 100))
    circ(d, x + 168, y + 22, 5, (90, 90, 100))
    # white wave chevrons on the sea
    for pts in (((16, 54), (28, 50), (40, 54)),
                ((76, 56), (88, 52), (100, 56)),
                ((130, 54), (142, 50), (154, 54))):
        thick(d, [(x + px, y + py) for px, py in pts], CARD, 4)
    # orange lifeboat in front of the hull, sand coast right
    poly(d, [(x + 14, y + 50), (x + 52, y + 50), (x + 46, y + 58),
             (x + 20, y + 58)], ORANGE)
    poly(d, [(x + 188, y + 40), (x + 202, y + 30), (x + 202, y + 40)], SAND)


def scene_watercannon(d, x, y, w, h):
    rect(d, x, y, w, h, SKY)
    wy = y + 42
    rect(d, x, wy, w, 18, SEA)
    # ships widened ~10%: white coast guard left, grey right
    rect(d, x + 4, wy - 16, 68, 16, CARD)
    rect(d, x + 14, wy - 26, 26, 10, CARD)
    rect(d, x + 126, wy - 16, 72, 16, (120, 128, 140))
    rect(d, x + 140, wy - 26, 26, 10, (120, 128, 140))
    # 5px water arc between them, starting clear of the badge
    pts = []
    for i in range(9):
        t = i / 8
        px = x + 72 + 60 * t
        py = wy - 22 - 18 * (1 - (2 * t - 1) ** 2)
        pts.append((px, py))
    thick(d, pts, (90, 170, 230), 5)
    circ(d, x + 132, wy - 20, 6, (90, 170, 230))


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
    # three r6 stones in the air, person ducking between SUVs
    for sx, sy in ((69, 30), (97, 28), (121, 34)):
        circ(d, x + sx, y + sy, 6, (100, 100, 105))
    person(d, x + w * 0.297, gy, h * 0.30, RED)


def scene_mi6(d, x, y, w, h):
    # Briefing screen 132x36 wholly below the UK ESTIMATE badge
    # (PLAN-v3 5.3 patch): gold Ukraine map, 600k at 22px, and
    # three big helmets fading right at y30..50.
    rect(d, x, y, w, h, (226, 232, 240))
    rect(d, x + 8, y + 22, 132, 36, NAVY)
    poly(d, [(x + 14, y + 40), (x + 24, y + 31), (x + 36, y + 35),
             (x + 45, y + 31), (x + 56, y + 39), (x + 50, y + 49),
             (x + 34, y + 52), (x + 20, y + 48)], GOLD_TXT)
    d.text((x + 62, y + 30), "600k", font=font(SANS_B, 22), fill=GOLD_TXT)
    rect(d, x + 66, y + 58, 20, 2, INK)
    for cx, shade in ((154, 60), (172, 130), (190, 200)):
        fill = (shade, shade + 10, min(255, shade + 25))
        d.pieslice([x + cx - 10, y + 30, x + cx + 10, y + 50], 180, 360,
                   fill=fill)
        rect(d, x + cx - 10, y + 46, 20, 4, fill)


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
    # Saturday rain over two big tents, mattress lifted clear
    # (PLAN-v3 5.4). Rain and tent peaks sit below the 12 CAMPS
    # badge; the mattress is drawn last so it reads as lifted.
    rect(d, x, y, w, h, (200, 208, 216))
    rect(d, x, y + 44, w, 16, (140, 108, 72))  # flood water
    for pts in (((14, 52), (30, 52)), ((60, 55), (76, 55)),
                ((96, 52), (112, 52))):
        thick(d, [(x + px, y + py) for px, py in pts], CARD, 3)
    # six slanted rain lines, all visible below the badge
    for rx in (30, 62, 94, 126, 158, 190):
        thick(d, [(x + rx, y + 22), (x + rx - 8, y + 40)], (90, 140, 200), 4)
    # two tents, feet below the water line
    for pts, door in ((((8, 50), (43, 24), (78, 50)),
                       ((38, 50), (43, 38), (48, 50))),
                      (((84, 50), (117, 26), (150, 50)),
                       ((112, 50), (117, 40), (122, 50)))):
        d.polygon([(x + px, y + py) for px, py in pts],
                  fill=(240, 236, 224), outline=INK, width=2)
        poly(d, [(x + px, y + py) for px, py in door], INK)
    # two figures in the water, arms up to the mattress
    person(d, x + 134, y + 58, 22, INK)
    person(d, x + 166, y + 58, 22, RED)
    thick(d, [(x + 134, y + 40), (x + 136, y + 24)], INK, 3)
    thick(d, [(x + 166, y + 40), (x + 172, y + 24)], RED, 3)
    d.rectangle([x + 122, y + 14, x + 180, y + 24], fill=(62, 120, 160),
                outline=INK, width=2)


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
    # big green turtle swimming away, rx24 ry7 at (117, 32)
    tx, ty = x + 117, y + 32
    d.ellipse([tx - 24, ty - 7, tx + 24, ty + 7], fill=GREEN)
    circ(d, tx + 29, ty, 5, GREEN)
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
    "riyadh": scene_riyadh, "gambia": scene_gambia, "f1": scene_f1,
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
        d.text((sx, 6), seg, font=seg_f, fill=color)
        sx += d.textlength(seg, font=seg_f)
    d.text((12, 51), MASTHEAD_SUB, font=font(SANS, FS["sub"]), fill=SUBC)
    # Audit box y14..68: gold rule, 16px headline, two 12px lines.
    d.rectangle([728, 14, 1012, 68], outline=GOLD_TXT, width=1)
    d.text((736, 17), AUDIT_LINES[0], font=font(SANS_B, FS["audit1"]),
           fill=CREAM)
    d.text((736, 38), AUDIT_LINES[1], font=font(SANS_SB, FS["audit"]),
           fill=GOLD_TXT)
    d.text((736, 52), AUDIT_LINES[2], font=font(SANS_SB, FS["audit"]),
           fill=CREAM)


def draw_strip(d):
    L = LAYOUT
    y = L["strip_y"]
    S = STRIP_OFF
    rect(d, 0, y, W, L["strip_h"], CARD)
    rect(d, 0, y, W, 2, RED)
    rect(d, 0, y + 68, W, 2, RED)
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
                                 (outlet, S["outlet"], SRC_DIM)):
            lw = d.textlength(text, font=lf)
            d.text((cx + (cell - lw) / 2, y + off), text, font=lf, fill=color)


def draw_timeline(d):
    L = LAYOUT
    y = L["timeline_y"]
    tf = font(SANS_SB, FS["timeline"])
    d.text((12, y), "UTC", font=font(SANS_B, 12), fill=RED)
    label = " · ".join(f"{t} {name} ({n})" for t, name, n in TIMELINE)
    d.text((48, y), label, font=tf, fill=INK)
    ly = y + 18
    thick(d, [(48, ly), (1012, ly)], GREY, 2)
    for t, _name, _n in TIMELINE:
        hh, mm = int(t[:2]), int(t[3:])
        tx = 48 + (hh * 60 + mm) / 1440 * (1012 - 48)
        circ(d, tx, ly, 2.5, RED)


def draw_overlay(d, p, x, y, w, sh):
    """One badge pill and the number circle over the scene.

    v3 drops the chip pill: status lives on the source line,
    so the scene's lower-right corner stays clear for the
    story's key object.
    """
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


def draw_panel(d, p, x, y, w, h, lead):
    rect(d, x, y, w, h, CARD)
    sh = SCENE_H_LEAD if lead else SCENE_H_MED
    SCENES[p["scene"]](d, x, y, w, sh)
    draw_overlay(d, p, x, y, w, sh)
    O = LEAD_OFF if lead else MED_OFF
    text_w = LAYOUT["lead_text_w"] if lead else LAYOUT["med_text_w"]
    pad = LAYOUT["card_pad"]
    tx = x + pad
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
               font=font(SANS_I, FS["why"]), fill=WHY_COLOR)
    thick(d, [(tx, y + O["divider"]), (x + w - pad, y + O["divider"])], BORDER, 1)
    # Source line: outlet left in ink, status segment right in
    # its chip colour, ending exactly at tx + text_w.
    outlet, seg = src_line(p)
    d.text((tx, y + O["src"]), outlet,
           font=font(SANS_SB, FS["src"]), fill=INK)
    cf = font(SANS_B, FS["chip"])
    d.text((tx + text_w - d.textlength(seg, font=cf), y + O["src"]), seg,
           font=cf, fill=CHIP_COLORS[p["chip"]])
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
    # Geo dots first, then ALSO dots, then numbered pins last:
    # pin 6 sits 8.94px from dot 15, so numbers must paint over
    # the dots to stay readable (PLAN-v3 6.2 patch note).
    for n, (px, py, gx, gy) in PINS.items():
        if math.hypot(px - gx, py - gy) > 4:
            thick(d, [(x + gx, y + gy), (x + px, y + py)], GREY, 1)
            circ(d, x + gx, y + gy, 1.8, INK)
    for n, (px, py, gx, gy) in PINS.items():
        if n > 13:
            circ(d, x + px, y + py, DOT_R, pin_color(n),
                 outline=CREAM, width=1)
    for n, (px, py, gx, gy) in PINS.items():
        if n <= 13:
            circ(d, x + px, y + py, PIN_R, pin_color(n),
                 outline=CARD, width=2)
            f = font(SANS_B, FS["pin"])
            tw = d.textlength(str(n), font=f)
            d.text((x + px - tw / 2, y + py - 7), str(n), font=f, fill=CARD)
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
            # Dot gaps tightened (10/6 -> 4/3): ALSO 29's new
            # "Fri" suffix needs 9px the v2 spacing did not have,
            # or its peg would touch the outlet column.
            dot_x = cx + 48 + head_w + 4
            circ(d, dot_x, ry + 7, 3, CHIP_TINTS[a["chip"]])
            d.text((dot_x + 3, ry), also_peg(a), font=hf, fill=PEG_DIM)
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
           fill=SRC_DIM)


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
