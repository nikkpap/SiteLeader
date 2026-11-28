#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════
#  SiteLeader — automatic update from GitHub (Raspberry Pi · Luckfox Pico · Debian/Ubuntu)
#  Runs from siteleader-update.timer (a few minutes after boot and every 6 hours)
#  or by hand:  siteleader update      (or: sudo siteleader-update --force)
#
#  Turn off:  siteleader autoupdate off   (or AUTO_UPDATE=off in siteleader-settings.txt)
#  Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
# ═══════════════════════════════════════════════════════════════════════════
REPO=nikkpap/SiteLeader
APP=/opt/siteleader/SiteLeader.py
DATA=/var/lib/siteleader
LOG=$DATA/update.log
TMP=/tmp/siteleader-update
FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1
[ "$(id -u)" = 0 ] || exec sudo bash "$0" "$@"
mkdir -p "$DATA"
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
[ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 100000 ] && tail -c 40000 "$LOG" > "$LOG.t" && mv "$LOG.t" "$LOG"

# ── enabled? ──
if [ "$FORCE" = 0 ]; then
  [ -f "$DATA/autoupdate.off" ] && { log "Auto-update: OFF (siteleader autoupdate on)"; exit 0; }
  if [ -f "$DATA/settings.applied" ] && grep -qiE '^[[:space:]]*AUTO_UPDATE[[:space:]]*=[[:space:]]*(off|no|0)' "$DATA/settings.applied"; then
    log "Auto-update: OFF (AUTO_UPDATE=off in settings)"; exit 0
  fi
fi

ver_of() { grep -m1 -oP '^APP_VERSION = "\K[^"]+' "$1" 2>/dev/null || echo 0; }
newer() { [ "$1" = "$2" ] && return 1; [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1)" = "$1" ]; }

CUR=$(ver_of "$APP")
JSON=$(curl -fsSL --max-time 25 -H "Accept: application/vnd.github+json" \
       "https://api.github.com/repos/$REPO/releases/latest" 2>/dev/null) \
  || { log "✖ GitHub did not answer (internet?) — current v$CUR"; exit 0; }
LATEST=$(echo "$JSON" | grep -m1 -oE '"tag_name": *"v?[^"]+"' | grep -oE '[0-9][0-9.]*[0-9]')
[ -n "$LATEST" ] || { log "✖ No version found on GitHub"; exit 0; }

if ! newer "$LATEST" "$CUR"; then
  log "✔ Up to date: v$CUR (GitHub: v$LATEST)"
  exit 0
fi

BOARD=$(cat "$DATA/board" 2>/dev/null)
case "$BOARD" in luckfox) PKG=SiteLeader-Luckfox ;; *) PKG=SiteLeader-Pi ;; esac
log "⬇ New version v$LATEST (current v$CUR) — downloading $PKG…"
rm -rf "$TMP"; mkdir -p "$TMP"
if ! curl -fsSL --max-time 300 -o "$TMP/pkg.zip" \
     "https://github.com/$REPO/releases/download/v$LATEST/${PKG}_v$LATEST.zip"; then
  curl -fsSL --max-time 300 -o "$TMP/pkg.zip" \
     "https://github.com/$REPO/releases/latest/download/$PKG.zip" \
    || { log "✖ Download failed"; exit 1; }
fi
command -v unzip >/dev/null || { apt-get install -y -qq unzip >/dev/null 2>&1 || python3 -c 1; }
if command -v unzip >/dev/null; then unzip -oq "$TMP/pkg.zip" -d "$TMP" || { log "✖ Broken zip"; exit 1; }
else python3 -m zipfile -e "$TMP/pkg.zip" "$TMP" || { log "✖ Broken zip"; exit 1; }; fi
P=$(ls -d "$TMP"/SiteLeader-*/ 2>/dev/null | head -1); P=${P%/}
NEWAPP=$(ls -1 "$P"/SiteLeader_v*.pyw 2>/dev/null | sort -V | tail -1)
[ -n "$NEWAPP" ] && python3 -m py_compile "$NEWAPP" 2>/dev/null || { log "✖ The new app failed the check — nothing changed"; exit 1; }
sed -i 's/\r$//' "$P"/*.sh "$P"/siteleader 2>/dev/null

# ── tools (scripts) ──
install -m 755 "$P/siteleader-boot.sh"   /usr/local/sbin/siteleader-boot
install -m 755 "$P/siteleader-update.sh" /usr/local/sbin/siteleader-update
install -m 755 "$P/siteleader"           /usr/local/bin/siteleader
install -D -m 755 "$P/tailscale.sh"    /usr/local/share/siteleader/tailscale.sh
[ -f "$P/siteleader-pwcheck.sh" ] && install -m 755 "$P/siteleader-pwcheck.sh" /usr/local/sbin/siteleader-pwcheck
# the user's tailscale.sh (exists = ON) — updated, keeping its AUTHKEY
U=$(cat "$DATA/user" 2>/dev/null); [ -n "$U" ] || U=$(getent passwd 1000 | cut -d: -f1); U=${U:-root}; UH=$(getent passwd "$U" | cut -d: -f6); UH=${UH:-/root}
if [ -f "$UH/tailscale.sh" ]; then
  K=$(grep -m1 -oP '^AUTHKEY="\K[^"]*' "$UH/tailscale.sh")
  cp -f "$P/tailscale.sh" "$UH/tailscale.sh"; [ -n "$K" ] && sed -i "s|^AUTHKEY=\"\"|AUTHKEY=\"$K\"|" "$UH/tailscale.sh"
  chown "$U": "$UH/tailscale.sh" 2>/dev/null
fi
# optional steps of the new version (e.g. new services)
[ -f "$P/post-update.sh" ] && bash "$P/post-update.sh" >> "$LOG" 2>&1

# ── the app: in the user's home (the boot service finds it there) ──
rm -f "$UH"/SiteLeader_v*.pyw
cp -f "$NEWAPP" "$UH/"; chown "$U": "$UH/$(basename "$NEWAPP")" 2>/dev/null
[ "$(df -m --output=size /run | tail -1 | tr -d ' ')" -lt 32 ] && mount -o remount,size=32M /run 2>/dev/null
systemctl daemon-reload 2>/dev/null
systemctl restart siteleader-boot
sleep 20
log "✔ Updated to v$(ver_of "$APP") ($(systemctl is-active siteleader-boot))"
rm -rf "$TMP"
