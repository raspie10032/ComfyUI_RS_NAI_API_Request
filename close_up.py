# SPDX-License-Identifier: GPL-3.0-only
"""Select detector results before character matching. No SAM or repair masks."""
from dataclasses import dataclass
import math

import numpy as np
from PIL import Image

from .errors import user_error

MODES = ("off", "highest_confidence", "all")


def inputs():
    size = {"default": 1024, "min": 64, "max": 4096, "step": 64,
            "tooltip": "Output pixels in multiples of 64. Anlas protection requires each side ≤1024."}
    return {
        "close_up_mode": (list(MODES), {"default": "off", "tooltip":
            "Off: correct faces on the original. Highest confidence: only the highest detector score. "
            "All: left to right up to max_regions. One request per accepted crop. "
            "Anlas protection uses focused inpainting. Turning it off uses standard img2img and may spend Anlas."}),
        "close_up_width": ("INT", dict(size)),
        "close_up_height": ("INT", dict(size)),
        "close_up_refine_prompt": ("BOOLEAN", {"default": True, "tooltip":
            "Add close-up and face focus, removing group and out-of-frame tags from the positive prompt."}),
        "noise": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01,
                            "tooltip": "Extra noise for standard img2img only. Ignored with Anlas protection."}),
    }


def blocked():
    try:
        from comfy_execution.graph import ExecutionBlocker
    except ImportError:  # Plain Python outside ComfyUI.
        return None
    return ExecutionBlocker(None)


@dataclass(frozen=True)
class CloseUp:
    mode: str
    width: int
    height: int
    refine_prompt: bool
    noise: float

    def validate(self, protected, strength, max_regions, threshold):
        if self.mode not in MODES[1:]:
            raise ValueError("Unknown close_up_mode.")
        if any(type(v) is not int or not 64 <= v <= 4096 or v % 64 for v in (self.width, self.height)):
            raise ValueError("Close-up width and height must be multiples of 64 from 64 to 4096.")
        if protected and max(self.width, self.height) > 1024:
            raise user_error("FREE_CONDITIONS", RuntimeError, "limit_opus_free requires both close-up dimensions ≤1024.")
        if type(max_regions) is not int or not 1 <= max_regions <= 64:
            raise ValueError("max_regions must be between 1 and 64.")
        for name, value in (("strength", strength), ("bbox_threshold", threshold), ("noise", 0 if protected else self.noise)):
            if type(value) not in (float, int) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be between 0 and 1.")


@dataclass(frozen=True)
class Face:
    bbox: tuple
    confidence: float
    crop_region: tuple
    frame: tuple


def _confidence(seg):
    score = getattr(seg, "confidence", None)
    if score is None or isinstance(score, bool):
        return None
    try:
        value = float(score.item() if hasattr(score, "item") else score)
    except (TypeError, ValueError, RuntimeError, OverflowError):
        return None
    return value if 0 <= value <= 1 else None


def _center(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _frame(box, boxes, size, aspect, factor):
    """Fit the whole face, limiting extra context at the midpoint to nearby faces."""
    w, h = size
    cx, cy = _center(box)
    minimum = max(box[3] - box[1], (box[2] - box[0]) / aspect)
    available = min(minimum * factor, h, w / aspect)
    for other in boxes:
        if other != box:
            x, y = _center(other)
            available = min(available, max(abs(x - cx) / aspect, abs(y - cy)))
    fh = max(minimum, available)
    fw, fh = max(1, round(fh * aspect)), max(1, round(fh))

    def start(center, extent, limit):
        edge = limit - extent
        return min(max(round(center - extent / 2), min(0, edge)), max(0, edge))

    x, y = start(cx, fw, w), start(cy, fh, h)
    return (x, y, x + fw, y + fh)


def plan(detected, size, settings, factor, threshold, max_regions):
    w, h = size
    candidates = []
    missing = False
    for seg in detected:
        x0, y0, x1, y1 = map(float, seg.bbox)
        if not all(map(math.isfinite, (x0, y0, x1, y1))):
            continue
        box = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        score = _confidence(seg)
        if score is None:
            missing = True
            continue
        if score < threshold:
            continue
        candidates.append((box, score))
    if not candidates and missing:
        raise ValueError("Close-up requires a detector with a valid confidence score. / 클로즈업에는 검출 신뢰도 점수가 필요합니다.")
    candidates.sort(key=lambda pair: _center(pair[0]))
    boxes = [box for box, _ in candidates]
    regions = []
    for box, score in candidates:
        frame = _frame(box, boxes, size, settings.width / settings.height, factor)
        x, y, right, bottom = frame
        crop = max(0, x), max(0, y), min(w, right), min(h, bottom)
        regions.append(Face(box, score, crop, frame))
    if regions and settings.mode == "highest_confidence":
        return regions, [max(range(len(regions)), key=lambda i: regions[i].confidence)]
    return regions, list(range(min(len(regions), max_regions)))


def crop_pixels(source, face, width, height):
    """Preserve aspect at the image edges without allocating a huge padded source."""
    left, top, right, bottom = face.crop_region
    crop = source.crop(face.crop_region).convert("RGB")
    if face.frame == face.crop_region:
        return crop.resize((width, height), Image.Resampling.LANCZOS)
    x0, y0, x1, y1 = face.frame
    sx, sy = width / (x1 - x0), height / (y1 - y0)
    x = min(width - 1, round((left - x0) * sx))
    y = min(height - 1, round((top - y0) * sy))
    x2 = max(x + 1, round((right - x0) * sx))
    y2 = max(y + 1, round((bottom - y0) * sy))
    pixels = np.asarray(crop.resize((x2 - x, y2 - y), Image.Resampling.LANCZOS))
    return Image.fromarray(np.pad(pixels, ((y, height - y2), (x, width - x2), (0, 0)), mode="edge"))
