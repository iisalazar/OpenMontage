import json

import pytest

from lib.approved_script import check_unchanged, import_approved
from lib.checkpoint import CheckpointValidationError, write_checkpoint

TEXT = "The sun is a guy.\n\nHe's   a superhero.\n"
WORDS = [
    {"word": w, "startMs": i * 500, "endMs": i * 500 + 400}
    for i, w in enumerate(["the", "Sun", "is", "a", "guy.", "He’s", "a", "superhero."])
]


def _import(tmp_path, **changes):
    voice = tmp_path / "v.WAV"
    voice.write_bytes(b"sound")
    options = {"title": "T", "script_text": TEXT, "voice": voice, "words": WORDS, "duration": 4.5}
    return import_approved("demo", pipeline_dir=tmp_path / "projects", **{**options, **changes})


def _script(project):
    return json.loads((project / "artifacts/script.json").read_text())


def test_import_times_each_paragraph(tmp_path):
    project = _import(tmp_path)
    assert [(s["text"], s["start_seconds"], s["end_seconds"]) for s in _script(project)["sections"]] == [
        ("The sun is a guy.", 0, 2.5),
        ("He's a superhero.", 2.5, 4.5),
    ]
    asset = json.loads((project / "artifacts/asset_manifest.json").read_text())["assets"][0]
    assert (project / asset["path"]).read_bytes() == b"sound"


def test_wrong_recording_is_refused(tmp_path):
    with pytest.raises(ValueError, match="doesn't match"):
        _import(tmp_path, words=[{"word": "hello", "startMs": 0, "endMs": 5}])
    assert not (tmp_path / "projects").exists()


def test_second_import_is_refused(tmp_path):
    _import(tmp_path)
    with pytest.raises(ValueError, match="already"):
        _import(tmp_path)


def test_same_words_in_other_sections_are_fine(tmp_path):
    project = _import(tmp_path)
    check_unchanged(project, {"sections": [{"text": "The sun is"}, {"text": "a guy. He's a superhero."}]})


@pytest.mark.parametrize("status", ["in_progress", "awaiting_human"])
def test_checkpoint_refuses_changed_words(tmp_path, monkeypatch, status):
    monkeypatch.setattr("lib.checkpoint._enforce_stage_prerequisites", lambda *a, **k: None)
    project = _import(tmp_path)
    script = _script(project)
    write_checkpoint(tmp_path / "projects", "demo", "script", status, {"script": script})
    script["sections"][1]["text"] = "He's a hero."
    with pytest.raises(CheckpointValidationError, match="may not be changed"):
        write_checkpoint(tmp_path / "projects", "demo", "script", status, {"script": script})
