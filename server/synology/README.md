# 🗄 SiteLeader server στο Synology (Container Manager) – μεταφορά από το Raspberry Pi

Για Synology με **Container Manager** (π.χ. DS223, DS224+, DS923+ · DSM 7.2+).
Ο Synology κάνει ό,τι έκανε το Raspberry Pi: **συγχρονισμό, χρήστες & PIN, φωτογραφίες, backup**.
Τα βαριά (MS Project / Java, Docling, αναφορές) συνεχίζουν στο **PC (SiteLeader.pyw)** όπως πριν.
Κινητά (APK), PC και browser δουλεύουν όπως είναι – αλλάζει μόνο η διεύθυνση του server.

**Χωρίς εντολές** – μόνο οθόνες του DSM. ⏱ ~15 λεπτά.

Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

---

## Βήμα 1 – Container Manager

DSM → **Κέντρο πακέτων** → αναζήτηση **Container Manager** → **Εγκατάσταση**.
(Φτιάχνει μόνο του τον κοινόχρηστο φάκελο **docker**.)

## Βήμα 2 – Φάκελοι

DSM → **File Station** → φάκελος **docker** → **Δημιουργία φακέλου**:

```
docker/
└── siteleader/
    └── data/
        └── import/
```

## Βήμα 3 – Πλήρες backup από το Raspberry Pi (από το PC)

Στο PC, με το **SiteLeader.pyw συνδεδεμένο ακόμα στο Pi**, ως **Admin**:

1. **⚙ Ρυθμίσεις → 💾 Backup (PC · NAS · ☁ …) · ♻ Επαναφορά…**
2. Διάλεξε **Φάκελο** (π.χ. Επιφάνεια εργασίας) → **💾 Backup τώρα**
3. Βγαίνει ένα αρχείο `SiteLeader-…-ΗΜΕΡΟΜΗΝΙΑ.zip` – περιέχει **όλα**: έργα, φωτογραφίες, χρήστες & PIN, συσκευές.

> 💡 Κάν' το **αμέσως πριν** τη μεταφορά και μην γράψεις τίποτα νέο μέχρι να τελειώσεις
> (ό,τι γραφτεί στο Pi μετά το backup δεν θα πάει στο NAS).

## Βήμα 4 – Ανέβασμα του backup στο NAS

File Station → **docker / siteleader / data / import** → **Μεταφόρτωση** → το zip του Βήματος 3.
(Μην το αποσυμπιέσεις – το κάνει ο server μόνος του.)

## Βήμα 5 – Κλείσιμο του server στο Raspberry Pi

Για να μη συγχρονίζουν τα κινητά σε δύο server:
- απλά **βγάλε το Pi από το ρεύμα**, ή
- PC → **🖥 Έλεγχος server** (στο Pi) → **⏻ Τερματισμός συσκευής**.

## Βήμα 6 – Δημιουργία του server στο NAS

Container Manager → **Έργο** (Project) → **Δημιουργία**:

| Πεδίο | Τιμή |
|---|---|
| Όνομα έργου | `siteleader` |
| Διαδρομή | **docker / siteleader** |
| Πηγή | **Δημιουργία docker-compose.yml** |

Επικόλλησε **όλο** το περιεχόμενο του [`compose.yaml`](compose.yaml) → **Επόμενο** → (Web Station: **όχι**) → **Ολοκλήρωση**.

Κατεβάζει το έτοιμο image (≈ 1–3′) και ξεκινά. Στην **πρώτη εκκίνηση** βρίσκει το zip στο `import/`,
**επαναφέρει τα πάντα** και το μετακινεί στο `import/done/`.
Έλεγχος: Container Manager → **Κοντέινερ → siteleader → Αρχείο καταγραφής** → πρέπει να δεις
`✔ … αρχεία επανήλθαν` και `▶ SiteLeader v… (docker)`.

## Βήμα 7 – Σύνδεση PC και κινητών

Διεύθυνση του server: **`http://<IP του NAS>:8766`** (π.χ. `http://192.168.1.20:8766`)

| Συσκευή | Τι κάνεις |
|---|---|
| **PC** | Στο ίδιο δίκτυο βρίσκει μόνο του τον νέο server. Αλλιώς: ⚙ Ρυθμίσεις → Server → η νέα διεύθυνση. Ίδιο όνομα χρήστη & PIN. |
| **Κινητό** | Στο ίδιο WiFi: «🔎 Ο server βρέθηκε σε νέα διεύθυνση» → OK. Από μακριά: βλ. Βήμα 8. Ίδιο PIN. |
| **Browser** | `http://<IP του NAS>:8766/app/` |

