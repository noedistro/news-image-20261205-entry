#!/usr/bin/env python3
"""Tests for the news-image-20261205 entry (v3).

Written from the kit RULES.txt and PLAN-v3 (Sesi B patch, sections
6-9) before the v3 renderer changes: whole-PNG gate with CRCs,
size and dimension caps, byte-identical double runs,
mounted-output behaviour, stdlib-only entrypoint, 31 sourced
stories with status on the source line, a 13-item DATE CHECK bar
(Fujian tunnel moved there), a 13px body floor with 21px medium
headlines, 8px card padding, one pill per card, card-text
contrasts at 7:1 or better, redrawn scene objects locked by
SCENE_SPEC plus pixel fractions measured on the v2 render,
overlay-free scene rects, tier geometry summing to 1024, map pin
spacing with the Abu Dhabi pin 6, and 300px legibility in three
measured layers. Geometry and offsets are read from the
renderer's own constants (LAYOUT, FS, LEAD_OFF, MED_OFF,
STRIP_OFF, OVERLAY, REGION_COLORS, PINS, LAND, SCENE_SPEC) so
the tests lock the same numbers the drawing uses.
"""
import hashlib
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import render as R  # noqa: E402

PNG_PATH = os.path.join(HERE, "entry.png")
GATE_BYTES = 1048576
HARD_CAP = 230000
TARGET_BYTES = 200000


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def panel(n):
    return [p for p in R.PANELS if p["n"] == n][0]


def kicker_of(p):
    return p["region"] + " · " + p["topic"]


def src_text(p):
    """Outlet + status segment as printed on the source line."""
    if hasattr(R, "src_line"):
        return " ".join(R.src_line(p))
    return p["src"]


def story_blob(p):
    return " ".join([kicker_of(p), p["head"], p["facts"], p["why"],
                     p["badge"], src_text(p)])


def contrast(a, b):
    def lum(rgb):
        def ch(v):
            v = v / 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, bl = rgb
        return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(bl)
    hi, lo = max(lum(a), lum(b)), min(lum(a), lum(b))
    return (hi + 0.05) / (lo + 0.05)


def timeline_label():
    return " · ".join(f"{t} {name} ({n})" for t, name, n in R.TIMELINE)


def every_text():
    parts = [story_blob(p) for p in R.PANELS]
    parts += [R.also_line(a) for a in R.ALSO]
    parts += list(R.DATE_ITEMS)
    parts += [R.MASTHEAD_KICKER, R.MASTHEAD_DATE, R.MASTHEAD_SUB,
              R.DATE_TITLE, R.FOOTER1, R.FOOTER2, R.ALSO_TITLE,
              R.MAP_TITLE, R.STRIP_TITLE, R.STRIP_RIGHT]
    parts += list(R.AUDIT_LINES)
    parts += [" ".join(str(x) for x in s) for s in R.STRIP]
    parts += [" ".join(str(x) for x in t) for t in R.TIMELINE]
    return " | ".join(parts)


class TestGate(unittest.TestCase):
    def test_png_whole_crcs_iend(self):
        with open(PNG_PATH, "rb") as fh:
            data = fh.read()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        pos, seen_iend, idat = 8, False, b""
        width = height = None
        color_type = None
        while pos < len(data):
            self.assertGreaterEqual(len(data) - pos, 12, "truncated chunk")
            (length,) = struct.unpack(">I", data[pos:pos + 4])
            ctype = data[pos + 4:pos + 8]
            body = data[pos + 8:pos + 8 + length]
            self.assertEqual(len(body), length, f"short chunk {ctype}")
            (crc_stored,) = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])
            self.assertEqual(zlib.crc32(ctype + body) & 0xFFFFFFFF, crc_stored,
                             f"bad CRC in {ctype}")
            if ctype == b"IHDR":
                width, height = struct.unpack(">II", body[:8])
                color_type = body[9]
            elif ctype == b"IDAT":
                idat += body
            elif ctype == b"IEND":
                seen_iend = True
            pos += 12 + length
        self.assertTrue(seen_iend, "missing IEND")
        self.assertEqual(pos, len(data), "trailing bytes after IEND")
        raw = zlib.decompress(idat)
        bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
        self.assertEqual(len(raw), height * (1 + width * bpp),
                         "image data does not match IHDR dimensions")

    def test_size_and_dimensions(self):
        size = os.path.getsize(PNG_PATH)
        self.assertLessEqual(size, GATE_BYTES)
        self.assertLessEqual(size, HARD_CAP,
                             f"entry.png {size} bytes over hard cap {HARD_CAP}")
        with open(PNG_PATH, "rb") as fh:
            head = fh.read(24)
        width, height = struct.unpack(">II", head[16:24])
        self.assertEqual((width, height), (1024, 1024))

    def test_render_twice_identical(self):
        outs = [hashlib.sha256(R.encode_png(R.render())).hexdigest()
                for _ in range(2)]
        self.assertEqual(outs[0], outs[1], "two renders differ")
        self.assertEqual(outs[0], sha256(PNG_PATH),
                         "committed entry.png differs from fresh render")


class TestEntrypoint(unittest.TestCase):
    def run_main(self, outdir):
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=outdir)
        return subprocess.run(["node", "main.ts"], cwd=HERE, env=env,
                              capture_output=True, text=True, timeout=60)

    def test_main_two_runs_identical(self):
        with tempfile.TemporaryDirectory() as td:
            shas = []
            for i in range(2):
                out = os.path.join(td, f"out{i}")
                res = self.run_main(out)
                self.assertEqual(res.returncode, 0, res.stderr)
                shas.append(sha256(os.path.join(out, "entry.png")))
            self.assertEqual(shas[0], shas[1])
            self.assertEqual(shas[0], sha256(PNG_PATH))

    def test_mounted_output_no_ebusy(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "out")
            os.makedirs(out)
            script = (f"mount -t tmpfs tmpfs {out} && "
                      f"MAKEFUN_OUTPUT_DIR={out} node main.ts && "
                      f"test -f {out}/entry.png")
            res = subprocess.run(["unshare", "-rm", "bash", "-c", script],
                                 cwd=HERE, capture_output=True, text=True,
                                 timeout=60)
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

    def test_no_output_dir_removal(self):
        with open(os.path.join(HERE, "main.ts")) as fh:
            src = fh.read()
        for bad in ("rmSync", "rmdirSync", "fs.rm", "rm -rf"):
            self.assertNotIn(bad, src, f"main.ts must not use {bad}")

    def test_stdlib_only(self):
        with open(os.path.join(HERE, "main.ts")) as fh:
            src = fh.read()
        imports = re.findall(r'from\s+"([^"]+)"', src)
        self.assertTrue(imports)
        for mod in imports:
            self.assertIn(mod, ("node:fs", "node:path", "node:url"),
                          f"unexpected import in main.ts: {mod}")
        for bad in ("fetch(", "http", "socket", "eval(", "Function("):
            self.assertNotIn(bad, src, f"main.ts must not use {bad}")
        with open(os.path.join(HERE, "render.py")) as fh:
            rsrc = fh.read()
        for bad in ("import random", "time.time", "datetime.now", "urllib"):
            self.assertNotIn(bad, rsrc, f"render.py must not use {bad}")


