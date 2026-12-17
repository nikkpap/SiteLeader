# SiteLeader ως πλήρες Web App – σχέδιο

> **Κατάσταση (v1.55.0, 17/12/2026): ΑΠΟΦΑΣΙΣΤΗΚΕ – σε υλοποίηση.**
> - ✅ Server σε **Docker** στον Ubuntu server (uranus) → [`server/README.md`](server/README.md) · μεταφορά από το RPi · **Tailscale HTTPS**
> - ⏳ Νέο web app **Svelte + TypeScript + Vite** (φάσεις 1–5 παρακάτω: υποδομή → καθημερινή δουλειά → γραφείο → modules → διαχείριση)
> - Το `SiteLeader.pyw`, το APK και το σημερινό web app (`docs/`) **συνεχίζουν να δουλεύουν όπως είναι** σε όλη τη μετάβαση.
>
> Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM

---

## 1. Στόχος

Όλη η εφαρμογή (όχι μόνο η καθημερινή καταγραφή) να δουλεύει από browser στο
**https://nikkpap.github.io/SiteLeader/** – σε PC, tablet, Android και iPhone – γρήγορα, και χωρίς σήμα,
ώστε το `SiteLeader.pyw` να μη χρειάζεται για την καθημερινή δουλειά.

## 2. Το βασικό τεχνικό εμπόδιο: HTTPS ↔ HTTP (mixed content)

- Το GitHub Pages σερβίρει **https://**. Ο server στο RPi απαντά σε **http://192.168.x.x:8766**.
- Ο browser **μπλοκάρει** κλήσεις από σελίδα https προς http (mixed content) και, όλο και περισσότερο,
  προς ιδιωτικές διευθύνσεις δικτύου (Private Network Access).

