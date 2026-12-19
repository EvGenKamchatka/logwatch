#!/bin/sh
# Туннель wg в рабочую сеть поднимается внутри контейнера (NET_ADMIN),
# затем стартует сам бот.
set -e
wg-quick down /etc/wireguard/wg0.conf 2>/dev/null || true
wg-quick up /etc/wireguard/wg0.conf
exec python -m logwatch --routers /config/устройства.ini --secrets /run/secrets.env --state /state/state.json --ros-ro /app/bin/ros-ro
