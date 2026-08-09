import numpy as np
import unittest
from PIL import Image

from color_swapper.core import ReplaceMode, replace_color


class ColorReplacementTests(unittest.TestCase):
    def test_solid_replacement_only_changes_pixels_in_threshold(self):
        image = Image.fromarray(np.array([[[0, 255, 0], [255, 0, 0]]], dtype=np.uint8), "RGB")
        result = np.asarray(replace_color(image, (0, 250, 0), (0, 0, 255), 10, ReplaceMode.SOLID))
        self.assertEqual(result.tolist(), [[[0, 0, 255], [255, 0, 0]]])

    def test_hue_shift_preserves_brightness_variation(self):
        image = Image.fromarray(np.array([[[0, 100, 0], [0, 200, 0]]], dtype=np.uint8), "RGB")
        result = np.asarray(replace_color(image, (0, 150, 0), (0, 0, 200), 80, ReplaceMode.HUE_SHIFT))
        self.assertLess(result[0, 0, 2], result[0, 1, 2])
        self.assertTrue(np.all(result[..., 2] > result[..., 0]))

    def test_alpha_channel_is_unchanged(self):
        image = Image.fromarray(np.array([[[0, 255, 0, 37]]], dtype=np.uint8), "RGBA")
        result = np.asarray(replace_color(image, (0, 255, 0), (0, 0, 255), 0, ReplaceMode.SOLID))
        self.assertEqual(result[0, 0].tolist(), [0, 0, 255, 37])

    def test_invalid_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            replace_color(Image.new("RGB", (1, 1)), (0, 0, 0), (1, 1, 1), 500)


if __name__ == "__main__":
    unittest.main()
