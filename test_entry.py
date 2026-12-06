#!/usr/bin/env python3
"""Tests for the news-image-20261205 entry (v2).

Written from the kit RULES.txt and PLAN-v2 sections 14-15 before
the v2 renderer: whole-PNG gate with CRCs, size and dimension
caps, byte-identical double runs, mounted-output behaviour,
stdlib-only entrypoint, 31 sourced stories with chips, date pegs,
kickers and badges, the 12-item DATE CHECK bar, a 12px font
floor, ink-fit against the panel widths, tier geometry summing
to 1024, scene bands at 38.2%/35.4% of card height, map pin
spacing, offsets and land/sea truth, region colour contrasts,
and 300px legibility in three measured layers. Geometry and
offsets are read from the renderer's own constants (LAYOUT, FS,
LEAD_OFF, MED_OFF, STRIP_OFF, OVERLAY, REGION_COLORS, PINS,
LAND) so the tests lock the same numbers the drawing uses.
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


def story_blob(p):
    return " ".join([kicker_of(p), p["head"], p["facts"], p["why"],
                     p["badge"], p["src"]])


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
            self.assertIn(p["peg"], p["src"], f"panel {p['n']} peg not shown")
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
        for token in ("8 hostages", "1,000+", "Sat night", "1 soldier",
                      "Fri night"):
            self.assertIn(token, blob2, f"panel 2 final lacks {token!r}")
        self.assertIn("siege ends", panel(2)["head"])
        self.assertEqual(panel(2)["badge"], "8 HOSTAGES DEAD")
        self.assertIn("Al Jazeera", panel(2)["src"])
        self.assertIn("19:17", story_blob(panel(3)))

    def test_update_origin_days_shown(self):
        for p in R.PANELS:
            blob = story_blob(p)
            if p["peg"] == "UPDATE":
                self.assertTrue(any(t in blob for t in
                                    ("Fri", "Thu", "Oct", "Nov")),
                                f"panel {p['n']} UPDATE hides origin day")
            if p["peg"] == "TODAY":
                self.assertTrue(any(t in blob for t in
                                    ("Sat", "TODAY")),
                                f"panel {p['n']} TODAY lacks Saturday evidence")
        # Panel 12 passes through its facts ("WHO Fri"); panel 2 is
        # TODAY and must not trip the UPDATE branch.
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
        self.assertIn("BLF", story_blob(panel(2)))
        self.assertIn("BLA", story_blob(panel(2)))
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
                                  "26", "12"])
        self.assertEqual([s[3] for s in R.STRIP], [1, 2, 5, 3, 6, 12])
        for value, caption, outlet, card_n in R.STRIP:
            self.assertIn("2026", outlet, f"strip outlet lacks year: {outlet}")
            self.assertTrue(caption.strip())
            self.assertIn(value, story_blob(panel(card_n)),
                          f"strip value {value} missing from card {card_n}")

    def test_timeline_utc(self):
        times = [t[0] for t in R.TIMELINE]
        self.assertEqual(times, ["04:56", "08:00", "10:43", "14:53",
                                 "19:17", "23:59"])
        self.assertEqual([t[2] for t in R.TIMELINE], [7, 5, 2, 1, 3, 25])
        self.assertEqual(
            timeline_label(),
            "04:56 Fujairah tanker (7) · 08:00 Gambia polls (5) · "
            "10:43 Reko Diq reported (2) · 14:53 Ukraine update (1) · "
            "19:17 Hasan executed (3) · 23:59 S. Sudan close (25)")

    def test_date_check_twelve(self):
        self.assertGreaterEqual(len(R.DATE_ITEMS), 8)
        self.assertEqual(len(R.DATE_ITEMS), 12)
        joined = " ".join(R.DATE_ITEMS)
        for token in ("Bolton Fri", "Holiday pardon Wed", "Tunisia boat Fri",
                      "Tuam Fri", "Gukesh G9 Fri", "Siegel Fri",
                      "Brazil GDP Wed", "Mercosur Thu-Fri", "FAA Nov",
                      "CELAC Fri", "Modi visit Fri", "Papua 1 Dec"):
            self.assertIn(token, joined, f"DATE CHECK lost {token}")
        self.assertEqual(R.DATE_TITLE, "DATE CHECK - left out, not 5 Dec:")
        for item in R.DATE_ITEMS:
            self.assertTrue(any(t in item for t in
                                ("Fri", "Wed", "Thu", "Nov", "Mon", "Dec")),
                            f"DATE CHECK item lacks a day: {item}")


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
        self.assertGreaterEqual(R.FS["med_head"], 19)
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
        for p in R.PANELS[:3]:
            hf = R.font(R.SERIF_B, R.FS["lead_head"])
            self.assertEqual(len(R.wrap(d, p["head"], hf, L["lead_text_w"])), 2,
                             f"lead {p['n']} headline not exactly 2 lines")
            ff = R.font(R.SANS, R.FS["lead_facts"])
            lines = R.wrap(d, p["facts"], ff, L["lead_text_w"])
            self.assertLessEqual(len(lines), 3, f"lead {p['n']} facts overflow")
            for ln in lines:
                self.assertLessEqual(self.ink_w(d, ln, ff), L["lead_text_w"])
            wf = R.font(R.SANS_I, R.FS["why"])
            self.assertLessEqual(self.ink_w(d, p["why"], wf), 322,
                                 f"lead {p['n']} why overflow past its bar")
            sf = R.font(R.SANS_SB, R.FS["src"])
            self.assertLessEqual(len(R.wrap(d, p["src"], sf, L["lead_text_w"])), 1,
                                 f"lead {p['n']} source wraps")
            kf = R.font(R.SANS_B, R.FS["label"])
            self.assertLessEqual(self.ink_w(d, kicker_of(p), kf), L["lead_text_w"],
                                 f"lead {p['n']} kicker overflow")
        for p in R.PANELS[3:]:
            hf = R.font(R.SERIF_B, R.FS["med_head"])
            self.assertEqual(len(R.wrap(d, p["head"], hf, L["med_text_w"])), 2,
                             f"panel {p['n']} headline not exactly 2 lines")
            ff = R.font(R.SANS, R.FS["med_facts"])
            lines = R.wrap(d, p["facts"], ff, L["med_text_w"])
            self.assertLessEqual(len(lines), 3, f"panel {p['n']} facts overflow")
            for ln in lines:
                self.assertLessEqual(self.ink_w(d, ln, ff), L["med_text_w"])
            sf = R.font(R.SANS_SB, R.FS["src"])
            self.assertLessEqual(len(R.wrap(d, p["src"], sf, L["med_text_w"])), 1,
                                 f"panel {p['n']} source wraps")
            kf = R.font(R.SANS_B, R.FS["label"])
            self.assertLessEqual(self.ink_w(d, kicker_of(p), kf), L["med_text_w"],
                                 f"panel {p['n']} kicker overflow")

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
        self.assertLessEqual(self.ink_w(d, timeline_label(),
                                        R.font(R.SANS_SB, R.FS["timeline"])), 964)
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
        self.assertEqual(tiers, [74, 74, 20, 262, 181, 181, 160, 30, 29])
        self.assertEqual(sum(tiers), 1011)
        self.assertEqual(L["gaps"], [2, 2, 2, 2, 2, 1, 1, 1])
        self.assertEqual(L["gap_total"], 13)
        self.assertEqual(sum(tiers) + L["gap_total"], 1024)
        ys = [L["masthead_y"], L["strip_y"], L["timeline_y"], L["leads_y"],
              L["med_y1"], L["med_y2"], L["bottom_y"], L["date_y"], L["footer_y"]]
        self.assertEqual(ys, [0, 76, 152, 174, 438, 621, 803, 964, 995])
        for i in range(len(ys) - 1):
            self.assertEqual(ys[i + 1], ys[i] + tiers[i] + L["gaps"][i])
        self.assertEqual(ys[-1] + tiers[-1], 1024)

    def test_scene_heights(self):
        self.assertEqual(R.SCENE_H_LEAD, 100)
        self.assertEqual(R.SCENE_H_MED, 64)
        self.assertGreaterEqual(R.SCENE_H_LEAD / R.LAYOUT["lead_h"], 0.38)
        self.assertGreaterEqual(R.SCENE_H_MED / R.LAYOUT["med_h"], 0.35)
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
        self.assertEqual(leaders, {2, 4, 7, 10, 12, 13, 15, 21, 30, 31},
                         "leader-dot set (Euclidean offset > 4) drifted")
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

        land_stories = {1, 2, 3, 4, 6, 9, 11, 16, 17, 18, 19, 20, 21,
                        23, 25, 26, 27, 30, 31}
        coastal = {5, 7, 10, 12, 13, 22, 28, 29}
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
        self.assertGreaterEqual(cap300(R.SERIF_B, R.FS["med_head"]), 3.5)
        # Layer B: ink row spans after a real downscale, zones per
        # PLAN-v2 section 15.7 (1024-space, floored per edge).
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

        self.assertGreaterEqual(ink_span(12, 8, 663, 56, light=True), 8,
                                "date ink span at 300px")
        cell = 1024 / 6
        for i in range(6):
            span = ink_span(i * cell + 4, 94, (i + 1) * cell - 4, 121)
            self.assertGreaterEqual(span, 6, f"strip cell {i} ink {span}px")
        lead_xs = [L["margin"] + i * (L["lead_w"] + L["gutter_lead"])
                   for i in range(3)]
        for x in lead_xs:
            span = ink_span(x + 4, 290, x + 332, 353)
            self.assertGreaterEqual(span, 12, f"lead head ink {span}px at {x}")
        for r, my in enumerate((L["med_y1"], L["med_y2"])):
            for c in range(5):
                x = L["margin"] + c * (L["med_w"] + L["gutter_med"])
                span = ink_span(x + 4, my + 77, x + 198, my + 119)
                self.assertGreaterEqual(span, 8,
                                        f"med head ink {span}px r{r}c{c}")
        # Layer C: every scene band keeps >=12% non-white pixels.
        zones = [(x, L["leads_y"], L["lead_w"], R.SCENE_H_LEAD)
                 for x in lead_xs]
        for my in (L["med_y1"], L["med_y2"]):
            for c in range(5):
                x = L["margin"] + c * (L["med_w"] + L["gutter_med"])
                zones.append((x, my, L["med_w"], R.SCENE_H_MED))
        for x, y, w, h in zones:
            total = hit = 0
            for yy in range(int(y * s), int((y + h) * s)):
                for xx in range(int(x * s), int((x + w) * s)):
                    r, g, b = small.getpixel((xx, yy))
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    total += 1
                    if abs(lum - 255) > 40:
                        hit += 1
            self.assertGreaterEqual(hit / total, 0.12,
                                    f"scene contrast at ({x},{y}) {hit/total:.2f}")
        px = list(img.getdata())
        density = sum(1 for r, g, b in px
                      if 0.299 * r + 0.587 * g + 0.114 * b < 100) / len(px)
        self.assertGreaterEqual(density, 0.08, f"dark density {density:.3f}")
        self.assertLessEqual(density, 0.38, f"dark density {density:.3f}")

    def test_scenes_stay_inside(self):
        from PIL import Image, ImageDraw
        rects = {"lead": (336, 100), "med": (202, 64)}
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

    def test_chip_overlay_geometry(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        O = R.OVERLAY
        bf = R.font(R.SANS_B, R.FS["badge"])
        cf = R.font(R.SANS_B, R.FS["chip"])
        for p in R.PANELS:
            lead = p["n"] <= 3
            w = R.LAYOUT["lead_w"] if lead else R.LAYOUT["med_w"]
            sh = R.SCENE_H_LEAD if lead else R.SCENE_H_MED
            badge_w = d.textlength(p["badge"], font=bf) + 2 * O["pad"]
            chip_w = d.textlength(p["chip"], font=cf) + 2 * O["pad"]
            badge = (O["badge_x"], O["badge_y"],
                     O["badge_x"] + badge_w, O["badge_y"] + O["badge_h"])
            circ = (w + O["num_dx"] - O["num_r"], O["num_y"] - O["num_r"],
                    w + O["num_dx"] + O["num_r"], O["num_y"] + O["num_r"])
            chip = (w - 4 - chip_w, sh + O["chip_dy"],
                    w - 4, sh + O["chip_dy"] + O["chip_h"])

            def overlap(a, b):
                return not (a[2] <= b[0] or b[2] <= a[0] or
                            a[3] <= b[1] or b[3] <= a[1])

            for name, r in (("badge", badge), ("circle", circ), ("chip", chip)):
                self.assertTrue(0 <= r[0] and r[2] <= w and
                                0 <= r[1] and r[3] <= sh,
                                f"panel {p['n']} {name} escapes scene band")
            self.assertFalse(overlap(badge, circ), f"panel {p['n']} badge/circle")
            self.assertFalse(overlap(badge, chip), f"panel {p['n']} badge/chip")
            self.assertFalse(overlap(circ, chip), f"panel {p['n']} circle/chip")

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
            peg_end = 48 + head_w + 10 + 6 + peg_w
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
                          "27 ON 2+ SOURCES · 12 DATE-CHECKS"])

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
            self.assertLessEqual(max(out_rows), 72, "strip ink hits bottom rule")
            self.assertGreaterEqual(min(cap_rows) - max(num_rows), 1,
                                    f"strip {value}: number/caption gap < 1px")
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

        def ink_box(text, fnt, y):
            b = d.textbbox((0, y), text, font=fnt)
            return b[1], b[3]

        def check(blocks, divider_y, card_h, label):
            # blocks: list of (name, [(text, font, draw_y), ...])
            prev_bottom = None
            for name, lines in blocks:
                tops, bottoms = [], []
                for text, fnt, y in lines:
                    t, b = ink_box(text, fnt, y)
                    tops.append(t)
                    bottoms.append(b)
                for i in range(1, len(lines)):
                    gap = tops[i] - bottoms[i - 1]
                    self.assertGreaterEqual(
                        gap, 1.0, f"{label} {name} line gap {gap:.1f}px")
                if prev_bottom is not None:
                    gap = min(tops) - prev_bottom
                    self.assertGreaterEqual(
                        gap, 1.5, f"{label} block gap before {name} {gap:.1f}px")
                prev_bottom = max(bottoms)
                if name == "facts":
                    self.assertGreaterEqual(divider_y - prev_bottom, 1.5,
                                            f"{label} facts/divider gap")
            self.assertGreaterEqual(card_h - prev_bottom, 2.5,
                                    f"{label} bottom pad {card_h - prev_bottom:.1f}px")

        for p in R.PANELS[:3]:
            O = R.LEAD_OFF
            hf = R.font(R.SERIF_B, R.FS["lead_head"])
            ff = R.font(R.SANS, R.FS["lead_facts"])
            blocks = [
                ("kicker", [(kicker_of(p), R.font(R.SANS_B, R.FS["label"]),
                             O["kicker"])]),
                ("head", [(ln, hf, O["head"] + i * O["head_pitch"])
                          for i, ln in enumerate(R.wrap(d, p["head"], hf, 328))]),
                ("facts", [(ln, ff, O["facts"] + i * O["facts_pitch"])
                           for i, ln in enumerate(R.wrap(d, p["facts"], ff, 328))]),
                ("why", [(p["why"], R.font(R.SANS_I, R.FS["why"]), O["why"])]),
                ("src", [(p["src"], R.font(R.SANS_SB, R.FS["src"]), O["src"])]),
            ]
            check(blocks, O["divider"], R.LAYOUT["lead_h"], f"lead {p['n']}")
        for p in R.PANELS[3:]:
            O = R.MED_OFF
            hf = R.font(R.SERIF_B, R.FS["med_head"])
            ff = R.font(R.SANS, R.FS["med_facts"])
            blocks = [
                ("kicker", [(kicker_of(p), R.font(R.SANS_B, R.FS["label"]),
                             O["kicker"])]),
                ("head", [(ln, hf, O["head"] + i * O["head_pitch"])
                          for i, ln in enumerate(R.wrap(d, p["head"], hf, 194))]),
                ("facts", [(ln, ff, O["facts"] + i * O["facts_pitch"])
                           for i, ln in enumerate(R.wrap(d, p["facts"], ff, 194))]),
                ("src", [(p["src"], R.font(R.SANS_SB, R.FS["src"]), O["src"])]),
            ]
            check(blocks, O["divider"], R.LAYOUT["med_h"], f"med {p['n']}")

    def test_no_stale_950(self):
        self.assertNotIn("950", every_text(), "stale midday Reko Diq figure")

    def test_panel2_final(self):
        p = panel(2)
        self.assertEqual(
            p["facts"],
            "Fri night to Sat night: 8 hostages dead (3 foreign); "
            "7 gunmen, 1 soldier dead; 1,000+ evacuated. BLF claimed; "
            "officials blame BLA-linked group.")
        self.assertEqual(p["head"], "Mine siege ends: 8 hostages dead")
        self.assertEqual(p["src"], "AP/Al Jazeera 2026 · TODAY")
        self.assertEqual(p["why"],
                         "Why it matters: 3 of the dead were foreign miners.")
        self.assertEqual(panel(12)["facts"],
                         "Sat: floods hit 12 camps, 4,000+ affected; aid "
                         "urged. WHO Fri: 570 meningitis suspects in total.")
        self.assertEqual(panel(13)["facts"],
                         "Sat report: patrol boats fuel-less; 150 litres in "
                         "Oct for 5,630 km of coast; no nets seized this year.")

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
            self.assertGreaterEqual(contrast(R.CARD, color), 4.5,
                                    f"{region} white-on-colour contrast")
            self.assertGreaterEqual(contrast(R.REGION_TINTS[region], R.NAVY), 4.5,
                                    f"{region} tint-on-navy contrast")
        for chip, color in R.CHIP_COLORS.items():
            self.assertGreaterEqual(contrast(R.CARD, color), 4.5,
                                    f"chip {chip} contrast")
        self.assertGreaterEqual(contrast(R.PEG_DIM, R.NAVY), 4.5)
        self.assertGreaterEqual(contrast(R.CREAM, R.RED), 4.5)
        self.assertGreaterEqual(contrast(R.INK, R.CARD), 15)
        self.assertEqual(R.DATE_TITLE_COLOR, R.CREAM,
                         "DATE CHECK title must be cream, never gold on red")


if __name__ == "__main__":
    unittest.main()