class TestStories(unittest.TestCase):
    def test_thirty_one_stories(self):
        self.assertEqual(len(R.PANELS), 13)
        self.assertEqual(len(R.ALSO), 18)
        total = len(R.PANELS) + len(R.ALSO)
        self.assertGreaterEqual(total, 29)
        self.assertEqual(total, 31)
        nums = [p["n"] for p in R.PANELS] + [a["n"] for a in R.ALSO]
        self.assertEqual(sorted(nums), list(range(1, 32)))
        self.assertEqual(len(set(nums)), 31, "story numbers must be unique")
        self.assertEqual([p["n"] for p in R.PANELS], list(range(1, 14)))
        self.assertEqual([a["n"] for a in R.ALSO], list(range(14, 32)))

    def test_every_story_complete(self):
        chips = {"CONFIRMED", "REPORTED", "CLAIM", "OFFICIAL"}
        pegs = {"TODAY", "UPDATE", "AHEAD"}
        for p in R.PANELS:
            for key in ("region", "topic", "head", "facts", "src", "badge"):
                self.assertTrue(p[key].strip(), f"panel {p['n']} missing {key}")
            self.assertTrue(kicker_of(p).strip(), f"panel {p['n']} empty kicker")
            self.assertIn(p["chip"], chips, f"panel {p['n']} bad chip")
            self.assertIn(p["peg"], pegs, f"panel {p['n']} bad peg")
            self.assertIn(p["scene"], R.SCENES, f"panel {p['n']} bad scene")
            self.assertIn("2026", p["src"], f"panel {p['n']} source lacks year")
            self.assertTrue(hasattr(R, "src_line"),
                            "v3 needs src_line(p): status on the source line")
            outlet, seg = R.src_line(p)
            self.assertIn("2026", outlet, f"panel {p['n']} outlet lacks year")
            self.assertTrue(seg.startswith(
                R.CHIP_SHORT[p["chip"]] + "·" + R.PEG_SHORT[p["peg"]]),
                f"panel {p['n']} source segment {seg!r} hides chip/peg")
        p6 = panel(6)
        self.assertEqual(p6["chip"], "CONFIRMED")
        self.assertEqual(p6["peg"], "TODAY")
        self.assertEqual(p6["badge"], "FIRST POLE")
        for a in R.ALSO:
            for key in ("code", "head", "outlet"):
                self.assertTrue(a[key].strip(), f"ALSO {a['n']} missing {key}")
            self.assertIn(a["chip"], chips, f"ALSO {a['n']} bad chip")
            self.assertIn(a["peg"], pegs, f"ALSO {a['n']} bad peg")
            self.assertIn(a["scene"], R.SCENES, f"ALSO {a['n']} bad scene")

    def test_ten_regions(self):
        regions = {p["region"] for p in R.PANELS}
        regions |= {a["region"] for a in R.ALSO}
        self.assertGreaterEqual(len(regions), 10, regions)

    def test_leads_locked(self):
        self.assertEqual([p["scene"] for p in R.PANELS[:3]],
                         ["kaniv", "rekodiq", "hasan"])
        for p in R.PANELS[:3]:
            self.assertEqual(p["peg"], "TODAY", f"lead {p['n']} must be TODAY")
        self.assertIn("12", story_blob(panel(1)))
        blob2 = story_blob(panel(2))
        for token in ("8 hostages", "1,000+", "Sat night", "1 soldier dead",
                      "Fri night", "BLF claimed", "BLA-linked"):
            self.assertIn(token, blob2, f"panel 2 final lacks {token!r}")
        self.assertIn("siege ends", panel(2)["head"])
        self.assertEqual(panel(2)["badge"], "8 HOSTAGES DEAD")
        self.assertEqual(panel(2)["src"], "AP/Al Jazeera 2026")
        self.assertIn("19:17", story_blob(panel(3)))

    def test_update_origin_days_shown(self):
        # v3: the 13-panel grid is purely Saturday events or first
        # Saturday reports; UPDATE lives only in ALSO, with its
        # origin day named (PLAN-v3 section 3 audit).
        for p in R.PANELS:
            self.assertNotEqual(p["peg"], "UPDATE",
                                f"panel {p['n']} is an UPDATE in the grid")
            self.assertIn("Sat", story_blob(p),
                          f"panel {p['n']} lacks Saturday evidence")
        self.assertEqual(panel(12)["peg"], "TODAY")
        self.assertIn("WHO Fri", panel(12)["facts"])
        self.assertEqual(panel(2)["peg"], "TODAY")
        for a in R.ALSO:
            if a["peg"] == "UPDATE":
                line = R.also_line(a)
                peg_text = R.also_peg(a)
                self.assertTrue(
                    ("UPD" in peg_text and
                     any(t in peg_text for t in ("Fri", "Thu", "Oct", "Nov")))
                    or any(t in a["head"] for t in ("Fri", "Thu")),
                    f"ALSO {a['n']} UPDATE hides origin: {line}")
            if a["peg"] == "AHEAD":
                self.assertIn("Mon 7", R.also_peg(a),
                              f"ALSO {a['n']} AHEAD must name its day")

    def test_two_sided_claims(self):
        self.assertIn("BLF claimed", story_blob(panel(2)))
        self.assertIn("BLA-linked", story_blob(panel(2)))
        self.assertIn("1 soldier", story_blob(panel(2)))
        self.assertIn("3 foreign", story_blob(panel(2)))
        self.assertIn("Manila", story_blob(panel(8)))
        self.assertIn("Beijing", story_blob(panel(8)))
        self.assertIn("unverified", story_blob(panel(10)).lower())
        self.assertTrue(panel(10)["head"].startswith("MI6:"))
        claim14 = [a for a in R.ALSO if a["n"] == 14][0]
        self.assertEqual(claim14["chip"], "CLAIM")
        self.assertIn("claims", claim14["head"].lower())

    def test_sarov_outlet_proven(self):
        row = [a for a in R.ALSO if a["n"] == 23][0]
        self.assertIn(row["outlet"], ("AP/AJP", "AJP", "AP"))
        self.assertEqual(row["peg"], "UPDATE")
        self.assertEqual(R.also_peg(row), "REP UPD Thu")

    def test_strip_numbers_saturday(self):
        values = [s[0] for s in R.STRIP]
        self.assertEqual(values, ["12", "8", "1,146,474", "19:17",
                                  "1:23.956", "12"])
        self.assertEqual([s[3] for s in R.STRIP], [1, 2, 5, 3, 6, 12])
        for value, caption, outlet, card_n in R.STRIP:
            self.assertIn("2026", outlet, f"strip outlet lacks year: {outlet}")
            self.assertTrue(caption.strip())
            self.assertIn(value, story_blob(panel(card_n)),
                          f"strip value {value} missing from card {card_n}")
        self.assertIn("1:23.956", panel(6)["facts"],
                      "pole lap time must sit on panel 6 itself")

    def test_timeline_utc(self):
        times = [t[0] for t in R.TIMELINE]
        self.assertEqual(times, ["04:56", "08:00", "10:43", "14:00",
                                 "19:17"])
        self.assertEqual([t[2] for t in R.TIMELINE], [7, 5, 2, 6, 3])
        self.assertEqual(
            timeline_label(),
            "04:56 Fujairah tanker (7) · 08:00 Gambia polls (5) · "
            "10:43 Reko Diq reported (2) · "
            "14:00 Abu Dhabi qualifying Q1 (6) · "
            "19:17 Hasan executed (3)")

    def test_date_check_thirteen(self):
        from PIL import Image, ImageDraw
        self.assertEqual(len(R.DATE_ITEMS), 13)
        joined = " ".join(R.DATE_ITEMS)
        for token in ("Bolton Fri", "Holiday pardon Wed", "Tunisia boat Fri",
                      "Tuam Fri", "Gukesh G9 Fri", "Siegel Fri",
                      "Brazil GDP Wed", "Mercosur Thu-Fri", "FAA Nov",
                      "CELAC Fri", "Modi visit Fri", "Papua 1 Dec",
                      "Fujian tunnel Fri, toll Sat"):
            self.assertIn(token, joined, f"DATE CHECK lost {token}")
        self.assertEqual(R.DATE_TITLE, "DATE CHECK - left out, not 5 Dec:")
        for item in R.DATE_ITEMS:
            self.assertTrue(any(t in item for t in
                                ("Fri", "Wed", "Thu", "Nov", "Mon", "Dec")),
                            f"DATE CHECK item lacks a day: {item}")
        fujian = [i for i in R.DATE_ITEMS if "Fujian" in i]
        self.assertEqual(len(fujian), 1)
        self.assertIn("Fri", fujian[0])
        self.assertIn("toll Sat", fujian[0])
        # Rendered form: mixed-weight wrap stays 2 lines and the
        # Fujian item survives whole on line 2 (PLAN-v3 section 2.5).
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        lines = R.wrap_date_check(d, 1000)
        self.assertEqual(len(lines), 2, "DATE CHECK must render in 2 lines")
        line2 = " ".join(w for w, _f in lines[1])
        self.assertIn("Fujian tunnel Fri, toll Sat", line2)


