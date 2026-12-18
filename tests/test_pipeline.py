#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-function and extraction tests for raw_to_social (no CLI subprocess).

Run from the repository root:
    python -m unittest discover -s raw-to-social/tests -p "test_*.py" -v
"""
from __future__ import annotations

import io
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

import common
import raw_to_social as rts


class TargetDimsTests(unittest.TestCase):
    def test_real_world_dimensions(self):
        # Sony A7R V 3:2 portrait -> 1365x2048, landscape -> 2048x1365
        self.assertEqual(rts.target_dims(6336, 9504, 2048), (1365, 2048))
        self.assertEqual(rts.target_dims(9504, 6336, 2048), (2048, 1365))
        self.assertEqual(rts.target_dims(6336, 9504, 1080), (720, 1080))

    def test_never_upscales(self):
        self.assertEqual(rts.target_dims(400, 600, 2048), (400, 600))
        self.assertEqual(rts.target_dims(600, 400, 2048), (600, 400))
        self.assertEqual(rts.target_dims(2048, 1365, 2048), (2048, 1365))

    def test_custom_long_edge(self):
        self.assertEqual(rts.target_dims(3000, 2000, 1024), (1024, 683))
        self.assertEqual(rts.target_dims(2000, 3000, 1024), (683, 1024))

    def test_exact_long_edge_rounding(self):
        for w, h in [(3000, 2000), (2000, 3000), (9504, 6336), (6336, 9504), (4032, 3024)]:
            for le in (512, 1024, 1600, 2048, 2560):
                if max(w, h) <= le:
                    continue
                tw, th = rts.target_dims(w, h, le)
                self.assertEqual(max(tw, th), le, (w, h, le, tw, th))


class CropBoxTests(unittest.TestCase):
    def test_portrait_4x5_trims_height(self):
        # 2:3 portrait -> 4:5: height 3000 -> 2500
        self.assertEqual(rts.compute_crop_box(2000, 3000, (4, 5), "top"), (0, 0, 2000, 2500))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (4, 5), "center"), (0, 250, 2000, 2750))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (4, 5), "bottom"), (0, 500, 2000, 3000))

    def test_landscape_4x5_trims_width(self):
        # 3:2 landscape -> 4:5: width 3000 -> 1600
        self.assertEqual(rts.compute_crop_box(3000, 2000, (4, 5), "left"), (0, 0, 1600, 2000))
        self.assertEqual(rts.compute_crop_box(3000, 2000, (4, 5), "center"), (700, 0, 2300, 2000))
        self.assertEqual(rts.compute_crop_box(3000, 2000, (4, 5), "right"), (1400, 0, 3000, 2000))

    def test_irrelevant_anchor_falls_back_to_center(self):
        # top/bottom do not move a horizontal crop; left/right do not move a vertical crop
        self.assertEqual(rts.compute_crop_box(3000, 2000, (4, 5), "top"),
                         rts.compute_crop_box(3000, 2000, (4, 5), "bottom"))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (4, 5), "left"),
                         rts.compute_crop_box(2000, 3000, (4, 5), "right"))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (4, 5), "left"), (0, 250, 2000, 2750))

    def test_same_aspect_is_a_noop(self):
        self.assertEqual(rts.compute_crop_box(3000, 2000, (3, 2), "left"), (0, 0, 3000, 2000))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (2, 3), "bottom"), (0, 0, 2000, 3000))

    def test_3x4_portrait(self):
        # 2:3 portrait -> 3:4: height 3000 -> 2667
        self.assertEqual(rts.compute_crop_box(2000, 3000, (3, 4), "top"), (0, 0, 2000, 2667))
        self.assertEqual(rts.compute_crop_box(2000, 3000, (3, 4), "bottom"), (0, 333, 2000, 3000))


class PlanGeometryTests(unittest.TestCase):
    def test_default_sony_portrait(self):
        g = rts.plan_geometry((6336, 9504), None, "center", 2048)
        self.assertIsNone(g["crop"])
        self.assertEqual(g["cropped_dims"], [6336, 9504])
        self.assertEqual(g["out_dims"], [1365, 2048])
        self.assertTrue(g["resized"])
        self.assertEqual(g["warnings"], [])

    def test_4x5_anchors_on_sony_portrait(self):
        # 4:5 on a 2:3 portrait trims height: 9504 -> 7920 (keep bottom => skip top 1584)
        cases = {
            "top": ([0, 0, 6336, 7920], [1638, 2048]),
            "center": ([0, 792, 6336, 8712], [1638, 2048]),
            "bottom": ([0, 1584, 6336, 9504], [1638, 2048]),
        }
        for anchor, (box, out) in cases.items():
            with self.subTest(anchor=anchor):
                g = rts.plan_geometry((6336, 9504), (4, 5), anchor, 2048)
                self.assertEqual(g["crop"]["box"], box)
                self.assertEqual(g["crop"]["dims"], [6336, 7920])
                self.assertEqual(g["out_dims"], out)

    def test_3x4_on_sony_portrait(self):
        # 3:4: height 9504 -> 8448, keep bottom => skip top 1056; output 1536x2048
        g = rts.plan_geometry((6336, 9504), (3, 4), "bottom", 2048)
        self.assertEqual(g["crop"]["box"], [0, 1056, 6336, 9504])
        self.assertEqual(g["out_dims"], [1536, 2048])

    def test_4x5_on_landscape_trims_width(self):
        g = rts.plan_geometry((9504, 6336), (4, 5), "left", 2048)
        self.assertEqual(g["crop"]["box"], [0, 0, 5069, 6336])
        self.assertEqual(g["out_dims"], [1638, 2048])
        g = rts.plan_geometry((9504, 6336), (4, 5), "right", 2048)
        self.assertEqual(g["crop"]["box"], [4435, 0, 9504, 6336])

    def test_no_upscale_warning(self):
        g = rts.plan_geometry((400, 600), None, "center", 2048)
        self.assertEqual(g["out_dims"], [400, 600])
        self.assertFalse(g["resized"])
        self.assertTrue(any("below the target 2048 px; not upscaling" in w for w in g["warnings"]))

    def test_crop_then_no_upscale(self):
        g = rts.plan_geometry((400, 600), (4, 5), "bottom", 2048)
        self.assertEqual(g["crop"]["dims"], [400, 500])
        self.assertEqual(g["out_dims"], [400, 500])


class OrientationTests(unittest.TestCase):
    """rotate_to_display must match Pillow's canonical exif_transpose mapping."""

    def test_matches_pillow_exif_transpose(self):
        for o in range(2, 9):
            with self.subTest(orientation=o):
                ex = Image.Exif()
                ex[274] = o
                buf = io.BytesIO()
                Image.new("RGB", (3, 2), (10, 20, 30)).save(buf, "JPEG", exif=ex.tobytes())
                buf.seek(0)
                with Image.open(buf) as im:
                    im.load()
                    ref = ImageOps.exif_transpose(im)
                    base = im.copy()
                out = rts.rotate_to_display(base, o)
                self.assertEqual(out.size, ref.size)
                self.assertTrue(np.array_equal(np.asarray(out), np.asarray(ref)),
                                f"orientation {o} differs from exif_transpose")

    def test_orientation_8_is_90_ccw(self):
        # stored 3x2:  red    green  blue
        #              yellow cyan   magenta
        # 90 deg CCW:  blue   magenta
        #              green  cyan
        #              red    yellow
        c = common.GRID_COLORS
        im = Image.new("RGB", (3, 2))
        im.putdata([c["red"], c["green"], c["blue"], c["yellow"], c["cyan"], c["magenta"]])
        expected = np.array([
            [[0, 0, 255], [255, 0, 255]],
            [[0, 255, 0], [0, 255, 255]],
            [[255, 0, 0], [255, 255, 0]],
        ], dtype=np.uint8)
        out = rts.rotate_to_display(im, 8)
        self.assertEqual(out.size, (2, 3))
        self.assertTrue(np.array_equal(np.asarray(out), expected))

    def test_orientation_6_is_90_cw(self):
        c = common.GRID_COLORS
        im = Image.new("RGB", (3, 2))
        im.putdata([c["red"], c["green"], c["blue"], c["yellow"], c["cyan"], c["magenta"]])
        expected = np.array([
            [[255, 255, 0], [255, 0, 0]],
            [[0, 255, 255], [0, 255, 0]],
            [[255, 0, 255], [0, 0, 255]],
        ], dtype=np.uint8)
        out = rts.rotate_to_display(im, 6)
        self.assertEqual(out.size, (2, 3))
        self.assertTrue(np.array_equal(np.asarray(out), expected))

    def test_orientation_3_is_180(self):
        c = common.GRID_COLORS
        im = Image.new("RGB", (3, 2))
        im.putdata([c["red"], c["green"], c["blue"], c["yellow"], c["cyan"], c["magenta"]])
        expected = np.array([
            [[255, 0, 255], [0, 255, 255], [255, 255, 0]],
            [[0, 0, 255], [0, 255, 0], [255, 0, 0]],
        ], dtype=np.uint8)
        out = rts.rotate_to_display(im, 3)
        self.assertTrue(np.array_equal(np.asarray(out), expected))

    def test_orientation_1_is_identity(self):
        im = Image.new("RGB", (5, 4), (1, 2, 3))
        out = rts.rotate_to_display(im, 1)
        self.assertIs(out, im)


