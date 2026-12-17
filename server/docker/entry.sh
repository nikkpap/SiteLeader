#!/bin/sh
# SiteLeader – εκκίνηση μέσα στο container: τρέχει την ΝΕΟΤΕΡΗ εφαρμογή (image ή /data/app)
DATA=${SITELEADER_DATA:-/data}
PORT=${SITELEADER_PORT:-8766}
mkdir -p "$DATA/app"
ver_of() { sed -n 's/^APP_VERSION = "\([^"]*\)".*/\1/p' "$1" 2>/dev/null | head -1; }
newer() { [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1)" = "$1" ]; }
APP=/opt/siteleader/SiteLeader.py
VI=$(ver_of "$APP")
if [ -f "$DATA/app/SiteLeader.py" ]; then
  VD=$(ver_of "$DATA/app/SiteLeader.py")
  if [ -n "$VD" ] && newer "$VD" "$VI" && python -c "import ast,sys;ast.parse(open(sys.argv[1],encoding='utf-8').read())" "$DATA/app/SiteLeader.py" 2>/dev/null; then
    APP="$DATA/app/SiteLeader.py"
  fi
fi
echo docker > "$DATA/board" 2>/dev/null
echo "▶ SiteLeader v$(ver_of "$APP") (docker) → http://0.0.0.0:$PORT   δεδομένα: $DATA"
exec python "$APP" --server --data "$DATA" --port "$PORT"