class TestCraft(unittest.TestCase):
    def ink_w(self, d, text, fnt):
        b = d.textbbox((0, 0), text, font=fnt)
        return b[2] - b[0]

    def test_font_floor(self):
        self.assertGreaterEqual(R.FONT_MIN, 12)
        for key, size in R.FS.items():
            self.assertGreaterEqual(size, 12, f"font {key} below floor")
        with open(os.path.join(HERE, "render.py")) as fh:
            src = fh.read()
        sizes = [float(s) for s in re.findall(r"font\([A-Z_]+,\s*([0-9.]+)\)", src)]
        sizes += [float(s) for s in re.findall(r"FS\[.+\]\s*=\s*([0-9.]+)", src)]
        for s in sizes:
            self.assertGreaterEqual(s, 12, f"literal font size {s} below floor")
        self.assertGreaterEqual(R.FS["lead_head"], 30)
        self.assertGreaterEqual(R.FS["med_head"], 21)
        self.assertGreaterEqual(R.FS["med_facts"], 13)
        self.assertGreaterEqual(R.FS["lead_facts"], 13)
        self.assertGreaterEqual(R.FS["why"], 13)
        self.assertGreaterEqual(R.FS["timeline"], 13)
        self.assertGreaterEqual(R.FS["strip_num"], 32)
        self.assertGreaterEqual(R.FS["date"], 44)

    def test_no_tofu_glyphs(self):
        text = every_text()
        for bad in ("−", "≈", "→"):
            self.assertNotIn(bad, text, f"forbidden glyph {bad!r} in text")
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        for fname in (R.SERIF_B, R.SANS, R.SANS_SB, R.SANS_B):
            f = R.font(fname, 40)
            notdef = d.textbbox((0, 0), chr(0x10FFFF), font=f)
            for ch in ("·", "'", "3", "C"):
                b = d.textbbox((0, 0), ch, font=f)
                self.assertNotEqual(b, notdef, f"{ch!r} tofu in {fname}")
                self.assertGreater(b[2] - b[0], 0)

    def test_ink_fit_panels(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        L = R.LAYOUT
        self.assertEqual((L["lead_text_w"], L["med_text_w"]), (320, 186),
                         "v3 text widths come from 8px card padding")
        for p in R.PANELS:
            lead = p["n"] <= 3
            tw = L["lead_text_w"] if lead else L["med_text_w"]
            hf = R.font(R.SERIF_B, R.FS["lead_head"] if lead else R.FS["med_head"])
            hlines = R.wrap(d, p["head"], hf, tw)
            self.assertEqual(len(hlines), 2,
                             f"panel {p['n']} headline not exactly 2 lines")
            for ln in hlines:
                # Ink bbox, not advance alone: the v2 "ablaze"
                # headline fit by advance but overflowed by ink.
                self.assertLessEqual(self.ink_w(d, ln, hf), tw,
                                     f"panel {p['n']} headline ink overflow")
            ff = R.font(R.SANS, R.FS["lead_facts"] if lead else R.FS["med_facts"])
            lines = R.wrap(d, p["facts"], ff, tw)
            self.assertLessEqual(len(lines), 3, f"panel {p['n']} facts overflow")
            for ln in lines:
                self.assertLessEqual(self.ink_w(d, ln, ff), tw,
                                     f"panel {p['n']} facts ink overflow")
            kf = R.font(R.SANS_B, R.FS["label"])
            self.assertLessEqual(self.ink_w(d, kicker_of(p), kf), tw,
                                 f"panel {p['n']} kicker overflow")
            # Source line fit is locked in test_chip_on_source_line.
            self.assertTrue(hasattr(R, "src_line"),
                            "v3 needs src_line(p) for the source line")
            outlet, _seg = R.src_line(p)
            sf = R.font(R.SANS_SB, R.FS["src"])
            self.assertLessEqual(self.ink_w(d, outlet, sf), tw,
                                 f"panel {p['n']} outlet overflow")
            if lead:
                wf = R.font(R.SANS_I, R.FS["why"])
                self.assertLessEqual(self.ink_w(d, p["why"], wf), 314,
                                     f"lead {p['n']} why overflow past its bar")

    def test_ink_fit_bars(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        L = R.LAYOUT
        self.assertLessEqual(self.ink_w(d, R.MASTHEAD_DATE,
                                        R.font(R.SERIF_B, R.FS["date"])), 660)
        self.assertLessEqual(self.ink_w(d, R.MASTHEAD_SUB,
                                        R.font(R.SANS, R.FS["sub"])), 660)
        self.assertLessEqual(self.ink_w(d, R.MASTHEAD_KICKER,
                                        R.font(R.SANS_SB, R.FS["kicker"])), 1000)
        self.assertLessEqual(self.ink_w(d, R.AUDIT_LINES[0],
                                        R.font(R.SANS_B, R.FS["audit1"])), 268)
        for ln in R.AUDIT_LINES[1:]:
            self.assertLessEqual(self.ink_w(d, ln, R.font(R.SANS_SB, R.FS["audit"])),
                                 268, f"audit line overflow: {ln}")
        self.assertIn("27 ON 2+ SOURCES", R.AUDIT_LINES[2])
        self.assertIn("13 DATE-CHECKS", R.AUDIT_LINES[2])
        self.assertLessEqual(self.ink_w(d, timeline_label(),
                                        R.font(R.SANS_SB, R.FS["timeline"])), 964)
        # Masthead ink stays inside the 70px tier (PLAN-v3 8.3):
        # date drawn at y6, subheading at y51 (1px above plan:
        # the g in "siege" descends to ink offset 16, so y52
        # would leave a 1px bottom pad). Bbox bottoms exclusive.
        db = d.textbbox((12, 6), R.MASTHEAD_DATE, font=R.font(R.SERIF_B, R.FS["date"]))
        self.assertLessEqual(db[3], 54, "date ink bottom past 54")
        sb = d.textbbox((12, 51), R.MASTHEAD_SUB, font=R.font(R.SANS, R.FS["sub"]))
        self.assertLessEqual(sb[3], 68, "subheading ink bottom past tier")
        self.assertIn("status sits on the source line", R.FOOTER1)
        af = R.font(R.SANS, R.FS["also"])
        for a in R.ALSO:
            self.assertLessEqual(self.ink_w(d, R.also_line(a), af), 420,
                                 f"ALSO {a['n']} logical line absurdly wide")
        # DATE CHECK wraps mixed Bold title + SemiBold items to 2 lines.
        lines = R.wrap_date_check(d, 1000)
        self.assertLessEqual(len(lines), 2, "DATE CHECK wraps past 2 lines")
        for foot in (R.FOOTER1, R.FOOTER2):
            self.assertLessEqual(self.ink_w(d, foot, R.font(R.SANS, R.FS["footer"])),
                                 1000, "footer overflow")
        map_title = "WHERE IT HAPPENED · PINS 1-13"
        self.assertLessEqual(self.ink_w(d, map_title,
                                        R.font(R.SANS_B, R.FS["map_title"])), 300)
        cell_w = 1024 / 6
        for value, caption, outlet, ref in R.STRIP:
            self.assertLessEqual(self.ink_w(d, value, R.font(R.SANS_B, R.FS["strip_num"])),
                                 cell_w, f"strip value {value} overflow")
            for ln in (caption, outlet):
                self.assertLessEqual(self.ink_w(d, ln, R.font(R.SANS, R.FS["strip_label"])),
                                     160, f"strip label {ln!r} overflow")

    def test_tier_geometry(self):
        L = R.LAYOUT
        tiers = [L["masthead_h"], L["strip_h"], L["timeline_h"], L["lead_h"],
                 L["med_h"], L["med_h"], L["bottom_h"], L["date_h"], L["footer_h"]]
        self.assertEqual(tiers, [70, 70, 22, 258, 188, 188, 160, 30, 29])
        self.assertEqual(sum(tiers), 1015)
        self.assertEqual(L["gaps"], [1, 1, 1, 2, 2, 1, 1, 0])
        self.assertEqual(L["gap_total"], 9)
        self.assertEqual(sum(tiers) + L["gap_total"], 1024)
        ys = [L["masthead_y"], L["strip_y"], L["timeline_y"], L["leads_y"],
              L["med_y1"], L["med_y2"], L["bottom_y"], L["date_y"], L["footer_y"]]
        self.assertEqual(ys, [0, 71, 142, 165, 425, 615, 804, 965, 995])
        for i in range(len(ys) - 1):
            self.assertEqual(ys[i + 1], ys[i] + tiers[i] + L["gaps"][i])
        self.assertEqual(ys[-1] + tiers[-1], 1024)

    def test_scene_heights(self):
        self.assertEqual(R.SCENE_H_LEAD, 99)
        self.assertEqual(R.SCENE_H_MED, 60)
        self.assertGreaterEqual(R.SCENE_H_LEAD / R.LAYOUT["lead_h"], 0.38)
        # Medium band 60/188 = 31.9%: the recorded trade for the
        # taller 128px text zone (PLAN-v3 section 8.1).
        self.assertGreaterEqual(R.SCENE_H_MED / R.LAYOUT["med_h"], 0.31)
        self.assertEqual(len(R.SCENES), 31)
        for p in R.PANELS:
            self.assertIn(p["scene"], R.SCENES)

    def test_map_pins(self):
        L = R.LAYOUT
        self.assertEqual((L["map_w"], L["map_h"]), (300, 160))
        self.assertEqual(sorted(R.PINS), list(range(1, 32)))
        numbered = {}
        leaders = set()
        for n, (px, py, gx, gy) in R.PINS.items():
            off = math.hypot(px - gx, py - gy)
            self.assertLessEqual(off, 22, f"pin {n} offset {off:.1f} over 22px")
            if off > 4:
                leaders.add(n)
            if n <= 13:
                numbered[n] = (px, py)
                self.assertTrue(10 <= px <= 290, f"pin {n} x out of bounds")
                self.assertTrue(10 <= py <= 134, f"pin {n} y out of bounds")
            else:
                self.assertTrue(5 <= px <= 295, f"dot {n} x out of bounds")
                self.assertTrue(5 <= py <= 139, f"dot {n} y out of bounds")
        self.assertEqual(leaders, {2, 4, 6, 7, 10, 12, 13, 15, 21, 30, 31},
                         "leader-dot set (Euclidean offset > 4) drifted")
        # Pin 6 geo recomputed from the projection, Yas Marina
        # Abu Dhabi (lon 54.60, lat 24.47): no hard-coded geo.
        gx = (54.60 + 180) / 360 * 300
        gy = (75 - 24.47) / 135 * 160
        self.assertLessEqual(abs(R.PINS[6][2] - gx), 0.6, "pin 6 geo x")
        self.assertLessEqual(abs(R.PINS[6][3] - gy), 0.6, "pin 6 geo y")
        self.assertEqual(R.PINS[6][:2], (204, 72), "pin 6 Abu Dhabi pin")
        self.assertEqual(R.PINS[2][:2], (206, 40))
        self.assertEqual(R.PINS[7][:2], (216, 58))
        self.assertEqual(R.PINS[10][:2], (188, 46))
        self.assertEqual(R.PINS[12][:2], (164, 44))
        for a in numbered:
            for b in numbered:
                if a < b:
                    dist = math.hypot(numbered[a][0] - numbered[b][0],
                                      numbered[a][1] - numbered[b][1])
                    self.assertGreaterEqual(dist, 18,
                                            f"pins {a}-{b} only {dist:.1f}px apart")
        pts = [(v[0], v[1]) for v in R.PINS.values()]
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dist = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                self.assertGreaterEqual(dist, 8, f"map points {i}-{j} too close")
        # Geo truth: land stories sit on land, sea stories off it,
        # coastal stories on land or within 5px of the shore.
        from PIL import Image, ImageDraw
        mask = Image.new("L", (300, 160), 0)
        md = ImageDraw.Draw(mask)
        for pts_land in R.LAND:
            md.polygon(pts_land, fill=255)
        for ix, iy, iw, ih in R.ISLANDS:
            md.rectangle([ix, iy, ix + iw, iy + ih], fill=255)
        land_px = [(xx, yy) for yy in range(160) for xx in range(300)
                   if mask.getpixel((xx, yy))]

        def shore_dist(gx, gy):
            return min(math.hypot(gx - xx, gy - yy) for xx, yy in land_px)

        land_stories = {1, 2, 3, 4, 9, 11, 16, 17, 18, 19, 20, 21,
                        23, 25, 26, 27, 30, 31}
        coastal = {5, 6, 7, 10, 12, 13, 22, 28, 29}
        sea = {8, 24, 14, 15}
        for n, (_px, _py, gx, gy) in R.PINS.items():
            on_land = mask.getpixel((round(gx), round(gy))) > 0
            if n in land_stories:
                self.assertTrue(on_land, f"story {n} geo point off land")
            elif n in sea:
                self.assertFalse(on_land, f"sea story {n} geo point on land")
            elif n in coastal:
                self.assertTrue(on_land or shore_dist(gx, gy) <= 5,
                                f"coastal story {n} geo point far from shore")

    def test_facts_contrast(self):
        def lum(rgb):
            def ch(v):
                v = v / 255
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = rgb
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        contrast = (lum(R.CARD) + 0.05) / (lum(R.INK) + 0.05)
        self.assertGreaterEqual(contrast, 15, f"facts contrast {contrast:.2f}:1")

    def test_300px_layers(self):
        from PIL import Image, ImageDraw
        L = R.LAYOUT
        s = 300 / 1024
        # Layer A: cap heights scaled to 300px, from font metrics.
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))

        def cap300(fname, size):
            b = d.textbbox((0, 0), "H", font=R.font(fname, size))
            return (b[3] - b[1]) * s

        self.assertGreaterEqual(cap300(R.SERIF_B, R.FS["date"]), 8.5)
        self.assertGreaterEqual(cap300(R.SANS_B, R.FS["strip_num"]), 6.0)
        self.assertGreaterEqual(cap300(R.SERIF_B, R.FS["lead_head"]), 5.5)
        # Serif-Bold 21px measures 4.69px here; 19px gave 4.10 and
        # Sans-Bold 21px only 4.39, so the headline font is locked.
        self.assertGreaterEqual(cap300(R.SERIF_B, R.FS["med_head"]), 4.6)
        # Layer B: ink row spans after a real downscale, zones per
        # PLAN-v3 section 8.4 (1024-space, floored per edge).
        img = R.render()
        small = img.resize((300, 300), Image.LANCZOS)

        def ink_span(x0, y0, x1, y1, light=False):
            rows = []
            for yy in range(max(0, int(y0 * s)), min(300, int(y1 * s))):
                for xx in range(max(0, int(x0 * s)), min(300, int(x1 * s))):
                    r, g, b = small.getpixel((xx, yy))
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    if (lum > 150) if light else (lum < 190):
                        rows.append(yy)
                        break
            return (max(rows) - min(rows) + 1) if rows else 0

        self.assertGreaterEqual(ink_span(12, 23, 663, 54, light=True), 8,
                                "date ink span at 300px")
        cell = 1024 / 6
        for i in range(6):
            span = ink_span(i * cell + 4, 87, (i + 1) * cell - 4, 114)
            self.assertGreaterEqual(span, 6, f"strip cell {i} ink {span}px")
        lead_xs = [L["margin"] + i * (L["lead_w"] + L["gutter_lead"])
                   for i in range(3)]
        for x in lead_xs:
            span = ink_span(x + 8, 280, x + 328, 342)
            self.assertGreaterEqual(span, 12, f"lead head ink {span}px at {x}")
        for r, my in enumerate((L["med_y1"], L["med_y2"])):
            for c in range(5):
                x = L["margin"] + c * (L["med_w"] + L["gutter_med"])
                span = ink_span(x + 8, my + 78, x + 194, my + 124)
                self.assertGreaterEqual(span, 8,
                                        f"med head ink {span}px r{r}c{c}")
        # Layer C: lead bands >=12%, medium bands >=20% non-white
        # pixels at 300px (v3 objects are bigger fractions).
        zones = [(x, L["leads_y"], L["lead_w"], R.SCENE_H_LEAD, 0.12)
                 for x in lead_xs]
        for my in (L["med_y1"], L["med_y2"]):
            for c in range(5):
                x = L["margin"] + c * (L["med_w"] + L["gutter_med"])
                zones.append((x, my, L["med_w"], R.SCENE_H_MED, 0.20))
        for x, y, w, h, floor in zones:
            total = hit = 0
            for yy in range(int(y * s), int((y + h) * s)):
                for xx in range(int(x * s), int((x + w) * s)):
                    r, g, b = small.getpixel((xx, yy))
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    total += 1
                    if abs(lum - 255) > 40:
                        hit += 1
            self.assertGreaterEqual(hit / total, floor,
                                    f"scene contrast at ({x},{y}) {hit/total:.2f}")
        px = list(img.getdata())
        density = sum(1 for r, g, b in px
                      if 0.299 * r + 0.587 * g + 0.114 * b < 100) / len(px)
        self.assertGreaterEqual(density, 0.08, f"dark density {density:.3f}")
        self.assertLessEqual(density, 0.38, f"dark density {density:.3f}")

    def test_scenes_stay_inside(self):
        from PIL import Image, ImageDraw
        rects = {"lead": (336, 99), "med": (202, 60)}
        lead_scenes = {p["scene"] for p in R.PANELS[:3]}
        for name, fn in R.SCENES.items():
            w, h = rects["lead"] if name in lead_scenes else rects["med"]
            img = Image.new("RGB", (w + 40, h + 40), (255, 255, 255))
            fn(ImageDraw.Draw(img), 20, 20, w, h)
            for yy in range(h + 40):
                for xx in range(w + 40):
                    if 20 <= xx <= 20 + w and 20 <= yy <= 20 + h:
                        continue
                    self.assertEqual(img.getpixel((xx, yy)), (255, 255, 255),
                                     f"scene {name} paints outside rect")

    def test_no_thin_arcs(self):
        with open(os.path.join(HERE, "render.py")) as fh:
            src = fh.read()
        self.assertNotIn(".arc(", src, "thin arcs are banned by the plan")
        # Scene strokes stay >=3px (map leader/outline 1px exempt):
        # every thick() call inside a scene function uses width >= 3.
        scene_src = src.split("# ---------- panel scenes")[1]
        scene_src = scene_src.split("# ---------- page layout")[0]
        for wdt in re.findall(r"thick\(d,[^)]*?,\s*([0-9.]+)\)", scene_src):
            self.assertGreaterEqual(float(wdt), 3,
                                    f"scene stroke {wdt}px below 3px")