class SharpenTests(unittest.TestCase):
    def test_flat_image_is_byte_for_byte_unchanged(self):
        # zero luma delta => RGB must not move at all (no YCbCr round-trip shift)
        im = Image.new("RGB", (64, 64), (37, 128, 201))
        out = rts.sharpen_luma(im, 0.8, 55, 3)
        self.assertTrue(np.array_equal(np.asarray(out), np.asarray(im)))

    def test_flat_colour_patches_keep_their_colour(self):
        im = Image.new("RGB", (120, 80), (128, 128, 128))
        for x in range(0, 60):
            for y in range(0, 80):
                im.putpixel((x, y), (200, 40, 40))
        out = rts.sharpen_luma(im, 0.8, 55, 3)
        self.assertEqual(out.getpixel((10, 10)), (200, 40, 40))
        self.assertEqual(out.getpixel((100, 40)), (128, 128, 128))

    def test_edges_are_sharpened(self):
        im = Image.new("L", (64, 64), 80)
        for x in range(32, 64):
            for y in range(64):
                im.putpixel((x, y), 180)
        rgb = Image.merge("RGB", (im, im, im))
        out = np.asarray(rts.sharpen_luma(rgb, 1.0, 100, 0), dtype=np.float32)
        base = np.asarray(rgb, dtype=np.float32)
        # an overshoot/undershoot must appear next to the edge
        diff = np.abs(out[..., 0] - base[..., 0])
        self.assertGreater(float(diff.max()), 5.0)


