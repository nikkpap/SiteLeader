# ═══════════════════════════════════════════════════════════════════════════
#  SiteLeader server σε Docker (x86-64 / arm64) – ίδιος server με το RPi (--server)
#  Δεδομένα: /data (volume) · η εφαρμογή ενημερώνεται μόνη της στο /data/app (χωρίς νέο build)
#  Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
# ═══════════════════════════════════════════════════════════════════════════
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Athens \
    SITELEADER_DATA=/data SITELEADER_PORT=8766 PIP_NO_CACHE_DIR=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata ca-certificates curl unzip fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir pillow reportlab openpyxl matplotlib

# η εφαρμογή που «ήρθε» με το image (αν υπάρχει νεότερη στο /data/app, προτιμάται εκείνη)
COPY desktop/SiteLeader.pyw /opt/siteleader/SiteLeader.py
COPY server/docker/entry.sh /usr/local/bin/siteleader-entry
COPY server/docker/update.sh /usr/local/sbin/siteleader-update
COPY server/docker/manager.py /opt/siteleader/manager.py
RUN chmod 755 /usr/local/bin/siteleader-entry /usr/local/sbin/siteleader-update \
 && echo docker > /opt/siteleader/board \
 && python -m py_compile /opt/siteleader/SiteLeader.py /opt/siteleader/manager.py

VOLUME ["/data"]
EXPOSE 8766/tcp 8766/udp
HEALTHCHECK --interval=60s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:${SITELEADER_PORT}/api/status" >/dev/null || exit 1
ENTRYPOINT ["/usr/local/bin/siteleader-entry"]
