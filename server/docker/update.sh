#!/bin/sh
# SiteLeader – ενημέρωση μέσα στο container (κουμπί «🔄 Ενημέρωση» της σελίδας διαχείρισης ή host timer)
# Κατεβάζει το νεότερο SiteLeader_vX.pyw από το GitHub στο /data/app και κάνει restart το container.
REPO=nikkpap/SiteLeader
DATA=${SITELEADER_DATA:-/data}
LOG=$DATA/update.log
FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
ver_of() { sed -n 's/^APP_VERSION = "\([^"]*\)".*/\1/p' "$1" 2>/dev/null | head -1; }
newer() { [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1)" = "$1" ]; }
[ "$FORCE" = 0 ] && [ -f "$DATA/autoupdate.off" ] && { log "Auto-update: OFF"; exit 0; }
CUR=$(ver_of /opt/siteleader/SiteLeader.py)
[ -f "$DATA/app/SiteLeader.py" ] && { V=$(ver_of "$DATA/app/SiteLeader.py"); newer "$V" "$CUR" && CUR=$V; }
JSON=$(curl -fsSL --max-time 25 -H "Accept: application/vnd.github+json" "https://api.github.com/repos/$REPO/releases/latest") \
  || { log "✖ GitHub δεν απάντησε (internet;) — τρέχουσα v$CUR"; exit 0; }
LATEST=$(echo "$JSON" | grep -m1 -oE '"tag_name": *"v?[^"]+"' | grep -oE '[0-9][0-9.]*[0-9]')
[ -n "$LATEST" ] || { log "✖ Δεν βρέθηκε έκδοση στο GitHub"; exit 0; }
if ! newer "$LATEST" "$CUR"; then log "✔ Ενημερωμένο: v$CUR (GitHub: v$LATEST)"; exit 0; fi
log "⬇ Νέα έκδοση v$LATEST (τρέχουσα v$CUR)…"
mkdir -p "$DATA/app"
curl -fsSL --max-time 300 -o "$DATA/app/new.py" \
  "https://github.com/$REPO/releases/download/v$LATEST/SiteLeader_v$LATEST.pyw" || { log "✖ Η λήψη απέτυχε"; exit 1; }
if ! python -c "import ast,sys;ast.parse(open(sys.argv[1],encoding='utf-8').read())" "$DATA/app/new.py" 2>/dev/null || [ "$(ver_of "$DATA/app/new.py")" != "$LATEST" ]; then
  rm -f "$DATA/app/new.py"; log "✖ Το νέο αρχείο δεν πέρασε τον έλεγχο — τίποτα δεν άλλαξε"; exit 1
fi
[ -f "$DATA/app/SiteLeader.py" ] && cp -f "$DATA/app/SiteLeader.py" "$DATA/app/SiteLeader.prev.py"
mv -f "$DATA/app/new.py" "$DATA/app/SiteLeader.py"
log "✔ Ενημερώθηκε σε v$LATEST → επανεκκίνηση"
( sleep 2; kill 1 ) >/dev/null 2>&1 &          # το Docker (restart: unless-stopped) το ξανανοίγει με τη νέα έκδοση
exit 0
