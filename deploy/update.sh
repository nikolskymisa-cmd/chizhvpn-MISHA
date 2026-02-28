#!/usr/bin/env bash
set -euo pipefail
cd /opt/vpnbot

echo "[1/3] Pull code (if git)"
if [ -d .git ]; then
  git pull --rebase
else
  echo "no git repo, skip pull"
fi

echo "[2/3] Migrations"
if [ -f alembic.ini ]; then
  /opt/vpnbot/.venv/bin/alembic upgrade head
else
  echo "no alembic.ini, skip"
fi

echo "[3/3] Restart"
systemctl restart vpnbot
systemctl status vpnbot --no-pager -l | head -n 25
echo "done"
