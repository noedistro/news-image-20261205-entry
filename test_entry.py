#!/usr/bin/env python3
"""Tests for the news-image-20261205 entry (v1).

Written from the kit RULES.txt and PLAN sections 6 and 8 before
the renderer: whole-PNG gate with CRCs, size and dimension caps,
byte-identical double runs, mounted-output behaviour, stdlib-only
entrypoint, 31 sourced stories with chips and date pegs, the
12-item DATE CHECK bar, an 11.5px font floor, ink-fit against the
panel widths, tier geometry summing to 1024, map pin spacing and
offsets, facts contrast, and 300px legibility measured as ink.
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


def story_blob(p):
    return " ".join([p["head"], p["facts"], p["why"], p["badge"], p["src"]])


def every_text():
    parts = [story_blob(p) for p in R.PANELS]
    parts += [R.also_line(a) for a in R.ALSO]
    parts += list(R.DATE_ITEMS)
    parts += [R.MASTHEAD_DATE, R.MASTHEAD_SUB, R.AUDIT_STRIP,
              R.DATE_TITLE, R.FOOTER1, R.FOOTER2, R.ALSO_TITLE,
              R.MAP_TITLE]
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
            for key in ("region", "head", "facts", "src"):
                self.assertTrue(p[key].strip(), f"panel {p['n']} missing {key}")
            if p["n"] <= 3:
                self.assertTrue(p["badge"].strip(), f"lead {p['n']} missing badge")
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
        self.assertIn("950", story_blob(panel(2)))
        self.assertIn("19:17", story_blob(panel(3)))

    def test_update_origin_days_shown(self):
        for p in R.PANELS:
            blob = story_blob(p)
            if p["peg"] == "UPDATE":
                self.assertTrue(any(t in blob for t in
                                    ("Fri", "Thu", "Sat appeal", "mid-Oct")),
                                f"panel {p['n']} UPDATE hides origin day")
            if p["peg"] == "TODAY":
                self.assertTrue(any(t in blob for t in
                                    ("Sat", "TODAY")),
                                f"panel {p['n']} TODAY lacks Saturday evidence")
        for a in R.ALSO:
            if a["peg"] == "UPDATE":
                self.assertTrue(any(t in R.also_line(a) for t in
                                    ("Fri", "Thu", "UPD")),
                                f"ALSO {a['n']} UPDATE hides origin")
            if a["peg"] == "AHEAD":
                self.assertIn("Mon", R.also_line(a),
                              f"ALSO {a['n']} AHEAD must name its day")

    def test_two_sided_claims(self):
        self.assertIn("BLF", story_blob(panel(2)))
        self.assertIn("BLA", story_blob(panel(2)))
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
        self.assertIn("Thu", R.also_line(row))

    def test_strip_numbers_saturday(self):
        values = [s[0] for s in R.STRIP]
        self.assertEqual(values, ["12", "950", "1,146,474", "19:17 UTC",
                                  "26", "12"])
        self.assertEqual([s[2] for s in R.STRIP], [1, 2, 5, 3, 6, 12])
        for value, _label, card_n in R.STRIP:
            token = value.replace(" UTC", "")
            self.assertIn(token, story_blob(panel(card_n)),
                          f"strip value {value} missing from card {card_n}")

    def test_timeline_utc(self):
        times = [t[0] for t in R.TIMELINE]
        self.assertEqual(times, ["04:56", "08:00", "10:43", "14:53",
                                 "19:17", "23:59"])
        self.assertEqual([t[2] for t in R.TIMELINE], [7, 5, 2, 1, 3, 25])

    def test_date_check_twelve(self):
        self.assertGreaterEqual(len(R.DATE_ITEMS), 8)
        self.assertEqual(len(R.DATE_ITEMS), 12)
        joined = " ".join(R.DATE_ITEMS)
        for token in ("Bolton", "Holiday", "Tunisia", "Gukesh", "Siegel",
                      "Brazil", "Mercosur", "CELAC", "Papua"):
            self.assertIn(token, joined, f"DATE CHECK lost {token}")
        for item in R.DATE_ITEMS:
            self.assertTrue(any(t in item for t in
                                ("Fri", "Wed", "Thu", "Nov", "Mon", "Dec")),
                            f"DATE CHECK item lacks a day: {item}")


class TestCraft(unittest.TestCase):
    def ink_w(self, d, text, fnt):
        b = d.textbbox((0, 0), text, font=fnt)
        return b[2] - b[0]

    def test_font_floor(self):
        self.assertGreaterEqual(R.FONT_MIN, 11.5)
        for key, size in R.FS.items():
            self.assertGreaterEqual(size, 11.5, f"font {key} below floor")
        with open(os.path.join(HERE, "render.py")) as fh:
            src = fh.read()
        sizes = [float(s) for s in re.findall(r"font\([A-Z_]+,\s*([0-9.]+)\)", src)]
        sizes += [float(s) for s in re.findall(r"FS\[.+\]\s*=\s*([0-9.]+)", src)]
        for s in sizes:
            self.assertGreaterEqual(s, 11.5, f"literal font size {s} below floor")
        self.assertGreaterEqual(R.FS["lead_head"], 30)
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
            self.assertLessEqual(len(R.wrap(d, p["head"], hf, L["lead_text_w"])), 2,
                                 f"lead {p['n']} headline wraps past 2 lines")
            ff = R.font(R.SANS, R.FS["lead_facts"])
            lines = R.wrap(d, p["facts"], ff, L["lead_text_w"])
            self.assertLessEqual(len(lines), 4, f"lead {p['n']} facts overflow")
            for ln in lines:
                self.assertLessEqual(self.ink_w(d, ln, ff), L["lead_text_w"])
            wf = R.font(R.SANS_I, R.FS["why"])
            self.assertLessEqual(len(R.wrap(d, p["why"], wf, L["lead_text_w"])), 1,
                                 f"lead {p['n']} why wraps")
            sf = R.font(R.SANS_SB, R.FS["src"])
            self.assertLessEqual(self.ink_w(d, p["src"], sf), L["lead_text_w"],
                                 f"lead {p['n']} source overflow")
        for p in R.PANELS[3:]:
            hf = R.font(R.SERIF_B, R.FS["med_head"])
            self.assertLessEqual(len(R.wrap(d, p["head"], hf, L["med_text_w"])), 2,
                                 f"panel {p['n']} headline wraps past 2 lines")
            ff = R.font(R.SANS, R.FS["med_facts"])
            lines = R.wrap(d, p["facts"], ff, L["med_text_w"])
            self.assertLessEqual(len(lines), 4, f"panel {p['n']} facts overflow")
            for ln in lines:
                self.assertLessEqual(self.ink_w(d, ln, ff), L["med_text_w"])
            sf = R.font(R.SANS_SB, R.FS["src"])
            self.assertLessEqual(len(R.wrap(d, p["src"], sf, L["med_text_w"])), 2,
                                 f"panel {p['n']} source wraps past 2 lines")

    def test_ink_fit_bars(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        L = R.LAYOUT
        self.assertLessEqual(self.ink_w(d, R.MASTHEAD_DATE,
                                        R.font(R.SERIF_B, R.FS["date"])), 1000)
        self.assertLessEqual(self.ink_w(d, R.AUDIT_STRIP,
                                        R.font(R.SANS_SB, R.FS["audit"])), 1000)
        af = R.font(R.SANS, R.FS["also"])
        for a in R.ALSO:
            self.assertLessEqual(self.ink_w(d, R.also_line(a), af), L["also_text_w"],
                                 f"ALSO {a['n']} line overflow")
        df = R.font(R.SANS, R.FS["date_check"])
        body = R.DATE_TITLE + " " + " · ".join(R.DATE_ITEMS)
        self.assertLessEqual(len(R.wrap(d, body, df, 1000)), 2,
                             "DATE CHECK wraps past 2 lines")
        for foot in (R.FOOTER1, R.FOOTER2):
            self.assertLessEqual(self.ink_w(d, foot, R.font(R.SANS, R.FS["footer"])),
                                 1000, "footer overflow")
        cell_w = 1000 / 6
        for value, label, _n in R.STRIP:
            self.assertLessEqual(self.ink_w(d, value, R.font(R.SANS_B, R.FS["strip_num"])),
                                 cell_w, f"strip value {value} overflow")
            for ln in label.split("\n"):
                self.assertLessEqual(self.ink_w(d, ln, R.font(R.SANS, R.FS["strip_label"])),
                                     cell_w, f"strip label {ln!r} overflow")

    def test_tier_geometry(self):
        L = R.LAYOUT
        tiers = [L["masthead_h"], L["strip_h"], L["timeline_h"], L["lead_h"],
                 L["med_h"], L["med_h"], L["bottom_h"], L["date_h"], L["footer_h"]]
        self.assertEqual(tiers, [78, 50, 20, 260, 170, 170, 158, 30, 26])
        self.assertEqual(sum(tiers), 962)
        self.assertEqual(L["gap_total"], 62)
        self.assertEqual(sum(tiers) + L["gap_total"], 1024)
        ys = [L["masthead_y"], L["strip_y"], L["timeline_y"], L["leads_y"],
              L["med_y1"], L["med_y2"], L["bottom_y"], L["date_y"], L["footer_y"]]
        for i in range(len(ys) - 1):
            self.assertGreater(ys[i + 1], ys[i] + tiers[i] - 1)
        self.assertEqual(ys[-1] + tiers[-1], 1024)

    def test_scene_heights(self):
        self.assertEqual(R.SCENE_H_LEAD, 64)
        self.assertEqual(R.SCENE_H_MED, 30)
        self.assertEqual(len(R.SCENES), 31)
        for p in R.PANELS:
            self.assertIn(p["scene"], R.SCENES)

    def test_map_pins(self):
        L = R.LAYOUT
        self.assertEqual((L["map_w"], L["map_h"]), (300, 158))
        self.assertEqual(sorted(R.PINS), list(range(1, 32)))
        numbered = {}
        for n, (px, py, gx, gy) in R.PINS.items():
            off = math.hypot(px - gx, py - gy)
            self.assertLessEqual(off, 22, f"pin {n} offset {off:.1f} over 22px")
            self.assertGreaterEqual(px, 4)
            self.assertLessEqual(px, 296)
            self.assertGreaterEqual(py, 4)
            self.assertLessEqual(py, 154)
            if n <= 13:
                numbered[n] = (px, py)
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

    def test_facts_contrast(self):
        def lum(rgb):
            def ch(v):
                v = v / 255
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = rgb
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        contrast = (lum(R.CARD) + 0.05) / (lum(R.INK) + 0.05)
        self.assertGreaterEqual(contrast, 15, f"facts contrast {contrast:.2f}:1")

    def test_300px_ink(self):
        from PIL import Image
        img = R.render()
        small = img.resize((300, 300), Image.LANCZOS)
        s = 300 / 1024
        L = R.LAYOUT

        def ink_span(x0, y0, x1, y1, light=False):
            rows = []
            for yy in range(max(0, y0), min(300, y1)):
                for xx in range(max(0, x0), min(300, x1)):
                    r, g, b = small.getpixel((xx, yy))
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    if (lum > 150) if light else (lum < 190):
                        rows.append(yy)
                        break
            return (max(rows) - min(rows) + 1) if rows else 0

        # Cap-height ink of the 44px date measures 9px at 300px
        # wide (44 * 0.7 cap ratio * 300/1024); 9px caps stay legible.
        date_span = ink_span(4, int(2 * s), int(700 * s), int(60 * s), light=True)
        self.assertGreaterEqual(date_span, 9, f"date ink {date_span}px at 300px")
        strip_span = ink_span(4, int(L["strip_y"] * s), int(170 * s),
                              int((L["strip_y"] + 40) * s))
        self.assertGreaterEqual(strip_span, 7, f"strip ink {strip_span}px at 300px")
        head_span = ink_span(4, int((L["leads_y"] + 100) * s), int(330 * s),
                             int((L["leads_y"] + 165) * s))
        self.assertGreaterEqual(head_span, 6, f"lead head ink {head_span}px at 300px")
        px = list(img.getdata())
        density = sum(1 for r, g, b in px
                      if 0.299 * r + 0.587 * g + 0.114 * b < 100) / len(px)
        self.assertGreaterEqual(density, 0.05, f"dark density {density:.3f}")
        self.assertLessEqual(density, 0.20, f"dark density {density:.3f}")

    def test_scenes_stay_inside(self):
        from PIL import Image, ImageDraw
        for name, fn in R.SCENES.items():
            img = Image.new("RGB", (360, 130), (255, 255, 255))
            fn(ImageDraw.Draw(img), 30, 20, 300, 90)
            for yy in range(130):
                for xx in range(360):
                    if 30 <= xx <= 330 and 20 <= yy <= 110:
                        continue
                    self.assertEqual(img.getpixel((xx, yy)), (255, 255, 255),
                                     f"scene {name} paints outside rect")

    def test_no_thin_arcs(self):
        with open(os.path.join(HERE, "render.py")) as fh:
            src = fh.read()
        self.assertNotIn(".arc(", src, "thin arcs are banned by the plan")


if __name__ == "__main__":
    unittest.main()