Οι χρήστες, τα PIN και οι εγγεγραμμένες συσκευές μεταφέρθηκαν – **κανείς δεν ξαναγράφεται**.

## Βήμα 8 – Από το εργοτάξιο (Tailscale – το έχεις ήδη στο NAS)

- Τα κινητά / PC με Tailscale μπαίνουν στο **`http://<όνομα-NAS>:8766`** (ή στην IP Tailscale του NAS, `100.x.y.z`) – δουλεύει αμέσως.
- **Προαιρετικά https** (για το web app στο κινητό ως εφαρμογή): DSM → Πίνακας ελέγχου → **Τερματικό & SNMP → Ενεργοποίηση SSH**, σύνδεση με PuTTY και:
  ```
  sudo tailscale serve --bg 8766
  ```
  Μία φορά στο <https://login.tailscale.com/admin/dns>: **MagicDNS** και **HTTPS Certificates** ON.
  Διεύθυνση: `https://<όνομα-NAS>.<tailnet>.ts.net`

## Βήμα 9 – ☁ Cloud (OneDrive / Google Drive)

Το `rclone.conf` (σύνδεση cloud) **δεν μπαίνει ποτέ σε backup** για ασφάλεια → στο PC:
**⚙ Ρυθμίσεις → ☁ Cloud αρχείων (OneDrive / Google Drive)…** → ξανά σύνδεση (ένα κλικ, ίδιος λογαριασμός). Τα αρχεία στο cloud μένουν όπως είναι.

## Βήμα 10 – Backup του NAS

DSM → **Hyper Backup** → φάκελος **docker/siteleader/data** → προορισμός (USB δίσκος, άλλο NAS ή cloud).
Ο server κρατά επίσης μόνος του καθημερινά αντίγραφα στο `data/backups/`.

---

## Ενημερώσεις

**Αυτόματες** κάθε 6 ώρες (νέα έκδοση από το GitHub μέσα στο `data/app/`) – δεν χρειάζεται να κάνεις τίποτα.
Χειροκίνητα: PC → 🖥 Έλεγχος server → **🔄 Ενημέρωση από GitHub τώρα**.
(Νέο image μόνο αν αλλάξει το Docker κομμάτι: Container Manager → Έργο siteleader → **Ενέργεια → Δημιουργία** ξανά.)

## Αν κάτι πάει στραβά

| Πρόβλημα | Λύση |
|---|---|
| Το έργο δεν δημιουργείται – «pull access denied» | Το image δεν είναι ακόμα δημόσιο – στείλε μου screenshot. |
| Ο server ξεκίνησε **άδειος** | Το zip δεν ήταν στο `data/import/` τη στιγμή της 1ης εκκίνησης → σταμάτα το έργο, **σβήσε** ό,τι υπάρχει στο `data/` εκτός από το `import/`, ξεκίνα ξανά. |
| «Δεν είναι backup του SiteLeader» στο αρχείο καταγραφής | Λάθος zip – πάρε το backup από **⚙ Ρυθμίσεις → 💾 Backup** (όχι από άλλο σημείο). |
| Θέλω πίσω το Pi | Απλά άναψέ το – τα δεδομένα του είναι εκεί όπως τα άφησες. |

---

# English summary

1. Install **Container Manager**; create `docker/siteleader/data/import/` in File Station.
2. On the PC (still connected to the Pi, as Admin): **⚙ Settings → 💾 Backup → Back up now** → full zip (projects, photos, users & PINs, devices).
3. Upload the zip to `docker/siteleader/data/import/`; switch the Pi off.
4. Container Manager → **Project → Create** → path `docker/siteleader` → paste [`compose.yaml`](compose.yaml). On first start the server restores the zip automatically (log: `✔ … files restored`).
5. Connect PC / phones to `http://<NAS-IP>:8766` (same users & PINs). Remote: Tailscale; optional https: `sudo tailscale serve --bg 8766`.
6. Reconnect the cloud (rclone.conf is never in backups); back up `docker/siteleader/data` with Hyper Backup. Updates are automatic every 6 h.
