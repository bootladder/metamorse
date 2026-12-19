# metamorse as a container (infra APP-CONTRACT.md). Linux, the meta key; no tone input.
# Runs as your uid with /dev/input, /dev/uinput and the desktop session passed in.
# Set METAMORSE_SPAWN so `sh` actions start on the desktop, not in here.
FROM debian:trixie-slim

# python3-tk: the OSD. x11-xserver-utils: xrandr, for its placement.
# systemd: only for the systemd-run client (METAMORSE_SPAWN); no init runs in here.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      python3 python3-evdev python3-tk x11-xserver-utils systemd \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY metamorse/ metamorse/
COPY share/ share/

# No checkout in the image for `git describe`: stamp the version instead.
ARG VERSION=unknown
RUN python3 -m metamorse.version "$VERSION"

ENTRYPOINT ["python3", "-m", "metamorse.cli"]
CMD ["run"]
