# Self-hosted fork

This fork of [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) adds, on the `self-host` branch:

- **A container** (`Containerfile`) for Podman or Docker, tested on ARM. No GPU.
- **Your own script and voice.** `scripts/import_approved.py` starts a project from them, and the words can't be changed afterwards.
- **No AI images or footage by default.** `policy.ai_media` in `config.yaml`, or `OPENMONTAGE_AI_MEDIA=on` for one run.
- **Offline HyperFrames rendering**, with the copy of GSAP in the container.

## Use

```bash
podman build -t openmontage .
podman run --rm -it --shm-size 1g -v ./projects:/opt/openmontage/projects:z -v openmontage-cache:/cache openmontage
```

With Docker, add `--user "$(id -u):$(id -g)"` so the files belong to you.

Inside the container:

```bash
python scripts/import_approved.py my-video --title "My video" --script projects/script.txt --voice projects/voice.wav
```

The creative work is done by a coding agent that follows `AGENT_GUIDE.md`. The container has the tools, not an agent.

## Update from the original

```bash
git fetch upstream && git merge upstream/main
```

License: AGPL-3.0, like the original. If other people use your changed version over a network, offer them its source.
