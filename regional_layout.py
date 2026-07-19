# -*- coding: utf-8 -*-
"""Layout preset → region masks for Attention Couple / regional prompting."""
from __future__ import annotations

import torch


def _rect_mask(h: int, w: int, x0: float, y0: float, x1: float, y1: float) -> torch.Tensor:
    """Normalized [0,1] rect → (1,H,W) mask."""
    mask = torch.zeros((1, h, w), dtype=torch.float32)
    xa = max(0, min(w, int(x0 * w)))
    xb = max(0, min(w, int(x1 * w)))
    ya = max(0, min(h, int(y0 * h)))
    yb = max(0, min(h, int(y1 * h)))
    if xb > xa and yb > ya:
        mask[:, ya:yb, xa:xb] = 1.0
    return mask


def _feather(mask: torch.Tensor, px: int) -> torch.Tensor:
    if px <= 0:
        return mask
    # box blur via avg pool
    k = px * 2 + 1
    pad = px
    m = mask.unsqueeze(0)  # 1,1,H,W
    m = torch.nn.functional.avg_pool2d(m, kernel_size=k, stride=1, padding=pad)
    return m.squeeze(0).clamp(0, 1)


# preset → list of (x0,y0,x1,y1) for A,B,C (None = unused)
PRESETS = {
    "OFF": [(0.0, 0.0, 1.0, 1.0), None, None],
    "!!": [(0.0, 0.0, 0.55, 1.0), (0.45, 0.0, 1.0, 1.0), None],
    "!!!": [(0.0, 0.0, 0.40, 1.0), (0.30, 0.0, 0.70, 1.0), (0.60, 0.0, 1.0, 1.0)],
    "TB": [(0.0, 0.0, 1.0, 0.55), (0.0, 0.45, 1.0, 1.0), None],
    "TMB": [(0.0, 0.0, 1.0, 0.38), (0.0, 0.30, 1.0, 0.70), (0.0, 0.62, 1.0, 1.0)],
}


def normalize_layout(s: str) -> str:
    t = (s or "!!").strip().upper().replace(" ", "")
    aliases = {
        "2": "!!",
        "3": "!!!",
        "LR": "!!",
        "LMR": "!!!",
        "TOPBOTTOM": "TB",
        "TOPMIDBOTTOM": "TMB",
        "TOP-MIDDLE-BOTTOM": "TMB",
        "TOP-BOTTOM": "TB",
        "SINGLE": "OFF",
        "FULL": "OFF",
        "1": "OFF",
    }
    t = aliases.get(t, t)
    if t not in PRESETS:
        # allow literal ! patterns
        if t.replace("!", "") == "" and len(t) in (1, 2, 3):
            t = "!" * len(t) if len(t) > 1 else "OFF"
            if t == "!":
                t = "OFF"
        else:
            t = "!!"
    return t


class RegionalLayoutMasks:
    """Build A/B/C masks from layout token: OFF | !! | !!! | TB | TMB"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "layout": (
                    "STRING",
                    {
                        "default": "!!",
                        "multiline": False,
                        "tooltip": "OFF | !! | !!! | TB | TMB (or from layout list)",
                    },
                ),
                "width": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8}),
                "height": ("INT", {"default": 1536, "min": 64, "max": 8192, "step": 8}),
                "feather": ("INT", {"default": 24, "min": 0, "max": 128}),
            }
        }

    RETURN_TYPES = ("MASK", "MASK", "MASK", "INT", "STRING")
    RETURN_NAMES = ("mask_a_wife", "mask_b_bull", "mask_c_husband", "region_count", "layout_used")
    FUNCTION = "build"
    CATEGORY = "utils/regional"

    def build(self, layout: str, width: int, height: int, feather: int = 24):
        key = normalize_layout(layout)
        rects = PRESETS[key]
        masks = []
        count = 0
        for r in rects:
            if r is None:
                masks.append(torch.zeros((1, height, width), dtype=torch.float32))
            else:
                m = _rect_mask(height, width, *r)
                m = _feather(m, feather)
                masks.append(m)
                count += 1
        # OFF counts as 1 region
        if key == "OFF":
            count = 1
        return (masks[0], masks[1], masks[2], count, key)


class RegionalLayoutInfo:
    """Parse layout token only (for switches / debug)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"layout": ("STRING", {"default": "!!", "forceInput": True})}}

    RETURN_TYPES = ("STRING", "INT")
    RETURN_NAMES = ("layout_used", "region_count")
    FUNCTION = "parse"
    CATEGORY = "utils/regional"

    def parse(self, layout: str):
        key = normalize_layout(layout)
        rects = PRESETS[key]
        count = sum(1 for r in rects if r is not None)
        if key == "OFF":
            count = 1
        return (key, count)


NODE_CLASS_MAPPINGS = {
    "RegionalLayoutMasks": RegionalLayoutMasks,
    "RegionalLayoutInfo": RegionalLayoutInfo,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "RegionalLayoutMasks": "Regional Layout Masks (!! / !!! / TB / TMB)",
    "RegionalLayoutInfo": "Regional Layout Info",
}
