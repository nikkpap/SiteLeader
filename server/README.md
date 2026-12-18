# 🐳 SiteLeader server σε Docker (Ubuntu – π.χ. uranus)

> 🗄 **Synology NAS;** → [`synology/README.md`](synology/README.md) (Container Manager, χωρίς εντολές, μεταφορά από το Pi με backup zip).

Ο **ίδιος** server που τρέχει στο Raspberry Pi, μέσα σε Docker σε οποιοδήποτε Ubuntu / Debian
(x86-64 ή arm64). Το `SiteLeader.pyw` στο PC, το APK και το web app δουλεύουν **όπως πριν** – απλώς
συνδέονται σε άλλη διεύθυνση.

Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

---

## 1. Εγκατάσταση (μία εντολή)

Στο Ubuntu (μέσω SSH / PuTTY ή από το Terminal του Cockpit):

```bash
curl -fsSL https://raw.githubusercontent.com/nikkpap/SiteLeader/main/server/siteleader-docker | sudo bash -s install
```

Κάνει μόνο του:

1. εγκατάσταση Docker (αν δεν υπάρχει)
2. λήψη του SiteLeader από το GitHub και χτίσιμο του image (πρώτη φορά ≈ 2–5′)
3. εκκίνηση του server (ξανανοίγει μόνος του μετά από διακοπή ρεύματος / reboot)
4. αυτόματες ενημερώσεις κάθε 6 ώρες
5. άνοιγμα της θύρας 8766 στο firewall (αν το ufw είναι ενεργό)

Στο τέλος δείχνει τη διεύθυνση, π.χ. `http://192.168.1.45:8766` (web app: `http://192.168.1.45:8766/app/`).

## 2. Μεταφορά των δεδομένων από το Raspberry Pi

```bash
sudo siteleader-docker migrate pi@192.168.1.50
```

(βάλε το δικό σου όνομα χρήστη και IP του Pi)

- σταματά τον server στο Pi (για να μην αλλάξει τίποτα στη διάρκεια της αντιγραφής)
- αντιγράφει **όλα** τα δεδομένα (έργα, φωτογραφίες, χρήστες & PIN, συσκευές, backups, cloud ρυθμίσεις)
- ξεκινά τον server στο νέο μηχάνημα
- ρωτά αν θα **απενεργοποιηθεί** ο server του Pi (προτείνεται «Y» – αλλιώς τα κινητά μπορεί να συγχρονίζουν σε δύο server)
- θα σου ζητηθεί ο κωδικός του Pi 1–2 φορές

Οι χρήστες, τα PIN και οι εγγεγραμμένες συσκευές μεταφέρονται, οπότε **κανείς δεν ξαναγράφεται**.

## 3. Πρόσβαση από παντού με HTTPS (Tailscale)

```bash
sudo siteleader-docker tailscale
```

- εγκαθιστά το Tailscale (αν δεν υπάρχει) και σου δείχνει link για σύνδεση
- ανοίγει `https://<όνομα>.<tailnet>.ts.net` → ο SiteLeader με **κανονικό https** (χωρίς ανοιχτές θύρες στο router)
- **μία φορά** στο <https://login.tailscale.com/admin/dns>: ενεργοποίησε **MagicDNS** και **HTTPS Certificates**
  (αν δεν είναι ενεργά, η εντολή σού το λέει – το ενεργοποιείς και την ξανατρέχεις)

## 4. Κινητά και PC μετά τη μεταφορά

| Συσκευή | Τι κάνεις |
|---|---|
| **PC (SiteLeader.pyw)** | Στο τοπικό δίκτυο βρίσκει μόνο του τον νέο server. Αλλιώς: Ρυθμίσεις → Server → νέα διεύθυνση. |
| **Κινητό (APK)** | Στο ίδιο WiFi βρίσκει μόνο του τη νέα διεύθυνση («🔎 Ο server βρέθηκε σε νέα διεύθυνση»). Από μακριά: Ρυθμίσεις → διεύθυνση `https://<όνομα>.<tailnet>.ts.net`. |
| **Browser** | `http://<ip>:8766/app/` στο τοπικό δίκτυο ή `https://<όνομα>.<tailnet>.ts.net/app/` από παντού. |

## 5. Καθημερινές εντολές

| Εντολή | Τι κάνει |
|---|---|
| `siteleader-docker status` | κατάσταση, έκδοση, διευθύνσεις |
| `siteleader-docker logs` | ζωντανά μηνύματα του server (Ctrl+C για έξοδο) |
| `siteleader-docker update` | έλεγχος / εγκατάσταση νέας έκδοσης τώρα (και από τη σελίδα διαχείρισης: «🔄 Ενημέρωση») |
| `sudo siteleader-docker backup` | αντίγραφο όλων των δεδομένων στο `/srv/siteleader/backups` (κρατά τα 14 τελευταία) |
| `siteleader-docker restart` | επανεκκίνηση του server |
| `sudo siteleader-docker pin 1234` | PIN ελέγχου server (σελίδα «Έλεγχος server») |
| `sudo siteleader-docker rebuild` | ξαναχτίζει το image (μόνο αν αλλάξει το Docker κομμάτι) |
| `sudo siteleader-docker uninstall` | αφαιρεί τον server – **τα δεδομένα μένουν** στο `/srv/siteleader/data` |

## 6. Πού είναι τι

```
/srv/siteleader/
├── data/                   ← ΟΛΑ τα δεδομένα (ίδια δομή με το /var/lib/siteleader του Pi)
│   ├── siteleader_data.json
│   ├── projects/ · photos/ · backups/
│   ├── security.json · rclone.conf     (ιδιωτικά, chmod 600)
│   ├── app/SiteLeader.py               (νεότερη έκδοση από αυτόματη ενημέρωση)
│   └── update.log
└── backups/                ← siteleader-docker backup
/opt/siteleader-docker/     ← Dockerfile, compose, ρυθμίσεις (.env)
```

Το Cockpit (`https://<ip>:9090`) δείχνει το container στο «Podman/Docker containers» αν εγκαταστήσεις
το αντίστοιχο πρόσθετο – δεν χρειάζεται για τη λειτουργία.

---

# English summary

- **Install (one command):** `curl -fsSL https://raw.githubusercontent.com/nikkpap/SiteLeader/main/server/siteleader-docker | sudo bash -s install` – installs Docker, builds the image, starts the server (auto-restart), auto-updates every 6 h.
- **Move data from the Pi:** `sudo siteleader-docker migrate <user>@<pi-ip>` – stops the Pi server, copies everything (users, PINs, devices kept), starts here, optionally disables the Pi server.
- **HTTPS from anywhere:** `sudo siteleader-docker tailscale` (enable MagicDNS + HTTPS Certificates once in the Tailscale admin).
- **Daily:** `status · logs · update · backup · restart · pin · rebuild · uninstall` (data in `/srv/siteleader/data` is never deleted).
