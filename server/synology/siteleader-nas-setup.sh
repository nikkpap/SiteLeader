#!/bin/sh
# ═══════════════════════════════════════════════════════════════════════════
#  SiteLeader @ Synology → server + 🗄 Manager (auto-update service + web GUI)
#
#  ssh to the NAS, then:
#    curl -fsSL https://raw.githubusercontent.com/nikkpap/SiteLeader/main/server/synology/siteleader-nas-setup.sh | sudo sh
#
#  • Keeps the mode you have now (🔒 only via Tailscale, or LAN) and all your data.
#  • Adds the "siteleader-manager" container: checks GitHub, updates the server by itself only during
#    the night (02:00–06:00, changeable), checks it came back up (rollback if not), GUI for status/update/backup/logs.
#  • GUI: https://<nas>.ts.net:8443 (Tailscale) or http://<NAS-IP>:8767 (LAN) · login with the Admin password/PIN.
#  Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
# ═══════════════════════════════════════════════════════════════════════════
DIR=${SITELEADER_DIR:-/volume1/docker/siteleader}
PORT=8766
MPORT=8767
MHTTPS=8443
ok()   { printf '\033[32m✔\033[0m %s\n' "$*"; }
info() { printf '\033[1m▶\033[0m %s\n' "$*"; }
warn() { printf '\033[33m⚠\033[0m %s\n' "$*"; }
die()  { printf '\033[31m✖ %s\033[0m\n' "$*"; exit 1; }

[ "$(id -u)" = 0 ] || die "Run it with sudo:  ... | sudo sh"
PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH
mkdir -p "$DIR/data" || die "Cannot create $DIR"
[ -S /var/run/docker.sock ] || die "Docker not found – install Container Manager from Package Center"
if docker compose version >/dev/null 2>&1; then DC="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then DC="docker-compose"
else die "docker compose not found"; fi

Y=""
for f in compose.yaml compose.yml docker-compose.yml docker-compose.yaml; do [ -f "$DIR/$f" ] && { Y="$DIR/$f"; break; }; done
[ -n "$Y" ] || Y="$DIR/compose.yaml"

# ── current mode: only Tailscale (bind 127.0.0.1 + URL) or LAN ──
URL=""; TSONLY=0
if [ -f "$Y" ] && grep -q "SITELEADER_BIND=127.0.0.1" "$Y"; then
  TSONLY=1
  URL=$(sed -n 's/.*SITELEADER_URL=\([^" ]*\).*/\1/p' "$Y" | head -1)
fi
TS=$(command -v tailscale 2>/dev/null)
[ -z "$TS" ] && [ -x /var/packages/Tailscale/target/bin/tailscale ] && TS=/var/packages/Tailscale/target/bin/tailscale
if [ $TSONLY = 1 ] && [ -z "$URL" ] && [ -n "$TS" ]; then
  N=$("$TS" status --json 2>/dev/null | sed -n 's/.*"DNSName": *"\([^"]*\)".*/\1/p' | head -1 | sed 's/\.$//')
  [ -n "$N" ] && URL="https://$N"
fi

echo
printf '\033[1mSiteLeader @ %s → server + 🗄 Manager (%s)\033[0m\n' "$(hostname)" "$( [ $TSONLY = 1 ] && echo '🔒 only via Tailscale' || echo 'LAN')"
ok "Data: $DIR/data (not touched)"

