#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end CLI tests for raw-to-social using synthetic TIFF/ARW fixtures.

Run from the repository root:
    python -m unittest discover -s raw-to-social/tests -p "test_*.py" -v

No real camera RAW is needed; see common.make_raw for the fixture format.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import common
from common import (BLUE, GREEN, GREY, RED, YELLOW, inspect_jpeg, is_blue, is_green,
                    is_grey, is_red, is_yellow, make_raw, run_cli, test_jpeg)


# --------------------------------------------------------------------------
# Fixture helpers
# --------------------------------------------------------------------------
def quad_arw(path, orientation=8, w=3000, h=2000):
    """Stored landscape quadrants: TL red, TR green, BR blue, BL yellow."""
    blocks = [
        (0, 0, w // 2, h // 2, RED),
        (w // 2, 0, w, h // 2, GREEN),
        (w // 2, h // 2, w, h, BLUE),
        (0, h // 2, w // 2, h, YELLOW),
    ]
    return make_raw(path, full=test_jpeg(w, h, blocks), orientation=orientation,
                    raw_dims=(w, h))


def portrait_bands(path, orientation=1):
    """2000x3000: red top band (0-500), green middle (1250-1750), blue bottom (2500-3000)."""
    blocks = [
        (0, 0, 2000, 500, RED),
        (0, 1250, 2000, 1750, GREEN),
        (0, 2500, 2000, 3000, BLUE),
    ]
    return make_raw(path, full=test_jpeg(2000, 3000, blocks, bg=GREY),
                    orientation=orientation, raw_dims=(2000, 3000))


def landscape_bands(path, orientation=1):
    """3000x2000: left third red, middle third green, right third blue."""
    blocks = [
        (0, 0, 1000, 2000, RED),
        (1000, 0, 2000, 2000, GREEN),
        (2000, 0, 3000, 2000, BLUE),
    ]
    return make_raw(path, full=test_jpeg(3000, 2000, blocks, bg=GREY),
                    orientation=orientation, raw_dims=(3000, 2000))


def plain_raw(path, w=3000, h=2000, orientation=1, ext=None, color=(128, 128, 128)):
    """Flat-colour fixture; the extension comes from the path unless ext is given."""
    p = Path(path)
    if ext is None:
        ext = p.suffix or ".arw"
    p = p.with_suffix(ext)
    return make_raw(p, full=test_jpeg(w, h, [], bg=color),
                    orientation=orientation, raw_dims=(w, h))


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class TempCase(unittest.TestCase):
    def setUp(self):
        self.tmp = common.make_tempdir("rts_cli_")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.src = self.tmp / "src"
        self.src.mkdir()
        self.out = self.tmp / "out"


# ==========================================================================
# Basics: version, help, argument validation, --check
# ==========================================================================
class BasicsTests(TempCase):
    def test_version(self):
        r = run_cli("--version")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout.strip(), r"^raw-to-social \d+\.\d+\.\d+$")

    def test_help_documents_the_interface(self):
        r = run_cli("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        for needle in ("--input", "--names", "--all", "--out", "--force", "--long-edge",
                       "--quality", "--sharpen", "--aspect", "--crop-anchor", "--report",
                       "--contact-sheet", "--dry-run", "--check", "--version"):
            self.assertIn(needle, r.stdout, f"--help should mention {needle}")

    def test_argument_and_selection_errors_exit_2(self):
        fixture = plain_raw(self.src / "sample.arw")
        empty = self.tmp / "empty"
        empty.mkdir()
        out_file = self.tmp / "out.txt"
        out_file.write_text("x")
        dup_dir = self.tmp / "dup"
        dup_dir.mkdir()
        dup2 = self.tmp / "dup2"
        dup2.mkdir()
        plain_raw(dup_dir / "same.arw")
        plain_raw(dup2 / "same.dng")
        bad = self.tmp / "notes.txt"
        bad.write_text("not a raw")
        cases = {
            "check+dry-run": ["--check", "--dry-run"],
            "crop-anchor without aspect": ["--input", str(self.src), "--names", "sample", "--crop-anchor", "bottom"],
            "quality out of range": ["--input", str(self.src), "--names", "sample", "--quality", "0"],
            "long-edge too small": ["--input", str(self.src), "--names", "sample", "--long-edge", "8"],
            "bad aspect": ["--input", str(self.src), "--names", "sample", "--aspect", "banana"],
            "missing input dir": ["--input", str(self.tmp / "nope"), "--names", "x"],
            "no arguments": [],
            "names+all": ["--input", str(self.src), "--names", "sample", "--all"],
            "input without selection": ["--input", str(self.src)],
            "positional + input": [str(fixture), "--input", str(self.src), "--names", "sample"],
            "all without input": [str(fixture), "--all"],
            "unknown name": ["--input", str(self.src), "--names", "nope"],
            "empty folder --all": ["--input", str(empty), "--all"],
            "unsupported positional ext": [str(bad), "--out", str(self.out)],
            "missing positional": [str(self.tmp / "missing.arw")],
            "duplicate output stems": [str(dup_dir / "same.arw"), str(dup2 / "same.dng")],
            "out is a file": ["--input", str(self.src), "--names", "sample", "--out", str(out_file)],
            "both names and all": ["--input", str(self.src), "--names", "sample", "--all"],
        }
        for label, args in cases.items():
            with self.subTest(label=label):
                r = run_cli(*args)
                self.assertEqual(r.returncode, 2, f"{label}: rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")
                self.assertIn("error:", r.stderr)
                self.assertFalse(self.out.exists(), f"{label}: nothing should be written")
        # duplicates: the error should name the collision
        r = run_cli(str(dup_dir / "same.arw"), str(dup2 / "same.dng"))
        self.assertIn("same output", r.stderr)
        # unsupported ext: explain what is supported
        r = run_cli(str(bad), "--out", str(self.out))
        self.assertIn("unsupported", r.stderr)
        self.assertIn(".arw", r.stderr)

    def test_check_environment_only(self):
        r = run_cli("--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        for needle in ("environment check", "python", "pillow", "numpy", "sRGB ICC",
                       "target: long edge 2048", "environment OK"):
            self.assertIn(needle, r.stdout)
        self.assertFalse(self.out.exists())

    def test_check_with_inputs_reports_embedded_and_preview_warning(self):
        plain_raw(self.src / "good.arw")
        make_raw(self.src / "prev.arw", full=test_jpeg(600, 400, []), raw_dims=(6000, 4000))
        r = run_cli("--check", "--input", str(self.src), "--names", "good", "prev")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("embedded 3000x2000", r.stdout)
        self.assertIn("PREVIEW-SIZED", r.stdout)
        self.assertIn("preview-sized", r.stdout)
        self.assertIn("2/2 inputs OK", r.stdout)
        self.assertFalse((self.src / "select").exists(), "--check must not create select/")

    def test_check_fails_on_unreadable_input(self):
        (self.src / "junk.arw").write_bytes(b"II*\x00\x08\x00\x00\x00" + b"junk" * 50)
        r = run_cli("--check", "--input", str(self.src), "--names", "junk")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("[fail]", r.stdout)
        self.assertIn("inputs FAIL", r.stdout)

    def test_check_does_not_write_anything(self):
        plain_raw(self.src / "a.arw")
        before = sorted(p.name for p in self.src.rglob("*"))
        r = run_cli("--check", "--input", str(self.src), "--all")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        after = sorted(p.name for p in self.src.rglob("*"))
        self.assertEqual(before, after)
        self.assertFalse(self.out.exists())


# ==========================================================================
# Input selection and default output folders
# ==========================================================================
class SelectionTests(TempCase):
    def test_input_default_out_is_select_beside_input(self):
        plain_raw(self.src / "sample.arw")
        r = run_cli("--input", str(self.src), "--names", "sample")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.src / "select" / "sample.jpg").exists())
        self.assertFalse(self.out.exists())

    def test_positional_files_default_out_is_cwd_select(self):
        f = plain_raw(self.src / "sample.arw")
        cwd = self.tmp / "work"
        cwd.mkdir()
        r = run_cli(str(f), cwd=cwd)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((cwd / "select" / "sample.jpg").exists())
        self.assertFalse((self.src / "select").exists())

    def test_explicit_out_overrides_default(self):
        f = plain_raw(self.src / "sample.arw")
        r = run_cli(str(f), "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.out / "sample.jpg").exists())
        self.assertFalse((self.src / "select").exists())

    def test_all_selects_only_supported_raws(self):
        plain_raw(self.src / "b.dng")
        plain_raw(self.src / "a.arw")
        (self.src / "notes.txt").write_text("ignore")
        plain_raw(self.src / "video.cr3")
        (self.src / "thumb.jpg").write_bytes(b"x")
        report = self.tmp / "rep.json"
        r = run_cli("--input", str(self.src), "--all", "--out", str(self.out), "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(p.name for p in self.out.glob("*.jpg")), ["a.jpg", "b.jpg"])
        data = load_json(report)
        self.assertEqual(data["run"]["selection"]["mode"], "all")
        self.assertEqual(len(data["run"]["selection"]["sources"]), 2)

    def test_names_accept_stems_or_file_names_and_dedupe(self):
        plain_raw(self.src / "a.arw")
        plain_raw(self.src / "b.dng")
        r = run_cli("--input", str(self.src), "--names", "a", "b.dng", "a.arw", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(p.name for p in self.out.glob("*.jpg")), ["a.jpg", "b.jpg"])
        self.assertIn("2 file(s)", r.stdout)

    def test_ambiguous_stem_requires_extension(self):
        plain_raw(self.src / "x.arw")
        plain_raw(self.src / "x.dng")
        r = run_cli("--input", str(self.src), "--names", "x", "--out", str(self.out))
        self.assertEqual(r.returncode, 2)
        self.assertIn("ambiguous", r.stderr)
        self.assertFalse(self.out.exists())
        r = run_cli("--input", str(self.src), "--names", "x.dng", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.out / "x.jpg").exists())

    def test_unknown_name_lists_available_stems(self):
        plain_raw(self.src / "available.arw")
        r = run_cli("--input", str(self.src), "--names", "missing", "--out", str(self.out))
        self.assertEqual(r.returncode, 2)
        self.assertIn("not found", r.stderr)
        self.assertIn("available", r.stderr)


# ==========================================================================
# Default pipeline, options, metadata stripping
# ==========================================================================
class DefaultExportTests(TempCase):
    def setUp(self):
        super().setUp()
        self.name = "DSC00001"
        self.arw = quad_arw(self.src / f"{self.name}.arw")

    def _export(self, *extra, report=True):
        args = ["--input", str(self.src), "--names", self.name, "--out", str(self.out)]
        report_path = self.tmp / "rep.json"
        if report:
            args += ["--report", str(report_path)]
        args += list(extra)
        r = run_cli(*args)
        data = load_json(report_path) if report and report_path.exists() else None
        return r, data

    def test_default_export_spec_and_orientation(self):
        r, data = self._export()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = self.out / f"{self.name}.jpg"
        self.assertTrue(out.exists())
        info = inspect_jpeg(out)
        self.assertEqual((info["width"], info["height"]), (1365, 2048))
        self.assertEqual(info["mode"], "RGB")
        self.assertEqual(info["sof"], "SOF0")
        self.assertFalse(info["jpeg_progressive"])
        self.assertEqual(info["sampling"], "4:4:4")
        self.assertIn("sRGB", info["icc_desc"])
        self.assertIn("IEC61966", info["icc_desc"].replace(" ", ""))
        self.assertGreater(info["icc_bytes"], 0)
        self.assertEqual(info["exif_tags"], 0)
        self.assertFalse(info["has_app1"])
        self.assertFalse(info["has_com"])
        self.assertFalse(info["has_app13"])
        self.assertFalse(info["has_app14"])
        self.assertFalse(info["has_gps_bytes"])
        self.assertIn("APP0", info["marker_names"])
        self.assertIn("APP2", info["marker_names"])

        # Orientation 8 = 90 deg CCW: stored top-left red -> bottom-left, etc.
        with Image.open(out) as im:
            self.assertTrue(is_green(im.getpixel((341, 512))), im.getpixel((341, 512)))    # top-left
            self.assertTrue(is_blue(im.getpixel((1024, 512))), im.getpixel((1024, 512)))   # top-right
            self.assertTrue(is_red(im.getpixel((341, 1536))), im.getpixel((341, 1536)))    # bottom-left
            self.assertTrue(is_yellow(im.getpixel((1024, 1536))), im.getpixel((1024, 1536)))  # bottom-right

        self.assertIn("OK 1365x2048", r.stdout)
        self.assertIn("source 3000x2000, orientation 8", r.stdout)
        # ---- report ----
        self.assertEqual(data["tool"], "raw-to-social")
        self.assertEqual(data["run"]["mode"], "export")
        self.assertEqual(data["run"]["long_edge"], 2048)
        self.assertEqual(data["run"]["quality"], 92)
        self.assertEqual(data["run"]["sharpen"], "light")
        self.assertIsNone(data["run"]["aspect"])
        self.assertIsNone(data["run"]["crop_anchor"])
        self.assertEqual(data["run"]["jpeg"]["subsampling"], "4:4:4")
        self.assertTrue(data["run"]["jpeg"]["baseline"])
        self.assertIsNone(data["contact_sheet"])
        rec = data["records"][0]
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["name"], self.name)
        self.assertEqual(rec["embedded"]["dims"], [3000, 2000])
        self.assertEqual(rec["orientation"], 8)
        self.assertEqual(rec["orientation_source"], "ifd")
        self.assertEqual(rec["exif_colorspace"], 1)
        self.assertEqual(rec["oriented_dims"], [2000, 3000])
        self.assertEqual(rec["out_dims"], [1365, 2048])
        self.assertIsNone(rec["crop"])
        self.assertTrue(rec["resized"])
        self.assertEqual(rec["sharpen"], {"mode": "luma-only USM", "radius": 0.8, "percent": 55, "threshold": 3})
        self.assertEqual(rec["out_sha256"], sha256(out))
        self.assertEqual(rec["out_bytes"], out.stat().st_size)
        self.assertIn("sRGB", rec["out_icc_desc"])
        self.assertEqual(rec["out_sampling"], "4:4:4")
        self.assertFalse(rec["out_progressive"])
        self.assertEqual(rec["out_exif_tags"], 0)
        self.assertEqual(rec["warnings"], [])
        self.assertFalse(rec["preview_sized"])
        self.assertIn("sRGB", rec["color_note"])
        self.assertEqual(data["summary"]["total"], 1)
        self.assertEqual(data["summary"]["ok"], 1)
        self.assertEqual(data["summary"]["failed"], 0)
        self.assertEqual(data["summary"]["total_bytes"], out.stat().st_size)
        self.assertTrue(data["environment"]["dependencies_ok"])

    def test_rerun_is_byte_identical(self):
        r, data = self._export()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.out / f"{self.name}.jpg"
        first = sha256(out)
        r, data = self._export("--force")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sha256(out), first, "same input + same options must be byte-identical")

    def test_sharpen_quality_and_long_edge_options(self):
        r, data = self._export()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = self.out / f"{self.name}.jpg"
        h_light = sha256(out)

        r, data = self._export("--force", "--sharpen", "none")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        h_none = sha256(out)
        self.assertNotEqual(h_none, h_light, "--sharpen none must produce different pixels")
        self.assertIsNone(data["records"][0]["sharpen"])
        self.assertIsNone(data["run"]["sharpen_preset"])

        r, data = self._export("--force", "--sharpen", "medium")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        h_medium = sha256(out)
        self.assertNotIn(h_medium, (h_light, h_none))
        self.assertEqual(data["run"]["sharpen_preset"]["radius"], 1.0)

        r, data = self._export("--force", "--quality", "80")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotEqual(sha256(out), h_light)
        self.assertEqual(data["run"]["quality"], 80)

        r, data = self._export("--force", "--long-edge", "1024")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(out)
        self.assertEqual((info["width"], info["height"]), (683, 1024))
        self.assertEqual(data["records"][0]["out_dims"], [683, 1024])

    def test_no_upscale_when_target_exceeds_source(self):
        # 3000x2000 source with --long-edge 4096 must stay 3000x2000 with a warning
        r, data = self._export("--force", "--long-edge", "4096")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(self.out / f"{self.name}.jpg")
        # stored 3000x2000 + Orientation 8 -> display 2000x3000; target 4096 > 3000 -> untouched
        self.assertEqual((info["width"], info["height"]), (2000, 3000))
        rec = data["records"][0]
        self.assertEqual(rec["out_dims"], [2000, 3000])
        self.assertFalse(rec["resized"])
        self.assertTrue(any("below the target 4096 px; not upscaling" in w for w in rec["warnings"]))
        self.assertFalse(rec["preview_sized"])
        self.assertIn("warning:", r.stdout)

    def test_tiny_source_is_flagged_as_preview_sized_and_not_upscaled(self):
        small = self.tmp / "small_src"
        small.mkdir()
        make_raw(small / "tiny.arw", full=test_jpeg(400, 600, []), orientation=1, raw_dims=(400, 600))
        report = self.tmp / "tiny.json"
        r = run_cli("--input", str(small), "--names", "tiny", "--out", str(self.tmp / "tiny_out"),
                    "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(self.tmp / "tiny_out" / "tiny.jpg")
        self.assertEqual((info["width"], info["height"]), (400, 600))
        rec = load_json(report)["records"][0]
        self.assertTrue(rec["preview_sized"])
        self.assertTrue(any("preview-sized" in w for w in rec["warnings"]))
        self.assertTrue(any("not upscaling" in w for w in rec["warnings"]))
        self.assertIn("warning:", r.stdout)

    def test_preview_sized_vs_declared_raw_dimensions(self):
        d = self.tmp / "prev_src"
        d.mkdir()
        make_raw(d / "prev.arw", full=test_jpeg(600, 400, []), raw_dims=(6000, 4000))
        report = self.tmp / "prev.json"
        out = self.tmp / "prev_out"
        r = run_cli("--input", str(d), "--names", "prev", "--out", str(out), "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rec = load_json(report)["records"][0]
        self.assertTrue(rec["preview_sized"])
        self.assertEqual(rec["raw_dims"], [6000, 4000])
        self.assertTrue(any("preview-sized" in w and "600x400" in w for w in rec["warnings"]))
        info = inspect_jpeg(out / "prev.jpg")
        self.assertEqual((info["width"], info["height"]), (600, 400), "must not upscale a preview source")
        self.assertIn("warning:", r.stdout)

    def test_dng_nef_cr2_pef_best_effort(self):
        for ext in (".dng", ".nef", ".cr2", ".pef"):
            with self.subTest(ext=ext):
                d = self.tmp / f"fmt_{ext.lstrip('.')}"
                d.mkdir()
                plain_raw(d / "img.arw", ext=ext)
                report = d / "rep.json"
                out = d / "out"
                r = run_cli("--input", str(d), "--names", "img", "--out", str(out), "--report", str(report))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                info = inspect_jpeg(out / "img.jpg")
                self.assertEqual((info["width"], info["height"]), (2048, 1365))
                rec = load_json(report)["records"][0]
                self.assertEqual(rec["format"], f"best-effort-{ext.lstrip('.')}")
                self.assertTrue(any("best-effort" in w for w in rec["warnings"]))

    def test_partial_failure_writes_report_and_sheet_for_good_images(self):
        d = self.tmp / "mixed"
        d.mkdir()
        plain_raw(d / "a_good.arw")
        (d / "z_bad.arw").write_bytes(b"II*\x00\x08\x00\x00\x00" + b"junk" * 40)
        out = self.tmp / "mixed_out"
        report = self.tmp / "mixed.json"
        sheet = self.tmp / "mixed_sheet.jpg"
        r = run_cli("--input", str(d), "--all", "--out", str(out), "--report", str(report),
                    "--contact-sheet", str(sheet))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertTrue((out / "a_good.jpg").exists())
        self.assertFalse((out / "z_bad.jpg").exists())
        self.assertIn("FAILED", r.stdout)
        data = load_json(report)
        statuses = {rec["name"]: rec["status"] for rec in data["records"]}
        self.assertEqual(statuses, {"a_good": "ok", "z_bad": "error"})
        self.assertEqual(data["summary"]["total"], 2)
        self.assertEqual(data["summary"]["ok"], 1)
        self.assertEqual(data["summary"]["failed"], 1)
        bad = [rec for rec in data["records"] if rec["name"] == "z_bad"][0]
        self.assertIn("error", bad)
        self.assertTrue(data["contact_sheet"]["ok"])
        self.assertEqual(data["contact_sheet"]["images"], 1)
        # one image: width = 400 + 2*14, height = 600 + 28 + 2*14
        with Image.open(sheet) as im:
            self.assertEqual(im.size, (428, 656))
            self.assertEqual(im.format, "JPEG")

    def test_all_images_failing_exits_1_and_no_contact_sheet(self):
        d = self.tmp / "bad_src"
        d.mkdir()
        (d / "bad.arw").write_bytes(b"II*\x00\x08\x00\x00\x00" + b"junk" * 40)
        out = self.tmp / "bad_out"
        sheet = self.tmp / "bad_sheet.jpg"
        report = self.tmp / "bad.json"
        r = run_cli("--input", str(d), "--all", "--out", str(out), "--report", str(report),
                    "--contact-sheet", str(sheet))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(list(out.glob("*.jpg")), [])
        self.assertFalse(sheet.exists())
        data = load_json(report)
        self.assertEqual(data["summary"]["failed"], 1)
        self.assertFalse(data["contact_sheet"]["ok"])
        self.assertEqual(data["contact_sheet"]["error"], "no images were exported")


# ==========================================================================
# Cropping: --aspect + --crop-anchor
# ==========================================================================
class CropTests(TempCase):
    def test_portrait_4x5_anchors(self):
        # 2000x3000 with red top band, green middle, blue bottom; 4:5 trims height.
        src = self.tmp / "bands"
        src.mkdir()
        portrait_bands(src / "p.arw")
        expectations = {
            "top": ([0, 0, 2000, 2500], "red", "grey"),
            "center": ([0, 250, 2000, 2750], "red", "blue"),
            "bottom": ([0, 500, 2000, 3000], "grey", "blue"),
        }
        check = {"red": is_red, "blue": is_blue, "grey": is_grey}
        for anchor, (box, top_color, bottom_color) in expectations.items():
            with self.subTest(anchor=anchor):
                out = self.tmp / f"out_{anchor}"
                report = self.tmp / f"rep_{anchor}.json"
                r = run_cli("--input", str(src), "--names", "p", "--out", str(out),
                            "--aspect", "4:5", "--crop-anchor", anchor, "--report", str(report))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                info = inspect_jpeg(out / "p.jpg")
                self.assertEqual((info["width"], info["height"]), (1638, 2048))
                with Image.open(out / "p.jpg") as im:
                    top_rgb = im.getpixel((819, 60))
                    bottom_rgb = im.getpixel((819, 1990))
                self.assertTrue(check[top_color](top_rgb), f"{anchor} top={top_rgb} expected {top_color}")
                self.assertTrue(check[bottom_color](bottom_rgb), f"{anchor} bottom={bottom_rgb} expected {bottom_color}")
                rec = load_json(report)["records"][0]
                self.assertEqual(rec["crop"]["aspect"], "4:5")
                self.assertEqual(rec["crop"]["anchor"], anchor)
                self.assertEqual(rec["crop"]["box"], box)
                self.assertEqual(rec["crop"]["dims"], [2000, 2500])
                self.assertEqual(rec["out_dims"], [1638, 2048])
                self.assertEqual(rec["oriented_dims"], [2000, 3000])
                self.assertEqual(load_json(report)["run"]["aspect"], "4:5")
                self.assertEqual(load_json(report)["run"]["crop_anchor"], anchor)

    def test_landscape_4x5_anchors(self):
        src = self.tmp / "bands_l"
        src.mkdir()
        landscape_bands(src / "l.arw")
        expectations = {
            "left": ([0, 0, 1600, 2000], "red", "green"),
            "center": ([700, 0, 2300, 2000], "red", "blue"),
            "right": ([1400, 0, 3000, 2000], "green", "blue"),
        }
        check = {"red": is_red, "green": is_green, "blue": is_blue}
        for anchor, (box, left_color, right_color) in expectations.items():
            with self.subTest(anchor=anchor):
                out = self.tmp / f"outl_{anchor}"
                report = self.tmp / f"repl_{anchor}.json"
                r = run_cli("--input", str(src), "--names", "l", "--out", str(out),
                            "--aspect", "4:5", "--crop-anchor", anchor, "--report", str(report))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                info = inspect_jpeg(out / "l.jpg")
                # The 1600x2000 crop already has a 2000 px long edge, so it is NOT upscaled to 2048.
                self.assertEqual((info["width"], info["height"]), (1600, 2000))
                with Image.open(out / "l.jpg") as im:
                    left_rgb = im.getpixel((60, 1000))
                    right_rgb = im.getpixel((1540, 1000))
                self.assertTrue(check[left_color](left_rgb), f"{anchor} left={left_rgb} expected {left_color}")
                self.assertTrue(check[right_color](right_rgb), f"{anchor} right={right_rgb} expected {right_color}")
                rec = load_json(report)["records"][0]
                self.assertEqual(rec["crop"]["box"], box)
                self.assertEqual(rec["crop"]["dims"], [1600, 2000])

    def test_3x4_output_dimensions_and_crop(self):
        src = self.tmp / "bands34"
        src.mkdir()
        portrait_bands(src / "p.arw")
        report = self.tmp / "rep34.json"
        r = run_cli("--input", str(src), "--names", "p", "--out", str(self.out),
                    "--aspect", "3:4", "--crop-anchor", "bottom", "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(self.out / "p.jpg")
        self.assertEqual((info["width"], info["height"]), (1536, 2048))
        rec = load_json(report)["records"][0]
        self.assertEqual(rec["crop"]["box"], [0, 333, 2000, 3000])
        self.assertEqual(rec["crop"]["dims"], [2000, 2667])
        self.assertEqual(rec["out_dims"], [1536, 2048])

    def test_anchor_irrelevant_axis_falls_back_to_center(self):
        src = self.tmp / "bands_fb"
        src.mkdir()
        portrait_bands(src / "p.arw")
        landscape_bands(src / "l.arw")
        r = run_cli("--input", str(src), "--names", "p", "--out", str(self.tmp / "o1"),
                    "--aspect", "4:5", "--crop-anchor", "left", "--report", str(self.tmp / "r1.json"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(load_json(self.tmp / "r1.json")["records"][0]["crop"]["box"], [0, 250, 2000, 2750])
        r = run_cli("--input", str(src), "--names", "l", "--out", str(self.tmp / "o2"),
                    "--aspect", "4:5", "--crop-anchor", "top", "--report", str(self.tmp / "r2.json"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(load_json(self.tmp / "r2.json")["records"][0]["crop"]["box"], [700, 0, 2300, 2000])

    def test_same_aspect_is_a_noop_crop(self):
        src = self.tmp / "same"
        src.mkdir()
        plain_raw(src / "l.arw")  # 3000x2000 = 3:2
        report = self.tmp / "rep_same.json"
        r = run_cli("--input", str(src), "--names", "l", "--out", str(self.out),
                    "--aspect", "3:2", "--crop-anchor", "left", "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(self.out / "l.jpg")
        self.assertEqual((info["width"], info["height"]), (2048, 1365))
        rec = load_json(report)["records"][0]
        self.assertEqual(rec["crop"]["box"], [0, 0, 3000, 2000])
        self.assertEqual(rec["crop"]["dims"], [3000, 2000])
        self.assertTrue(rec["resized"])  # 3000x2000 -> 2048x1365

    def test_crop_does_not_upscale_small_source(self):
        src = self.tmp / "smallp"
        src.mkdir()
        portrait_bands(src / "p.arw")
        # rebuild at 400x600 so the 4:5 crop is 400x500 and the target (2048) is not reached
        small = make_raw(src / "s.arw", full=test_jpeg(400, 600, [
            (0, 0, 400, 100, RED), (0, 250, 400, 350, GREEN), (0, 500, 400, 600, BLUE),
        ], bg=GREY), orientation=1, raw_dims=(400, 600))
        report = self.tmp / "rep_small.json"
        r = run_cli("--input", str(src), "--names", "s", "--out", str(self.out),
                    "--aspect", "4:5", "--crop-anchor", "bottom", "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = inspect_jpeg(self.out / "s.jpg")
        self.assertEqual((info["width"], info["height"]), (400, 500))
        rec = load_json(report)["records"][0]
        self.assertEqual(rec["crop"]["dims"], [400, 500])
        self.assertTrue(any("not upscaling" in w for w in rec["warnings"]))


# ==========================================================================
# Dry-run, overwrite safety, --force
# ==========================================================================
class DryRunAndOverwriteTests(TempCase):
    def setUp(self):
        super().setUp()
        self.a = plain_raw(self.src / "a.arw")
        self.b = plain_raw(self.src / "b.arw")

    def test_dry_run_writes_nothing(self):
        report = self.tmp / "dry_rep.json"
        sheet = self.tmp / "dry_sheet.jpg"
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out),
                    "--dry-run", "--report", str(report), "--contact-sheet", str(sheet))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("dry run", r.stdout)
        self.assertIn("would export 1 file(s)", r.stdout)
        self.assertIn("2048x1365", r.stdout)
        self.assertIn("no files were written", r.stdout)
        self.assertIn("not written in --dry-run", r.stdout)
        self.assertFalse(self.out.exists(), "dry-run must not create the output folder")
        self.assertFalse(report.exists(), "dry-run must not write --report")
        self.assertFalse(sheet.exists(), "dry-run must not write --contact-sheet")

    def test_dry_run_prints_crop_plan(self):
        src = self.tmp / "p_src"
        src.mkdir()
        portrait_bands(src / "p.arw")
        r = run_cli("--input", str(src), "--names", "p", "--out", str(self.tmp / "p_out"),
                    "--aspect", "4:5", "--crop-anchor", "bottom", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("crop", r.stdout)
        self.assertIn("1638x2048", r.stdout)
        self.assertFalse((self.tmp / "p_out").exists())

    def test_dry_run_mirrors_preflight_conflict(self):
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.out / "a.jpg").exists())
        # now the same export has a conflict
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out), "--dry-run")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("already exist", r.stderr)
        self.assertIn("would abort", r.stderr)
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out),
                    "--dry-run", "--force")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("would be overwritten", r.stdout)

    def test_dry_run_reports_bad_input(self):
        d = self.tmp / "bad"
        d.mkdir()
        (d / "bad.arw").write_bytes(b"II*\x00\x08\x00\x00\x00" + b"junk" * 40)
        r = run_cli("--input", str(d), "--names", "bad", "--out", str(self.out), "--dry-run")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("ERROR", r.stdout)
        self.assertFalse(self.out.exists())

    def test_preflight_aborts_before_writing_anything(self):
        # export only a first
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        a_path = self.out / "a.jpg"
        a_hash = sha256(a_path)
        a_stat = a_path.stat()
        # now export a and b: a.jpg exists -> preflight abort -> b.jpg must NOT appear
        r = run_cli("--input", str(self.src), "--names", "a", "b", "--out", str(self.out))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("already exist", r.stderr)
        self.assertIn("--force", r.stderr)
        self.assertIn("a.jpg", r.stderr)
        self.assertFalse((self.out / "b.jpg").exists(), "preflight must abort before writing any output")
        self.assertEqual(sha256(a_path), a_hash)
        self.assertEqual(a_path.stat().st_mtime_ns, a_stat.st_mtime_ns)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["a.jpg"])
        self.assertNotIn("OK", r.stdout)

    def test_force_overwrites(self):
        # Use a textured fixture: sharpening needs edges to make a visible difference.
        d = self.tmp / "tex"
        d.mkdir()
        quad_arw(d / "t.arw")
        r = run_cli("--input", str(d), "--names", "t", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        a_path = self.out / "t.jpg"
        first = sha256(a_path)
        r = run_cli("--input", str(d), "--names", "t", "--out", str(self.out),
                    "--force", "--sharpen", "none")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotEqual(sha256(a_path), first)
        self.assertIn("overwriting 1 existing output", r.stdout)
        # --force with no existing outputs is fine too
        r = run_cli("--input", str(self.src), "--names", "b", "--out", str(self.out), "--force")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.out / "b.jpg").exists())


