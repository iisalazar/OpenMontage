# Everything OpenMontage needs to render, without a GPU. Your projects stay in the folder you mount.
# Build: podman build -t openmontage .     or: docker build -f Containerfile -t openmontage .
FROM node:22-trixie-slim
# Chromium also brings the libraries Remotion's own browser needs.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git make ffmpeg python3 python3-venv chromium fonts-liberation fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/openmontage
COPY requirements.txt requirements-dev.txt ./
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -q 'pip>=26.2.2' \
 && /opt/venv/bin/pip install --no-cache-dir -q -r requirements-dev.txt piper-tts faster-whisper
COPY remotion-composer/package.json remotion-composer/package-lock.json remotion-composer/
RUN cd remotion-composer && npm ci --no-audit --no-fund && npx remotion browser ensure \
 && ln -s "$(find "$PWD/node_modules/.remotion" -type f -name '*headless*shell*' -perm -u+x | head -1)" /usr/local/bin/chrome-headless-shell \
 && chrome-headless-shell --version
RUN npm install -g --no-audit --no-fund hyperframes@0.10.74 gsap@3.14.2
COPY . .
# Remotion writes here, also when the container runs as another user (docker run --user).
RUN mkdir -p projects remotion-composer/projects remotion-composer/node_modules/.cache /cache \
 && chmod 777 projects remotion-composer remotion-composer/projects remotion-composer/node_modules remotion-composer/node_modules/.cache /cache
ENV PATH=/opt/venv/bin:/usr/local/bin:/usr/bin:/bin VIRTUAL_ENV=/opt/venv HOME=/cache \
    OPENMONTAGE_GSAP=/usr/local/lib/node_modules/gsap/dist/gsap.min.js HYPERFRAMES_BROWSER_PATH=/usr/local/bin/chrome-headless-shell \
    PYTHONDONTWRITEBYTECODE=1
VOLUME /cache
CMD ["bash"]