class TestV2(unittest.TestCase):
    def ink_w(self, d, text, fnt):
        b = d.textbbox((0, 0), text, font=fnt)
        return b[2] - b[0]

    def test_badge_circle_geometry(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        O = R.OVERLAY
        self.assertNotIn("chip_dy", O, "v3 has no chip pill overlay")
        bf = R.font(R.SANS_B, R.FS["badge"])
        for p in R.PANELS:
            lead = p["n"] <= 3
            w = R.LAYOUT["lead_w"] if lead else R.LAYOUT["med_w"]
            sh = R.SCENE_H_LEAD if lead else R.SCENE_H_MED
            badge_w = d.textlength(p["badge"], font=bf) + 2 * O["pad"]
            self.assertLessEqual(badge_w, 140 if lead else 120,
                                 f"panel {p['n']} badge pill too wide")
            badge = (O["badge_x"], O["badge_y"],
                     O["badge_x"] + badge_w, O["badge_y"] + O["badge_h"])
            circ = (w + O["num_dx"] - O["num_r"], O["num_y"] - O["num_r"],
                    w + O["num_dx"] + O["num_r"], O["num_y"] + O["num_r"])

            def overlap(a, b):
                return not (a[2] <= b[0] or b[2] <= a[0] or
                            a[3] <= b[1] or b[3] <= a[1])

            for name, r in (("badge", badge), ("circle", circ)):
                self.assertTrue(0 <= r[0] and r[2] <= w and
                                0 <= r[1] and r[3] <= sh,
                                f"panel {p['n']} {name} escapes scene band")
            self.assertFalse(overlap(badge, circ), f"panel {p['n']} badge/circle")

    def test_kickers_fit(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        kf = R.font(R.SANS_B, R.FS["label"])
        for p in R.PANELS:
            tw = R.LAYOUT["lead_text_w"] if p["n"] <= 3 else R.LAYOUT["med_text_w"]
            self.assertLessEqual(self.ink_w(d, kicker_of(p), kf), tw,
                                 f"kicker overflow panel {p['n']}")
            self.assertIn(p["region"], R.REGION_COLORS)

    def test_badge_all_panels(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        bf = R.font(R.SANS_B, R.FS["badge"])
        for p in R.PANELS:
            self.assertTrue(p["badge"].strip(), f"panel {p['n']} badge empty")
            pill = d.textlength(p["badge"], font=bf) + 12
            cap = 140 if p["n"] <= 3 else 120
            self.assertLessEqual(pill, cap, f"panel {p['n']} badge pill {pill:.0f}px")
        self.assertEqual(panel(2)["badge"], "8 HOSTAGES DEAD")

    def test_also_segments(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.assertEqual(R.ALSO_BG, (18, 32, 54), "ALSO panel must be navy")
        self.assertEqual(len(R.ALSO), 18)
        self.assertEqual([a["n"] for a in R.ALSO[:9]], list(range(14, 23)))
        self.assertEqual([a["n"] for a in R.ALSO[9:]], list(range(23, 32)))
        hf = R.font(R.SANS, R.FS["also"])
        for a in R.ALSO:
            head_w = d.textlength(a["head"], font=hf)
            peg = R.also_peg(a)
            peg_w = d.textlength(peg, font=hf)
            # Dot gaps 4/3 in v3 (ALSO 29's Fri suffix needs the
            # 9px); number/code/headline offsets stay 0/17/48.
            peg_end = 48 + head_w + 4 + 3 + peg_w
            outlet_w = d.textlength(a["outlet"], font=hf)
            self.assertLessEqual(peg_end + 7, 350 - outlet_w,
                                 f"ALSO {a['n']} peg crowds outlet")
            self.assertIn(a["region"], R.REGION_TINTS)
            self.assertIn(a["chip"], R.CHIP_TINTS)

    def test_pin_region_colors(self):
        self.assertEqual(R.PIN_R, 9)
        self.assertEqual(R.DOT_R, 4)
        for p in R.PANELS:
            self.assertEqual(R.pin_color(p["n"]), R.REGION_COLORS[p["region"]],
                             f"pin {p['n']} colour is not its region colour")
        for a in R.ALSO:
            self.assertEqual(R.pin_color(a["n"]), R.REGION_COLORS[a["region"]],
                             f"dot {a['n']} colour is not its region colour")

    def test_masthead_fit(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        seg_f = R.font(R.SERIF_B, R.FS["date"])
        total = sum(d.textlength(s, font=seg_f) for s, _c in R.DATE_SEGMENTS)
        self.assertLessEqual(total, 660, f"date segments {total:.0f}px")
        self.assertLessEqual(12 + total, 720, "date runs into audit box")
        self.assertEqual("".join(s for s, _c in R.DATE_SEGMENTS),
                         "SATURDAY 5 DECEMBER 2026")
        self.assertLessEqual(self.ink_w(d, R.MASTHEAD_SUB,
                                        R.font(R.SANS, R.FS["sub"])), 660)
        self.assertEqual(R.AUDIT_LINES,
                         ["31 STORIES · 10 REGIONS",
                          "ALL DATED SAT 5 DEC 2026",
                          "27 ON 2+ SOURCES · 13 DATE-CHECKS"])
        # Audit box y14..68 inside the 70px masthead (PLAN-v3 8.3):
        # line draws at y17 (16B), y38, y52 (12SB).
        b1 = d.textbbox((736, 17), R.AUDIT_LINES[0],
                        font=R.font(R.SANS_B, R.FS["audit1"]))
        b3 = d.textbbox((736, 52), R.AUDIT_LINES[2],
                        font=R.font(R.SANS_SB, R.FS["audit"]))
        self.assertGreaterEqual(b1[1], 14, "audit line 1 above its box")
        self.assertLessEqual(b3[3], 68, "audit line 3 below its box")

    def test_strip_superscript(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        cell = 1024 / 6
        nf = R.font(R.SANS_B, R.FS["strip_num"])
        sf = R.font(R.SANS_B, R.FS["strip_label"])
        lf = R.font(R.SANS, R.FS["strip_label"])
        S = R.STRIP_OFF
        for value, caption, outlet, ref in R.STRIP:
            group = d.textlength(value, font=nf) + 2 + d.textlength(str(ref), font=sf)
            self.assertLessEqual(group, cell - 4,
                                 f"strip group {value}+{ref} overflows cell")
            # Pixel-row gaps, as measured in PLAN-v2 section 15.5.

            def ink_rows(draw_fn):
                img = Image.new("RGB", (int(cell), 80), (255, 255, 255))
                dd = ImageDraw.Draw(img)
                draw_fn(dd)
                rows, cols = {}, {}
                for yy in range(80):
                    for xx in range(int(cell)):
                        if img.getpixel((xx, yy)) != (255, 255, 255):
                            rows.setdefault(yy, set()).add(xx)
                return rows

            def draw_num(dd):
                x0 = (cell - group) / 2
                dd.text((x0, S["num"]), value, font=nf, fill=R.INK)
                dd.text((x0 + d.textlength(value, font=nf) + 2, S["sup"]),
                        str(ref), font=sf, fill=R.RED)

            def draw_cap(dd):
                w = dd.textlength(caption, font=lf)
                dd.text(((cell - w) / 2, S["caption"]), caption, font=lf,
                        fill=R.INK)

            def draw_out(dd):
                w = dd.textlength(outlet, font=lf)
                dd.text(((cell - w) / 2, S["outlet"]), outlet, font=lf,
                        fill=R.INK)

            num_rows = ink_rows(draw_num)
            cap_rows = ink_rows(draw_cap)
            out_rows = ink_rows(draw_out)
            self.assertLessEqual(max(out_rows), 67, "strip ink hits bottom rule")
            self.assertGreaterEqual(min(cap_rows) - max(num_rows), 1,
                                    f"strip {value}: number/caption gap < 1px")
            self.assertGreaterEqual(min(out_rows) - max(cap_rows), 1,
                                    f"strip {value}: caption/outlet gap < 1px")
            shared = set(cap_rows) & set(out_rows)
            for yy in shared:
                self.assertFalse(cap_rows[yy] & out_rows[yy],
                                 f"strip {value}: caption/outlet column clash")
        # The strip title row must not collide with any superscript:
        # title ink and superscript ink share no column in any row.
        title_img = Image.new("RGB", (1024, 80), (255, 255, 255))
        td = ImageDraw.Draw(title_img)
        td.text((12, S["title"]), R.STRIP_TITLE,
                font=R.font(R.SANS_B, R.FS["strip_title"]), fill=R.INK)
        rf = R.font(R.SANS_SB, R.FS["strip_title"])
        td.text((1012 - td.textlength(R.STRIP_RIGHT, font=rf), S["title"]),
                R.STRIP_RIGHT, font=rf, fill=R.INK)
        sup_img = Image.new("RGB", (1024, 80), (255, 255, 255))
        sd = ImageDraw.Draw(sup_img)
        for i, (value, _cap, _out, ref) in enumerate(R.STRIP):
            vw = sd.textlength(value, font=nf)
            sw = sd.textlength(str(ref), font=sf)
            gx = i * cell + (cell - (vw + 2 + sw)) / 2
            sd.text((gx + vw + 2, S["sup"]), str(ref), font=sf, fill=R.RED)
        for yy in range(80):
            tcols = {xx for xx in range(1024)
                     if title_img.getpixel((xx, yy)) != (255, 255, 255)}
            scols = {xx for xx in range(1024)
                     if sup_img.getpixel((xx, yy)) != (255, 255, 255)}
            self.assertFalse(tcols & scols,
                             f"strip title/superscript clash in row {yy}")

    def test_card_block_gaps(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        L = R.LAYOUT
        ink_cache = {}

        def ink_box(text, fnt, y):
            # True pixel ink rows (textbbox pads some fonts past
            # their glyphs, e.g. SemiBold bottom 16 vs ink 15),
            # drawn at the same fractional offset as the card so
            # half-pixel pitches measure their real rows.
            frac = y - int(y)
            key = (text, fnt.path, fnt.size, frac)
            if key not in ink_cache:
                img = Image.new("RGB", (420, 90), (255, 255, 255))
                dd = ImageDraw.Draw(img)
                dd.text((0, 30 + frac), text, font=fnt, fill=(0, 0, 0))
                rows = [yy - 30 for yy in range(90) for xx in range(420)
                        if img.getpixel((xx, yy)) != (255, 255, 255)]
                ink_cache[key] = (min(rows), max(rows) + 1)
            top, bot = ink_cache[key]
            return int(y) + top, int(y) + bot

        def check(blocks, scene_h, divider_y, card_h, label):
            # blocks: [(name, [(text, font, draw_y), ...], multiline)]
            # v3 floors on pixel ink, in clear rows between ink
            # (PLAN-v3 8.2 counts inclusive rows, so its gap 2 is
            # 1 clear row here): scene->kicker pad >=4 (leads;
            # mediums measure 6), block and divider gaps >=1
            # clear row, bottom pad >=2, and lines never collide
            # in ink pixels (shared rows are allowed only where
            # descenders pass beside ascenders with zero shared
            # pixels). Two J descenders (JUSTICE kicker, Al
            # Jazeera outlet) cost the lead stack 4px against the
            # plan's boxes; no join drops below 1 clear row.
            prev_bottom = None
            for name, lines, multiline in blocks:
                tops, bottoms = [], []
                for text, fnt, y in lines:
                    t, b = ink_box(text, fnt, y)
                    tops.append(t)
                    bottoms.append(b)
                if multiline:
                    # Ink-pixel collision between consecutive
                    # lines must be zero (shared rows with
                    # disjoint columns are clean typography).
                    masks = []
                    for text, fnt, y in lines:
                        frac = y - int(y)
                        img = Image.new("L", (340, 90), 0)
                        dd = ImageDraw.Draw(img)
                        dd.text((0, 30 + frac), text, font=fnt, fill=255)
                        masks.append({(int(y) + yy - 30, xx)
                                      for yy in range(90) for xx in range(340)
                                      if img.getpixel((xx, yy)) > 0})
                    for i in range(1, len(masks)):
                        self.assertFalse(
                            masks[i] & masks[i - 1],
                            f"{label} {name} lines collide in ink pixels")
                if prev_bottom is None:
                    self.assertGreaterEqual(
                        min(tops) - scene_h, 4,
                        f"{label} scene/kicker pad {min(tops) - scene_h:.1f}px")
                else:
                    gap = min(tops) - prev_bottom
                    self.assertGreaterEqual(
                        gap, 1.0, f"{label} block gap before {name} {gap:.1f}px")
                prev_bottom = max(bottoms)
                if name in ("facts", "why"):
                    self.assertGreaterEqual(
                        divider_y - prev_bottom, 1.0,
                        f"{label} {name}/divider gap")
                if name == "src":
                    self.assertGreaterEqual(
                        min(tops) - divider_y, 1.0,
                        f"{label} divider/src gap")
            self.assertGreaterEqual(card_h - prev_bottom, 2,
                                    f"{label} bottom pad {card_h - prev_bottom:.1f}px")

        for p in R.PANELS:
            lead = p["n"] <= 3
            O = R.LEAD_OFF if lead else R.MED_OFF
            tw = L["lead_text_w"] if lead else L["med_text_w"]
            hf = R.font(R.SERIF_B, R.FS["lead_head"] if lead else R.FS["med_head"])
            ff = R.font(R.SANS, R.FS["lead_facts"] if lead else R.FS["med_facts"])
            self.assertTrue(hasattr(R, "src_line"), "v3 needs src_line(p)")
            outlet, seg = R.src_line(p)
            blocks = [
                ("kicker", [(kicker_of(p), R.font(R.SANS_B, R.FS["label"]),
                             O["kicker"])], False),
                ("head", [(ln, hf, O["head"] + i * O["head_pitch"])
                          for i, ln in enumerate(R.wrap(d, p["head"], hf, tw))],
                 True),
                ("facts", [(ln, ff, O["facts"] + i * O["facts_pitch"])
                           for i, ln in enumerate(R.wrap(d, p["facts"], ff, tw))],
                 True),
            ]
            if lead:
                blocks.append(
                    ("why", [(p["why"], R.font(R.SANS_I, R.FS["why"]),
                              O["why"])], False))
            blocks.append(
                ("src", [(outlet, R.font(R.SANS_SB, R.FS["src"]), O["src"]),
                         (seg, R.font(R.SANS_B, R.FS["chip"]), O["src"])],
                 False))
            check(blocks, R.SCENE_H_LEAD if lead else R.SCENE_H_MED,
                  O["divider"], L["lead_h"] if lead else L["med_h"],
                  f"panel {p['n']}")

    def test_no_stale_950(self):
        self.assertNotIn("950", every_text(), "stale midday Reko Diq figure")
        for p in R.PANELS:
            self.assertNotIn("Tunnel fire", p["head"] + p["facts"],
                             "Fujian tunnel must leave the grid in v3")
        for _v, caption, _o, _r in R.STRIP:
            self.assertNotIn("tunnel fire dead", caption,
                             "stale tunnel strip figure")

    def test_panel2_final(self):
        p = panel(2)
        self.assertEqual(
            p["facts"],
            "Fri night to Sat night: 8 hostages dead (3 foreign), "
            "7 gunmen, 1 soldier dead; 1,000+ evacuated. BLF claimed; "
            "officials: BLA-linked.")
        self.assertEqual(p["head"], "Mine siege ends: 8 hostages dead")
        self.assertEqual(p["src"], "AP/Al Jazeera 2026")
        self.assertEqual(p["why"],
                         "Why it matters: 3 of the dead were foreign miners.")
        self.assertEqual(panel(12)["facts"],
                         "Sat floods: 12 camps, 4,000+ hit; aid urged. "
                         "WHO Fri: 570 meningitis suspects since Oct.")
        self.assertEqual(panel(13)["facts"],
                         "Sat report: boats fuel-less, 150 litres in Oct; "
                         "no nets seized along 5,630 km coast.")
        self.assertEqual(panel(9)["facts"],
                         "Sat: stones hit Machado convoy; none hurt. "
                         "First threat since October return.")

    def test_region_contrasts(self):
        def lum(rgb):
            def ch(v):
                v = v / 255
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = rgb
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

        def contrast(a, b):
            hi, lo = max(lum(a), lum(b)), min(lum(a), lum(b))
            return (hi + 0.05) / (lo + 0.05)

        for region, color in R.REGION_COLORS.items():
            # v3: region colour is kicker text on white AND badge
            # fill under white text; both directions need 7:1.
            self.assertGreaterEqual(contrast(R.CARD, color), 7.0,
                                    f"{region} white-on-colour contrast")
            self.assertGreaterEqual(contrast(color, R.CARD), 7.0,
                                    f"{region} colour-on-white contrast")
            self.assertGreaterEqual(contrast(R.REGION_TINTS[region], R.NAVY), 5.5,
                                    f"{region} tint-on-navy contrast")
        for chip, color in R.CHIP_COLORS.items():
            self.assertGreaterEqual(contrast(color, R.CARD), 7.0,
                                    f"chip {chip} text-on-white contrast")
        self.assertGreaterEqual(contrast(R.PEG_DIM, R.NAVY), 4.5)
        self.assertGreaterEqual(contrast(R.CREAM, R.RED), 4.5)
        self.assertGreaterEqual(contrast(R.INK, R.CARD), 15)
        self.assertEqual(R.DATE_TITLE_COLOR, R.CREAM,
                         "DATE CHECK title must be cream, never gold on red")


class TestV3(unittest.TestCase):
    """New v3 tests (PLAN-v3 section 6.1). Pixel thresholds are
    locked from Sesi B's measurements on the v2 render (MI6 navy
    0.191, Gambia gold 0.0053, tanker fire 0.000), never from a
    v3 render of our own."""

    def test_body_floor_13_and_med_head_21(self):
        self.assertTrue(hasattr(R, "BODY_MIN"), "v3 needs BODY_MIN")
        self.assertGreaterEqual(R.BODY_MIN, 13)
        self.assertGreaterEqual(R.FS["med_facts"], 13)
        self.assertGreaterEqual(R.FS["lead_facts"], 13)
        self.assertGreaterEqual(R.FS["why"], 13)
        self.assertGreaterEqual(R.FS["med_head"], 21)
        self.assertGreaterEqual(R.FS["timeline"], 13)

    def test_body_contrast_7(self):
        self.assertGreaterEqual(contrast(R.INK, R.CARD), 7.0)
        self.assertTrue(hasattr(R, "WHY_COLOR"), "v3 needs WHY_COLOR")
        self.assertTrue(hasattr(R, "SRC_DIM"), "v3 needs SRC_DIM")
        self.assertGreaterEqual(contrast(R.WHY_COLOR, R.CARD), 7.0,
                                "WHY text contrast")
        self.assertGreaterEqual(contrast(R.SRC_DIM, R.CARD), 7.0,
                                "strip outlet / footer contrast")
        for region, color in R.REGION_COLORS.items():
            self.assertGreaterEqual(contrast(color, R.CARD), 7.0,
                                    f"{region} kicker contrast")
            self.assertGreaterEqual(contrast(R.CARD, color), 7.0,
                                    f"{region} badge contrast")
        for chip, color in R.CHIP_COLORS.items():
            self.assertGreaterEqual(contrast(color, R.CARD), 7.0,
                                    f"chip {chip} segment contrast")

    def test_single_pill_overlay(self):
        import inspect
        self.assertNotIn("chip_dy", R.OVERLAY)
        src = inspect.getsource(R.draw_overlay)
        self.assertEqual(src.count("rounded_rectangle"), 1,
                         "exactly one pill (the badge) may overlay a scene")
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        O = R.OVERLAY
        bf = R.font(R.SANS_B, R.FS["badge"])
        for p in R.PANELS:
            w = R.LAYOUT["lead_w"] if p["n"] <= 3 else R.LAYOUT["med_w"]
            sh = R.SCENE_H_LEAD if p["n"] <= 3 else R.SCENE_H_MED
            bw = d.textlength(p["badge"], font=bf) + 2 * O["pad"]
            badge = (O["badge_x"], O["badge_y"],
                     O["badge_x"] + bw, O["badge_y"] + O["badge_h"])
            circ = (w + O["num_dx"] - O["num_r"], O["num_y"] - O["num_r"],
                    w + O["num_dx"] + O["num_r"], O["num_y"] + O["num_r"])
            for name, r in (("badge", badge), ("circle", circ)):
                self.assertTrue(0 <= r[0] and r[2] <= w and
                                0 <= r[1] and r[3] <= sh,
                                f"panel {p['n']} {name} escapes scene band")
            overlap = not (badge[2] <= circ[0] or circ[2] <= badge[0] or
                           badge[3] <= circ[1] or circ[3] <= badge[1])
            self.assertFalse(overlap, f"panel {p['n']} badge/circle overlap")

    def test_chip_on_source_line(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.assertTrue(hasattr(R, "src_line"), "v3 needs src_line(p)")
        of = R.font(R.SANS_SB, R.FS["src"])
        cf = R.font(R.SANS_B, R.FS["chip"])
        for p in R.PANELS:
            outlet, seg = R.src_line(p)
            self.assertIn("2026", outlet, f"panel {p['n']} outlet lacks year")
            want = R.CHIP_SHORT[p["chip"]] + "·" + R.PEG_SHORT[p["peg"]]
            self.assertTrue(seg.startswith(want),
                            f"panel {p['n']} segment {seg!r} != {want!r}...")
            tw = (R.LAYOUT["lead_text_w"] if p["n"] <= 3
                  else R.LAYOUT["med_text_w"])
            ow = d.textlength(outlet, font=of)
            sw = d.textlength(seg, font=cf)
            # Segment right-aligned to tx+text_w; the outlet ->
            # segment gap must stay >=3px (0.6 float tolerance).
            self.assertLessEqual(ow + sw + 3, tw + 0.6,
                                 f"panel {p['n']} source line crowds: "
                                 f"{ow:.1f}+{sw:.1f} in {tw}")
        self.assertEqual(R.src_line(panel(3))[1], "CONF·SAT 19:17 UTC")
        self.assertEqual(R.src_line(panel(12))[1], "REP·SAT")
        self.assertEqual(R.src_line(panel(10))[1], "OFF·SAT")

    def test_panel6_f1_and_fujian_datecheck(self):
        p6 = panel(6)
        self.assertEqual(p6["region"], "MIDDLE EAST")
        self.assertEqual(p6["topic"], "FORMULA 1")
        self.assertEqual(p6["scene"], "f1")
        self.assertIn("Hadjar", p6["head"])
        self.assertIn("pole", p6["head"])
        for token in ("1:23.956", "0.117s", "Antonelli", "Sat", "Red Bull"):
            self.assertIn(token, p6["facts"], f"panel 6 facts lack {token!r}")
        self.assertEqual(p6["badge"], "FIRST POLE")
        self.assertEqual(p6["chip"], "CONFIRMED")
        self.assertEqual(p6["peg"], "TODAY")
        self.assertEqual(R.STRIP[4], ("1:23.956", "Hadjar pole lap, Abu Dhabi",
                                      "AP/Formula1 2026", 6))
        # The lap time is printed by Formula1.com, not by AP, so
        # the strip outlet must name Formula1 (PLAN-v3 2.3 patch).
        self.assertIn("Formula1", R.STRIP[4][2])
        for p in R.PANELS:
            self.assertNotIn("Tunnel fire", p["head"] + p["facts"])
        self.assertEqual(len(R.DATE_ITEMS), 13)
        fujian = [i for i in R.DATE_ITEMS if "Fujian" in i]
        self.assertEqual(fujian, ["Fujian tunnel Fri, toll Sat"])
        self.assertNotIn("26", [s[0] for s in R.STRIP])

    def test_timeline_five_13px(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.assertEqual(len(R.TIMELINE), 5)
        self.assertGreaterEqual(R.FS["timeline"], 13)
        self.assertEqual(
            timeline_label(),
            "04:56 Fujairah tanker (7) · 08:00 Gambia polls (5) · "
            "10:43 Reko Diq reported (2) · "
            "14:00 Abu Dhabi qualifying Q1 (6) · "
            "19:17 Hasan executed (3)")
        w = d.textlength(timeline_label(),
                         font=R.font(R.SANS_SB, R.FS["timeline"]))
        self.assertLessEqual(w, 964, f"timeline label {w:.0f}px over 964")
        xs = []
        for t, _name, _n in R.TIMELINE:
            mins = int(t[:2]) * 60 + int(t[3:])
            xs.append(round(48 + mins / 1440 * 964))
        self.assertEqual(xs, [246, 369, 478, 610, 823])

    def test_card_padding_8(self):
        import inspect
        L = R.LAYOUT
        self.assertEqual(L.get("card_pad"), 8)
        self.assertEqual(L["lead_text_w"], 320)
        self.assertEqual(L["med_text_w"], 186)
        self.assertEqual(L["lead_w"] - 2 * L["card_pad"], L["lead_text_w"])
        self.assertEqual(L["med_w"] - 2 * L["card_pad"], L["med_text_w"])
        src = inspect.getsource(R.draw_panel)
        self.assertIn("card_pad", src,
                      "draw_panel must place text at x + card_pad")
        self.assertIn("x + w - pad", src,
                      "divider must run x+pad .. x+w-pad")

    def test_scene_objects_specific(self):
        self.assertTrue(hasattr(R, "SCENE_SPEC"), "v3 needs SCENE_SPEC")
        spec = R.SCENE_SPEC
        self.assertGreaterEqual(spec["gambia"]["drum_w_frac"], 0.40)
        self.assertGreaterEqual(spec["gambia"]["marble_r"], 7)
        self.assertTrue(spec["gambia"]["booth"])
        self.assertGreaterEqual(spec["tanker"]["hull_w_frac"], 0.78)
        self.assertGreaterEqual(spec["tanker"]["flame_h"], 30)
        self.assertGreaterEqual(spec["mi6"]["screen_w_frac"], 0.65)
        self.assertGreaterEqual(spec["mi6"]["screen_y0"], 22)
        self.assertGreaterEqual(spec["mi6"]["figure_px"], 22)
        self.assertEqual(spec["gaza"]["tents"], 2)
        self.assertGreaterEqual(spec["gaza"]["rain_lines"], 6)
        self.assertGreaterEqual(spec["gaza"]["mattress_w_frac"], 0.29)
        self.assertGreaterEqual(spec["f1"]["car_w_frac"], 0.60)
        self.assertGreaterEqual(spec["f1"]["board_px"], 18)
        # Pixel fractions on the rendered bands (thresholds locked
        # from Sesi B's v2 measurements, see class docstring).
        img = R.render()
        L = R.LAYOUT

        def band_frac(n, pred):
            j = n - 4
            r, c = divmod(j, 5)
            x = int(L["margin"] + c * (L["med_w"] + L["gutter_med"]))
            y = L["med_y1"] if r == 0 else L["med_y2"]
            hit = total = 0
            for yy in range(y, y + R.SCENE_H_MED):
                for xx in range(x, x + L["med_w"]):
                    total += 1
                    if pred(img.getpixel((xx, yy))):
                        hit += 1
            return hit / total

        navy = band_frac(10, lambda px: px[2] > 40 and px[0] < 60 and px[1] < 80)
        self.assertGreaterEqual(navy, 0.30, f"MI6 navy fraction {navy:.3f}")
        gold = band_frac(5, lambda px: px[0] > 200 and px[1] > 150 and px[2] < 110)
        self.assertGreaterEqual(gold, 0.009, f"Gambia gold fraction {gold:.4f}")
        fire = band_frac(7, lambda px: px[0] > 180 and px[1] < 140 and px[2] < 80)
        self.assertGreaterEqual(fire, 0.03, f"tanker fire fraction {fire:.3f}")

    def test_date_audit_markers(self):
        p12 = panel(12)
        for token in ("Sat floods", "WHO Fri", "meningitis", "since Oct"):
            self.assertIn(token, p12["facts"], f"panel 12 lacks {token!r}")
        self.assertEqual(p12["peg"], "TODAY")
        self.assertTrue(hasattr(R, "src_line"), "v3 needs src_line(p)")
        self.assertEqual(R.src_line(p12)[1], "REP·SAT")
        for p in R.PANELS:
            self.assertNotEqual(p["peg"], "UPDATE",
                                f"grid panel {p['n']} still UPDATE")
        also = {a["n"]: a for a in R.ALSO}
        self.assertEqual(also[29]["suffix"], "Fri")
        self.assertEqual(also[26]["suffix"], "local")
        for token in ("Fri night", "Sat night"):
            self.assertIn(token, panel(2)["facts"])
        self.assertIn("04:56 UTC", panel(7)["facts"])
        self.assertIn("Fri: 3 hurt", panel(7)["facts"])

    def test_scene_overlay_free(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.assertTrue(hasattr(R, "SCENE_SPEC"), "v3 needs SCENE_SPEC")
        bf = R.font(R.SANS_B, R.FS["badge"])
        circle = (176, 4, 198, 26)
        want_rects = {
            "gambia": {"booth": (8, 22, 40, 20), "marble": (105, 6, 14, 14),
                       "flag": (167, 30, 28, 15)},
            "tanker": {"superstructure": (28, 22, 30, 26),
                       "flame": (140, 18, 24, 30)},
            "mi6": {"screen": (8, 22, 132, 36), "helmets": (144, 30, 56, 20)},
            "gaza": {"tent_peaks": (8, 24, 142, 26),
                     "mattress": (122, 14, 58, 10)},
            "f1": {"board": (142, 10, 36, 24), "board_text": (150, 14, 22, 18),
                   "car": (14, 22, 126, 38)},
        }
        # Declared corner overlaps (width px) with the number
        # circle: Gaza mattress 4px, F1 board 2px (PLAN-v3 5.4/5.5).
        corner_ok = {("gaza", "mattress"): 4, ("f1", "board"): 2}
        scene_panel = {"gambia": 5, "tanker": 7, "mi6": 10, "gaza": 12,
                       "f1": 6}
        for scene, rects in want_rects.items():
            spec_rects = R.SCENE_SPEC[scene]["rects"]
            p = panel(scene_panel[scene])
            bw = d.textlength(p["badge"], font=bf) + 12
            badge = (4, 4, 4 + bw, 20)
            for name, want in rects.items():
                self.assertIn(name, spec_rects,
                              f"{scene} spec lacks rect {name}")
                x, y, w, h = spec_rects[name]
                self.assertEqual((x, y, w, h), want,
                                 f"{scene}.{name} rect drifted from PLAN")
                r = (x, y, x + w, y + h)
                for oname, o in (("badge", badge), ("circle", circle)):
                    iw = min(r[2], o[2]) - max(r[0], o[0])
                    ih = min(r[3], o[3]) - max(r[1], o[1])
                    if iw > 0 and ih > 0:
                        allowed = corner_ok.get((scene, name), 0)
                        self.assertLessEqual(
                            iw, allowed,
                            f"{scene}.{name} hidden under {oname} by {iw:.0f}px")


if __name__ == "__main__":
    unittest.main()
