"""Whether tools that generate images or footage with AI may run.

Set by ``policy.ai_media`` in config.yaml; ``OPENMONTAGE_AI_MEDIA=on|off``
overrides it for one run. Stock libraries, renderers, drawing tools, voices and
transcription are never affected.
"""

from __future__ import annotations

import os
from typing import Any

ENV_VAR = "OPENMONTAGE_AI_MEDIA"
GENERATED_CAPABILITIES = {
    "image_generation",
    "video_generation",
    "avatar",
    "3d_asset_generation",
}


def ai_media_allowed() -> bool:
    value = os.environ.get(ENV_VAR, "").strip().lower()
    if value:
        return value in {"1", "on", "true", "yes"}
    from lib.config_model import OpenMontageConfig

    return OpenMontageConfig.load().policy.ai_media


def generates_ai_media(tool: Any) -> bool:
    if tool.capability not in GENERATED_CAPABILITIES or tool.provider == "selector":
        # Selectors only pick a provider, and each provider is checked itself.
        return False
    return not any(c.startswith("stock_") for c in tool.capabilities)


def refusal(tool: Any) -> str | None:
    """Why this tool may not run, or None when it may."""
    if not generates_ai_media(tool) or ai_media_allowed():
        return None
    return (
        f"{tool.name} makes AI images or footage, which is turned off here. "
        f"Ask the user before turning it on (policy.ai_media in config.yaml, or {ENV_VAR}=on)."
    )
