"""Start a project from an approved script and your own voice recording.

    python scripts/import_approved.py my-video --title "My video" \
        --script script.txt --voice voice.wav [--words words.json]

script.txt is only the spoken words, with a blank line between scenes.
words.json is a list of {"word", "startMs", "endMs"}. Without it, the recording
is transcribed on this computer with faster-whisper.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.approved_script import import_approved  # noqa: E402


def transcribe(voice: Path) -> list[dict]:
    from tools.analysis.transcriber import Transcriber

    with tempfile.TemporaryDirectory() as folder:
        result = Transcriber().execute({"input_path": str(voice), "output_dir": folder})
    if not result.success:
        raise ValueError(f"Could not transcribe the recording: {result.error}")
    return [
        {"word": w["word"].strip(), "startMs": round(float(w["start"]) * 1000), "endMs": round(float(w["end"]) * 1000)}
        for segment in result.data["segments"]
        for w in segment["words"]
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project_id")
    parser.add_argument("--title", required=True)
    parser.add_argument("--script", required=True, type=Path)
    parser.add_argument("--voice", required=True, type=Path)
    parser.add_argument("--words", type=Path)
    parser.add_argument("--pipeline", default="animation")
    args = parser.parse_args()
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(args.voice)],
            capture_output=True, text=True, check=True,
        )
        project = import_approved(
            args.project_id,
            title=args.title,
            script_text=args.script.read_text(encoding="utf-8"),
            voice=args.voice,
            words=json.loads(args.words.read_text(encoding="utf-8")) if args.words else transcribe(args.voice),
            duration=float(probe.stdout),
            pipeline_type=args.pipeline,
        )
    except subprocess.CalledProcessError as error:
        print(f"Could not read {args.voice}: {error.stderr.strip()}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Created {project}. Script and voice are locked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
