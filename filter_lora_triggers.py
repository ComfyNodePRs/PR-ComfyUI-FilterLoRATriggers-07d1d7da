# -*- coding: utf-8 -*-
"""Filter LoRA Manager trigger_words before appending to positives."""
from __future__ import annotations

import re
from typing import Iterable

# Substring match (case-insensitive) — drop whole trigger token if hit
BLOCK_SUBSTR = [
    "prostitut",
    "money",
    "cash",
    "dollar",
    "payment",
    "wallet",
    "condom",
    "used condom",
    "condom wrapper",
    "holding money",
    "holding used",
    "holding condom",
    "sugar daddy",
    "sugar baby",
    "pay for sex",
    "paid sex",
    "brothel",
    "hooker",
    "whore",
    "escort",
    "windows\\",
    "windowspowershell",
    "program files",
    "system32",
    ".ps1",
    ".ps1xml",
    ".xml",
    "c:\\",
    "g:\\",
    "modules\\",
    "storagebus",
    "format.ps1",
    "imminet",  # common typo junk from some packs
]

# Exact / near-exact drops (after normalize)
BLOCK_EXACT = {
    "prostitution",
    "money",
    "cash",
    "condom",
    "holding money",
    "holding used condom",
    "holding condom wrapper",
}


def _normalize_token(tok: str) -> str:
    t = tok.strip().strip(",").strip()
    # LoRA manager often emits @TriggerName
    if t.startswith("@"):
        t = t[1:]
    t = re.sub(r"\s+", " ", t)
    return t


def _is_blocked(tok: str) -> bool:
    if not tok:
        return True
    # filesystem / path garbage
    if "/" in tok or "\\" in tok or ":" in tok and len(tok) > 3:
        # allow normal tags like "cheating (relationship)" — colon rarely used
        if re.search(r"[A-Za-z]:\\", tok) or "\\" in tok or tok.endswith((".xml", ".ps1", ".ps1xml", ".py", ".txt")):
            return True
    low = tok.lower()
    if low in BLOCK_EXACT:
        return True
    for b in BLOCK_SUBSTR:
        if b in low:
            return True
    # drop pure noise
    if len(low) <= 1:
        return True
    return False


def filter_trigger_words(text: str, extra_block: str = "") -> str:
    if not text or not str(text).strip():
        return ""

    extra = [x.strip().lower() for x in re.split(r"[,;\n]+", extra_block or "") if x.strip()]

    # LoRA Manager joins with ",, "
    raw_parts = re.split(r",,+|\n+|;+", str(text))
    kept: list[str] = []
    seen: set[str] = set()

    for part in raw_parts:
        tok = _normalize_token(part)
        if not tok:
            continue
        low = tok.lower()
        if low in seen:
            continue
        if any(e and e in low for e in extra):
            continue
        if _is_blocked(tok):
            continue
        seen.add(low)
        kept.append(tok)

    return ", ".join(kept)


class FilterLoRATriggers:
    """Clean LoRA Manager trigger_words before concat into positive."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "trigger_words": ("STRING", {"forceInput": True, "multiline": True}),
            },
            "optional": {
                "extra_blocklist": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": "Extra comma-separated substrings to drop (case-insensitive)",
                    },
                ),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("filtered_triggers",)
    FUNCTION = "filter"
    CATEGORY = "utils/prompt"

    def filter(self, trigger_words: str, extra_blocklist: str = ""):
        return (filter_trigger_words(trigger_words, extra_blocklist),)


NODE_CLASS_MAPPINGS = {
    "FilterLoRATriggers": FilterLoRATriggers,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "FilterLoRATriggers": "Filter LoRA Triggers (block money/prostitution/paths)",
}