if [ $TSONLY = 1 ]; then MBIND=127.0.0.1; else MBIND=0.0.0.0; fi
[ -f "$Y" ] && cp -f "$Y" "$Y.bak-$(date +%Y%m%d-%H%M%S)" && ok "Backup of the YAML: $(basename "$Y").bak-…"
{
  echo "# SiteLeader – Synology Container Manager · server + manager · $(date '+%F %T')"
  echo "services:"
  echo "  siteleader:"
  echo "    image: ghcr.io/nikkpap/siteleader-server:latest"
  echo "    pull_policy: always"
  echo "    container_name: siteleader"
  echo "    restart: unless-stopped"
  echo "    network_mode: host"
  echo "    environment:"
  echo "      - TZ=Europe/Athens"
  echo "      - SITELEADER_PORT=$PORT"
  if [ $TSONLY = 1 ]; then
    echo "      - SITELEADER_BIND=127.0.0.1"
    [ -n "$URL" ] && echo "      - SITELEADER_URL=$URL"
  fi
  echo "      - SITELEADER_AUTOUPDATE=0      # updates are done by the manager (at night)"
  echo "    volumes:"
  echo "      - ./data:/data"
  echo "    logging:"
  echo "      driver: json-file"
  echo "      options: {max-size: \"5m\", max-file: \"3\"}"
  echo "  manager:"
  echo "    image: ghcr.io/nikkpap/siteleader-server:latest"
  echo "    pull_policy: always"
  echo "    container_name: siteleader-manager"
  echo "    command: manager"
  echo "    restart: unless-stopped"
  echo "    network_mode: host"
  echo "    environment:"
  echo "      - TZ=Europe/Athens"
  echo "      - SITELEADER_PORT=$PORT"
  echo "      - MANAGER_PORT=$MPORT"
  echo "      - MANAGER_BIND=$MBIND"
  echo "      - MANAGER_NAME=siteleader-manager"
  echo "      - SERVER_CONTAINER=siteleader"
  echo "    volumes:"
  echo "      - ./data:/data"
  echo "      - /var/run/docker.sock:/var/run/docker.sock"
  echo "    healthcheck:"
  echo "      test: [\"CMD\", \"curl\", \"-fsS\", \"http://127.0.0.1:$MPORT/api/ping\"]"
  echo "      interval: 60s"
  echo "    logging:"
  echo "      driver: json-file"
  echo "      options: {max-size: \"2m\", max-file: \"2\"}"
} > "$Y.new" && mv -f "$Y.new" "$Y"
ok "New YAML (server + manager): $Y"

info "Starting (pulls the newest image)…"
cd "$DIR" || die "cd $DIR"
$DC -p siteleader -f "$Y" pull -q 2>/dev/null
$DC -p siteleader -f "$Y" up -d --remove-orphans || die "docker compose up failed – the previous YAML is in $(basename "$Y").bak-…"

i=0
until curl -fsS --max-time 3 "http://127.0.0.1:$PORT/api/status" >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 45 ] && { docker logs --tail 30 siteleader; die "The server did not answer"; }; sleep 2
done
VER=$(curl -fsS --max-time 3 "http://127.0.0.1:$PORT/api/status" | sed -n 's/.*"version": *"\([^"]*\)".*/\1/p')
ok "SiteLeader v$VER is running"
i=0
until curl -fsS --max-time 3 "http://127.0.0.1:$MPORT/api/ping" >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 30 ] && { docker logs --tail 30 siteleader-manager; die "The manager did not answer"; }; sleep 2
done
ok "🗄 Manager is running (auto-update service: ON, 02:00–06:00)"

MURL=""
if [ $TSONLY = 1 ] && [ -n "$TS" ]; then
  if ! "$TS" serve status 2>/dev/null | grep -q "127.0.0.1:$MPORT"; then
    "$TS" serve --bg --https=$MHTTPS "$MPORT" >/dev/null 2>&1 || warn "tailscale serve for the manager failed"
  fi
  "$TS" serve status 2>/dev/null | grep -q "127.0.0.1:$MPORT" && MURL="${URL}:$MHTTPS"
  [ -n "$MURL" ] && ok "Tailscale: $MURL → manager (tailnet only)"
else
  LAN=$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1)
  MURL="http://${LAN:-<NAS-IP>}:$MPORT"
fi
[ -n "$MURL" ] && echo "$MURL" > "$DIR/data/manager.url"

echo
printf '\033[1m  🗄 NAS Manager (GUI):\033[0m  %s\n' "${MURL:-http://127.0.0.1:$MPORT}"
echo   "     login: the Admin password / PIN of SiteLeader · on a phone: ⋮ → Add to Home screen"
[ $TSONLY = 1 ] && echo "  SiteLeader:  $URL   (web app: $URL/app/)"
echo   "  Container Manager → Project → siteleader: now has 2 containers (siteleader, siteleader-manager)."
