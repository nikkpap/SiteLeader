#!/bin/sh
# SiteLeader – https μέσω Tailscale στο Synology (Χρονοδιάγραμμα εργασιών → εκτέλεση ως root)
# Γράφει το αποτέλεσμα και τη διεύθυνση https στο docker/siteleader/tailscale.txt
T=$(command -v tailscale 2>/dev/null)
[ -z "$T" ] && [ -x /var/packages/Tailscale/target/bin/tailscale ] && T=/var/packages/Tailscale/target/bin/tailscale
OUT=/volume1/docker/siteleader/tailscale.txt
{
  echo "SiteLeader · tailscale serve · $(date '+%F %T')"
  if [ -z "$T" ]; then echo "✖ Δεν βρέθηκε το Tailscale – εγκατάστασέ το από το Κέντρο πακέτων"; exit 0; fi
  "$T" serve --bg 8766 2>&1
  echo "──"
  "$T" serve status 2>&1
  echo "──"
  echo "Η διεύθυνσή σου (βάλ' τη στο SITELEADER_URL με https:// μπροστά, χωρίς την τελεία στο τέλος):"
  "$T" status --json 2>/dev/null | grep -m1 '"DNSName"'
} > "$OUT" 2>&1
