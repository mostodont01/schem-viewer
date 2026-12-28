#!/usr/bin/env bash
# From the laptop: ./install.sh server   (static site as a user service on 127.0.0.1:8793; no admin rights used)
set -euo pipefail
HOST=${1:?usage: install.sh <ssh-host>}
ssh "$HOST" bash -s <<'REMOTE'
set -euo pipefail
mkdir -p ~/schem-viewer/site ~/.config/systemd/user
cat > ~/.config/systemd/user/schem-viewer.service <<UNIT
[Unit]
Description=Schematics on the phone

[Service]
ExecStart=/usr/bin/python3 -m http.server 8793 --bind 127.0.0.1 --directory %h/schem-viewer/site
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload
systemctl --user enable --now schem-viewer.service
sleep 1; curl -fsS -o /dev/null http://127.0.0.1:8793/ && echo "running on 127.0.0.1:8793"
REMOTE
echo "Needs admin rights once: ssh $HOST sudo tailscale serve --bg --https=8446 8793"
