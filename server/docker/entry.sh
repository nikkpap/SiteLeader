#!/bin/sh
# SiteLeader – εκκίνηση μέσα στο container: τρέχει την ΝΕΟΤΕΡΗ εφαρμογή (image ή /data/app)
DATA=${SITELEADER_DATA:-/data}
PORT=${SITELEADER_PORT:-8766}
# 🗄 ίδιο image, άλλος ρόλος: ο manager (service ενημερώσεων + web GUI για το NAS)
case "${1:-}" in
  manager) exec python /opt/siteleader/manager.py ;;
  manager-selfupdate) exec python /opt/siteleader/manager.py --recreate "${MANAGER_NAME:-siteleader-manager}" ;;
esac
mkdir -p "$DATA/app" "$DATA/import"
# 📦 Πρώτη εκκίνηση (άδειος φάκελος): αυτόματη επαναφορά από το backup zip που έβαλες στο import/
#    (μεταφορά από Raspberry Pi / άλλον server: PC → «💾 Backup τώρα» → το zip στο data/import/)
if [ ! -f "$DATA/siteleader_data.json" ]; then
  Z=$(ls -1t "$DATA"/import/*.zip 2>/dev/null | head -1)
  if [ -n "$Z" ]; then
    echo "📦 Επαναφορά δεδομένων από $(basename "$Z")…"
    if python - "$Z" "$DATA" <<'PY'
import os, sys, zipfile
src, dst = sys.argv[1], os.path.realpath(sys.argv[2])
n = 0
with zipfile.ZipFile(src) as z:
    if "siteleader_data.json" not in z.namelist():
        sys.exit("✖ Δεν είναι backup του SiteLeader (λείπει το siteleader_data.json)")
    for m in z.infolist():
        name = m.filename.replace("\\", "/")
        if name.startswith("_pc_settings/") or name.endswith("/"):
            continue
        out = os.path.realpath(os.path.join(dst, name))
        if not out.startswith(dst + os.sep):          # ασφάλεια: τίποτα έξω από τον φάκελο δεδομένων
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with z.open(m) as r, open(out, "wb") as w:
            w.write(r.read())
        n += 1
print(f"✔ {n} αρχεία επανήλθαν")
PY
    then
      mkdir -p "$DATA/import/done" && mv -f "$Z" "$DATA/import/done/"
      chmod 600 "$DATA/security.json" 2>/dev/null
      rm -f "$DATA/board"
    else
      echo "✖ Η επαναφορά απέτυχε – ο server ξεκινά άδειος, το zip έμεινε στο import/"
    fi
  fi
fi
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
# 🔄 αυτόματη ενημέρωση κάθε 6 ώρες μέσα από το container (Synology / NAS χωρίς timer στο host)
if [ "${SITELEADER_AUTOUPDATE:-1}" != "0" ]; then
  ( sleep 900; while true; do /usr/local/sbin/siteleader-update >/dev/null 2>&1; sleep 21600; done ) &
fi
echo "▶ SiteLeader v$(ver_of "$APP") (docker) → http://0.0.0.0:$PORT   δεδομένα: $DATA"
exec python "$APP" --server --data "$DATA" --port "$PORT"
