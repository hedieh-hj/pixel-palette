"""Image color replacement routines shared by the GUI and tests."""

from __future__ import annotations

from enum import Enum

import numpy as np
from PIL import Image


class ReplaceMode(str, Enum):
    SOLID = "Solid color"
    HUE_SHIFT = "Preserve shading"


def _rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """Convert float RGB [0, 1] to HSV [0, 1] without extra dependencies."""
    maximum = rgb.max(axis=-1)
    minimum = rgb.min(axis=-1)
    delta = maximum - minimum
    hue = np.zeros_like(maximum)
    nonzero = delta > 1e-10

    red = nonzero & (maximum == rgb[..., 0])
    green = nonzero & (maximum == rgb[..., 1])
    blue = nonzero & (maximum == rgb[..., 2])
    hue[red] = ((rgb[..., 1][red] - rgb[..., 2][red]) / delta[red]) % 6
    hue[green] = (rgb[..., 2][green] - rgb[..., 0][green]) / delta[green] + 2
    hue[blue] = (rgb[..., 0][blue] - rgb[..., 1][blue]) / delta[blue] + 4
    hue /= 6

    saturation = np.divide(delta, maximum, out=np.zeros_like(delta), where=maximum > 0)
    return np.stack((hue, saturation, maximum), axis=-1)


def _hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    hue = (hsv[..., 0] % 1.0) * 6
    saturation = np.clip(hsv[..., 1], 0, 1)
    value = np.clip(hsv[..., 2], 0, 1)
    sector = np.floor(hue).astype(np.int16) % 6
    fraction = hue - np.floor(hue)
    p = value * (1 - saturation)
    q = value * (1 - fraction * saturation)
    t = value * (1 - (1 - fraction) * saturation)
    choices = (
        np.stack((value, t, p), axis=-1), np.stack((q, value, p), axis=-1),
        np.stack((p, value, t), axis=-1), np.stack((p, q, value), axis=-1),
        np.stack((t, p, value), axis=-1), np.stack((value, p, q), axis=-1),
    )
    return np.choose(sector[..., None], choices)


def replace_color(
    image: Image.Image,
    source_rgb: tuple[int, int, int],
    target_rgb: tuple[int, int, int],
    threshold: int,
    mode: ReplaceMode = ReplaceMode.HUE_SHIFT,
    feather: int = 0,
) -> Image.Image:
    """Replace pixels close to ``source_rgb`` while retaining the input mode.

    Distance is Euclidean in RGB. In hue-shift mode, each selected pixel's hue
    is rotated by the source-to-target hue difference while its local shading
    is retained. Target saturation/value act as gentle scale factors.
    """
    if not 0 <= threshold <= 442:
        raise ValueError("threshold must be between 0 and 442")
    if feather < 0:
        raise ValueError("feather must be non-negative")

    original_mode = image.mode
    rgba = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
    rgb = rgba[..., :3].astype(np.float32)
    source = np.asarray(source_rgb, dtype=np.float32)
    distance = np.linalg.norm(rgb - source, axis=-1)

    if feather:
        weight = np.clip((threshold + feather - distance) / feather, 0, 1)[..., None]
    else:
        weight = (distance <= threshold).astype(np.float32)[..., None]

    if mode == ReplaceMode.SOLID:
        replacement = np.broadcast_to(np.asarray(target_rgb, dtype=np.float32), rgb.shape)
    else:
        pixels_hsv = _rgb_to_hsv(rgb / 255.0)
        source_hsv = _rgb_to_hsv(source.reshape(1, 1, 3) / 255.0)[0, 0]
        target_hsv = _rgb_to_hsv(np.asarray(target_rgb, dtype=np.float32).reshape(1, 1, 3) / 255.0)[0, 0]
        pixels_hsv[..., 0] = (pixels_hsv[..., 0] + target_hsv[0] - source_hsv[0]) % 1.0
        if source_hsv[1] > 1e-6:
            pixels_hsv[..., 1] = np.clip(pixels_hsv[..., 1] * target_hsv[1] / source_hsv[1], 0, 1)
        replacement = _hsv_to_rgb(pixels_hsv) * 255.0

    rgba[..., :3] = np.rint(rgb * (1 - weight) + replacement * weight).astype(np.uint8)
    result = Image.fromarray(rgba, "RGBA")
    if original_mode == "RGBA":
        return result
    if original_mode in {"RGB", "L", "LA"}:
        return result.convert(original_mode)
    return result.convert("RGB")

