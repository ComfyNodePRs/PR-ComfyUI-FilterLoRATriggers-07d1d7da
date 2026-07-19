# -*- coding: utf-8 -*-
"""
Load nodes without relative imports (hyphenated folder names break `from .module`).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_DIR = Path(__file__).resolve().parent
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}


def _load(mod_name: str, file_name: str):
    path = _DIR / file_name
    if not path.exists():
        print(f"[ComfyUI-FilterLoRATriggers] missing {path}")
        return None
    # unique module name to avoid collisions
    full_name = f"comfyui_filter_lora_triggers_{mod_name}"
    spec = importlib.util.spec_from_file_location(full_name, path)
    if spec is None or spec.loader is None:
        print(f"[ComfyUI-FilterLoRATriggers] cannot load {path}")
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print(f"[ComfyUI-FilterLoRATriggers] error loading {file_name}: {e}")
        return None
    return mod


for _name, _file in (
    ("filter_lora_triggers", "filter_lora_triggers.py"),
    ("regional_layout", "regional_layout.py"),
):
    _m = _load(_name, _file)
    if _m is None:
        continue
    if hasattr(_m, "NODE_CLASS_MAPPINGS"):
        NODE_CLASS_MAPPINGS.update(_m.NODE_CLASS_MAPPINGS)
    if hasattr(_m, "NODE_DISPLAY_NAME_MAPPINGS"):
        NODE_DISPLAY_NAME_MAPPINGS.update(_m.NODE_DISPLAY_NAME_MAPPINGS)

print(
    "[ComfyUI-FilterLoRATriggers] registered:",
    list(NODE_CLASS_MAPPINGS.keys()),
)

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
