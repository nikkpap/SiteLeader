#!/bin/sh
# ═══════════════════════════════════════════════════════════════════════════
#  SiteLeader @ Synology → 🔒 ONLY via Tailscale (https) – automatic
#
#  ssh to the NAS, then:
#    curl -fsSL https://raw.githubusercontent.com/nikkpap/SiteLeader/main/server/synology/siteleader-tailscale-only.sh | sudo sh
#  Back to LAN (undo):
#    curl -fsSL https://raw.githubusercontent.com/nikkpap/SiteLeader/main/server/synology/siteleader-tailscale-only.sh | sudo sh -s -- --undo
#
#  Does: tailscale serve 8766 (https, tailnet only) → backup of the project YAML → new YAML
#  (SITELEADER_BIND=127.0.0.1 + SITELEADER_URL) → restart → checks. Data is never touched.
#  Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
# ═══════════════════════════════════════════════════════════════════════════
DIR=${SITELEADER_DIR:-/volume1/docker/siteleader}
PORT=8766
UNDO=0; [ "${1:-}" = "--undo" ] && UNDO=1
ok()   { printf '\033[32m✔\033[0m %s\n' "$*"; }
info() { printf '\033[1m▶\033[0m %s\n' "$*"; }
warn() { printf '\033[33m⚠\033[0m %s\n' "$*"; }
die()  { printf '\033[31m✖ %s\033[0m\n' "$*"; exit 1; }

[ "$(id -u)" = 0 ] || die "Run it with sudo:  ... | sudo sh"
[ -d "$DIR" ] || die "Project folder not found: $DIR"
PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH

# ── docker compose (Container Manager) ──
if docker compose version >/dev/null 2>&1; then DC="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then DC="docker-compose"
else die "docker compose not found – is Container Manager installed?"; fi

# ── project YAML file ──
Y=""
for f in compose.yaml compose.yml docker-compose.yml docker-compose.yaml; do
  [ -f "$DIR/$f" ] && { Y="$DIR/$f"; break; }
done
[ -n "$Y" ] || Y="$DIR/compose.yaml"
if grep -q "siteleader-manager" "$Y" 2>/dev/null; then
  die "This project already has the 🗄 Manager – use siteleader-nas-setup.sh (it keeps the Tailscale mode)"
fi

# ── Tailscale ──
TS=$(command -v tailscale 2>/dev/null)
[ -z "$TS" ] && [ -x /var/packages/Tailscale/target/bin/tailscale ] && TS=/var/packages/Tailscale/target/bin/tailscale
[ -n "$TS" ] || die "Tailscale not found – install it from Package Center"
NAME=$("$TS" status --json 2>/dev/null | sed -n 's/.*"DNSName": *"\([^"]*\)".*/\1/p' | head -1 | sed 's/\.$//')
[ -n "$NAME" ] || die "Tailscale is not connected (tailscale status)"
URL="https://$NAME"

write_yaml() {   # $1 = 1 → tailscale only
  {
    echo "# SiteLeader server – Synology Container Manager · $( [ "$1" = 1 ] && echo '🔒 ONLY via Tailscale' || echo 'LAN' ) · $(date '+%F %T')"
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
    if [ "$1" = 1 ]; then
      echo "      - SITELEADER_BIND=127.0.0.1"
      echo "      - SITELEADER_URL=$URL"
    fi
    echo "    volumes:"
    echo "      - ./data:/data"
    echo "    logging:"
    echo "      driver: json-file"
    echo "      options:"
    echo "        max-size: \"5m\""
    echo "        max-file: \"3\""
  } > "$Y.new" && mv -f "$Y.new" "$Y"
}

echo
printf '\033[1mSiteLeader @ %s → %s\033[0m\n' "$(hostname)" "$( [ $UNDO = 1 ] && echo 'back to LAN' || echo '🔒 only via Tailscale')"
[ -d "$DIR/data" ] && ok "Data: $DIR/data (not touched)" || warn "No data folder yet ($DIR/data)"

if [ $UNDO = 0 ]; then
  info "Tailscale https (tailnet only)…"
  if ! "$TS" serve status 2>/dev/null | grep -q "127.0.0.1:$PORT"; then
    "$TS" serve --bg "$PORT" || die "tailscale serve failed – open the link it shows, press Enable, run again"
  fi
  "$TS" serve status 2>/dev/null | grep -q "127.0.0.1:$PORT" || die "tailscale serve is not active"
  ok "Tailscale: $URL → 127.0.0.1:$PORT (tailnet only)"
fi

[ -f "$Y" ] && cp -f "$Y" "$Y.bak-$(date +%Y%m%d-%H%M%S)" && ok "Backup of the YAML: $(basename "$Y").bak-…"
write_yaml $((1 - UNDO))
ok "New YAML: $Y"

info "Restarting the server (pulls the newest image)…"
cd "$DIR" || die "cd $DIR"
$DC -p siteleader -f "$Y" pull -q 2>/dev/null
$DC -p siteleader -f "$Y" up -d --remove-orphans || die "docker compose up failed – undo: ... | sudo sh -s -- --undo"

info "Waiting for the server…"
i=0
until curl -fsS --max-time 3 "http://127.0.0.1:$PORT/api/status" >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 45 ] && { docker logs --tail 30 siteleader; die "The server did not answer"; }
  sleep 2
done
VER=$(curl -fsS --max-time 3 "http://127.0.0.1:$PORT/api/status" | sed -n 's/.*"version": *"\([^"]*\)".*/\1/p')
ok "SiteLeader v$VER is running"

LAN=$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1)
if [ $UNDO = 0 ]; then
  if [ -n "$LAN" ] && curl -fsS --max-time 3 "http://$LAN:$PORT/api/status" >/dev/null 2>&1; then
    warn "LAN still answers on http://$LAN:$PORT – the image may be older than v1.55.2; wait 1–2′ and run again"
  else
    ok "LAN closed: http://${LAN:-<ip>}:$PORT does not answer (as intended)"
  fi
  docker logs --tail 20 siteleader 2>&1 | grep -m1 "🔒" >/dev/null && ok "Log: 🔒 only via Tailscale"
  echo
  printf '\033[1m  Address for PC / phones / browser:\033[0m  %s\n' "$URL"
  echo   "  Web app:  $URL/app/"
  echo   "  (devices need Tailscale on · PC SiteLeader v1.55.2+ · APK v1.55.2+ · same users & PINs)"
else
  "$TS" serve --https=443 off >/dev/null 2>&1
  ok "Tailscale https removed"
  echo
  printf '\033[1m  Address (LAN):\033[0m  http://%s:%s\n' "${LAN:-<NAS-IP>}" "$PORT"
fi
echo "  Container Manager: Project → siteleader shows the new YAML (refresh the page)."