# ==========================================================================
# Report and contact sheet
# ==========================================================================
class ReportAndSheetTests(TempCase):
    def test_report_and_contact_sheet(self):
        plain_raw(self.src / "land.arw", 3000, 2000, orientation=1)
        plain_raw(self.src / "port.arw", 2000, 3000, orientation=1)
        report = self.tmp / "nested" / "deep" / "rep.json"
        sheet = self.tmp / "nested" / "sheet.jpg"
        r = run_cli("--input", str(self.src), "--all", "--out", str(self.out),
                    "--report", str(report), "--contact-sheet", str(sheet))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(report.exists())
        self.assertTrue(sheet.exists())
        data = load_json(report)
        self.assertEqual(len(data["records"]), 2)
        self.assertEqual(data["summary"], {**data["summary"], "total": 2, "ok": 2, "failed": 0})
        for rec in data["records"]:
            self.assertEqual(rec["status"], "ok")
            p = Path(rec["out_path"])
            self.assertTrue(p.exists())
            self.assertEqual(rec["out_sha256"], sha256(p))
            self.assertEqual(rec["out_dims"], [2048, 1365] if rec["name"] == "land" else [1365, 2048])
        cs = data["contact_sheet"]
        self.assertTrue(cs["ok"])
        self.assertEqual(cs["images"], 2)
        self.assertEqual(cs["columns"], 2)
        self.assertEqual(cs["rows"], 1)
        # width = 2*400 + 3*14 = 842; height = 600 + 28 + 2*14 = 656
        self.assertEqual((cs["width"], cs["height"]), (842, 656))
        with Image.open(sheet) as im:
            self.assertEqual(im.size, (842, 656))
            self.assertEqual(im.format, "JPEG")
            self.assertEqual(im.mode, "RGB")
        self.assertIn("contact sheet:", r.stdout)
        self.assertIn("report:", r.stdout)

    def test_contact_sheet_columns_option(self):
        plain_raw(self.src / "a.arw")
        plain_raw(self.src / "b.arw")
        sheet = self.tmp / "one_col.jpg"
        r = run_cli("--input", str(self.src), "--names", "a", "b", "--out", str(self.out),
                    "--contact-sheet", str(sheet), "--contact-sheet-columns", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # 1 column, 2 rows: width = 400 + 2*14 = 428; height = 2*(600+28) + 3*14 = 1298
        with Image.open(sheet) as im:
            self.assertEqual(im.size, (428, 1298))

    def test_report_without_contact_sheet(self):
        plain_raw(self.src / "a.arw")
        report = self.tmp / "rep.json"
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out),
                    "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = load_json(report)
        self.assertIsNone(data["contact_sheet"])
        self.assertEqual(data["run"]["selection"]["mode"], "names")
        self.assertEqual(data["run"]["selection"]["requested_names"], ["a"])

    def test_report_is_utf8_and_ends_with_newline(self):
        plain_raw(self.src / "a.arw")
        report = self.tmp / "rep.json"
        r = run_cli("--input", str(self.src), "--names", "a", "--out", str(self.out),
                    "--report", str(report))
        self.assertEqual(r.returncode, 0, r.stderr)
        raw = report.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        json.loads(raw.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
