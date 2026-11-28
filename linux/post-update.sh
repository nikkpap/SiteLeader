#!/bin/bash
# SiteLeader — system services. Runs from the installer and after every automatic update.
# Same for every board: Raspberry Pi · Luckfox Pico · other Debian/Ubuntu.
HERE=$(cd "$(dirname "$0")" && pwd)
DATA=/var/lib/siteleader
mkdir -p "$DATA"
RUN_MB=$(df -m --output=size /run 2>/dev/null | tail -1 | tr -d ' ')
[ "${RUN_MB:-99}" -lt 32 ] && mount -o remount,size=32M /run 2>/dev/null

# ── board ──
MODEL=$(tr -d '\0' < /proc/device-tree/model 2>/dev/null)
case "$MODEL" in
  *Raspberry*) BOARD=pi ;;
  *Luckfox*|*luckfox*|*LUCKFOX*) BOARD=luckfox ;;
  *) if [ -f /etc/rpi-issue ]; then BOARD=pi; elif grep -qi rv1106 /proc/device-tree/compatible 2>/dev/null; then BOARD=luckfox; else BOARD=linux; fi ;;
esac
echo "$BOARD" > "$DATA/board"
echo "${MODEL:-$(uname -m)}" > "$DATA/model"

# ── old Raspberry Pi install (install_pi.sh ≤ v1.6.13: service «siteleader», data in ~/siteleader-data) ──
for OLD in siteleader siteleader; do
  F=/etc/systemd/system/$OLD.service
  [ -f "$F" ] || continue
  OD=$(grep -m1 -oP -- '--data \K\S+' "$F")
  systemctl disable --now "$OLD" >/dev/null 2>&1
  rm -f "$F"
  if [ -n "$OD" ] && [ -d "$OD" ] && ! ls "$DATA"/*.db >/dev/null 2>&1; then
    cp -an "$OD"/. "$DATA"/ && echo "✔ Old data $OD → $DATA (the old folder is kept)"
  fi
  echo "✔ Old service «$OLD» replaced by siteleader-boot"
done
systemctl disable --now siteleader-bootwifi >/dev/null 2>&1; rm -f /etc/systemd/system/siteleader-bootwifi.service
rm -f /opt/siteleader/SiteLeader.pyw /opt/siteleader/VERSION /usr/local/bin/siteleader-wifi
[ -e /usr/local/bin/siteleader ] && ln -sf /usr/local/bin/siteleader /usr/local/bin/siteleader   # old command still works

# ── helper tools ──
[ -f "$HERE/siteleader-pwcheck.sh" ] && { sed 's/\r$//' "$HERE/siteleader-pwcheck.sh" > /usr/local/sbin/siteleader-pwcheck; chmod 755 /usr/local/sbin/siteleader-pwcheck; }
[ -f "$HERE/siteleader-password.sh" ] && { sed 's/\r$//' "$HERE/siteleader-password.sh" > /etc/profile.d/siteleader-password.sh; chmod 644 /etc/profile.d/siteleader-password.sh; }
if [ -f "$HERE/siteleader_wifi.py" ] && command -v nmcli >/dev/null; then
  sed 's/\r$//' "$HERE/siteleader_wifi.py" > /usr/local/bin/siteleader-wifi; chmod 755 /usr/local/bin/siteleader-wifi
fi

# ── /run size: only on low-RAM boards (Luckfox) ──
if [ "${RUN_MB:-99}" -lt 32 ] || [ "$BOARD" = luckfox ]; then
cat > /etc/systemd/system/siteleader-run-size.service <<'EOF'
[Unit]
Description=SiteLeader — larger /run (low RAM)
DefaultDependencies=no
After=local-fs.target
Before=sysinit.target

[Service]
Type=oneshot
ExecStart=/bin/sh -c '[ "$(df -m --output=size /run | tail -1 | tr -d " ")" -lt 32 ] && mount -o remount,size=32M /run; true'

[Install]
WantedBy=sysinit.target
EOF
  RUNSIZE=1
else
  systemctl disable siteleader-run-size >/dev/null 2>&1; rm -f /etc/systemd/system/siteleader-run-size.service
  RUNSIZE=0
fi

cat > /etc/systemd/system/siteleader-boot.service <<'EOF'
[Unit]
Description=SiteLeader server (site progress) — autostart
Wants=network-online.target time-sync.target
After=network-online.target time-sync.target

[Service]
Type=simple
ExecStart=/usr/local/sbin/siteleader-boot
Restart=always
RestartSec=10
TimeoutStartSec=infinity
Environment=PYTHONUNBUFFERED=1
Nice=5

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/siteleader-update.service <<'EOF'
[Unit]
Description=SiteLeader — check GitHub for a new version
Wants=network-online.target
After=network-online.target siteleader-boot.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/siteleader-update
Nice=10
EOF

cat > /etc/systemd/system/siteleader-update.timer <<'EOF'
[Unit]
Description=SiteLeader — auto-update (10 min after boot and every 6 hours)

[Timer]
OnBootSec=10min
OnUnitActiveSec=6h
RandomizedDelaySec=15min
Persistent=true

[Install]
WantedBy=timers.target
EOF

# ── Raspberry Pi: WiFi from the SD card (siteleader-wifi.txt on the boot partition) ──
if [ -x /usr/local/bin/siteleader-wifi ]; then
cat > /etc/systemd/system/siteleader-bootwifi.service <<'EOF'
[Unit]
Description=SiteLeader — WiFi from the SD card (siteleader-wifi.txt on the boot partition)
After=NetworkManager.service
Wants=NetworkManager.service
Before=siteleader-boot.service

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/bin/siteleader-wifi bootfile

[Install]
WantedBy=multi-user.target
EOF
  BOOTWIFI=1
else
  BOOTWIFI=0
fi

# ── time zone: default Europe/Athens (until you choose another with: siteleader clock Zone/City) ──
[ -s "$DATA/timezone" ] || echo "Europe/Athens" > "$DATA/timezone"
TZW=$(cat "$DATA/timezone" 2>/dev/null)
if [ -f "/usr/share/zoneinfo/$TZW" ] && [ "$(readlink -f /etc/localtime)" != "$(readlink -f "/usr/share/zoneinfo/$TZW")" ]; then
  timedatectl set-timezone "$TZW" 2>/dev/null || { ln -sf "/usr/share/zoneinfo/$TZW" /etc/localtime; echo "$TZW" > /etc/timezone; }
  echo "✔ time zone: $TZW (UTC$(TZ=$TZW date +%:z))"
fi

systemctl daemon-reload 2>/dev/null || { mount -o remount,size=32M /run; systemctl daemon-reload; }
[ "$RUNSIZE" = 1 ] && systemctl enable siteleader-run-size >/dev/null 2>&1
[ "$BOOTWIFI" = 1 ] && systemctl enable siteleader-bootwifi >/dev/null 2>&1
systemctl enable siteleader-boot >/dev/null 2>&1
systemctl enable --now siteleader-update.timer >/dev/null 2>&1
echo "✔ services ready (board: $BOARD)"
exit 0