class PreviewWarningTests(unittest.TestCase):
    def test_full_size_embedded_does_not_warn(self):
        preview, warnings = rts._preview_warnings((9504, 6336), (9504, 6336))
        self.assertFalse(preview)
        self.assertEqual(warnings, [])

    def test_small_embedded_vs_declared_raw_warns(self):
        preview, warnings = rts._preview_warnings((600, 400), (6000, 4000))
        self.assertTrue(preview)
        self.assertTrue(any("preview-sized" in w for w in warnings))

    def test_tiny_embedded_without_raw_dims_warns(self):
        preview, warnings = rts._preview_warnings((1616, 1080), None)
        self.assertTrue(preview)
        self.assertTrue(any("preview-sized" in w for w in warnings))

    def test_medium_embedded_without_raw_dims_does_not_warn(self):
        preview, warnings = rts._preview_warnings((4000, 2667), None)
        self.assertFalse(preview)
        self.assertEqual(warnings, [])


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = common.make_tempdir("rts_extract_")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_largest_embedded_jpeg_is_selected(self):
        full = common.test_jpeg(3000, 2000, [(0, 0, 500, 500, common.RED)])
        prev = common.test_jpeg(600, 400, [(0, 0, 100, 100, common.BLUE)])
        p = common.make_raw(self.tmp / "x.arw", full=full, preview=prev, orientation=8,
                            colorspace=1, model="TST")
        info, blob = rts.load_source(p)
        self.assertEqual(blob, full)
        self.assertEqual(info["embedded"]["dims"], [3000, 2000])
        self.assertEqual(info["embedded"]["method"], "ifd")
        self.assertEqual(info["embedded"]["length"], len(full))
        self.assertEqual(len(info["embedded"]["candidates"]), 2)
        self.assertEqual(info["orientation"], 8)
        self.assertEqual(info["orientation_source"], "ifd")
        self.assertEqual(info["exif_colorspace"], 1)
        self.assertEqual(info["raw_dims"], [3000, 2000])
        self.assertFalse(info["preview_sized"])
        self.assertEqual(info["warnings"], [])

    def test_scan_only_fallback(self):
        full = common.test_jpeg(3000, 2000, [])
        p = common.make_raw(self.tmp / "scan.arw", full=full, scan_only=True, orientation=1)
        info, blob = rts.load_source(p)
        self.assertEqual(blob, full)
        self.assertEqual(info["embedded"]["method"], "soi-scan")
        self.assertEqual(info["embedded"]["dims"], [3000, 2000])
        self.assertIsNotNone(info["raw_dims"])

    def test_preview_only_source_is_flagged(self):
        prev = common.test_jpeg(600, 400, [])
        p = common.make_raw(self.tmp / "prev.arw", full=prev, raw_dims=(6000, 4000))
        info, blob = rts.load_source(p)
        self.assertEqual(info["embedded"]["dims"], [600, 400])
        self.assertTrue(info["preview_sized"])
        self.assertTrue(any("preview-sized" in w for w in info["warnings"]))
        self.assertEqual(info["raw_dims"], [6000, 4000])

    def test_no_embedded_jpeg_raises(self):
        p = self.tmp / "junk.arw"
        p.write_bytes(b"II*\x00\x08\x00\x00\x00" + b"not a raw file" * 20)
        with self.assertRaises(ValueError):
            rts.load_source(p)

    def test_read_source_tags(self):
        full = common.test_jpeg(1000, 700, [])
        p = common.make_raw(self.tmp / "tags.arw", full=full, orientation=6,
                            colorspace=2, raw_dims=(1000, 700), model="ABC")
        tags = rts.read_source_tags(p)
        self.assertEqual(tags["orientation"], 6)
        self.assertEqual(tags["colorspace"], 2)
        self.assertEqual(tags["model"], "ABC")

    def test_embedded_exif_orientation_wins_when_present(self):
        # Build an embedded JPEG that carries its own orientation 6 while the
        # TIFF IFD says 1; the embedded JPEG's tag describes those pixels.
        ex = Image.Exif()
        ex[274] = 6
        buf = io.BytesIO()
        Image.new("RGB", (3000, 2000), (100, 100, 100)).save(
            buf, "JPEG", quality=90, subsampling=0, exif=ex.tobytes())
        p = common.make_raw(self.tmp / "embori.arw", full=buf.getvalue(), orientation=1)
        info, _blob = rts.load_source(p)
        self.assertEqual(info["orientation"], 6)
        self.assertEqual(info["orientation_source"], "embedded-jpeg-exif")


class ConstantsTests(unittest.TestCase):
    def test_defaults_match_the_documented_spec(self):
        self.assertEqual(rts.DEFAULT_LONG_EDGE, 2048)
        self.assertEqual(rts.DEFAULT_QUALITY, 92)
        self.assertEqual(rts.DEFAULT_SHARPEN, "light")
        self.assertEqual(rts.SHARPEN_PRESETS["light"], (0.8, 55, 3))
        self.assertEqual(rts.SHARPEN_PRESETS["medium"], (1.0, 75, 3))
        self.assertIsNone(rts.SHARPEN_PRESETS["none"])
        self.assertEqual(set(rts.CROP_ANCHORS), {"center", "top", "bottom", "left", "right"})

    def test_version_is_exported(self):
        self.assertRegex(rts.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
