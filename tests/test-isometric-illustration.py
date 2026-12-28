#!/usr/bin/env python3
"""Run with python3 tests/test-isometric-illustration.py (see skill for dependencies)."""
import io
import math
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / ".claude/skills/isometric-illustration/scripts"
sys.path.insert(0, str(SCRIPTS))
import gif
import iso
import render
import smooth


def build(s, t):
    s.tile(0, 0, 0, 3, 2, "floor")
    s.box(1 + math.sin(2 * math.pi * t), 0.5, 0, 0.6, 0.6, 1, "teal")


class Rendering(unittest.TestCase):
    def test_svg_and_raster(self):
        s = iso.Scene()
        for x in (0, 1):
            p = (x, 0, 0.5)
            s.tube([(p, 0.5, p, 0.5, "teal", "r", "r")])
        for x in (0, 0.3):
            s.line([(x, 0, 1), (x + 1, 0, 0)], "sky", opacity=[(0.22, 1), (0.22, 0.5)])
        dark = s.svg("dark", title="Tea & rain")
        root = ET.fromstring(dark)
        self.assertEqual(root.attrib["viewBox"], ET.fromstring(s.svg("light")).attrib["viewBox"])
        self.assertEqual(dark.count("<radialGradient"), 1)
        self.assertEqual(dark.count("<linearGradient"), 1)
        self.assertIn('stop-opacity="0"', dark)
        self.assertIn('offset=".52"', dark)
        im = iso.rasterize(dark, "#0F1728", (185, 101))
        self.assertEqual(im.size, (185, 101))
        self.assertEqual(im.getpixel((0, 0)), (15, 23, 40))
        self.assertGreater(len(im.getcolors(10000)), 100)

    def test_exposure_wraps_and_is_centered(self):
        self.assertEqual(gif._phases(1, 10, 1), [0.1])
        phases = gif._phases(0, 10, 3)
        self.assertTrue(0.98 < phases[0] < 1)
        self.assertEqual(phases[1], 0)
        self.assertAlmostEqual(1 - phases[0], phases[2])

    def test_subpixel_motion_and_static_grid(self):
        def model(m):
            m.box(0, 0, 0, 1, 1, 1, "gold")

        def moving(s, t):
            s.place(model, 0.02 * t, 0)
            positions.append(s.instances[0].bb[0])

        positions = []
        moving(iso.Scene(), 0.5)
        self.assertEqual(positions.pop(), 0)  # placement in a still scene
        precision = smooth.PLACES, smooth.TIGHT
        with tempfile.TemporaryDirectory() as folder, patch("gif.os.cpu_count", return_value=1):
            with patch("gif._encode") as encode, patch("gif.os.path.getsize", return_value=0):
                iso.write_gif(moving, "slow", folder, frames=4, samples=1, themes=("light",), report=False)
            self.assertEqual(positions, [0, 0.005, 0.01, 0.015])
            self.assertGreater(len(np.unique(encode.call_args.args[0], axis=0)), 1)
        self.assertEqual(precision, (smooth.PLACES, smooth.TIGHT))
        self.assertFalse(gif._JOB)

    def test_decoded_gif_and_duration(self):
        with tempfile.TemporaryDirectory() as folder, patch("gif.os.cpu_count", return_value=1):
            with patch("gif.smoothness") as report:
                paths = iso.write_gif(build, "loop", folder, frames=6, fps=60, width=128, themes=("dark",))
            with Image.open(paths[0]) as im:
                self.assertEqual(im.width, 128)
                self.assertEqual(im.info["loop"], 0)
                self.assertEqual(im.n_frames, 5)
                for i in range(im.n_frames):
                    im.seek(i)
                    self.assertEqual(im.info["duration"], 20)
            decoded = gif.read(paths[0])
            np.testing.assert_array_equal(report.call_args.args[0], decoded)
            self.assertTrue(np.any(decoded[0] != decoded[1]))
            self.assertTrue(np.all(decoded[:, 0, 0] == [15, 23, 40]))

    def test_missing_encoder_fails_before_render(self):
        with tempfile.TemporaryDirectory() as folder, patch("gif.has_mp4_encoder", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "libx264"), patch("gif._map") as render_pass:
                gif.write_animation(build, "loop", folder, formats=("mp4",))
            render_pass.assert_not_called()

    @unittest.skipUnless(gif.has_mp4_encoder(), "MP4 needs FFmpeg with libx264")
    def test_video_and_published_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            img = root / "assets/img"
            img.mkdir(parents=True)
            scene = root / "test-iso-box.py"
            scene.write_text("FRAMES, FPS = 5, 50\ndef build(s, t):\n    s.box(t, 0, 0, 1, 1, 1, 'teal')\n")
            args = ["render.py", str(scene), "--out", folder, "--width", "121",
                    "--mp4", "--gif", "--publish", "--card"]
            out = io.StringIO()
            with redirect_stdout(out), patch.object(render, "ROOT", root), patch.object(sys, "argv", args):
                render.main()
            for theme in ("light", "dark"):
                base = img / ("test-iso-box-" + theme)
                self.assertTrue(base.with_suffix(".mp4").is_file())
                self.assertTrue(base.with_suffix(".svg").is_file())
                with Image.open(base.with_suffix(".gif")) as im:
                    self.assertEqual((im.width, im.n_frames), (120, 5))
                self.assertIn(f'iso-{theme} iso-still', out.getvalue())
            with Image.open(img / "test-ill-box.webp") as card:
                self.assertEqual(card.size, (1456, 1092))
            self.assertEqual(out.getvalue().count("120 x "), 4)
            self.assertEqual(out.getvalue().count("smoothness:"), 4)
            self.assertEqual(out.getvalue().count("<video "), 2)
            self.assertIn("prefers-reduced-motion", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
