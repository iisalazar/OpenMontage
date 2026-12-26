"""Start a project from a script and voice recording a person already approved.

The words are locked: ``write_checkpoint`` refuses a script that differs.
"""

from __future__ import annotations

import json
import re
import shutil
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

LOCK_FILENAME = "approved_script.txt"


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", re.sub(r"['’]", "", text.lower()))


def _paragraph_times(
    paragraphs: list[str], words: list[dict[str, Any]], duration: float
) -> list[tuple[float, float]]:
    """Start and end of each paragraph, from word times (startMs, endMs)."""
    heard = [(token, w) for w in words for token in _tokens(w["word"])]
    wanted = [token for p in paragraphs for token in _tokens(p)]
    matcher = SequenceMatcher(None, wanted, [token for token, _ in heard], autojunk=False)
    at = {b.a + k: heard[b.b + k][1] for b in matcher.get_matching_blocks() for k in range(b.size)}
    if len(at) < 0.8 * len(wanted):
        raise ValueError(
            f"The recording doesn't match the script: only {len(at)} of {len(wanted)} words line up."
        )
    starts, position = [], 0
    for index, paragraph in enumerate(paragraphs):
        count = len(_tokens(paragraph))
        first = next((at[i] for i in range(position, position + count) if i in at), None)
        if first is None:
            raise ValueError(f"The recording doesn't contain paragraph {index + 1}: {paragraph[:60]!r}")
        starts.append(0.0 if index == 0 else first["startMs"] / 1000)
        position += count
    return list(zip(starts, [*starts[1:], duration]))


def import_approved(
    project_id: str,
    *,
    title: str,
    script_text: str,
    voice: Path,
    words: list[dict[str, Any]],
    duration: float,
    pipeline_type: str = "animation",
    pipeline_dir: Path | None = None,
) -> Path:
    """Create the project with its script, voice and caption files. Returns its folder."""
    from lib.checkpoint import init_project
    from lib.paths import PROJECTS_DIR
    from schemas.artifacts import validate_artifact

    base = pipeline_dir or PROJECTS_DIR
    if (base / project_id / LOCK_FILENAME).exists():
        raise ValueError(f"{project_id} already has an approved script. Use a new project name.")
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", script_text) if _tokens(p)]
    if not paragraphs:
        raise ValueError("The script is empty.")
    script = {
        "version": "1.0",
        "title": title,
        "total_duration_seconds": duration,
        "sections": [
            {"id": f"s{i}", "text": text, "start_seconds": start, "end_seconds": end}
            for i, (text, (start, end)) in enumerate(
                zip(paragraphs, _paragraph_times(paragraphs, words, duration)), 1
            )
        ],
        "metadata": {"approved_by_user": True},
    }
    validate_artifact("script", script)

    project = init_project(project_id, title=title, pipeline_type=pipeline_type, pipeline_dir=base)
    narration = project / "assets" / "audio" / f"narration{voice.suffix.lower()}"
    shutil.copy2(voice, narration)
    manifest = {
        "version": "1.0",
        "assets": [
            {
                "id": "narration",
                "type": "narration",
                "path": str(narration.relative_to(project)),
                "source_tool": "user_supplied",
                "scene_id": "all",
                "duration_seconds": duration,
            }
        ],
        "total_cost_usd": 0,
    }
    validate_artifact("asset_manifest", manifest)
    for name, data in {"script": script, "asset_manifest": manifest, "captions": words}.items():
        (project / "artifacts" / f"{name}.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    # Last, so a failed import can be repeated.
    (project / LOCK_FILENAME).write_text("\n\n".join(paragraphs) + "\n", encoding="utf-8")
    return project


def check_unchanged(project: Path, script: Any) -> None:
    """Raise ValueError if ``script`` changes words the user approved."""
    lock = project / LOCK_FILENAME
    if not lock.exists() or not isinstance(script, dict):
        return
    approved = lock.read_text(encoding="utf-8").split()
    current = " ".join(s.get("text", "") for s in script.get("sections", [])).split()
    if approved != current:
        i = next((i for i, (a, b) in enumerate(zip(approved, current)) if a != b), min(len(approved), len(current)))
        raise ValueError(
            "This script was approved by the user and may not be changed. "
            f"Approved: {' '.join(approved[i:i + 8])!r}. Got: {' '.join(current[i:i + 8])!r}."
        )