**Λύση:**
1. **Tailscale HTTPS** στο RPi: `tailscale serve` / πιστοποιητικό για `https://siteleader.<tailnet>.ts.net`
   (κανονικό Let's Encrypt, δωρεάν, χωρίς ανοιχτές θύρες στο router). Ενεργοποίηση μία φορά:
   Tailscale admin → DNS → *HTTPS Certificates*.
2. Ο server προσθέτει **CORS** μόνο για `https://nikkpap.github.io` (και το ίδιο του το origin).
3. Εναλλακτικά για τοπικό δίκτυο χωρίς Tailscale: το ίδιο web app σερβίρεται **και από το RPi**
   (ίδιο origin → κανένα πρόβλημα mixed content).

## 3. Αρχιτεκτονική που προτείνεται

```
 Browser / PWA (GitHub Pages)            Server 24/7 – Docker (Python – υπάρχει ήδη)
 ┌──────────────────────────────┐        ┌────────────────────────────────────┐
 │ Svelte + TypeScript (Vite)   │ HTTPS  │ ίδιος SiteLeader --server          │
 │ IndexedDB (offline δεδομένα) │◄──────►│ /api/* (sync, ops, view, files)    │
 │ Service Worker (offline app) │Tailscale│ ρόλοι · modules · audit · backup  │
 │ outbox (ίδιο μοντέλο με      │        │ cloud (rclone)                     │
 │ Android)                     │        │ + /api/report/* (PDF/Excel)        │
 └──────────────────────────────┘        └───────────────┬────────────────────┘
                                                         │ βαριές δουλειές που δεν
                                                         ▼ χωράνε στο RPi Zero
                                          PC «βοηθός» (το .pyw σε λειτουργία worker):
                                          .mpp (MPXJ/Java), Docling, μεγάλα PDF
```

| Κομμάτι | Τεχνολογία | Γιατί |
|---|---|---|
| Backend | **Ο υπάρχων Python server** | Η λογική συγχρονισμού, δικαιωμάτων, ρόλων, modules, backup και cloud υπάρχει και είναι δοκιμασμένη. Δεν ξαναγράφεται. |
| Βαριές εργασίες | **Python** (reportlab, openpyxl, matplotlib, Docling, MPXJ) | Νέα endpoints `/api/report/*`, `/api/import/*`. Ο browser ανεβάζει / ζητά και παίρνει έτοιμο αρχείο. Ό,τι είναι βαρύ για RPi Zero (Java για .mpp, Docling) το εκτελεί ένα PC «βοηθός» όταν είναι ανοιχτό (ουρά εργασιών στον server). |
| Frontend | **Svelte 5 + TypeScript + Vite** | Πολύ μικρό bundle, γρήγορο σε φτηνά κινητά, απλό στη συντήρηση. Build με GitHub Actions → `gh-pages`. |
| Offline | **IndexedDB** (π.χ. Dexie) + **Service Worker** | Δεδομένα και εφαρμογή διαθέσιμα χωρίς σήμα· ίδια ουρά αλλαγών (outbox → `/api/ops`) με το Android. |
| Γραφήματα | Chart.js ή uPlot | Καμπύλη S, πίτες, ράβδοι – ελαφριά. |
| Gantt / κάτοψη / μετρήσεις | Canvas (ή Konva) | Ζουμ, σημεία, πολύγωνα, γρήγορα με χιλιάδες στοιχεία. |
| Σκανάρισμα | BarcodeDetector API + fallback (ZXing-js) | Barcode / QR από την κάμερα και σε iPhone. |
| Γλώσσες | Εξαγωγή του `_I18N_ROWS` σε JSON | Οι ίδιες μεταφράσεις (7 γλώσσες) σε PC και web. |
| Εγκατάσταση | PWA (manifest + icons) | «Προσθήκη στην αρχική οθόνη» σε Android / iPhone / Windows. |

### Τι απορρίφθηκε και γιατί
- **PyScript / Pyodide (Python μέσα στον browser):** 30+ MB λήψη, αργή εκκίνηση, βαρύ για κινητά πεδίου.
- **Μεταφορά του PyQt UI 1:1:** δεν υπάρχει αξιόπιστος δρόμος· το UI ξαναγράφεται, η λογική μένει στον server.
- **Πλήρες backend στο cloud (Firebase / Supabase κ.λπ.):** τα δεδομένα θα έφευγαν από το εργοτάξιο / τον λογαριασμό σου και θα χανόταν η λειτουργία χωρίς internet με τοπικό RPi.

## 4. Φάσεις (κάθε φάση = έκδοση που δουλεύει μόνη της)

| Φάση | Περιεχόμενο | Αποτέλεσμα |
|---|---|---|
| **1. Υποδομή** | Tailscale HTTPS στο RPi · CORS · σύνδεση όνομα + PIN → token · σκελετός Svelte app · build/deploy CI · offline (IndexedDB + SW) · i18n JSON | Νέο web app ανοίγει από GitHub Pages και συνδέεται με ασφάλεια στο RPi |
| **2. Καθημερινή δουλειά** | Σήμερα · Ημερολόγιο (με κλείδωμα) · Εργασίες / ανάλυση · Καιρός & Διακοπές · Προσωπικό · φωτογραφίες | Ο εργοδηγός δουλεύει μόνο από browser |
| **3. Modules** | Logistics (κάμερα) · Εκκρεμότητες με κάτοψη · Σχέδια · H&S · Κάτοψη προόδου · Modules ανά έργο / χρήστη | Ισοδύναμο με το Android + περισσότερα |
| **4. Γραφείο** | Χρονοδιάγραμμα / Gantt · Διαγράμματα · Επιμετρήσεις & πιστοποιήσεις · Μετρήσεις στην κάτοψη · αναφορές PDF / Excel από τον server · εισαγωγή .mpp / Excel / PDF μέσω PC-βοηθού | Ο Site Manager κάνει τα πάντα από browser |
| **5. Διαχείριση** | Χρήστες & ρόλοι · προσκλήσεις · ρυθμίσεις έργου · backup / επαναφορά / cloud · αρχείο σφαλμάτων · σελίδα διαχείρισης server | Καμία ρύθμιση δεν θέλει το .pyw |
| **6. Ολοκλήρωση** | Το `.pyw` γίνεται μόνο server / PC-βοηθός (ή προαιρετικός desktop client) · οδηγοί / PDF ενημερωμένα | Μία εφαρμογή παντού |

## 5. Αλλαγές στον server (Python) που θα χρειαστούν

- `CORS` + `OPTIONS` preflight για το origin του GitHub Pages.
- Endpoints αναφορών: `/api/report/daily`, `/api/report/full`, `/api/report/weekly`, `/api/report/gantt`,
  `/api/report/xlsx`, `/api/report/punch`, `/api/report/cert` – επιστρέφουν PDF / XLSX.
- Endpoints εισαγωγής: `/api/import/mpp`, `/api/import/xlsx`, `/api/import/pay` (ουρά εργασιών → PC-βοηθός).
- Ουρά εργασιών (`jobs`) με κατάσταση (σε αναμονή / σε εξέλιξη / έτοιμο) – υπάρχει ήδη κάτι αντίστοιχο στο admin.
- Ίδια λογική `apply_op` / `restrict_merge` / `mods_for` – **καμία αλλαγή στους κανόνες ασφαλείας**.

## 6. Κίνδυνοι & ανοιχτά θέματα

- **RPi Zero 2 W (512 MB):** PDF με πολλές φωτογραφίες και matplotlib μπορεί να είναι αργά → μικρότερες εικόνες
  στις αναφορές ή εκτέλεση στον PC-βοηθό.
- **iPhone / Safari:** περιορισμοί PWA (αποθήκευση, background sync) → συχνότερος συγχρονισμός όταν η εφαρμογή είναι ανοιχτή.
- **Μέγεθος έργου:** χιλιάδες εγγραφές ημερολογίου → σελιδοποίηση / εικονική λίστα στο UI.
- **Διπλή συντήρηση** κατά τη μετάβαση (.pyw + web) → οι φάσεις 2–5 να γίνουν σχετικά συνεχόμενα.

## 7. Απόφαση που εκκρεμεί

- [x] Έγκριση της αρχιτεκτονικής (Svelte + υπάρχων Python server + Tailscale HTTPS) – 17/12/2026.
- [x] Server σε Docker (uranus) + μεταφορά από το RPi + `siteleader-docker tailscale` – v1.55.0.
- [ ] Ενεργοποίηση *HTTPS Certificates* στο Tailscale admin (μία φορά).
- [ ] Φάση 1 (υποδομή Svelte) → 2 → 3 → 4 → 5.

---
---

# English summary

**Status (v1.55.0): decided – in progress.** Server runs in Docker on the Ubuntu box (see `server/README.md`, Pi migration, Tailscale HTTPS). Next: the new Svelte web app, phase by phase; the `.pyw`, APK and current `docs/` web app keep working throughout.

- **Goal:** the whole SiteLeader app in the browser at https://nikkpap.github.io/SiteLeader/, fast and offline-capable, so the `.pyw` is no longer needed for daily work.
- **Main obstacle:** GitHub Pages is HTTPS, the RPi server is plain HTTP on the LAN → browsers block it (mixed content / private network access). **Fix:** Tailscale HTTPS certificate on the RPi + CORS for `nikkpap.github.io`; the RPi can also serve the same app on the LAN.
- **Architecture:** keep the existing, tested **Python server** (sync, roles, modules, audit, backup, cloud). New frontend in **Svelte + TypeScript + Vite**, offline with **IndexedDB + Service Worker**, same outbox model as Android. Heavy jobs (PDF/Excel reports, Docling, `.mpp` via MPXJ/Java) stay in Python as server endpoints, or run on a PC "helper" when the RPi Zero is too small.
- **Rejected:** Pyodide/PyScript (too heavy), 1:1 PyQt port (not feasible), third-party cloud backend (data leaves your control, no offline LAN mode).
- **Phases:** 1 infrastructure → 2 daily work → 3 modules → 4 office features & reports → 5 administration → 6 `.pyw` becomes server/helper only.
- **Pending decision:** approve architecture, enable Tailscale HTTPS certificates, start phase 1.
