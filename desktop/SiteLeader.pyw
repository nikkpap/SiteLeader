# -*- coding: utf-8 -*-
"""
SiteLeader v1.2.0  (πρώην SiteProgress)
Παρακολούθηση προόδου εργασιών εργοταξίου – υπολογιστής, πλακέτα (Raspberry Pi / Luckfox) και κινητό.

Νέα στη 1.2.0:
  • 🏠 Οθόνη «Σήμερα» με μεγάλα κουμπιά, πλακίδια θεμελίων και «➡ Επόμενο» με ένα κλικ
  • 🧙 Οδηγός νέου έργου + μπάρα «επόμενο βήμα» που σε καθοδηγεί
  • 📓 Αυτόματη εγγραφή ημερολογίου σε κάθε έναρξη / ολοκλήρωση · ↶ Αναίρεση (Ctrl+Z)
  • 📡 Συγχρονισμός με server (Raspberry Pi Zero 2 W / Luckfox Pico / άλλος PC) και Android εφαρμογή
  • 🔄 Αυτόματες ενημερώσεις (OTA) από το GitHub
  • Ο ίδιος ο υπολογιστής μπορεί να είναι server για τα κινητά

Στη 1.1.0:
  1. Θεμέλια / ζώνες (πολλά θεμέλια σε ένα έργο, πίνακας θεμέλια × εργασίες)
  2. Ποσότητες (m³, kg, m², τεμ.) – η πρόοδος βγαίνει αυτόματα
  3. Ημερήσιο ημερολόγιο (ποσότητα, συνεργείο, άτομα, μηχανήματα)
  4. Καμπύλη S προγραμματισμένη vs πραγματική, SPI, καθυστέρηση σε ημέρες
  5. Εξαρτήσεις εργασιών (προειδοποίηση + βέλη στο Gantt)
  6. Φωτογραφίες ανά εργασία (και στο PDF)
  7. Λίστες ελέγχου – δεν κλείνει εργασία με ανοιχτά σημεία
  8. Καιρός (Open-Meteo) & ημέρες διακοπής που δεν μετράνε
  9. Εβδομαδιαία αναφορά PDF με ένα κλικ
 10. Εισαγωγή/εξαγωγή Excel, κοινόχρηστος φάκελος δεδομένων, λειτουργία μόνο ανάγνωσης

Developer: Nikolaos K. Paridis (aka nikkpap)
ALU DEV TEAM
"""

APP_NAME = "SiteLeader"
APP_VERSION = "1.19.0"
OLD_NAME = "SiteProgress"
CREDIT = "Nikolaos K. Paridis (aka nikkpap)"
TEAM = "ALU DEV TEAM"

import os
import sys
import json
import csv
import io
import time
import uuid
import site
import copy
import shutil
import socket
import getpass
import functools
import bisect
import threading
import subprocess
import importlib
import importlib.util
import unicodedata
import urllib.request
import urllib.parse
import datetime as dt

# ════════════════════════════════════════════════════════════════════
#  1. ΑΥΤΟΜΑΤΗ ΕΓΚΑΤΑΣΤΑΣΗ ΒΙΒΛΙΟΘΗΚΩΝ
# ════════════════════════════════════════════════════════════════════
REQUIRED = [("PyQt6", "PyQt6"), ("matplotlib", "matplotlib"), ("reportlab", "reportlab"),
            ("openpyxl", "openpyxl"), ("PIL", "Pillow"), ("qrcode", "qrcode"), ("pillow_heif", "pillow-heif")]


def _missing():
    importlib.invalidate_caches()
    return [pip for mod, pip in REQUIRED if importlib.util.find_spec(mod) is None]


def _pip_install(pkgs):
    flags = 0x08000000 if os.name == "nt" else 0

    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, creationflags=flags).returncode == 0
        except Exception:
            return False

    py = sys.executable
    if not run([py, "-m", "pip", "--version"]):
        run([py, "-m", "ensurepip", "--upgrade"])
    base = [py, "-m", "pip", "install", "--disable-pip-version-check"]
    return run(base + pkgs) or run(base + ["--user"] + pkgs)


def _pip_one(pkg):
    flags = 0x08000000 if os.name == "nt" else 0

    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, creationflags=flags).returncode == 0
        except Exception:
            return False
    base = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"]
    return run(base + [pkg]) or run(base + ["--user", pkg])


_PKG_LABEL = {"PyQt6": "Γραφικό περιβάλλον (PyQt6)", "matplotlib": "Διαγράμματα (matplotlib)",
              "reportlab": "Αναφορές PDF (reportlab)", "openpyxl": "Excel (openpyxl)", "Pillow": "Εικόνες (Pillow)",
              "qrcode": "QR για κινητά (qrcode)", "pillow-heif": "Φωτογραφίες iPhone (pillow-heif)"}


def _splash_tk(miss):
    """🎨 Οθόνη εκκίνησης (tkinter – υπάρχει πάντα στην Python) που εγκαθιστά μόνη της ό,τι λείπει,
    με λογότυπο και μπάρα προόδου. Επιστρέφει True αν όλα εγκαταστάθηκαν."""
    import tkinter as tk
    W, H = 620, 380
    root = tk.Tk()
    root.overrideredirect(True)
    root.configure(bg="#0f1b2d")
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 2}")
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    cv = tk.Canvas(root, width=W, height=H, highlightthickness=0, bd=0, bg="#0f1b2d")
    cv.pack(fill="both", expand=True)

    def lerp(c1, c2, t):
        a_ = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
        b_ = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(int(a_[k] + (b_[k] - a_[k]) * t) for k in range(3))
    for y in range(H):                                     # φόντο με διαβάθμιση
        cv.create_line(0, y, W, y, fill=lerp("#0f1b2d", "#13324f", y / H))
    cv.create_rectangle(1, 1, W - 2, H - 2, outline="#2e86de")
    # λογότυπο: στρογγυλό τετράγωνο με διαβάθμιση + γερανός + μπάρες προόδου
    x0, y0, S = 44, 58, 132
    for i in range(S):
        cv.create_line(x0, y0 + i, x0 + S, y0 + i, fill=lerp("#2e86de", "#10ac84", i / S))
    for cx, cy in ((x0, y0), (x0 + S, y0), (x0, y0 + S), (x0 + S, y0 + S)):     # στρογγυλεμένες γωνίες
        r = 14
        cv.create_rectangle(cx - (r if cx > x0 else 0), cy - (r if cy > y0 else 0),
                            cx + (r if cx == x0 else 0), cy + (r if cy == y0 else 0), fill="#0f1b2d", outline="")
    for cx, cy, st in ((x0, y0, 90), (x0 + S - 28, y0, 0), (x0, y0 + S - 28, 180), (x0 + S - 28, y0 + S - 28, 270)):
        cv.create_arc(cx, cy, cx + 28, cy + 28, start=st, extent=90, style="pieslice",
                      fill=lerp("#2e86de", "#10ac84", (cy - y0 + 14) / S), outline="")
    wc = "#ffffff"
    m = x0 + 34                                             # πύργος γερανού
    cv.create_line(m, y0 + 112, m, y0 + 26, fill=wc, width=4)
    cv.create_line(m + 10, y0 + 112, m + 10, y0 + 26, fill=wc, width=4)
    for k in range(4):
        yy = y0 + 106 - k * 20
        cv.create_line(m, yy, m + 10, yy - 20, fill=wc, width=2)
    cv.create_line(m - 14, y0 + 26, x0 + 116, y0 + 26, fill=wc, width=4)     # μπούμα
    cv.create_line(m + 5, y0 + 14, x0 + 116, y0 + 26, fill=wc, width=2)
    cv.create_line(m + 5, y0 + 14, m - 14, y0 + 26, fill=wc, width=2)
    cv.create_line(x0 + 98, y0 + 26, x0 + 98, y0 + 52, fill=wc, width=2)     # γάντζος
    cv.create_rectangle(x0 + 92, y0 + 52, x0 + 104, y0 + 60, fill=wc, outline="")
    for k, hh in enumerate((18, 30, 44)):                   # μπάρες προόδου = «κτίριο που ανεβαίνει»
        bx = x0 + 66 + k * 18
        cv.create_rectangle(bx, y0 + 112 - hh, bx + 13, y0 + 112, fill=wc, outline="")
    cv.create_line(x0 + 14, y0 + 116, x0 + S - 14, y0 + 116, fill=wc, width=3)
    # κείμενα
    cv.create_text(206, 92, text=APP_NAME, anchor="w", fill="#ffffff", font=("Segoe UI", 30, "bold"))
    cv.create_text(208, 134, text="Πρόοδος εργασιών εργοταξίου", anchor="w", fill="#9fc5e8", font=("Segoe UI", 13))
    cv.create_text(208, 162, text=f"έκδοση {APP_VERSION}", anchor="w", fill="#6c8db0", font=("Segoe UI", 10))
    st = cv.create_text(44, 236, text="Προετοιμασία…", anchor="w", fill="#e8f1fb", font=("Segoe UI", 11, "bold"))
    sub = cv.create_text(44, 258, text="Πρώτη εκκίνηση: εγκαθίστανται αυτόματα όσα χρειάζεται η εφαρμογή",
                         anchor="w", fill="#8fa9c4", font=("Segoe UI", 9))
    bx0, by0, bx1, by1 = 44, 278, W - 44, 296
    cv.create_rectangle(bx0, by0, bx1, by1, fill="#1d2f45", outline="#2b4a6b")
    bar = cv.create_rectangle(bx0 + 1, by0 + 1, bx0 + 1, by1 - 1, fill="#2e86de", outline="")
    shine = cv.create_rectangle(bx0, by0 + 1, bx0, by1 - 1, fill="#5dade2", outline="")
    pct = cv.create_text(bx1, 316, text="0%", anchor="e", fill="#e8f1fb", font=("Segoe UI", 10, "bold"))
    cv.create_text(44, 316, text="Χρειάζεται σύνδεση στο internet · 1–3 λεπτά", anchor="w", fill="#6c8db0",
                   font=("Segoe UI", 9))
    cv.create_text(W // 2, H - 22, text=f"{CREDIT}  ·  {TEAM}", fill="#6c8db0", font=("Segoe UI", 9))
    state = {"target": 0.0, "shown": 0.0, "done": False, "ok": True, "text": "", "t": 0}

    def tick():
        # «ψεύτικη» ομαλή πρόοδος: πλησιάζει τον στόχο, και μέσα σε κάθε βήμα συνεχίζει να κυλά αργά
        tg = state["target"]
        state["shown"] += (tg - state["shown"]) * 0.12 + 0.0008
        state["shown"] = min(state["shown"], tg if state["done"] else min(tg, 0.995))
        v = max(0.0, min(1.0, state["shown"]))
        x = bx0 + 1 + (bx1 - bx0 - 2) * v
        cv.coords(bar, bx0 + 1, by0 + 1, x, by1 - 1)
        cv.itemconfigure(bar, fill=lerp("#2e86de", "#10ac84", v))
        state["t"] = (state["t"] + 9) % max(1, int(x - bx0) + 60)
        sx = bx0 + state["t"] - 60
        cv.coords(shine, max(bx0 + 1, sx), by0 + 1, max(bx0 + 1, min(x, sx + 46)), by1 - 1)
        cv.itemconfigure(pct, text=f"{int(v * 100)}%")
        cv.itemconfigure(st, text=state["text"])
        if state["done"] and v >= 0.999:
            root.after(450, root.destroy)
            return
        root.after(30, tick)

    def work():
        flags = 0x08000000 if os.name == "nt" else 0
        state["text"] = "Έλεγχος εργαλείου εγκατάστασης (pip)…"
        try:
            ok_pip = subprocess.run([sys.executable, "-m", "pip", "--version"], capture_output=True,
                                    creationflags=flags).returncode == 0
            if not ok_pip:
                subprocess.run([sys.executable, "-m", "ensurepip", "--upgrade"], capture_output=True, creationflags=flags)
        except Exception:
            pass
        n = len(miss)
        for i, pkg in enumerate(miss):
            state["text"] = f"Εγκατάσταση {i + 1}/{n}:  {_PKG_LABEL.get(pkg, pkg)}…"
            state["target"] = (i + 0.85) / (n + 0.4)
            if not _pip_one(pkg):
                state["ok"] = False
            state["target"] = (i + 1) / (n + 0.4)
        state["text"] = "✔ Όλα έτοιμα – ξεκινάμε!" if state["ok"] else "Κάποια πακέτα δεν εγκαταστάθηκαν…"
        state["target"] = 1.0
        state["done"] = True

    threading.Thread(target=work, daemon=True).start()
    root.after(30, tick)
    root.mainloop()
    return state["ok"]


def bootstrap():
    miss = _missing()
    if not miss:
        return
    try:
        import tkinter as tk
        from tkinter import messagebox
    except Exception:
        tk = messagebox = None
    if "--after-install" in sys.argv:
        msg = ("Δεν ήταν δυνατή η αυτόματη εγκατάσταση των πακέτων:\n  " + ", ".join(miss) +
               "\n\nΑνοίξτε γραμμή εντολών και γράψτε:\n  pip install " + " ".join(miss))
        if messagebox:
            r = tk.Tk(); r.withdraw(); messagebox.showerror(APP_NAME, msg); r.destroy()
        else:
            print(msg)
        sys.exit(1)
    if tk is None:
        _pip_install(miss)
    else:
        try:
            _splash_tk(miss)
        except Exception:
            _pip_install(miss)
    try:
        site.addsitedir(site.getusersitepackages())
    except Exception:
        pass
    subprocess.Popen([sys.executable, os.path.abspath(__file__)] + sys.argv[1:] + ["--after-install"])
    sys.exit(0)



# ════════════════════════════════════════════════════════════════════
#  3. ΣΤΑΘΕΡΕΣ & ΒΙΒΛΙΟΘΗΚΗ
# ════════════════════════════════════════════════════════════════════
def _lib(name, cat, w, uom, qty, days, checklist=()):
    return {"name": name, "category": cat, "weight": w, "uom": uom, "qty": qty, "days": days,
            "checklist": list(checklist)}


DEFAULT_LIBRARY = [
    _lib("Εξυγίανση αδρανή", "Θεμελίωση", 6, "m³", 0, 2,
         ["Εκσκαφή στο σωστό βάθος", "Διάστρωση σε στρώσεις ≤30 cm",
          "Συμπύκνωση – δοκιμή πλάκας / Proctor OK", "Τοπογραφικός έλεγχος στάθμης"]),
    _lib("Τοποθέτηση ξυλοτύπου", "Θεμελίωση", 5, "m²", 0, 1,
         ["Διαστάσεις σύμφωνα με τα σχέδια", "Κατακορυφότητα / ευστάθεια", "Καθαρισμός & λάδωμα"]),
    _lib("Τοποθέτηση οπλισμού", "Θεμελίωση", 7, "kg", 0, 2,
         ["Διάμετροι & αποστάσεις σύμφωνα με τα σχέδια", "Επικαλύψεις – αποστατήρες",
          "Μήκη υπερκάλυψης", "Παραλαβή από επίβλεψη"]),
    _lib("Τοποθέτηση αγκυρίων & γειώσεων", "Θεμελίωση", 6, "τεμ.", 0, 1,
         ["Θέσεις αγκυρίων – τοπογραφικός έλεγχος", "Υψόμετρα αγκυρίων",
          "Template / οδηγός στερεωμένος", "Συνέχεια γείωσης & αναμονές"]),
    _lib("Σκυροδέτηση", "Θεμελίωση", 9, "m³", 0, 1,
         ["Δελτία αποστολής – κατηγορία σκυροδέματος", "Δόνηση", "Λήψη δοκιμίων",
          "Τελείωμα επιφάνειας", "Έναρξη συντήρησης (curing)"]),
    _lib("Τοπογραφική χάραξη", "Προετοιμασία", 3, "", 0, 1),
    _lib("Εκσκαφή", "Χωματουργικά", 6, "m³", 0, 2),
    _lib("Επίχωση & συμπύκνωση", "Χωματουργικά", 5, "m³", 0, 2),
    _lib("Σκυροδέτηση καθαριότητας", "Θεμελίωση", 3, "m³", 0, 1),
    _lib("Αφαίρεση ξυλοτύπου", "Θεμελίωση", 2, "m²", 0, 1),
    _lib("Συντήρηση σκυροδέματος", "Θεμελίωση", 2, "", 0, 7),
    _lib("Κανάλια καλωδίων / σωληνώσεις", "Η/Μ", 5, "m", 0, 3),
]


# 📋 Πρότυπα σειράς εργασιών: (όνομα, ημέρες, βαρύτητα, σύνδεση με την προηγούμενη, καθυστέρηση, έλεγχος)
def _tstep(name, days, weight=5, link="FS", lag=0, qc="", after=""):
    """after: μετά από ποια εργασία του προτύπου (κενό = την προηγούμενη)."""
    return {"name": name, "days": days, "weight": weight, "link": link, "lag": lag, "qc": qc, "after": after}


DEFAULT_TEMPLATES = [
    {"id": "tpl_az", "name": "Θεμέλιο αποζεύκτη / εξοπλισμού", "steps": [
        _tstep("Τοπογραφική χάραξη", 1, 2),
        _tstep("Εκσκαφή", 2, 6),
        _tstep("Εξυγίανση θεμελίων", 2, 6),
        _tstep("Έλεγχος φόρτισης πλάκας", 1, 2, qc="Φόρτιση πλάκας (Ev2)"),
        _tstep("Έλεγχος συμπύκνωσης (κώνος άμμου)", 1, 2, qc="Κώνος άμμου (συμπύκνωση)"),
        _tstep("Σκυροδέτηση καθαριότητας", 1, 3),
        _tstep("Τοποθέτηση οπλισμού", 2, 7),
        _tstep("Έλεγχος οπλισμού", 1, 2, qc="Έλεγχος οπλισμού (επίβλεψη)"),
        _tstep("Τοποθέτηση ξυλοτύπου", 1, 5),
        _tstep("Τοποθέτηση αγκυρίων & γειώσεων", 1, 6),
        _tstep("Σκυροδέτηση", 1, 9),
        _tstep("Λήψη δοκιμίων σκυροδέματος", 1, 1, "SS", 0, "Δοκίμια σκυροδέματος"),
        _tstep("Συντήρηση σκυροδέματος", 5, 2, after="Σκυροδέτηση"),
        _tstep("Αφαίρεση ξυλοτύπου", 1, 2),
        _tstep("Επίχωση & συμπύκνωση", 2, 5),
    ]},
]

DAY_MODES = ["Ημερολογιακές ημέρες", "Χωρίς Κυριακές (Δευ–Σαβ)", "Μόνο εργάσιμες (Δευ–Παρ)"]
STATUS_LABEL = {"todo": "Δεν ξεκίνησε", "progress": "Σε εξέλιξη", "done": "Ολοκληρώθηκε"}
STATUS_COLOR = {"todo": "#9e9e9e", "progress": "#f39c12", "done": "#27ae60"}
PALETTE = ["#2e86de", "#10ac84", "#ee5253", "#ff9f43", "#5f27cd", "#01a3a4", "#f368e0",
           "#feca57", "#576574", "#48dbfb", "#1dd1a1", "#c8d6e5", "#8395a7", "#ff6b6b"]
GR_DAYS = ["Δευ", "Τρι", "Τετ", "Πεμ", "Παρ", "Σαβ", "Κυρ"]


def wmo_text(code):
    if code is None:
        return ""
    c = int(code)
    if c == 0: return "☀ Αίθριος"
    if c in (1, 2): return "🌤 Λίγα σύννεφα"
    if c == 3: return "☁ Συννεφιά"
    if c in (45, 48): return "🌫 Ομίχλη"
    if 51 <= c <= 57: return "🌦 Ψιχάλα"
    if 61 <= c <= 67: return "🌧 Βροχή"
    if 71 <= c <= 77: return "❄ Χιόνι"
    if 80 <= c <= 82: return "🌧 Μπόρες"
    if c in (85, 86): return "❄ Χιονόπτωση"
    if c >= 95: return "⛈ Καταιγίδα"
    return f"κωδ. {c}"


def wmo_plain(code):
    """Χωρίς emoji – για PDF."""
    t = wmo_text(code)
    return t.split(" ", 1)[1] if " " in t else t


# ════════════════════════════════════════════════════════════════════
#  4. ΡΥΘΜΙΣΕΙΣ, ΑΠΟΘΗΚΕΥΣΗ, ΚΛΕΙΔΩΜΑ
# ════════════════════════════════════════════════════════════════════
def local_dir():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(base, APP_NAME)
    if not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
        # μεταφορά από την παλιά SiteProgress (αντιγραφή – τα παλιά μένουν ως αντίγραφο ασφαλείας)
        old = os.path.join(base, OLD_NAME)
        if os.path.isdir(old):
            for name in ("config.json", OLD_DATA_NAME):
                if os.path.exists(os.path.join(old, name)):
                    try:
                        shutil.copy2(os.path.join(old, name), os.path.join(d, name))
                    except Exception:
                        pass
            if os.path.isdir(os.path.join(old, "photos")):
                try:
                    shutil.copytree(os.path.join(old, "photos"), os.path.join(d, "photos"), dirs_exist_ok=True)
                except Exception:
                    pass
            try:
                cfgp = os.path.join(d, "config.json")
                if os.path.exists(cfgp):
                    with open(cfgp, "r", encoding="utf-8") as fh:
                        cfg = json.load(fh)
                    if os.path.normcase(os.path.abspath(cfg.get("data_dir", ""))) == os.path.normcase(os.path.abspath(old)):
                        cfg["data_dir"] = d
                        with open(cfgp, "w", encoding="utf-8") as fh:
                            json.dump(cfg, fh, ensure_ascii=False, indent=2)
            except Exception:
                pass
    return d


OLD_DATA_NAME = "siteprogress_data.json"
DATA_NAME = "siteleader_data.json"
LOCK_NAME = "siteleader.lock"
CONFIG_FILE = os.path.join(local_dir(), "config.json")


def load_config():
    cfg = {"data_dir": local_dir(), "readonly": False, "user": getpass.getuser()}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    if not cfg.get("data_dir") or not os.path.isdir(cfg["data_dir"]):
        cfg["data_dir"] = local_dir()
    return cfg


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def new_id():
    return uuid.uuid4().hex[:12]


def new_project(name="Νέο έργο"):
    return {"id": new_id(), "name": name, "location": "", "client": "", "contractor": "",
            "manager": "", "notes": "", "day_mode": 0, "logo": "", "lat": "", "lon": "",
            "rain_mm": 10.0, "frost_c": -3.0,
            "units": [{"id": new_id(), "name": "Γενικά"}],
            "tasks": [], "log": [], "stop_days": [], "weather": {}, "auto_sched": True}


def migrate_task(t, p):
    t.setdefault("id", new_id())
    t.setdefault("unit", p["units"][0]["id"])
    for k, v in (("category", ""), ("weight", 5), ("uom", ""), ("qty_total", 0), ("start", ""), ("end", ""),
                 ("progress", 0), ("plan_start", ""), ("plan_end", ""), ("notes", "")):
        t.setdefault(k, v)
    for k in ("deps", "checklist", "photos"):
        t.setdefault(k, [])
    # μετατροπή "planned" της 1.0.0
    pl = int(t.pop("planned", 0) or 0)
    if pl and t.get("start") and not t.get("plan_start"):
        s = dt.date.fromisoformat(t["start"])
        t["plan_start"] = s.isoformat()
        t["plan_end"] = add_work_days(s, pl, int(p.get("day_mode", 0))).isoformat()


def migrate_project(p):
    base = new_project(p.get("name", "Έργο"))
    for k, v in base.items():
        if k not in p:
            p[k] = copy.deepcopy(v) if k != "id" else v
    if not p["units"]:
        p["units"] = [{"id": new_id(), "name": "Γενικά"}]
    for t in p["tasks"]:
        migrate_task(t, p)
    return p


def migrate_library(lib):
    defaults = {_noacc(x["name"]).upper(): x for x in DEFAULT_LIBRARY}
    for x in lib:
        d = defaults.get(_noacc(x.get("name", "")).upper(), {})
        x.setdefault("category", d.get("category", ""))
        x.setdefault("weight", d.get("weight", 5))
        x.setdefault("uom", d.get("uom", ""))
        x.setdefault("qty", d.get("qty", 0))
        x.setdefault("days", d.get("days", 1))
        x.setdefault("checklist", list(d.get("checklist", [])))
    return lib


# ── Ονόματα εργασιών σε πεζά με τόνους («ΕΚΣΚΑΦΗ» → «Εκσκαφή»)
#    Τα κεφαλαία ελληνικά δεν έχουν τόνους, οπότε οι συνηθισμένες λέξεις εργοταξίου παίρνουν τον τόνο από λεξικό.
_ACC_WORDS = """
εκσκαφή εκσκαφής εκσκαφές εξυγίανση εξυγίανσης αδρανή αδρανών αδρανές τοποθέτηση τοποθέτησης ξυλότυπος ξυλοτύπου ξυλότυποι
ξυλοτύπων οπλισμός οπλισμού οπλισμοί αγκύρια αγκυρίων αγκύριο γειώσεις γειώσεων γείωση γείωσης σκυροδέτηση σκυροδέτησης
σκυρόδεμα σκυροδέματος σκυροδέματα τοπογραφική τοπογραφικός τοπογραφικές χάραξη χάραξης επίχωση επίχωσης συμπύκνωση
συμπύκνωσης καθαριότητας καθαριότητα αφαίρεση αφαίρεσης συντήρηση συντήρησης κανάλια καναλιών κανάλι καναλιού καλώδια καλωδίων
καλώδιο καλωδίου σωληνώσεις σωληνώσεων σωλήνωση σωλήνας σωλήνων σωλήνες θεμελίωση θεμελίωσης θεμέλια θεμελίων θεμέλιο
βάση βάσης βάσεις βάσεων νέα νέων νέο νέες νέος διάνοιξη διάνοιξης οπή οπής οπές οπών σύνδεση σύνδεσης αναμονή αναμονές
αναμονών υφιστάμενο υφιστάμενου υφιστάμενα πλέγμα πλέγματος προπαρασκευαστικές προπαρασκευαστικά εργασίες εργασία εργασιών
προστασία προστασίας πλάκα πλάκας πλάκες πλακών μόνωση μόνωσης στεγάνωση στεγάνωσης επιχωμάτωση επιχωμάτωσης κατασκευή
κατασκευής κατασκευές αποξήλωση αποξήλωσης καθαρισμός καθαρισμού μεταφορά μεταφοράς φόρτωση εκφόρτωση κοπή διάστρωση
διάστρωσης ισοπέδωση ισοπέδωσης εγκατάσταση εγκατάστασης ηλεκτρολογικά ηλεκτρολογικός ηλεκτρολογικές πίνακας πίνακα πίνακες
πινάκων κυβώτιο κυβωτίου κυβώτια κυβωτίων φρεάτιο φρεατίου φρεάτια φρεατίων τάφρος τάφρου τάφροι τάφρων περίφραξη
περίφραξης πύλη πύλης πύλες ζυγός ζυγού ζυγοί φάση φάσης φάσεις ασφαλτόστρωση οδοποιία οδοποιίας βαφή βαφής έλεγχος ελέγχου
δοκιμή δοκιμές δοκιμών παραλαβή παραλαβής αποστράγγιση αποστράγγισης αποχέτευση αποχέτευσης αγωγός αγωγού αγωγοί αγωγών
στύλος στύλου στύλοι στύλων ικρίωμα ικριώματα ικριωμάτων καλούπι καλούπια λάδωμα άντληση άντλησης υδάτων νερού γεώτρηση
γεωτρήσεις πασσάλων πάσσαλοι πάσσαλος κεφαλόδεσμος κεφαλόδεσμου πέδιλο πέδιλα πεδίλων συνδετήριες δοκοί δοκών δοκός
τοιχίο τοιχίου τοιχία τοιχίων τοίχος τοίχου πλαίσιο πλαισίου πλαίσια μεταλλικό μεταλλικά μεταλλικών κοχλίωση κοχλιώσεις
συγκόλληση συγκολλήσεις μετασχηματιστής μετασχηματιστή μετασχηματιστών αποζεύκτης αποζεύκτη αποζευκτών διακόπτης διακόπτη
διακοπτών εξοπλισμός εξοπλισμού εξοπλισμών έδραση έδρασης διαμόρφωση διαμόρφωσης εδάφους έδαφος χωματουργικά υπόβαση
υπόβασης θραυστό θραυστά αμμοχάλικο σκάψιμο ρίψη άμμου άμμος σκυροδέτησης περιμετρική περιμετρικά εσωτερική εξωτερική
προκατασκευασμένα προκατασκευή τελείωμα επιφάνειας επιφάνεια επιστρώσεις επίστρωση ρείθρο κράσπεδα κρασπέδων πεζοδρόμιο
σήμανση σήμανσης φωτισμός φωτισμού κάμερες κάμερα ασφάλεια ασφαλείας πυρόσβεση πυρασφάλεια σωληνωτά οχετός οχετού
υψηλής μέσης χαμηλής τάσης τάση ζεύξη μεταφορέας γερανός γερανού ανύψωση ανύψωσης συναρμολόγηση συναρμολόγησης ρύθμιση
ευθυγράμμιση ευθυγράμμισης ηλεκτρικές μηχανολογικές μηχανολογικά δοκιμαστική λειτουργία λειτουργίας ενεργοποίηση
εκτός προέκταση προέκτασης αντικατάσταση αντικατάστασης νέας νέου θεμελίου επέκταση επέκτασης
υποσταθμός υποσταθμού υποσταθμών κτίριο κτιρίου κτίρια ελέγχου προσωρινή οριστική αποκατάσταση αποκατάστασης
""".split()
_ACC = {}


def _noacc(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def _acc_init():
    if not _ACC:
        for w in _ACC_WORDS:
            _ACC[_noacc(w)] = w


@functools.lru_cache(maxsize=8192)
def nice_name(s):
    """Μόνο για ονόματα γραμμένα ΟΛΑ ΚΕΦΑΛΑΙΑ: πρώτο γράμμα κεφαλαίο, τα υπόλοιπα πεζά με τόνους.
    Συντομογραφίες (ΧΤ, Η/Μ, ΜΣ, 400kV…) μένουν όπως είναι. Ό,τι έχει ήδη πεζά δεν αλλάζει."""
    s = " ".join(str(s or "").split())

    def greek(ch):
        return "\u0370" <= ch <= "\u03ff" or "\u1f00" <= ch <= "\u1fff"
    # κρίνεται μόνο από τις ελληνικές λέξεις (κωδικοί όπως 400kV, PVC, UE ROD-LAK δεν μετράνε)
    letters = [ch for w in s.split() if not any(c.isdigit() for c in w) for ch in w if greek(ch) and ch.isalpha()]
    _acc_init()
    import re
    if not letters:
        return s
    if not all(ch.isupper() for ch in letters):
        # ήδη με πεζά: μόνο οι τόνοι που λείπουν (π.χ. «Τοποθετηση» → «Τοποθέτηση»)
        def fix(m):
            w = m.group(0)
            if len(w) < 3 or not w[1:].islower() or _noacc(w) != w.lower():
                return w
            a = _ACC.get(w.lower())
            if not a or a == w.lower():
                return w
            return (a[0].upper() + a[1:]) if w[0].isupper() else a
        return re.sub(r"[\u0370-\u03ff\u1f00-\u1fff]+", fix, s)
    out = []
    for i, tok in enumerate(re.split(r"(\s+)", s)):
        if not tok or tok.isspace():
            out.append(tok)
            continue
        core = tok.strip("()«»\"',.;:!·")
        pre, post = tok[:tok.find(core)] if core else "", tok[tok.find(core) + len(core):] if core else ""
        vowels = set("ΑΕΗΙΟΥΩΆΈΉΊΌΎΏAEIOUY")
        keep = (not core or "/" in core or any(ch.isdigit() for ch in core) or
                any("a" <= ch.lower() <= "z" for ch in core) or
                (len(core) <= 4 and not any(ch in vowels for ch in core.upper())) or
                (len(core) <= 2 and len(s.split()) > 1 and core not in ("ΚΑΙ", "ΜΕ", "ΣΕ", "ΤΟ", "ΤΑ", "Η", "Ο", "ΟΙ")))
        if keep:
            out.append(tok)
            continue
        low = core.lower()
        if low.endswith("σ"):
            low = low[:-1] + "ς"
        low = _ACC.get(_noacc(low), low)
        out.append(pre + low + post)
    res = "".join(out)
    for k, ch in enumerate(res):
        if ch.isalpha():
            return res[:k] + ch.upper() + res[k + 1:]
    return res


def migrate_names(data):
    """Μία φορά: βιβλιοθήκη και εργασίες όλων των έργων από ΚΕΦΑΛΑΙΑ σε κανονικά γράμματα."""
    if data.get("names_v3"):
        return False
    ren = {}
    for x in data.get("library", []):
        n = nice_name(x.get("name", ""))
        if n != x.get("name"):
            ren[x["name"]] = n
            x["name"] = n
    for p in data.get("projects", []):
        for t in p.get("tasks", []):
            n = nice_name(t.get("name", ""))
            if n != t.get("name"):
                t["name"] = n
            for x in t.get("parts") or []:           # και τα επίπεδα της ανάλυσης (ΖΥΓΟΣ 3 → Ζυγός 3)
                if isinstance(x, dict) and x.get("path"):
                    np_ = task_path(x)
                    if np_ != x["path"]:
                        x["path"] = np_
        for u in p.get("units", []):
            nm = PATH_SEP.join(nice_name(" ".join(y.split())) for y in str(u.get("name", "")).split("›") if y.strip())
            if nm:
                u["name"] = nm
    data["names_v2"] = data["names_v3"] = True
    return True


PROJ_DIR = "projects"            # μία βάση SQLite για κάθε έργο: projects/<id>.sqlite
KV_KEYS = ("weather",)           # λεξικά με πολλές εγγραφές → μία γραμμή ανά ημερομηνία


def _jd(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def proj_rows(p):
    """Έργο → γραμμές βάσης {(kind, coll, id): (ord, json)}.
    m = πεδίο έργου · i = στοιχείο λίστας με id (εργασίες, θεμέλια, ημερολόγιο…) · k = εγγραφή λεξικού (καιρός)."""
    rows = {}
    for k, v in p.items():
        if (isinstance(v, list) and v and all(isinstance(x, dict) and "id" in x for x in v)
                and len({str(x["id"]) for x in v}) == len(v)):
            rows[("m", k, "")] = (0, '"__items__"')
            for i, x in enumerate(v):
                rows[("i", k, str(x["id"]))] = (i, _jd(x))
        elif k in KV_KEYS and isinstance(v, dict) and v:
            rows[("m", k, "")] = (0, '"__kv__"')
            for kk, vv in v.items():
                rows[("k", k, str(kk))] = (0, _jd(vv))
        else:
            rows[("m", k, "")] = (0, _jd(v))
    return rows


def proj_from_rows(rows):
    p, items, kvs = {}, {}, {}
    for kind, coll, id_, ord_, data in rows:
        try:
            v = json.loads(data)
        except Exception:
            continue
        if kind == "m":
            if v == "__items__":
                items.setdefault(coll, [])
            elif v == "__kv__":
                kvs.setdefault(coll, {})
            else:
                p[coll] = v
        elif kind == "i":
            items.setdefault(coll, []).append((ord_ or 0, v))
        elif kind == "k":
            kvs.setdefault(coll, {})[id_] = v
    for coll, L in items.items():
        p[coll] = [v for _o, v in sorted(L, key=lambda x: x[0])]
    p.update(kvs)
    return p


def _db_open(path):
    import sqlite3
    con = sqlite3.connect(path, timeout=15)
    con.execute("PRAGMA journal_mode=DELETE")      # ασφαλές και σε κοινόχρηστο φάκελο δικτύου
    con.execute("PRAGMA synchronous=FULL")
    con.execute("CREATE TABLE IF NOT EXISTS rows(kind TEXT, coll TEXT, id TEXT, ord INTEGER, data TEXT, "
                "PRIMARY KEY(kind, coll, id))")
    con.execute("CREATE TABLE IF NOT EXISTS info(key TEXT PRIMARY KEY, value TEXT)")
    return con


def db_read_project(path):
    con = _db_open(path)
    try:
        rows = con.execute("SELECT kind, coll, id, ord, data FROM rows").fetchall()
    finally:
        con.close()
    return proj_from_rows(rows)


def db_write_project(path, p, old_rows=None):
    """Γράφει μόνο ό,τι άλλαξε (σε μία συναλλαγή). Επιστρέφει τις νέες γραμμές και πόσες άλλαξαν."""
    new = proj_rows(p)
    old = old_rows if old_rows is not None else {}
    up = [(k[0], k[1], k[2], v[0], v[1]) for k, v in new.items() if old.get(k) != v]
    dl = [k for k in old if k not in new]
    if not up and not dl and os.path.exists(path):
        return new, 0
    con = _db_open(path)
    try:
        with con:
            if old_rows is None:
                con.execute("DELETE FROM rows")
            con.executemany("INSERT OR REPLACE INTO rows(kind, coll, id, ord, data) VALUES(?,?,?,?,?)", up)
            con.executemany("DELETE FROM rows WHERE kind=? AND coll=? AND id=?", dl)
            con.executemany("INSERT OR REPLACE INTO info(key, value) VALUES(?,?)",
                            [("app", f"{APP_NAME} v{APP_VERSION}"), ("project", p.get("name", "")),
                             ("id", p.get("id", "")), ("saved", dt.datetime.now().isoformat(timespec="seconds"))])
    finally:
        con.close()
    return new, len(up) + len(dl)


class Store:
    """Δεδομένα εφαρμογής: siteleader_data.json (βιβλιοθήκη, σειρά έργων, ρυθμίσεις)
    + μία βάση SQLite για κάθε έργο στον φάκελο projects/ (αποθήκευση αμέσως, μόνο ό,τι άλλαξε)."""

    def __init__(self, data_dir, create_default=True):
        self.dir = data_dir
        self.create_default = create_default
        self.lock = threading.RLock()
        os.makedirs(data_dir, exist_ok=True)
        self.file = os.path.join(data_dir, DATA_NAME)
        self.pdir = os.path.join(data_dir, PROJ_DIR)
        os.makedirs(self.pdir, exist_ok=True)
        self.mtime = 0
        self.sig = None
        self.last_saved = None
        self.last_changes = 0
        self._rows = {}
        self._main_json = None
        old = os.path.join(data_dir, OLD_DATA_NAME)
        if not os.path.exists(self.file) and os.path.exists(old):
            try:
                shutil.copy2(old, self.file)   # μεταφορά δεδομένων SiteProgress
            except Exception:
                pass
        self.load()

    def db_path(self, pid):
        return os.path.join(self.pdir, f"{pid}.sqlite")

    def _disk_sig(self):
        sig = []
        for f in [self.file] + sorted(os.path.join(self.pdir, x) for x in os.listdir(self.pdir) if x.endswith(".sqlite")):
            try:
                sig.append((f, os.path.getmtime(f), os.path.getsize(f)))
            except Exception:
                pass
        return tuple(sig)

    def load(self):
        with self.lock:
            self.data = {"library": copy.deepcopy(DEFAULT_LIBRARY), "projects": [], "last_project": None,
                         "first_run": True}
            legacy = None
            if os.path.exists(self.file):
                try:
                    with open(self.file, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    legacy = d.pop("projects", None)       # παλιά μορφή: όλα τα έργα μέσα στο json
                    self.data.update(d)
                    self.mtime = os.path.getmtime(self.file)
                except Exception:
                    shutil.copy(self.file, self.file + f".corrupt_{int(time.time())}.bak")
            order = list(self.data.pop("project_order", []) or [])
            projects, self._rows = [], {}
            have = {}
            for fn in os.listdir(self.pdir):
                if fn.endswith(".sqlite"):
                    have[fn[:-7]] = os.path.join(self.pdir, fn)
            for pid in order + sorted(k for k in have if k not in order):
                path = have.get(pid)
                if not path:
                    continue
                try:
                    p = db_read_project(path)
                except Exception:
                    try:
                        os.replace(path, path + f".corrupt_{int(time.time())}")
                    except Exception:
                        pass
                    continue
                if not p.get("id"):
                    continue
                projects.append(p)
                self._rows[p["id"]] = proj_rows(p)
            if legacy:
                # μεταφορά από v1.x: κάθε έργο στη δική του βάση (το παλιό αρχείο μένει ως αντίγραφο)
                known = {p["id"] for p in projects}
                for p in legacy:
                    if p.get("id") and p["id"] not in known:
                        projects.append(p)
                try:
                    bak = self.file + ".before_v1.9.bak"
                    if not os.path.exists(bak):
                        shutil.copy2(self.file, bak)
                except Exception:
                    pass
            self.data["projects"] = projects
            migrate_library(self.data["library"])
            for p in self.data["projects"]:
                migrate_project(p)
            if not self.data["projects"] and self.create_default:
                p = new_project("Το έργο μου")
                p["_placeholder"] = True          # δεν στέλνεται στον server όσο είναι άδειο
                self.data["projects"].append(p)
            stamp(None, self.data)
            self.snapshot = copy.deepcopy(self.data)
            if legacy:
                self.save(stamp_changes=False)
            if migrate_names(self.data):          # v1.9.2: ΕΚΣΚΑΦΗ → Εκσκαφή (συγχρονίζεται κανονικά)
                self.save()
            self.sig = self._disk_sig()

    def save(self, stamp_changes=True):
        with self.lock:
            if stamp_changes:
                stamp(self.snapshot, self.data)
            for p in self.data.get("projects", []):
                if p.get("_placeholder") and (p["tasks"] or len(p["units"]) > 1):
                    p.pop("_placeholder", None)
            main = {k: v for k, v in self.data.items() if k != "projects"}
            main["project_order"] = [p["id"] for p in self.data["projects"]]
            main["storage"] = "sqlite-per-project"
            js = json.dumps(main, ensure_ascii=False, indent=1)
            if js != self._main_json or not os.path.exists(self.file):
                tmp = self.file + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(js)
                os.replace(tmp, self.file)
                self._main_json = js
            n = 0
            alive = set()
            for p in self.data["projects"]:
                pid = p["id"]
                alive.add(pid)
                path = self.db_path(pid)
                old = self._rows.get(pid) if os.path.exists(path) else None
                self._rows[pid], c = db_write_project(path, p, old)
                n += c
            for pid in [k for k in self._rows if k not in alive]:
                # διαγραμμένο έργο: η βάση του φυλάγεται στο projects/_deleted
                src = self.db_path(pid)
                if os.path.exists(src):
                    dd = os.path.join(self.pdir, "_deleted")
                    os.makedirs(dd, exist_ok=True)
                    try:
                        os.replace(src, os.path.join(dd, f"{pid}_{int(time.time())}.sqlite"))
                    except Exception:
                        pass
                self._rows.pop(pid, None)
            self.mtime = os.path.getmtime(self.file)
            self.sig = self._disk_sig()
            self.last_saved = dt.datetime.now()
            self.last_changes = n
            self.snapshot = copy.deepcopy(self.data)

    def changed_on_disk(self):
        try:
            return self._disk_sig() != self.sig
        except Exception:
            return False

    def import_db(self, path, as_copy=False):
        """📥 Άνοιγμα βάσης έργου (.sqlite) από αλλού – ως νέο έργο ή αντικατάσταση του ίδιου έργου."""
        p = db_read_project(path)
        if not p.get("id") or not isinstance(p.get("tasks"), list):
            raise ValueError("Το αρχείο δεν είναι βάση έργου SiteLeader")
        migrate_project(p)
        if as_copy:
            p["id"] = new_id()
            p["name"] = p.get("name", "Έργο") + " (αντίγραφο)"
        cur = [i for i, x in enumerate(self.data["projects"]) if x["id"] == p["id"]]
        if cur:
            self.data["projects"][cur[0]] = p
        else:
            self.data["projects"].append(p)
        self._rows.pop(p["id"], None)
        return p

    def photo_dir(self, pid):
        d = os.path.join(self.dir, "photos", pid)
        os.makedirs(d, exist_ok=True)
        return d

    def photo_path(self, rel):
        return os.path.join(self.dir, rel) if rel and not os.path.isabs(rel) else rel

    @property
    def library(self):
        return self.data["library"]

    @property
    def projects(self):
        return self.data["projects"]


def me_str(cfg):
    return f"{cfg.get('user') or getpass.getuser()} @ {socket.gethostname()}"


def read_lock(data_dir):
    try:
        with open(os.path.join(data_dir, LOCK_NAME), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def write_lock(data_dir, who):
    try:
        with open(os.path.join(data_dir, LOCK_NAME), "w", encoding="utf-8") as f:
            json.dump({"who": who, "beat": time.time()}, f)
    except Exception:
        pass


def remove_lock(data_dir, who):
    lk = read_lock(data_dir)
    if lk and lk.get("who") == who:
        try:
            os.remove(os.path.join(data_dir, LOCK_NAME))
        except Exception:
            pass


# ════════════════════════════════════════════════════════════════════
#  5. ΥΠΟΛΟΓΙΣΜΟΙ
# ════════════════════════════════════════════════════════════════════
def parse_date(s):
    if isinstance(s, dt.datetime):
        return s.date()
    if isinstance(s, dt.date):
        return s
    if not s:
        return None
    s = str(s).strip()
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s[:10] if f == "%Y-%m-%d" else s, f).date()
        except Exception:
            pass
    return None


def fmt_date(s):
    d = parse_date(s)
    return d.strftime("%d/%m/%Y") if d else "—"


def fmt_short(s):
    d = parse_date(s)
    return d.strftime("%d/%m/%y") if d else "—"


def is_work(d, mode, stops=()):
    if d in stops:
        return False
    wd = d.weekday()
    return not ((mode == 1 and wd == 6) or (mode == 2 and wd >= 5))


def count_days(start, end, mode, stops=()):
    if not start or not end or end < start:
        return 0
    if mode == 0 and not stops:
        return (end - start).days + 1
    n, d, one = 0, start, dt.timedelta(days=1)
    while d <= end:
        if is_work(d, mode, stops):
            n += 1
        d += one
    return n


def add_work_days(start, n, mode, stops=()):
    """Ημερομηνία λήξης ώστε η εργασία να διαρκεί n εργάσιμες ημέρες από start."""
    n = max(1, int(n))
    d, cnt, one = start, 0, dt.timedelta(days=1)
    for _ in range(5000):
        if is_work(d, mode, stops):
            cnt += 1
            if cnt >= n:
                return d
        d += one
    return d


def next_work(d, mode, stops=()):
    one = dt.timedelta(days=1)
    for _ in range(60):
        if is_work(d, mode, stops):
            return d
        d += one
    return d


PATH_SEP = " › "
NO_CAT = ("\x00",)


def task_path(t):
    """Κατηγορία εργασίας σε επίπεδα, π.χ. ['ΕΚΣΚΑΦΗ', 'ΠΥΛΗ 830', 'ΖΥΓΟΣ 3', 'ΦΑΣΗ Α']."""
    v = t.get("path") or []
    if isinstance(v, str):
        v = [x for x in (y.strip() for y in v.replace(">", "›").replace("/", "›").split("›"))]
    return [nice_name(" ".join(str(x).split())) for x in v if str(x).strip()]


def path_str(t):
    return PATH_SEP.join(task_path(t))


def parse_path(s):
    import re
    return [" ".join(x.split()) for x in re.split(r"\s*(?:›|>|/|\\|»)\s*", str(s or "")) if x.strip()]


def path_match(t, sel):
    if sel is None:
        return True
    pth = task_path(t)
    if sel == NO_CAT:
        return not pth
    return tuple(pth[:len(sel)]) == tuple(sel)


def path_children(tasks, prefix=()):
    """Τιμές του επόμενου επιπέδου κάτω από το prefix, με τη σειρά που εμφανίζονται."""
    out = []
    n = len(prefix)
    for t in tasks:
        pth = task_path(t)
        if len(pth) > n and tuple(pth[:n]) == tuple(prefix) and pth[n] not in out:
            out.append(pth[n])
    return out


def path_tree(tasks):
    """[(path_tuple, [εργασίες κάτω από αυτό])] σε σειρά δέντρου (γονέας πριν από παιδιά)."""
    order = []
    seen = {}
    for t in tasks:
        pth = task_path(t)
        for i in range(1, len(pth) + 1):
            k = tuple(pth[:i])
            if k not in seen:
                seen[k] = []
                order.append(k)
            seen[k].append(t)
    def kids(pref):
        return [k for k in order if len(k) == len(pref) + 1 and k[:len(pref)] == pref]
    res = []

    def walk(pref):
        for k in kids(pref):
            res.append((k, seen[k]))
            walk(k)
    walk(())
    return res


def task_status(t):
    if t.get("end"):
        return "done"
    if t.get("start"):
        return "progress"
    return "todo"


def wgt(t):
    try:
        return int(t.get("weight", 1))
    except Exception:
        return 1


# ── 🧩 Ανάλυση εργασίας: κάθε εργασία του χρονοδιαγράμματος σπάει σε υπο-εργασίες με επίπεδα
#    (π.χ. ΕΚΣΚΑΦΗ → ΠΥΛΗ 830 → ΖΥΓΟΣ 3 → ΦΑΣΗ Α). Η πρόοδος της εργασίας βγαίνει από αυτές.
def parts_of(t):
    return [x for x in (t.get("parts") or []) if isinstance(x, dict)]


def part_pct(x):
    st = task_status(x)
    if st == "done":
        return 100.0
    if st == "todo":
        return 0.0
    return float(max(0, min(99, int(x.get("progress", 0) or 0))))


def parts_progress(t):
    ps = parts_of(t)
    tw = sum(max(0.1, float(x.get("weight", 1) or 1)) for x in ps)
    if not ps or tw <= 0:
        return None
    return sum(part_pct(x) * max(0.1, float(x.get("weight", 1) or 1)) for x in ps) / tw


def parts_under(t, prefix):
    n = len(prefix)
    return [x for x in parts_of(t) if tuple(task_path(x)[:n]) == tuple(prefix)]


def parts_counts(t):
    ps = parts_of(t)
    return sum(1 for x in ps if x.get("end")), len(ps)


def sync_parts(t):
    """Η εργασία ακολουθεί τις υπο-εργασίες: ξεκινά με την πρώτη, τελειώνει όταν κλείσουν όλες."""
    ps = parts_of(t)
    if not ps:
        return
    starts = [parse_date(x.get("start")) for x in ps if x.get("start")]
    starts = [d for d in starts if d]
    if starts:                       # η έναρξη της εργασίας = η πρώτη έναρξη υπο-εργασίας
        t["start"] = min(starts).isoformat()
    if all(x.get("end") for x in ps):
        ends = [parse_date(x["end"]) for x in ps if parse_date(x.get("end"))]
        if ends:
            t["end"] = max(ends).isoformat()
    elif t.get("end"):
        t["end"] = ""
    pp = parts_progress(t)
    if pp is not None:
        t["progress"] = int(min(99, pp))


def part_actual_at(x, d, today):
    s = parse_date(x.get("start"))
    if not s or d < s:
        return 0.0
    e = parse_date(x.get("end"))
    if e and d >= e:
        return 100.0
    if e:
        return 100.0 * ((d - s).days + 1) / ((e - s).days + 1)
    cur = part_pct(x)
    if d >= today:
        return cur
    return cur * (d - s).days / max(1, (today - s).days)


def checklist_open(t):
    return [c["text"] for c in t.get("checklist", []) if not c.get("done")]


# ── 📅 Δυναμικό χρονοδιάγραμμα: συνδέσεις (FS/SS/FF/SF + καθυστέρηση), αυτόματες ημερομηνίες & βαρύτητες
LINK_TYPES = {"FS": "Τέλος → Έναρξη", "SS": "Έναρξη → Έναρξη", "FF": "Τέλος → Τέλος", "SF": "Έναρξη → Τέλος"}
LINK_SHORT = {"FS": "Τ→Ε", "SS": "Ε→Ε", "FF": "Τ→Τ", "SF": "Ε→Τ"}


# ── ⏰ Ωράριο εργασίας: ώρες ανά ημέρα (Σάββατο μπορεί να είναι διαφορετικό) → ανθρωποώρες στο ημερολόγιο
DEFAULT_HOURS = {"start": "07:00", "end": "15:00", "break": 0, "sat": False, "sat_start": "07:00", "sat_end": "13:00"}


def _hm(s, default):
    try:
        h, m = str(s or default).split(":")[:2]
        return int(h) * 60 + int(m)
    except Exception:
        h, m = default.split(":")
        return int(h) * 60 + int(m)


def work_hours_cfg(p):
    wh = dict(DEFAULT_HOURS)
    wh.update({k: v for k, v in (p.get("work_hours") or {}).items() if v not in (None, "")})
    return wh


def work_hours(p, d=None):
    """Εργάσιμες ώρες μιας ημέρας με βάση το ωράριο του έργου (χωρίς το διάλειμμα)."""
    wh = work_hours_cfg(p)
    if d is not None and d.weekday() == 5 and wh.get("sat"):
        mins = _hm(wh["sat_end"], "13:00") - _hm(wh["sat_start"], "07:00")
    else:
        mins = _hm(wh["end"], "15:00") - _hm(wh["start"], "07:00") - int(wh.get("break") or 0)
    return max(0.0, round(mins / 60.0, 2))


def hours_text(p):
    wh = work_hours_cfg(p)
    t = f"⏰ {wh['start']}–{wh['end']} ({work_hours(p):g} ώρ.)"
    if wh.get("sat"):
        t += f" · Σάβ {wh['sat_start']}–{wh['sat_end']}"
    return t


def entry_hours(p, x):
    """Ώρες μιας εγγραφής ημερολογίου (ό,τι γράφτηκε, αλλιώς το ωράριο της ημέρας)."""
    try:
        h = float(x.get("hours") or 0)
    except Exception:
        h = 0
    return h if h > 0 else work_hours(p, parse_date(x.get("date")))


# ── 👷 Προσωπικό ανά εργολάβο & ειδικότητα: κάθε εγγραφή ημερολογίου έχει γραμμές
#    {"sub": εργολάβος, "trade": ειδικότητα, "n": άτομα, "hours": ώρες}
TRADES = ["Σιδεράδες", "Καλουπατζήδες", "Μπετατζήδες", "Χειριστές μηχανημάτων", "Οδηγοί φορτηγών", "Εργάτες",
          "Ηλεκτρολόγοι", "Υδραυλικοί", "Ηλεκτροσυγκολλητές", "Μηχανουργοί / συναρμολογητές", "Τοπογράφοι",
          "Ελαιοχρωματιστές", "Μονωτές", "Εργοδηγοί / μηχανικοί"]


def crew_lines(x):
    """Γραμμές προσωπικού μιας εγγραφής (παλιές εγγραφές: συνεργείο + άτομα → μία γραμμή)."""
    lines = [y for y in (x.get("crew_lines") or []) if isinstance(y, dict) and int(y.get("n") or 0) > 0]
    if lines:
        return lines
    if int(x.get("workers") or 0) > 0:
        return [{"sub": x.get("crew", ""), "trade": "", "n": int(x.get("workers") or 0), "hours": 0}]
    return []


def entry_workers(x):
    return sum(int(y.get("n") or 0) for y in crew_lines(x))


def man_hours(p, x):
    return sum(int(y.get("n") or 0) * (float(y.get("hours") or 0) or entry_hours(p, x)) for y in crew_lines(x))


def crew_text(x, short=False):
    """«Ζάχος: 4 σιδεράδες, 2 καλουπατζήδες · Ηλεκτρ. ΑΕ: 3 ηλεκτρολόγοι»"""
    by = {}
    for y in crew_lines(x):
        by.setdefault(y.get("sub") or "—", []).append(y)
    parts = []
    for sub, ys in by.items():
        tr = ", ".join(f"{int(y['n'])} {(y.get('trade') or 'άτομα').lower()}" for y in ys)
        parts.append(tr if short and sub == "—" else f"{sub}: {tr}")
    return " · ".join(parts) or (x.get("crew") or "")


def crew_summary(p, entries):
    """{(εργολάβος, ειδικότητα): {"days": set, "n": άτομα·ημέρες, "mh": ανθρωποώρες, "first", "last"}}"""
    out = {}
    for x in entries:
        d = parse_date(x.get("date"))
        for y in crew_lines(x):
            k = (y.get("sub") or "—", y.get("trade") or "—")
            r = out.setdefault(k, {"days": set(), "n": 0, "mh": 0.0, "first": d, "last": d})
            r["days"].add(d)
            r["n"] += int(y.get("n") or 0)
            r["mh"] += int(y.get("n") or 0) * (float(y.get("hours") or 0) or entry_hours(p, x))
            if d and (not r["first"] or d < r["first"]):
                r["first"] = d
            if d and (not r["last"] or d > r["last"]):
                r["last"] = d
    return out


def sync_log_to_tasks(p):
    """🔁 Ημερολόγιο → εργασίες (και φάσεις), αυτόματα σε κάθε αποθήκευση:
    έναρξη = η πρώτη εγγραφή · πρόοδος = το τελευταίο % · λήξη = η εγγραφή «ολοκληρώθηκε».
    Ό,τι ήρθε από το ημερολόγιο σημειώνεται (_log_*), ώστε αν σβήσεις/αλλάξεις εγγραφές να ξαναϋπολογίζεται·
    ό,τι έγραψες με το χέρι στην εργασία δεν πειράζεται (εκτός αν το ημερολόγιο έχει πιο νωρίς έναρξη)."""
    by = {}
    for e in p.get("log", []):
        d = parse_date(e.get("date"))
        if d and e.get("task"):
            by.setdefault((e["task"], e.get("part") or ""), []).append((d, e))
    changed = []

    def apply(obj, es):
        ch = False
        es = sorted(es, key=lambda x: x[0])
        if es:
            first = es[0][0].isoformat()
            cur = obj.get("start") or ""
            if not cur or obj.get("_log_start") or cur > first:
                if cur != first:
                    obj["start"] = first
                    ch = True
                obj["_log_start"] = True
        elif obj.get("_log_start"):
            obj.pop("_log_start", None)
            if not obj.get("end"):
                obj["start"] = ""
                obj["progress"] = 0
                ch = True
        pcts = [(d, int(e["pct"])) for d, e in es if e.get("pct") not in (None, "", -1) and int(e.get("pct", -1)) >= 0]
        dones = [d for d, e in es if e.get("done")]
        if dones:
            end = max(dones).isoformat()
            if not obj.get("end") or obj.get("_log_end"):
                if obj.get("end") != end:
                    obj["end"] = end
                    obj["progress"] = 100
                    ch = True
                obj["_log_end"] = True
        elif obj.get("_log_end"):
            obj.pop("_log_end", None)
            obj["end"] = ""
            ch = True
        if pcts and not obj.get("end"):
            v = max(0, min(99, pcts[-1][1]))
            if int(obj.get("progress", 0) or 0) != v:
                obj["progress"] = v
                ch = True
        return ch
    for t in p.get("tasks", []):
        ch = apply(t, by.get((t["id"], ""), [])) if (by.get((t["id"], "")) or t.get("_log_start") or t.get("_log_end")) \
            else False
        ps = parts_of(t)
        pch = False
        for x in ps:
            es = by.get((t["id"], x["id"]), [])
            if es or x.get("_log_start") or x.get("_log_end"):
                pch = apply(x, es) or pch
        if pch:
            sync_parts(t)
        if ch or pch:
            changed.append(t)
    return changed


def nonwork_days(p, d1, d2, weekly=True):
    """⛔ Μη εργάσιμες ημέρες στο διάστημα, πάντα από τα τρέχοντα στοιχεία (δυναμικά):
    [(ημερομηνία, είδος 'stop' | 'hol' | 'off', αιτία)]. stop = δηλωμένη διακοπή, hol = αργία χρονοδιαγράμματος,
    off = ρεπό εβδομάδας (Κυριακή / Σαββατοκύριακο ανάλογα με τη μέτρηση ημερών)."""
    stops = {parse_date(x.get("date")): x.get("reason", "") or "Διακοπή" for x in p.get("stop_days", [])
             if parse_date(x.get("date"))}
    hol = {parse_date(d) for d in (p.get("schedule") or {}).get("holidays", []) if parse_date(d)}
    mode = int(p.get("day_mode", 0))
    out, d = [], d1
    while d and d2 and d <= d2:
        if d in stops:
            out.append((d, "stop", stops[d]))
        elif d in hol:
            out.append((d, "hol", "Αργία (χρονοδιάγραμμα)"))
        elif weekly and not is_work(d, mode):
            out.append((d, "off", "Κυριακή" if d.weekday() == 6 else "Σαββατοκύριακο"))
        d += dt.timedelta(days=1)
    return out


def plan_holidays(p):
    out = {parse_date(x.get("date")) for x in p.get("stop_days", []) if parse_date(x.get("date"))}
    out |= {parse_date(d) for d in (p.get("schedule") or {}).get("holidays", []) if parse_date(d)}
    out.discard(None)
    return out


def task_links(t):
    """[(id προκατόχου, τύπος, καθυστέρηση σε εργάσιμες)] – προεπιλογή Τέλος→Έναρξη χωρίς καθυστέρηση."""
    lk = t.get("links") or {}
    out = []
    for i in t.get("deps", []) or []:
        x = lk.get(i) or {}
        ty = x.get("t", "FS") if x.get("t") in LINK_TYPES else "FS"
        try:
            lag = int(round(float(x.get("lag", 0) or 0)))
        except Exception:
            lag = 0
        out.append((i, ty, lag))
    return out


def work_shift(d, n, mode, hol):
    """n εργάσιμες μετά (n>0) ή πριν (n<0) από την d· n=0 → η ίδια ή η επόμενη εργάσιμη."""
    one = dt.timedelta(days=1)
    if n == 0:
        return next_work(d, mode, hol)
    step = one if n > 0 else -one
    k = 0
    for _ in range(5000):
        d += step
        if is_work(d, mode, hol):
            k += 1
            if k >= abs(n):
                return d
    return d


def work_back(end, dur, mode, hol):
    """Έναρξη ώστε η εργασία να τελειώνει στην end με διάρκεια dur εργάσιμες."""
    d = end
    while not is_work(d, mode, hol):
        d -= dt.timedelta(days=1)
    return work_shift(d, -(max(1, dur) - 1), mode, hol) if dur > 1 else d


def _topo(tasks):
    by = {t["id"]: t for t in tasks}
    seen, out, onst = set(), [], set()

    def visit(t):
        if t["id"] in seen or t["id"] in onst:
            return
        onst.add(t["id"])
        for i in t.get("deps", []) or []:
            if i in by:
                visit(by[i])
        onst.discard(t["id"])
        seen.add(t["id"])
        out.append(t)
    for t in tasks:
        visit(t)
    return out


def _link_start(ty, lag, ps, pe, dur, mode, hol):
    """Νωρίτερη έναρξη που επιτρέπει μια σύνδεση από προκάτοχο με έναρξη ps / λήξη pe."""
    if ty == "SS":
        return work_shift(ps, lag, mode, hol)
    if ty == "FF":
        return work_back(work_shift(pe, lag, mode, hol), dur, mode, hol)
    if ty == "SF":
        return work_back(work_shift(ps, lag - 1, mode, hol), dur, mode, hol)
    return work_shift(pe, 1 + lag, mode, hol)                              # FS


def reschedule(p):
    """Ξαναϋπολογίζει τις προγραμματισμένες ημερομηνίες από τις συνδέσεις (όπως το MS Project, «όσο νωρίτερα»).
    Εργασίες χωρίς προκατόχους κρατούν την έναρξή τους. Επιστρέφει τις εργασίες που μετακινήθηκαν."""
    if not p.get("auto_sched"):          # παλιά έργα: μόνο αν το ενεργοποιήσει ο χρήστης (ή με εισαγωγή MS Project)
        return []
    mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
    pl = [t for t in p["tasks"] if parse_date(t.get("plan_start")) and parse_date(t.get("plan_end"))]
    by = {t["id"]: t for t in pl}
    dates, moved = {}, []
    for t in _topo(pl):
        ps, pe = parse_date(t["plan_start"]), parse_date(t["plan_end"])
        dur = max(1, count_days(ps, pe, mode, hol))
        links = [(i, ty, lag) for i, ty, lag in task_links(t) if i in dates]
        if links:
            ns = max(_link_start(ty, lag, dates[i][0], dates[i][1], dur, mode, hol) for i, ty, lag in links)
            sn = parse_date(t.get("snet"))           # «όχι νωρίτερα από» (όταν τη σύρεις στο Gantt)
            if sn and sn > ns:
                ns = sn
            ns = next_work(ns, mode, hol)
            ne = add_work_days(ns, dur, mode, hol)
            if ns != ps or ne != pe:
                t["plan_start"], t["plan_end"] = ns.isoformat(), ne.isoformat()
                moved.append(t)
            ps, pe = ns, ne
        dates[t["id"]] = (ps, pe)
    return moved


def auto_weights(p):
    """Βαρύτητα 1–10 ανάλογα με τη διάρκεια (όσες εργασίες δεν έχουν χειροκίνητη βαρύτητα)."""
    if not p.get("auto_weight"):
        return []
    mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
    ds = {}
    for t in p["tasks"]:
        ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
        if ps and pe:
            ds[t["id"]] = max(1, count_days(ps, pe, mode, hol))
    if not ds:
        return []
    mx = max(ds.values())
    ch = []
    for t in p["tasks"]:
        if t["id"] in ds and not t.get("w_manual"):
            w = max(1, min(10, int(round(10 * ds[t["id"]] / mx))))
            if wgt(t) != w:
                t["weight"] = w
                ch.append(t)
    return ch


def forecast(p, today=None):
    """Πρόβλεψη έναρξης/λήξης κάθε εργασίας με βάση τι έχει γίνει στην πράξη: μια καθυστέρηση
    «σπρώχνει» αυτόματα όλες τις επόμενες μέσω των συνδέσεων. → {id: (έναρξη, λήξη)}"""
    today = today or dt.date.today()
    mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
    out = {}
    for t in _topo(p["tasks"]):
        ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
        a_s, a_e = parse_date(t.get("start")), parse_date(t.get("end"))
        dur = max(1, count_days(ps, pe, mode, hol)) if ps and pe else 1
        if a_e:
            out[t["id"]] = (a_s or a_e, a_e)
            continue
        if a_s:
            fe = add_work_days(a_s, dur, mode, hol)
            prog = max(0, min(99, int(t.get("progress", 0) or 0)))
            if fe < today:                       # έπρεπε να έχει τελειώσει: ό,τι μένει από σήμερα
                left = max(1, int(round(dur * (100 - prog) / 100.0)))
                fe = add_work_days(next_work(today, mode, hol), left, mode, hol)
            out[t["id"]] = (a_s, fe)
            continue
        if not ps:
            continue
        fs = ps
        for i, ty, lag in task_links(t):
            if i in out:
                fs = max(fs, _link_start(ty, lag, out[i][0], out[i][1], dur, mode, hol))
        sn = parse_date(t.get("snet"))
        if sn and sn > fs:
            fs = sn
        if fs < today:
            fs = today
        fs = next_work(fs, mode, hol)
        out[t["id"]] = (fs, add_work_days(fs, dur, mode, hol))
    return out


class Calc:
    """Όλοι οι υπολογισμοί ενός έργου, με cache του ημερολογίου."""

    def __init__(self, p):
        self.p = p
        self.mode = int(p.get("day_mode", 0))
        self.today = dt.date.today()
        self.stops = {parse_date(s.get("date")) for s in p.get("stop_days", []) if parse_date(s.get("date"))}
        self.hol = plan_holidays(p)
        self.by_id = {t["id"]: t for t in p["tasks"]}
        self.unit_name = {u["id"]: u["name"] for u in p["units"]}
        raw = {}
        for e in p.get("log", []):
            d = parse_date(e.get("date"))
            if not d or e.get("task") not in self.by_id:
                continue
            pct = e.get("pct")
            pct = int(pct) if pct is not None and str(pct) != "" and int(pct) >= 0 else -1
            raw.setdefault(e["task"], []).append((d, float(e.get("qty") or 0), pct))
        self.logs = {}
        for tid, L in raw.items():
            L.sort(key=lambda x: x[0])
            cum, c = [], 0.0
            for x in L:
                c += x[1]
                cum.append(c)
            self.logs[tid] = ([x[0] for x in L], cum, [(x[0], x[2]) for x in L if x[2] >= 0])

    # ── ανά εργασία
    def unit_of(self, t):
        return self.unit_name.get(t.get("unit"), "—")

    def days(self, t):
        s = parse_date(t.get("start"))
        if not s:
            return 0
        return count_days(s, parse_date(t.get("end")) or self.today, self.mode, self.stops)

    def plan_days(self, t):
        ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
        return (count_days(ps, pe, self.mode, self.hol) or 1) if ps and pe else 0

    def qty_done(self, t, upto=None):
        L = self.logs.get(t["id"])
        if not L:
            return 0.0
        dates, cum, _ = L
        if upto is None:
            return cum[-1]
        i = bisect.bisect_right(dates, upto)
        return cum[i - 1] if i else 0.0

    def progress(self, t):
        st = task_status(t)
        if st == "done":
            return 100
        if st == "todo":
            return 0
        pp = parts_progress(t)
        if pp is not None:
            return max(0, min(99, int(pp)))
        q = float(t.get("qty_total") or 0)
        if q > 0:
            return max(0, min(99, int(self.qty_done(t) / q * 100)))
        pr = int(t.get("progress", 0) or 0)
        L = self.logs.get(t["id"])
        if L and L[2]:
            pr = max(pr, L[2][-1][1])
        return max(0, min(99, pr))

    def actual_at(self, t, d):
        s = parse_date(t.get("start"))
        if not s or d < s:
            return 0.0
        e = parse_date(t.get("end"))
        if e and d >= e:
            return 100.0
        ps = parts_of(t)
        if ps:
            tw = sum(max(0.1, float(x.get("weight", 1) or 1)) for x in ps)
            return min(99.0, sum(part_actual_at(x, d, self.today) * max(0.1, float(x.get("weight", 1) or 1))
                                 for x in ps) / tw)
        q = float(t.get("qty_total") or 0)
        if q > 0:
            return min(99.0, self.qty_done(t, d) / q * 100)
        L = self.logs.get(t["id"])
        if L and L[2]:
            prev = [pc for dd, pc in L[2] if dd <= d]
            if prev:
                return float(prev[-1])
        if e:
            return 100.0 * ((d - s).days + 1) / ((e - s).days + 1)
        cur = self.progress(t)
        if d >= self.today:
            return float(cur)
        return cur * (d - s).days / max(1, (self.today - s).days)

    @staticmethod
    def planned_at(t, d):
        ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
        if not ps or not pe:
            return None
        if d < ps:
            return 0.0
        if d >= pe:
            return 100.0
        return 100.0 * ((d - ps).days + 1) / ((pe - ps).days + 1)

    def unfinished_deps(self, t):
        return [self.by_id[i] for i in t.get("deps", []) if i in self.by_id and task_status(self.by_id[i]) != "done"]

    # ── σύνολα
    @staticmethod
    def total_weight(tasks):
        return sum(wgt(t) for t in tasks)

    def overall(self, tasks):
        W = self.total_weight(tasks)
        return sum(wgt(t) * self.progress(t) for t in tasks) / W if W else 0.0

    def contribution(self, t, tasks):
        W = self.total_weight(tasks)
        return wgt(t) * self.progress(t) / W if W else 0.0

    def overall_actual_at(self, tasks, d):
        W = self.total_weight(tasks)
        return sum(wgt(t) * self.actual_at(t, d) for t in tasks) / W if W else 0.0

    def overall_planned_at(self, tasks, d):
        pl = [t for t in tasks if t.get("plan_start") and t.get("plan_end")]
        W = self.total_weight(pl)
        return sum(wgt(t) * self.planned_at(t, d) for t in pl) / W if W else None

    @staticmethod
    def status_counts(tasks):
        c = {"todo": 0, "progress": 0, "done": 0}
        for t in tasks:
            c[task_status(t)] += 1
        return c

    def span(self, tasks):
        starts = [parse_date(t["start"]) for t in tasks if t.get("start")]
        if not starts:
            return None, None, 0
        s = min(starts)
        e = max(parse_date(t["end"]) for t in tasks) if all(t.get("end") for t in tasks) else self.today
        return s, e, count_days(s, e, self.mode, self.stops)

    def curve(self, tasks):
        planned = [t for t in tasks if t.get("plan_start") and t.get("plan_end")]
        base = planned if planned else tasks
        ds = [parse_date(t["start"]) for t in base if t.get("start")]
        ds += [parse_date(t["plan_start"]) for t in planned]
        if not ds:
            return None
        d0 = min(ds)
        d1 = max([self.today] + [parse_date(t["plan_end"]) for t in planned] +
                 [parse_date(t["end"]) for t in base if t.get("end")])
        n = (d1 - d0).days + 1
        step = 1 if n <= 400 else 7
        dates = [d0 + dt.timedelta(days=i) for i in range(0, n, step)]
        if dates[-1] != d1:
            dates.append(d1)
        act = [self.overall_actual_at(base, d) if d <= self.today else None for d in dates]
        pl = [self.overall_planned_at(planned, d) for d in dates] if planned else None
        return {"dates": dates, "actual": act, "planned": pl, "has_plan": bool(planned)}

    def schedule(self, tasks):
        planned = [t for t in tasks if t.get("plan_start") and t.get("plan_end")]
        if not planned:
            return None
        A = self.overall(planned)
        P = self.overall_planned_at(planned, self.today)
        spi = (A / P) if P else None
        delay = 0
        if P is not None and A < P - 0.05:
            d = min(parse_date(t["plan_start"]) for t in planned)
            while d < self.today:
                if (self.overall_planned_at(planned, d) or 0) >= A:
                    break
                d += dt.timedelta(days=1)
            delay = count_days(d, self.today, self.mode, self.stops) - 1
        return {"actual": A, "planned": P, "spi": spi, "delay": max(0, delay)}

    def units_summary(self):
        out = []
        for u in self.p["units"]:
            ts = [t for t in self.p["tasks"] if t.get("unit") == u["id"]]
            c = self.status_counts(ts)
            out.append({"unit": u, "tasks": ts, "n": len(ts), "done": c["done"], "progress": c["progress"],
                        "pct": self.overall(ts)})
        return out

    def task_names(self, tasks=None):
        seen = []
        for t in (tasks if tasks is not None else self.p["tasks"]):
            if t["name"] not in seen:
                seen.append(t["name"])
        return seen


# ════════════════════════════════════════════════════════════════════
#  6. ΚΑΙΡΟΣ (Open-Meteo, χωρίς κλειδί)
# ════════════════════════════════════════════════════════════════════
def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(name):
    q = urllib.parse.urlencode({"name": name, "count": 1, "language": "el", "format": "json"})
    d = http_json("https://geocoding-api.open-meteo.com/v1/search?" + q)
    res = d.get("results") or []
    if not res:
        return None
    r = res[0]
    return r["latitude"], r["longitude"], f"{r.get('name', '')}, {r.get('admin1', '')}, {r.get('country', '')}"


def _parse_daily(d, out):
    daily = d.get("daily") or {}
    for i, day in enumerate(daily.get("time", [])):
        def g(k):
            v = daily.get(k, [None] * (i + 1))
            return v[i] if i < len(v) else None
        if g("temperature_2m_max") is None:
            continue
        out[day] = {"tmax": g("temperature_2m_max"), "tmin": g("temperature_2m_min"),
                    "precip": g("precipitation_sum") or 0.0, "code": g("weather_code")}


def fetch_weather(lat, lon, start, end):
    vars_ = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"
    out = {}
    today = dt.date.today()
    arch_end = min(end, today - dt.timedelta(days=6))
    if start <= arch_end:
        q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": start.isoformat(),
                                    "end_date": arch_end.isoformat(), "daily": vars_, "timezone": "auto"})
        _parse_daily(http_json("https://archive-api.open-meteo.com/v1/archive?" + q), out)
    if end > arch_end:
        past = min(92, max(1, (today - max(start, arch_end)).days + 1))
        q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "past_days": past, "forecast_days": 1,
                                    "daily": vars_, "timezone": "auto"})
        tmp = {}
        _parse_daily(http_json("https://api.open-meteo.com/v1/forecast?" + q), tmp)
        for k, v in tmp.items():
            dk = parse_date(k)
            if dk and start <= dk <= end:
                out[k] = v
    return out


def weather_short(w):
    if not w:
        return ""
    return f"{wmo_text(w.get('code'))}  {w.get('tmin', 0):.0f}/{w.get('tmax', 0):.0f}°C  {w.get('precip', 0):.1f}mm"


# ════════════════════════════════════════════════════════════════════
#  6b. ΣΥΓΧΡΟΝΙΣΜΟΣ (χωρίς εξωτερικές βιβλιοθήκες – ίδιος κώδικας σε PC και πλακέτα)
#      Κάθε στοιχείο (έργο, θεμέλιο, εργασία, εγγραφή, διακοπή) έχει «_u» = πότε άλλαξε.
#      Η συγχώνευση κρατά το πιο πρόσφατο· οι διαγραφές γράφονται στο «_deleted».
# ════════════════════════════════════════════════════════════════════
SERVER_PORT = 8766
GITHUB_REPO = "nikkpap/SiteLeader"
_NESTED = ("units", "tasks", "log", "stop_days", "weather")


def now_ms():
    return int(time.time() * 1000)


def _proj_head(p):
    return {k: v for k, v in p.items() if k not in _NESTED and k != "_u"}


def _sig(obj):
    return json.dumps({k: v for k, v in obj.items() if k != "_u"}, sort_keys=True, ensure_ascii=False, default=str)


def _iter_entities(data):
    for x in data.get("library", []):
        yield f"lib:{x.get('name')}", x, x
    for p in data.get("projects", []):
        yield f"project:{p['id']}", p, _proj_head(p)
        for u in p.get("units", []):
            yield f"unit:{u['id']}", u, u
        for t in p.get("tasks", []):
            yield f"task:{t['id']}", t, t
        for e in p.get("log", []):
            yield f"log:{e['id']}", e, e
        for s in p.get("stop_days", []):
            yield f"stop:{p['id']}:{s.get('date')}", s, s


def _photo_keys(data):
    return {f"photo:{ph.get('file')}" for p in data.get("projects", []) for t in p.get("tasks", [])
            for ph in t.get("photos", [])}


def _prep_orders(data):
    for p in data.get("projects", []):
        p["task_order"] = [t["id"] for t in p.get("tasks", [])]
        p["unit_order"] = [u["id"] for u in p.get("units", [])]


def stamp(old, new):
    """Βάζει «_u» σε ό,τι άλλαξε από το old και γράφει τις διαγραφές στο new['_deleted']."""
    ts = now_ms()
    _prep_orders(new)
    if old is None:
        for _, e, _s in _iter_entities(new):
            e.setdefault("_u", ts)
        new.setdefault("_deleted", {})
        return
    oldmap = {k: _sig(s) for k, _e, s in _iter_entities(old)}
    seen = set()
    for k, e, s in _iter_entities(new):
        seen.add(k)
        if "_u" not in e or k not in oldmap or oldmap[k] != _sig(s):
            e["_u"] = ts
    dl = new.setdefault("_deleted", {})
    for k in oldmap:
        if k not in seen:
            dl[k] = ts
    for k in _photo_keys(old) - _photo_keys(new):
        dl[k] = ts
    cut = ts - 365 * 86400 * 1000
    for k in [k for k, v in dl.items() if v < cut]:
        del dl[k]


def merge(a, b):
    """Συγχώνευση δύο αντιγράφων. Το αποτέλεσμα κρατά τη σειρά/τοπικά πεδία του a."""
    dl = dict(a.get("_deleted", {}))
    for k, v in b.get("_deleted", {}).items():
        dl[k] = max(dl.get(k, 0), v)

    def alive(key, e):
        return dl.get(key, -1) < e.get("_u", 0)

    def newer(x, y):
        return x if x.get("_u", 0) >= y.get("_u", 0) else y

    def mlist(la, lb, keyf):
        order, best = [], {}
        for e in list(la) + list(lb):
            k = keyf(e)
            if k not in best:
                order.append(k)
                best[k] = e
            else:
                best[k] = newer(best[k], e)
        return [copy.deepcopy(best[k]) for k in order if alive(k, best[k])]

    out = {k: copy.deepcopy(v) for k, v in a.items() if k not in ("library", "projects", "_deleted")}
    for k, v in b.items():
        if k not in out and k not in ("library", "projects", "_deleted", "last_project", "first_run"):
            out[k] = copy.deepcopy(v)
    out["_deleted"] = dl
    out["library"] = mlist(a.get("library", []), b.get("library", []), lambda x: f"lib:{x.get('name')}")
    pa = {p["id"]: p for p in a.get("projects", [])}
    pb = {p["id"]: p for p in b.get("projects", [])}
    projects = []
    for pid in list(pa) + [i for i in pb if i not in pa]:
        x, y = pa.get(pid), pb.get(pid)
        if x and y:
            head = copy.deepcopy(_proj_head(newer(x, y)))
            head["_u"] = max(x.get("_u", 0), y.get("_u", 0))
            p = head
            p["units"] = mlist(x.get("units", []), y.get("units", []), lambda u: f"unit:{u['id']}")
            # εργασίες: νικά η πιο πρόσφατη, οι φωτογραφίες ενώνονται
            tb = {t["id"]: t for t in y.get("tasks", [])}
            ta = {t["id"]: t for t in x.get("tasks", [])}
            tasks = mlist(x.get("tasks", []), y.get("tasks", []), lambda t: f"task:{t['id']}")
            for t in tasks:
                phs, seen = [], set()
                for src in (ta.get(t["id"], {}), tb.get(t["id"], {})):
                    for ph in src.get("photos", []):
                        f = ph.get("file")
                        if f and f not in seen and f"photo:{f}" not in dl:
                            seen.add(f)
                            phs.append(copy.deepcopy(ph))
                t["photos"] = phs
            p["tasks"] = tasks
            p["log"] = mlist(x.get("log", []), y.get("log", []), lambda e: f"log:{e['id']}")
            p["stop_days"] = mlist(x.get("stop_days", []), y.get("stop_days", []),
                                   lambda s, pid=pid: f"stop:{pid}:{s.get('date')}")
            w = dict(y.get("weather", {}))
            w.update(x.get("weather", {}))
            p["weather"] = w
        else:
            src = x or y
            if not alive(f"project:{pid}", src):
                continue
            p = copy.deepcopy(src)
        if not alive(f"project:{pid}", p):
            continue
        # σειρά: όπως την έχει η πιο πρόσφατη εκδοχή του έργου
        for lst, okey in (("tasks", "task_order"), ("units", "unit_order")):
            order = {i: n for n, i in enumerate(p.get(okey) or [])}
            p[lst] = sorted(p[lst], key=lambda e: order.get(e["id"], 10 ** 6))
        projects.append(p)
    out["projects"] = projects
    return out


# ════════════════════════════════════════════════════════════════════
#  6c. ΕΝΕΡΓΕΙΕΣ (ίδιες για PC, κινητό και server) – με αυτόματη εγγραφή ημερολογίου
# ════════════════════════════════════════════════════════════════════
def today_iso():
    return dt.date.today().isoformat()


def find_task(data, tid):
    for p in data.get("projects", []):
        for t in p.get("tasks", []):
            if t["id"] == tid:
                return p, t
    return None, None


def find_project(data, pid):
    return next((p for p in data.get("projects", []) if p["id"] == pid), None)


def auto_log(p, t, date, note, who=""):
    e = {"id": new_id(), "date": date, "task": t["id"], "qty": 0, "pct": -1, "crew": "", "workers": 0,
         "machines": "", "notes": note, "auto": True}
    if who:
        e["by"] = who
    p.setdefault("log", []).append(e)
    return e


def unit_tasks(p, uid):
    return [t for t in p["tasks"] if t.get("unit") == uid]


def unit_current(p, uid):
    """Η εργασία που «τρέχει» στο θεμέλιο (σε εξέλιξη, αλλιώς η πρώτη που δεν ξεκίνησε)."""
    ts = unit_tasks(p, uid)
    prog = [t for t in ts if task_status(t) == "progress"]
    if prog:
        return prog[0]
    return next((t for t in ts if task_status(t) == "todo"), None)


def unit_next_after(p, t):
    ts = unit_tasks(p, t.get("unit"))
    i = ts.index(t) if t in ts else -1
    return next((x for x in ts[i + 1:] if task_status(x) == "todo"), None)


# ── 🧪 Ποιοτικοί έλεγχοι ως «πύλες»: η επόμενη εργασία δεν ξεκινά αν ο έλεγχος δεν περάσει
QC_TYPES = ["Φόρτιση πλάκας (Ev2)", "Κώνος άμμου (συμπύκνωση)", "Δοκίμια σκυροδέματος", "Έλεγχος οπλισμού (επίβλεψη)",
            "Τοπογραφικός έλεγχος", "Μέτρηση γείωσης", "Άλλος έλεγχος"]
QC_LABEL = {"pending": "🧪 Αναμονή αποτελέσματος", "pass": "✅ Πέρασε", "fail": "❌ Απέτυχε"}
QC_COLOR = {"pending": "#8e44ad", "pass": "#27ae60", "fail": "#e74c3c"}


def is_qc(t):
    return isinstance(t.get("qc"), dict) and bool(t["qc"].get("type"))


def qc_status(t):
    return (t.get("qc") or {}).get("status") or "pending" if is_qc(t) else ""


def qc_blocks(p, t):
    """Έλεγχοι (προκάτοχοι) που δεν έχουν περάσει → εμποδίζουν την έναρξη."""
    by = {x["id"]: x for x in p["tasks"]}
    return [by[i] for i in t.get("deps", []) or [] if i in by and is_qc(by[i]) and qc_status(by[i]) != "pass"]


def op_start(p, t, date=None, force=False, who=""):
    date = date or today_iso()
    if t.get("start") and not t.get("end"):
        return True, f"Η «{t['name']}» είναι ήδη σε εξέλιξη"
    qb = qc_blocks(p, t)
    if qb and not force:
        return False, "qc:" + " | ".join(f"{x['name']} ({QC_LABEL[qc_status(x)]})" for x in qb)
    pend = Calc(p).unfinished_deps(t)
    if pend and not force:
        return False, "deps:" + " | ".join(x["name"] for x in pend)
    t["start"] = date
    t["end"] = ""
    auto_log(p, t, date, "▶ Έναρξη", who)
    return True, f"▶ Ξεκίνησε: {t['name']}"


def op_finish(p, t, date=None, force=False, who=""):
    date = date or today_iso()
    if t.get("end"):
        return True, f"Η «{t['name']}» έχει ήδη ολοκληρωθεί"
    op = checklist_open(t)
    if op and not force:
        return False, "checklist:" + " | ".join(op)
    if not t.get("start") or (parse_date(t["start"]) and parse_date(t["start"]) > parse_date(date)):
        t["start"] = date
    t["end"] = date
    for x in parts_of(t):
        if not x.get("end"):
            x["start"] = x.get("start") or date
            x["end"] = date
    if is_qc(t) and qc_status(t) != "pass":       # από κινητό χωρίς μέτρηση: ο έλεγχος θεωρείται ότι πέρασε
        t["qc"].update({"status": "pass", "date": date})
        t["qc"].setdefault("history", []).append({"date": date, "status": "pass", "notes": "Ολοκλήρωση" +
                                                   (f" ({who})" if who else "")})
    auto_log(p, t, date, "✔ Ολοκλήρωση", who)
    return True, f"✔ Ολοκληρώθηκε: {t['name']}"


def op_next(p, uid, date=None, force=False, who=""):
    """➡ Επόμενο: κλείνει ό,τι τρέχει στο θεμέλιο και ξεκινά το επόμενο (ή ξεκινά το πρώτο)."""
    date = date or today_iso()
    cur = unit_current(p, uid)
    if not cur:
        return False, "Όλες οι εργασίες του θεμελίου έχουν ολοκληρωθεί 🎉"
    if task_status(cur) == "progress":
        ok, msg = op_finish(p, cur, date, force, who)
        if not ok:
            return ok, msg
        nxt = unit_next_after(p, cur)
        if nxt:
            op_start(p, nxt, date, True, who)
            return True, f"✔ {cur['name']}  →  ▶ {nxt['name']}"
        return True, f"✔ {cur['name']} – το θεμέλιο ολοκληρώθηκε 🎉"
    return op_start(p, cur, date, force, who)


def apply_op(data, op, who=""):
    """Εφαρμόζει μία ενέργεια (από κινητό / server). → (ok, μήνυμα)"""
    typ = op.get("type")
    date = op.get("date") or today_iso()
    force = bool(op.get("force"))
    if typ in ("start", "finish", "reopen", "unstart", "progress", "check", "log_add", "set"):
        p, t = find_task(data, op.get("task") or (op.get("entry") or {}).get("task"))
        if not t:
            return False, "Η εργασία δεν βρέθηκε (ίσως διαγράφηκε)"
        if typ == "start":
            return op_start(p, t, date, force, who)
        if typ == "finish":
            return op_finish(p, t, date, force, who)
        if typ == "set":          # αναίρεση από το κινητό: επαναφορά έναρξης/λήξης + σβήσιμο των αυτόματων εγγραφών
            ns, ne = op.get("start", ""), op.get("end", "")
            notes = set()
            if t.get("start") and not ns:
                notes.add("▶ Έναρξη")
            if t.get("end") and not ne:
                notes.add("✔ Ολοκλήρωση")
            if notes:
                p["log"] = [e for e in p.get("log", []) if not (e.get("auto") and e.get("task") == t["id"]
                                                                and e.get("notes") in notes and e.get("date") == date)]
            t["start"], t["end"] = ns, ne
            if "progress" in op:
                t["progress"] = int(op["progress"])
            return True, f"↶ Αναίρεση: {t['name']}"
        if typ == "reopen":
            t["end"] = ""
            return True, f"↶ Ξανά σε εξέλιξη: {t['name']}"
        if typ == "unstart":
            t["start"] = t["end"] = ""
            t["progress"] = 0
            return True, f"↶ Αναίρεση έναρξης: {t['name']}"
        if typ == "progress":
            t["progress"] = max(0, min(99, int(op.get("pct", 0))))
            return True, f"{t['name']}: {t['progress']}%"
        if typ == "check":
            i = int(op.get("index", -1))
            if 0 <= i < len(t.get("checklist", [])):
                t["checklist"][i]["done"] = bool(op.get("done"))
                return True, "✓"
            return False, "Λάθος σημείο ελέγχου"
        if typ == "log_add":
            e = dict(op.get("entry") or {})
            e.setdefault("id", new_id())
            e["task"] = t["id"]
            e["date"] = e.get("date") or date
            if who:
                e["by"] = who
            if any(x.get("id") == e["id"] for x in p.get("log", [])):
                return True, "υπάρχει ήδη"
            p.setdefault("log", []).append(e)
            if not t.get("start") or parse_date(t["start"]) > parse_date(e["date"]):
                t["start"] = e["date"]
            if e.get("pct") not in (None, "", -1):
                t["progress"] = max(int(t.get("progress", 0) or 0), int(e["pct"]))
            if op.get("done"):
                ok, msg = op_finish(p, t, e["date"], force, who)
                if not ok:
                    return True, "Γράφτηκε – αλλά δεν κλείνει: " + msg
            return True, "📓 Γράφτηκε στο ημερολόγιο"
    if typ == "next":
        p = find_project(data, op.get("project"))
        if not p:
            return False, "Το έργο δεν βρέθηκε"
        return op_next(p, op.get("unit"), date, force, who)
    if typ == "log_del":
        for p in data.get("projects", []):
            for e in list(p.get("log", [])):
                if e.get("id") == op.get("id"):
                    p["log"].remove(e)
                    return True, "Διαγράφηκε"
        return True, "δεν υπήρχε"
    if typ == "stop_add":
        p = find_project(data, op.get("project"))
        if not p:
            return False, "Το έργο δεν βρέθηκε"
        if not any(s.get("date") == date for s in p.setdefault("stop_days", [])):
            p["stop_days"].append({"date": date, "reason": op.get("reason") or "Διακοπή"})
        return True, f"⛔ Ημέρα διακοπής {fmt_date(date)}"
    if typ == "stop_del":
        p = find_project(data, op.get("project"))
        if p:
            p["stop_days"] = [s for s in p.get("stop_days", []) if s.get("date") != date]
        return True, "Αφαιρέθηκε"
    return False, f"Άγνωστη ενέργεια: {typ}"


def build_view(data, pid=None):
    """Έτοιμη «εικόνα» για το κινητό: ό,τι χρειάζεται για να σχεδιάσει τις οθόνες, χωρίς υπολογισμούς."""
    projects = data.get("projects", [])
    p = find_project(data, pid) if pid else None
    p = p or (projects[0] if projects else None)
    out = {"app": APP_NAME, "version": APP_VERSION, "today": today_iso(),
           "projects": [{"id": x["id"], "name": x["name"]} for x in projects], "project": None}
    if not p:
        return out
    c = Calc(p)
    k = c.status_counts(p["tasks"])
    sc = c.schedule(p["tasks"])
    td = today_iso()
    units = []
    for u in p["units"]:
        ts = unit_tasks(p, u["id"])
        if not ts:
            continue
        cur = unit_current(p, u["id"])
        tl = []
        for t in ts:
            tl.append({"id": t["id"], "name": t["name"], "status": task_status(t), "progress": c.progress(t),
                       "weight": wgt(t), "start": t.get("start", ""), "end": t.get("end", ""),
                       "days": c.days(t), "plan_start": t.get("plan_start", ""), "plan_end": t.get("plan_end", ""),
                       "plan_days": c.plan_days(t), "uom": t.get("uom", ""),
                       "parts": [{"id": x["id"], "path": path_str(x), "status": task_status(x), "progress": int(part_pct(x)),
                                  "start": x.get("start", ""), "end": x.get("end", "")} for x in parts_of(t)],
                       "qty_total": float(t.get("qty_total") or 0), "qty_done": c.qty_done(t),
                       "checklist": t.get("checklist", []),
                       "deps_open": [x["name"] for x in c.unfinished_deps(t)],
                       "photos": [ph.get("file") for ph in t.get("photos", [])],
                       "late": bool(c.plan_days(t) and c.days(t) > c.plan_days(t))})
        units.append({"id": u["id"], "name": u["name"], "pct": round(c.overall(ts), 1),
                      "done": all(task_status(t) == "done" for t in ts),
                      "current": cur["id"] if cur else "", "tasks": tl})
    recent = sorted(p.get("log", []), key=lambda e: e.get("date", ""), reverse=True)
    crews = []
    machines = []
    for e in recent[:200]:
        if e.get("crew") and e["crew"] not in crews:
            crews.append(e["crew"])
        for m in (e.get("machines") or "").split(","):
            m = m.strip()
            if m and m not in machines:
                machines.append(m)
    today_log = [{"id": e["id"], "task": c.by_id[e["task"]]["name"] if e.get("task") in c.by_id else "",
                  "unit": c.unit_of(c.by_id[e["task"]]) if e.get("task") in c.by_id else "",
                  "notes": e.get("notes", ""), "qty": e.get("qty") or 0, "auto": bool(e.get("auto"))}
                 for e in recent if e.get("date") == td]
    out["project"] = {
        "id": p["id"], "name": p["name"], "location": p.get("location", ""),
        "pct": round(c.overall(p["tasks"]), 1), "counts": k, "total": len(p["tasks"]),
        "schedule": ({"planned": round(sc["planned"] or 0, 1), "actual": round(sc["actual"], 1),
                      "delay": sc["delay"], "spi": round(sc["spi"], 2) if sc["spi"] else None} if sc else None),
        "stop_today": any(s.get("date") == td for s in p.get("stop_days", [])),
        "weather_today": p.get("weather", {}).get(td),
        "units": units, "today_log": today_log, "crews": crews[:12], "machines": machines[:12],
    }
    return out


# ════════════════════════════════════════════════════════════════════
#  6d. SERVER (πλακέτα Raspberry Pi / Luckfox ή ο ίδιος ο υπολογιστής) – μόνο Python stdlib
# ════════════════════════════════════════════════════════════════════
def local_ips():
    ips = []
    try:
        out = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3).stdout.split()
        ips += [x for x in out if "." in x]
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for x in socket.gethostbyname_ex(socket.gethostname())[2]:
            ips.append(x)
    except Exception:
        pass
    seen = []
    for x in ips:
        if x not in seen and not x.startswith("127.") and not x.startswith("169.254."):
            seen.append(x)
    return seen


def tailscale_urls(port):
    out = []
    try:
        r = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=3)
        for ip in r.stdout.split():
            out.append(f"http://{ip}:{port}")
        r = subprocess.run(["tailscale", "status", "--peers=false", "--json"], capture_output=True, text=True, timeout=3)
        dn = (json.loads(r.stdout).get("Self") or {}).get("DNSName", "").rstrip(".")
        if dn:
            out.append(f"http://{dn}:{port}")
    except Exception:
        pass
    return out


class SiteServer:
    """HTTP API για κινητά και υπολογιστές.
    run(fn): εκτελεί fn() με ασφάλεια (κλείδωμα στην πλακέτα · στο κύριο νήμα στο PC)."""

    def __init__(self, store, port=SERVER_PORT, pin="", run=None, on_change=None, files_dir=None):
        self.store = store
        self.port = int(port)
        self.pin = pin or ""
        self.lock = threading.RLock()
        self.run = run or self._run_locked
        self.on_change = on_change
        self.rev = 0
        self.ops_done = []
        self.httpd = None
        self.started = time.time()

    def _run_locked(self, fn, write=False):
        with self.lock:
            return fn()

    # ── δεδομένα ──
    def changed(self):
        self.rev += 1
        self.store.save()
        if self.on_change:
            self.on_change()

    def do_sync(self, client):
        def fn():
            merged = merge(self.store.data, client)
            before = json.dumps(self.store.data, sort_keys=True, default=str)
            self.store.data = merged
            migrate_library(merged.get("library", []))
            for p in merged.get("projects", []):
                migrate_project(p)
            if json.dumps(merged, sort_keys=True, default=str) != before:
                self.store.snapshot = copy.deepcopy(merged)
                self.rev += 1
                self.store.save(stamp_changes=False)
                if self.on_change:
                    self.on_change()
            return {"ok": True, "rev": self.rev, "data": self.store.data}
        return self.run(fn, True)

    def do_ops(self, ops, who):
        def fn():
            res = []
            changed = False
            for op in ops:
                oid = op.get("id")
                if oid and oid in self.ops_done:
                    res.append({"id": oid, "ok": True, "msg": "ήδη εφαρμόστηκε"})
                    continue
                try:
                    ok, msg = apply_op(self.store.data, op, who)
                except Exception as ex:
                    ok, msg = False, f"σφάλμα: {ex}"
                res.append({"id": oid, "ok": ok, "msg": msg})
                if ok:
                    changed = True
                    if oid:
                        self.ops_done.append(oid)
            self.ops_done = self.ops_done[-3000:]
            if changed:
                self.changed()
            return {"ok": True, "rev": self.rev, "results": res}
        return self.run(fn, True)

    def do_photo(self, pid, tid, body, caption, date):
        def fn():
            p, t = find_task(self.store.data, tid)
            if not t:
                return {"ok": False, "msg": "Η εργασία δεν βρέθηκε"}
            name = new_id() + ".jpg"
            d = self.store.photo_dir(p["id"])
            with open(os.path.join(d, name), "wb") as f:
                f.write(body)
            t.setdefault("photos", []).append({"file": f"photos/{p['id']}/{name}", "date": date or today_iso(),
                                               "caption": caption or ""})
            self.changed()
            return {"ok": True, "file": f"photos/{p['id']}/{name}"}
        return self.run(fn, True)

    def status(self):
        urls = [{"url": f"http://{ip}:{self.port}", "kind": "local"} for ip in local_ips()]
        urls.append({"url": f"http://{socket.gethostname()}.local:{self.port}", "kind": "mdns"})
        urls += [{"url": u, "kind": "tailscale"} for u in tailscale_urls(self.port)]
        d = self.store.data
        return {"app": APP_NAME, "version": APP_VERSION, "rev": self.rev, "host": socket.gethostname(),
                "pin": bool(self.pin), "projects": len(d.get("projects", [])), "urls": urls,
                "uptime": int(time.time() - self.started), "time": dt.datetime.now().isoformat(timespec="seconds")}

    # ── HTTP ──
    def serve(self, background=False):
        from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
        srv = self

        class H(BaseHTTPRequestHandler):
            server_version = f"{APP_NAME}/{APP_VERSION}"

            def log_message(self, *a):
                pass

            def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
                if isinstance(body, (dict, list)):
                    body = json.dumps(body, ensure_ascii=False, default=str).encode("utf-8")
                elif isinstance(body, str):
                    body = body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Headers", "*")
                self.send_header("Cache-Control", "no-store")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            def _q(self):
                u = urllib.parse.urlparse(self.path)
                return u.path, {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}

            def _auth(self, q):
                if not srv.pin:
                    return True
                given = self.headers.get("X-PIN") or q.get("pin") or ""
                ck = self.headers.get("Cookie") or ""
                if f"slpin={srv.pin}" in ck:
                    return True
                return given == srv.pin

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(n) if n > 0 else b""

            def _json(self):
                try:
                    return json.loads(self._body().decode("utf-8") or "{}")
                except Exception:
                    return None

            def do_OPTIONS(self):
                self._send(204, b"")

            def do_HEAD(self):
                self.do_GET()

            def do_GET(self):
                path, q = self._q()
                if path == "/api/status":
                    return self._send(200, srv.status())
                if path in ("/", "/index.html"):
                    if not self._auth(q):
                        return self._send(200, web_login_page(), "text/html; charset=utf-8")
                    ck = {"Set-Cookie": f"slpin={q['pin']}; Path=/; Max-Age=31536000"} if q.get("pin") else None
                    return self._send(200, srv.run(lambda: web_page(srv, q.get("project"))),
                                      "text/html; charset=utf-8", ck)
                if not self._auth(q):
                    return self._send(401, {"ok": False, "msg": "Λάθος PIN"})
                if path == "/api/data":
                    return self._send(200, srv.run(lambda: {"ok": True, "rev": srv.rev, "data": srv.store.data}))
                if path == "/api/view":
                    return self._send(200, srv.run(lambda: dict(build_view(srv.store.data, q.get("project")),
                                                                rev=srv.rev)))
                if path == "/api/photos":
                    base = os.path.join(srv.store.dir, "photos")
                    files = []
                    for root, _d, fs in os.walk(base):
                        for f in fs:
                            full = os.path.join(root, f)
                            files.append(os.path.relpath(full, srv.store.dir).replace("\\", "/"))
                    return self._send(200, {"ok": True, "files": files})
                if path.startswith("/files/"):
                    rel = urllib.parse.unquote(path[len("/files/"):])
                    if not rel.startswith("photos/") or ".." in rel:
                        return self._send(403, {"ok": False})
                    full = os.path.join(srv.store.dir, rel)
                    if not os.path.isfile(full):
                        return self._send(404, {"ok": False})
                    with open(full, "rb") as f:
                        data = f.read()
                    ct = "image/png" if full.lower().endswith(".png") else "image/jpeg"
                    return self._send(200, data, ct, {"Cache-Control": "max-age=86400"})
                return self._send(404, {"ok": False, "msg": "not found"})

            def do_POST(self):
                path, q = self._q()
                if not self._auth(q):
                    return self._send(401, {"ok": False, "msg": "Λάθος PIN"})
                who = self.headers.get("X-Device") or self.client_address[0]
                try:
                    if path == "/api/sync":
                        j = self._json()
                        if not j or "data" not in j:
                            return self._send(400, {"ok": False, "msg": "χωρίς δεδομένα"})
                        return self._send(200, srv.do_sync(j["data"]))
                    if path == "/api/ops":
                        j = self._json() or {}
                        return self._send(200, srv.do_ops(j.get("ops", []), who))
                    if path == "/api/photo":
                        body = self._body()
                        if not body:
                            return self._send(400, {"ok": False, "msg": "κενή φωτογραφία"})
                        return self._send(200, srv.do_photo(q.get("project"), q.get("task"), body,
                                                            q.get("caption", ""), q.get("date", "")))
                    if path == "/api/file":
                        rel = q.get("path", "")
                        if not rel.startswith("photos/") or ".." in rel:
                            return self._send(403, {"ok": False})
                        full = os.path.join(srv.store.dir, rel)
                        os.makedirs(os.path.dirname(full), exist_ok=True)
                        with open(full, "wb") as f:
                            f.write(self._body())
                        return self._send(200, {"ok": True})
                except RuntimeError as ex:      # π.χ. το PC έχει ανοιχτό παράθυρο → ξαναδοκίμασε
                    return self._send(503, {"ok": False, "msg": str(ex), "retry": True})
                return self._send(404, {"ok": False, "msg": "not found"})

        class TS(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.httpd = TS(("0.0.0.0", self.port), H)
        if background:
            threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        else:
            self.httpd.serve_forever()

    def stop(self):
        if self.httpd:
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
            self.httpd = None


def _h(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def web_login_page():
    return f"""<!doctype html><html lang="el"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{APP_NAME}</title>
<style>body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;background:#0f1a2b;color:#fff;display:flex;
min-height:100vh;align-items:center;justify-content:center;margin:0}}form{{background:#1e3a5f;padding:28px;border-radius:16px;
text-align:center}}input{{font-size:22px;padding:10px;border-radius:10px;border:0;width:160px;text-align:center}}
button{{font-size:18px;margin-top:14px;padding:10px 24px;border:0;border-radius:10px;background:#27ae60;color:#fff}}</style>
</head><body><form><h2>🏗 {APP_NAME}</h2><p>PIN</p><input name="pin" type="password" inputmode="numeric" autofocus>
<br><button>Είσοδος</button></form></body></html>"""


def web_page(srv, pid=None):
    v = build_view(srv.store.data, pid)
    p = v.get("project")
    st = srv.status()
    apk = f"https://github.com/{GITHUB_REPO}/releases/latest"
    if not p:
        body = "<p>Δεν υπάρχει ακόμα έργο. Φτιάξτε το από το πρόγραμμα του υπολογιστή (SiteLeader) ή το κινητό.</p>"
    else:
        sc = p.get("schedule")
        light = ("🟢 Εντός προγράμματος" if not sc or not sc.get("delay") else f"🔴 Καθυστέρηση {sc['delay']} ημ.")
        tiles = []
        for u in p["units"]:
            cur = next((t for t in u["tasks"] if t["id"] == u["current"]), None)
            col = "#27ae60" if u["done"] else ("#f39c12" if u["pct"] > 0 else "#7f8c8d")
            curtxt = "✔ Ολοκληρώθηκε" if u["done"] else (
                f"{'▶' if cur and cur['status'] == 'progress' else '○'} {_h(cur['name'])}" if cur else "")
            tiles.append(f"""<div class="tile" style="border-top:6px solid {col}"><b>{_h(u['name'])}</b>
<div class="big">{u['pct']:.0f}%</div><div class="bar"><i style="width:{u['pct']}%;background:{col}"></i></div>
<small>{curtxt}</small></div>""")
        opts = "".join(f'<option value="{x["id"]}"{" selected" if x["id"] == p["id"] else ""}>{_h(x["name"])}</option>'
                       for x in v["projects"])
        body = f"""<select onchange="location='?project='+this.value">{opts}</select>
<div class="head"><div class="pct">{p['pct']:.1f}%</div><div>{light}<br><small>✔ {p['counts']['done']} · ◐ {p['counts']['progress']}
 · ○ {p['counts']['todo']} εργασίες</small></div></div>
<div class="bar big"><i style="width:{p['pct']}%"></i></div><div class="grid">{''.join(tiles)}</div>"""
    urls = "".join(f"<li>{_h(u['url'])}</li>" for u in st["urls"])
    return f"""<!doctype html><html lang="el"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="60">
<title>{APP_NAME}</title><style>
body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;background:#f3f5f9;margin:0;color:#14202e}}
header{{background:#1e3a5f;color:#fff;padding:14px 18px;font-size:20px}} main{{padding:14px;max-width:1100px;margin:auto}}
select{{font-size:16px;padding:8px;border-radius:8px;width:100%;margin-bottom:12px}}
.head{{display:flex;gap:18px;align-items:center}} .pct{{font-size:44px;font-weight:800;color:#1e3a5f}}
.bar{{height:10px;background:#e3e6ea;border-radius:6px;overflow:hidden;margin:6px 0}} .bar.big{{height:16px}}
.bar i{{display:block;height:100%;background:#27ae60}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:14px}}
.tile{{background:#fff;border-radius:12px;padding:10px;box-shadow:0 1px 3px #0002}} .tile .big{{font-size:26px;font-weight:700}}
footer{{color:#667;font-size:13px;padding:16px;text-align:center}} a.btn{{display:inline-block;background:#2e86de;color:#fff;
padding:10px 16px;border-radius:10px;text-decoration:none;margin:8px 0}}</style></head><body>
<header>🏗 {APP_NAME} <small style="opacity:.7">v{APP_VERSION} · {_h(st['host'])}</small></header><main>{body}
<p><a class="btn" href="{apk}">📱 Εφαρμογή Android (APK)</a></p>
<details><summary>Διευθύνσεις του server</summary><ul>{urls}</ul></details></main>
<footer>{CREDIT} · {TEAM}</footer></body></html>"""


# ════════════════════════════════════════════════════════════════════
#  6e. ΓΡΑΜΜΗ ΕΝΤΟΛΩΝ (πλακέτα): --server --data /var/lib/siteleader --port 8766
# ════════════════════════════════════════════════════════════════════
def server_cfg_path(data_dir):
    return os.path.join(data_dir, "server.json")


def load_server_cfg(data_dir):
    try:
        with open(server_cfg_path(data_dir), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_server_cfg(data_dir, cfg):
    os.makedirs(data_dir, exist_ok=True)
    with open(server_cfg_path(data_dir), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)


CLI_HELP = f"""{APP_NAME} v{APP_VERSION} – {CREDIT} · {TEAM}
  (χωρίς παραμέτρους)              ανοίγει την εφαρμογή (Windows / γραφικό περιβάλλον)
  --server [--data DIR] [--port N]  server χωρίς οθόνη (Raspberry Pi / Luckfox) – μόνο Python 3
  --status [--data DIR]             σύνοψη δεδομένων
  --set-pin [ΑΡΙΘΜΟΣ] [--data DIR]  PIN για κινητά/web (κενό = χωρίς PIN)
  --version                         έκδοση
"""


def cli_main(argv):
    def opt(name, default=None):
        if name in argv:
            i = argv.index(name)
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                return argv[i + 1]
            return ""
        return default

    data_dir = opt("--data") or ("/var/lib/siteleader" if os.name != "nt" and os.path.isdir("/var/lib/siteleader")
                                 else local_dir())
    os.makedirs(data_dir, exist_ok=True)
    if "--version" in argv:
        print(APP_VERSION)
        return 0
    if "--help-cli" in argv or "--help" in argv:
        print(CLI_HELP)
        return 0
    if "--set-pin" in argv:
        cfg = load_server_cfg(data_dir)
        cfg["pin"] = (opt("--set-pin") or "").strip()
        save_server_cfg(data_dir, cfg)
        print("✔ PIN: " + ("ορίστηκε" if cfg["pin"] else "χωρίς PIN"))
        return 0
    store = Store(data_dir, create_default=False)
    if "--status" in argv:
        print(f"{APP_NAME} v{APP_VERSION} · δεδομένα: {store.file} · βάσεις έργων: {store.pdir}")
        for p in store.projects:
            c = Calc(p)
            print(f"  ✔ {p['name']}: {c.overall(p['tasks']):.1f}% · {len(p['tasks'])} εργασίες · "
                  f"{len(p['units'])} θεμέλια · {len(p.get('log', []))} εγγραφές")
        if not store.projects:
            print("  (κανένα έργο ακόμα – συνδέστε το SiteLeader του υπολογιστή ή το κινητό)")
        return 0
    port = int(opt("--port") or load_server_cfg(data_dir).get("port") or SERVER_PORT)
    pin = load_server_cfg(data_dir).get("pin", "")
    srv = SiteServer(store, port, pin)
    print(f"▶ {APP_NAME} v{APP_VERSION} server · http://0.0.0.0:{port} · δεδομένα {data_dir} · "
          f"PIN {'ναι' if pin else 'όχι'}", flush=True)
    srv.serve()
    return 0


SERVER_MODE = any(a in sys.argv for a in ("--server", "--status", "--set-pin", "--help-cli", "--version", "--headless"))
if SERVER_MODE and __name__ == "__main__":
    if "--headless" in sys.argv and "--server" not in sys.argv:
        sys.argv.append("--server")
    sys.exit(cli_main(sys.argv))


bootstrap()

# ════════════════════════════════════════════════════════════════════
#  2. IMPORTS
# ════════════════════════════════════════════════════════════════════
from PyQt6.QtCore import Qt, QDate, QTimer, QSize, QObject, pyqtSignal, QUrl
from PyQt6.QtGui import QAction, QColor, QFont, QBrush, QPixmap, QIcon, QKeySequence, QCursor, QDesktopServices
from PyQt6.QtWidgets import QStyledItemDelegate
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout, QSizePolicy,
    QTreeWidget, QTreeWidgetItem, QTreeWidgetItemIterator,
    QLabel, QPushButton, QToolButton, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QTabWidget, QDialog, QDialogButtonBox, QLineEdit, QSpinBox, QDoubleSpinBox,
    QCheckBox, QDateEdit, QSlider, QPlainTextEdit, QProgressBar, QMessageBox, QFileDialog, QMenu,
    QInputDialog, QToolBar, QStatusBar, QTextBrowser, QFrame, QListWidget, QListWidgetItem,
    QListView, QScrollArea, QGroupBox,
)

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.dates as mdates

# ════════════════════════════════════════════════════════════════════
#  2a. ΓΛΩΣΣΑ (i18n) – ελληνικά / English / Română / Deutsch / Français / Español / Italiano
#  Τα κείμενα γράφονται στα ελληνικά μέσα στον κώδικα· εδώ μεταφράζονται τη στιγμή που μπαίνουν
#  σε ετικέτες, κουμπιά, μενού, πίνακες, μηνύματα κ.λπ. Ακριβές ταίριασμα ή πρότυπο με {0},{1}…
#  (ποτέ αντικατάσταση μέσα σε δεδομένα του χρήστη).
# ════════════════════════════════════════════════════════════════════
import re as _re
from PyQt6.QtWidgets import QMenuBar, QAbstractButton, QRadioButton

LANGS = [("el", "Ελληνικά"), ("en", "English"), ("ro", "Română"), ("de", "Deutsch"),
         ("fr", "Français"), ("es", "Español"), ("it", "Italiano")]
_LANG_IDX = {k: i for i, (k, _) in enumerate(LANGS)}


def _ui_lang():
    try:
        lg = str(load_config().get("lang", "el") or "el")
    except Exception:
        lg = "el"
    return lg if lg in _LANG_IDX else "el"


LANG = _ui_lang()
_GREEK = _re.compile("[Ͱ-Ͽἀ-῿]")
_PH = _re.compile(r"\{\d+\}|%[sd]")
_TR = None          # ακριβή: ελληνικό → μετάφραση
_TR_TPL = []        # (κλειδί, regex, μετάφραση, σειρά %s)
_TR_FRAG = []       # κομμάτια μηνυμάτων που κολλάνε με άλλα (π.χ. «\n\nΣυνέχεια;»)
_TR_CACHE = {}
_LEAD = _re.compile(r"^\s*(?:·|,|→)\s*")
_BULLET = _re.compile(r"^(\s*(?:•|⏳|⚠|🔗|📂|✔|◐|○|▶)\s+)(.+?)(\s*)$", _re.S)


def _tr_build():
    global _TR, _TR_TPL, _TR_FRAG
    col = _LANG_IDX[LANG]
    exact, tpl, frag = {}, [], []
    items = []
    for row in _I18N_ROWS:
        src, kind = row[0], row[1]
        out = row[1 + col] if len(row) > 1 + col and row[1 + col] else row[2]   # κενό → English
        if not out or out == src:
            continue
        items.append((src, kind, out))
        s2, o2 = _LEAD.sub("", src).strip(), _LEAD.sub("", out).strip()     # «  ·  Χ» → και «Χ» σκέτο
        if s2 != src and s2 and _GREEK.search(s2):
            items.append((s2, "", o2))
    for src, kind, out in items:
        if not _PH.search(src):
            exact[src.replace("{{", "{").replace("}}", "}")] = out.replace("{{", "{").replace("}}", "}")
        else:
            parts = _PH.split(src)
            phs = _PH.findall(src)
            if not any(_GREEK.search(p) for p in parts):
                continue
            rx, seen, q = "", set(), 0
            for i, p in enumerate(parts):
                rx += _re.escape(p.replace("{{", "{").replace("}}", "}"))
                if i < len(phs):
                    ph = phs[i]
                    if ph.startswith("{"):
                        n = "p" + ph[1:-1]
                        rx += f"(?P={n})" if n in seen else f"(?P<{n}>.*?)"
                        seen.add(n)
                    else:
                        rx += f"(?P<q{q}>.*?)"; q += 1
            key = max((p for p in parts if _GREEK.search(p)), key=len)
            try:
                tpl.append((key, _re.compile(rx + r"\Z", _re.S), out, len("".join(parts))))
            except _re.error:
                pass
        if kind == "f" and not _PH.search(src):
            frag.append((src, out))
    tpl.sort(key=lambda x: -x[3])
    frag.sort(key=lambda x: -len(x[0]))
    _TR, _TR_TPL, _TR_FRAG = exact, tpl, frag


def _tr_fill(out, m):
    q = [0]

    def grp(name):
        v = m.group(name)
        return _TR.get(v, v) if v else v           # μόνο αν η τιμή είναι κι αυτή κείμενο της εφαρμογής

    def rep2(mm):
        t = mm.group(0)
        if t.startswith("{"):
            try:
                return grp("p" + t[1:-1])
            except (IndexError, _re.error):
                return t
        try:
            v = grp("q%d" % q[0])
        except (IndexError, _re.error):
            v = t
        q[0] += 1
        return v
    return _PH.sub(rep2, out).replace("{{", "{").replace("}}", "}")


_SEG_SEP = _re.compile(r"(\s*·\s*|<br\s*/?>|\n)")
_TAGWRAP = _re.compile(r"^((?:\s*<[a-z][^>]*>)+)(.*?)((?:</[a-z]+>\s*)+)$", _re.S)


def _tr_one(s, allow_sep=False):
    r = _TR.get(s)
    if r is not None:
        return r
    st = s.strip()
    if st != s and st in _TR:
        return s[:len(s) - len(s.lstrip())] + _TR[st] + s[len(s.rstrip()):]
    for key, rx, out, _n in _TR_TPL:
        if key in s:
            m = rx.match(s)
            if m and (allow_sep or not any(v and _SEG_SEP.search(v) for v in m.groupdict().values())):
                return _tr_fill(out, m)
    m = _BULLET.match(s)
    if m and m.group(2) in _TR:
        return m.group(1) + _TR[m.group(2)] + m.group(3)
    m = _TAGWRAP.match(s)
    if m and _GREEK.search(m.group(2)):
        inner = _tr_one(m.group(2))
        if inner is not None:
            return m.group(1) + inner + m.group(3)
    return None


def _tr_lookup(s):
    r = _TR.get(s)
    if r is not None:
        return r
    if "\t" in s:                                   # «Αναίρεση\tCtrl+Z»
        a, b = s.split("\t", 1)
        return tr(a) + "\t" + b
    r = _tr_one(s)
    if r is not None:
        return r
    parts = _SEG_SEP.split(s)                       # σύνθετο κείμενο: «Α  ·  Β<br>Γ» → κάθε κομμάτι χωριστά
    if len(parts) > 1:
        done = False
        for i in range(0, len(parts), 2):
            if parts[i] and _GREEK.search(parts[i]):
                r = _tr_one(parts[i])
                if r is not None:
                    parts[i], done = r, True
        if done:
            return "".join(parts)
    else:
        for key, rx, out, _n in _TR_TPL:
            if key in s:
                m = rx.match(s)
                if m:
                    return _tr_fill(out, m)
    o = s
    for f, t in _TR_FRAG:
        if f in o:
            o = o.replace(f, t)
    return o


def tr(s):
    """Μετάφραση ενός κειμένου του περιβάλλοντος στη γλώσσα της εφαρμογής (ελληνικά = όπως είναι)."""
    if LANG == "el" or not isinstance(s, str) or not s or not _GREEK.search(s):
        return s
    r = _TR_CACHE.get(s)
    if r is None:
        if _TR is None:
            _tr_build()
        r = _tr_lookup(s)
        if len(_TR_CACHE) < 50000:
            _TR_CACHE[s] = r
    return r


_STD_BTN = {"el": ("Ναι", "Όχι", "OK", "Άκυρο"), "en": ("Yes", "No", "OK", "Cancel"),
            "ro": ("Da", "Nu", "OK", "Anulare"), "de": ("Ja", "Nein", "OK", "Abbrechen"),
            "fr": ("Oui", "Non", "OK", "Annuler"), "es": ("Sí", "No", "Aceptar", "Cancelar"),
            "it": ("Sì", "No", "OK", "Annulla")}


def _mb_btn_texts(mb):
    y, n, o, c = _STD_BTN.get(LANG, _STD_BTN["el"])
    SB = QMessageBox.StandardButton
    for sb, t in ((SB.Yes, y), (SB.No, n), (SB.Ok, o), (SB.Cancel, c)):
        b = mb.button(sb)
        if b is not None:
            b.setText(t)


def _i18n_install():
    """Μεταφράζει αυτόματα ό,τι κείμενο μπαίνει στα γραφικά στοιχεία (μόνο όταν η γλώσσα δεν είναι ελληνικά)."""
    def ta(x):
        if isinstance(x, str):
            return tr(x)
        if isinstance(x, (list, tuple)) and x and all(isinstance(y, str) for y in x):
            return type(x)(tr(y) for y in x)
        return x

    def wrap(cls, name, idx=None, kws=(), guard=None):
        orig = getattr(cls, name, None)
        if orig is None:
            return

        def f(self, *a, **k):
            if guard is None or guard(self):
                a = tuple(ta(x) if (idx is None or i in idx) else x for i, x in enumerate(a))
                for kk in kws:
                    if kk in k:
                        k[kk] = ta(k[kk])
            return orig(self, *a, **k)
        f.__name__ = name
        setattr(cls, name, f)

    def wrap_static(cls, name, idx, kws=()):
        orig = getattr(cls, name, None)
        if orig is None:
            return

        def f(*a, **k):
            a = tuple(ta(x) if i in idx else x for i, x in enumerate(a))
            for kk in kws:
                if kk in k:
                    k[kk] = ta(k[kk])
            return orig(*a, **k)
        setattr(cls, name, staticmethod(f))

    # κατασκευαστές
    for C in (QLabel, QPushButton, QCheckBox, QRadioButton, QGroupBox, QAction, QMenu, QToolBar,
              QTreeWidgetItem, QListWidgetItem, QTableWidgetItem):
        wrap(C, "__init__")
    # μέθοδοι
    for C, names in ((QWidget, ("setToolTip", "setWindowTitle", "setStatusTip")),
                     (QLabel, ("setText",)), (QAbstractButton, ("setText",)),
                     (QAction, ("setText", "setToolTip", "setStatusTip", "setIconText")),
                     (QGroupBox, ("setTitle",)), (QLineEdit, ("setPlaceholderText",)),
                     (QPlainTextEdit, ("setPlaceholderText",)),
                     (QMenu, ("addMenu", "addAction", "addSection", "setTitle")),
                     (QMenuBar, ("addMenu", "addAction")), (QToolBar, ("addAction",)),
                     (QTabWidget, ("addTab", "insertTab", "setTabText", "setTabToolTip")),
                     (QTreeWidget, ("setHeaderLabels", "setHeaderLabel")),
                     (QTableWidget, ("setHorizontalHeaderLabels", "setVerticalHeaderLabels")),
                     (QTreeWidgetItem, ("setText", "setToolTip")),
                     (QTableWidgetItem, ("setText", "setToolTip")), (QListWidgetItem, ("setText", "setToolTip")),
                     (QListWidget, ("addItem", "addItems", "insertItem")),
                     (QStatusBar, ("showMessage",)), (QProgressBar, ("setFormat",)),
                     (QFormLayout, ("addRow", "insertRow")), (QDialogButtonBox, ("addButton",)),
                     (QTextBrowser, ("setHtml",)), (QMessageBox, ("setText", "setInformativeText"))):
        for n in names:
            wrap(C, n)
    not_editable = lambda cb: not cb.isEditable()
    for n in ("addItem", "addItems", "insertItem", "setItemText", "setPlaceholderText"):
        wrap(QComboBox, n, guard=not_editable)
    wrap(QMessageBox, "__init__")
    wrap_static(QMessageBox, "about", (1, 2))
    for n in ("getText", "getInt", "getDouble", "getItem", "getMultiLineText"):
        wrap_static(QInputDialog, n, (1, 2))
    for n in ("getOpenFileName", "getSaveFileName", "getOpenFileNames", "getExistingDirectory"):
        wrap_static(QFileDialog, n, (1, 3), ("caption", "filter"))
    try:
        from matplotlib.axes import Axes as _Ax
        for n in ("set_title", "set_xlabel", "set_ylabel"):
            wrap(_Ax, n, idx={0})
    except Exception:
        pass


def _mb_static(icon, dflt):
    def f(parent, title, text, buttons=None, defaultButton=None):
        mb = QMessageBox(parent)
        mb.setIcon(icon)
        mb.setWindowTitle(tr(title))
        mb.setText(tr(text))
        mb.setStandardButtons(buttons if buttons is not None else dflt)
        if defaultButton is not None and defaultButton != QMessageBox.StandardButton.NoButton:
            mb.setDefaultButton(defaultButton)
        _mb_btn_texts(mb)
        r = mb.exec()
        try:
            return QMessageBox.StandardButton(r)
        except Exception:
            return r
    return staticmethod(f)


QMessageBox.information = _mb_static(QMessageBox.Icon.Information, QMessageBox.StandardButton.Ok)
QMessageBox.warning = _mb_static(QMessageBox.Icon.Warning, QMessageBox.StandardButton.Ok)
QMessageBox.critical = _mb_static(QMessageBox.Icon.Critical, QMessageBox.StandardButton.Ok)
QMessageBox.question = _mb_static(QMessageBox.Icon.Question,
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
if LANG != "el":
    _i18n_install()

# ════════════════════════════════════════════════════════════════════
#  2b. ΘΕΜΑ (σκούρο / φωτεινό) – όλα τα χρώματα της εφαρμογής από εδώ
# ════════════════════════════════════════════════════════════════════
THEMES = {
    "light": dict(dark=False, bg="#eef1f5", surface="#ffffff", surface2="#f4f6f9", input="#ffffff", border="#d5dde8",
                  border2="#c3cdd9", text="#14202e", muted="#5d6d7e", faint="#8a96a3", primary="#2e86de",
                  primary_h="#1b6fc2", sel="#2e86de", sel_text="#ffffff", header="#1e3a5f", header2="#2c4f7c",
                  header_text="#ffffff", header_muted="#d6e2f0", guide_bg="#fff8e1", guide_border="#f1c40f",
                  guide_text="#3d2f00", done_bg="#eafaf1", prog_bg="#fff5e6", todo_bg="#f4f6f8", stop_bg="#fdecea",
                  track="#e3e6ea", tab="#e3e8ef", tab_sel="#ffffff", alt="#f7f9fb", grid="#e3e8ef",
                  tooltip_bg="#fffbe6", disabled="#9aa5b1", btn="#e9edf2", btn_h="#dce3eb", chart_bg="#ffffff",
                  wait="#7f8c8d"),
    "dark": dict(dark=True, bg="#11151c", surface="#1a2029", surface2="#222a35", input="#1d242e", border="#2d3744",
                 border2="#3c4858", text="#e8edf4", muted="#a6b1c0", faint="#7d8897", primary="#3b8ef3",
                 primary_h="#5aa2f6", sel="#2f6fbf", sel_text="#ffffff", header="#1d3557", header2="#2b4a77",
                 header_text="#ffffff", header_muted="#c9d6e6", guide_bg="#2e2914", guide_border="#8a6d12",
                 guide_text="#ffe7a3", done_bg="#13301f", prog_bg="#33270f", todo_bg="#1f2631", stop_bg="#3b1d1d",
                 track="#2c3542", tab="#171c24", tab_sel="#222a35", alt="#1e252f", grid="#2a3340",
                 tooltip_bg="#273140", disabled="#6b7685", btn="#27303c", btn_h="#334052", chart_bg="#1a2029",
                 wait="#8c97a6"),
}
T = dict(THEMES["light"])


def theme_is_dark(mode):
    if mode in ("dark", "light"):
        return mode == "dark"
    try:
        return QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def _theme_icons():
    d = os.path.join(local_dir(), "theme")
    os.makedirs(d, exist_ok=True)
    files = {
        "check.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
                     '<path d="M4 9.5l3.2 3.2L14 5.8" fill="none" stroke="#ffffff" stroke-width="2.6" '
                     'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "up.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 10 10">'
                   f'<path d="M1.5 6.8L5 3.2l3.5 3.6" fill="none" stroke="{T["muted"]}" stroke-width="1.8" '
                   'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "down.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 10 10">'
                     f'<path d="M1.5 3.2L5 6.8l3.5-3.6" fill="none" stroke="{T["muted"]}" stroke-width="1.8" '
                     'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "dot.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
                   '<circle cx="9" cy="9" r="4" fill="#ffffff"/></svg>',
    }
    out = {}
    for n, c in files.items():
        p = os.path.join(d, n)
        try:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(c)
        except Exception:
            pass
        out[n] = p.replace("\\", "/")
    return out


def app_qss():
    t = T
    ic = _theme_icons()
    return f"""
QWidget {{ color:{t['text']}; }}
QMainWindow, QDialog, QMessageBox {{ background:{t['bg']}; }}
QLabel {{ background:transparent; }}
QMenuBar {{ background:{t['surface']}; color:{t['text']}; border-bottom:1px solid {t['border']}; }}
QMenuBar::item {{ padding:5px 10px; background:transparent; }}
QMenuBar::item:selected {{ background:{t['btn_h']}; border-radius:4px; }}
QMenu {{ background:{t['surface']}; color:{t['text']}; border:1px solid {t['border']}; padding:4px; }}
QMenu::item {{ padding:7px 24px; border-radius:4px; }}
QMenu::item:selected {{ background:{t['sel']}; color:{t['sel_text']}; }}
QMenu::separator {{ height:1px; background:{t['border']}; margin:4px 8px; }}
QToolBar {{ background:{t['surface']}; border:none; border-bottom:1px solid {t['border']}; padding:4px; spacing:2px; }}
QToolBar QToolButton {{ color:{t['text']}; padding:6px 10px; border-radius:6px; background:transparent; }}
QToolBar QToolButton:hover {{ background:{t['btn_h']}; }}
QToolBar::separator {{ background:{t['border']}; width:1px; margin:6px 6px; }}
QStatusBar {{ background:{t['surface']}; color:{t['muted']}; border-top:1px solid {t['border']}; }}
QStatusBar QLabel {{ color:{t['muted']}; }}
QTabWidget::pane {{ border:1px solid {t['border']}; border-radius:10px; background:{t['bg']}; top:-1px; }}
QTabBar::tab {{ background:{t['tab']}; color:{t['muted']}; padding:8px 16px; border:1px solid {t['border']};
               border-bottom:none; border-top-left-radius:8px; border-top-right-radius:8px; margin-right:3px; }}
QTabBar::tab:selected {{ background:{t['tab_sel']}; color:{t['text']}; font-weight:bold; border-top:3px solid {t['primary']}; }}
QTabBar::tab:hover:!selected {{ color:{t['text']}; background:{t['btn_h']}; }}
QPushButton {{ background:{t['btn']}; color:{t['text']}; border:1px solid {t['border2']}; border-radius:7px; padding:6px 12px; }}
QPushButton:hover {{ background:{t['btn_h']}; border-color:{t['primary']}; }}
QPushButton:pressed {{ background:{t['border2']}; }}
QPushButton:disabled {{ color:{t['disabled']}; border-color:{t['border']}; }}
QPushButton:flat {{ border:none; background:transparent; }}
QToolButton {{ color:{t['text']}; }}
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {{
    background:{t['input']}; color:{t['text']}; border:1px solid {t['border2']}; border-radius:6px; padding:5px 7px;
    selection-background-color:{t['sel']}; selection-color:{t['sel_text']}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus,
QComboBox:focus {{ border:1px solid {t['primary']}; }}
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QDateEdit:disabled, QComboBox:disabled {{
    color:{t['disabled']}; background:{t['surface2']}; }}
QSpinBox::up-button, QDoubleSpinBox::up-button, QDateEdit::up-button {{ subcontrol-origin:border;
    subcontrol-position:top right; width:20px; border:none; border-left:1px solid {t['border']}; }}
QSpinBox::down-button, QDoubleSpinBox::down-button, QDateEdit::down-button {{ subcontrol-origin:border;
    subcontrol-position:bottom right; width:20px; border:none; border-left:1px solid {t['border']}; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QDateEdit::up-arrow {{ image:url("{ic['up.svg']}"); width:10px; height:10px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QDateEdit::down-arrow, QComboBox::down-arrow {{
    image:url("{ic['down.svg']}"); width:11px; height:11px; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover, QDoubleSpinBox::up-button:hover,
QDoubleSpinBox::down-button:hover {{ background:{t['btn_h']}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ subcontrol-origin:padding; subcontrol-position:top right; width:24px;
    border:none; border-left:1px solid {t['border']}; }}
QComboBox QAbstractItemView {{ background:{t['surface']}; color:{t['text']}; border:1px solid {t['border']};
    selection-background-color:{t['sel']}; selection-color:{t['sel_text']}; outline:0; }}
QTextBrowser {{ background:{t['surface']}; color:{t['text']}; border:1px solid {t['border']}; border-radius:8px; padding:6px; }}
QTableWidget, QTableView {{ background:{t['surface']}; alternate-background-color:{t['alt']}; color:{t['text']};
    gridline-color:{t['grid']}; border:1px solid {t['border']}; border-radius:8px;
    selection-background-color:{t['sel']}; selection-color:{t['sel_text']}; }}
QHeaderView::section {{ background:{t['surface2']}; color:{t['muted']}; font-weight:bold; padding:6px 4px; border:none;
    border-right:1px solid {t['grid']}; border-bottom:1px solid {t['border']}; }}
QTableCornerButton::section {{ background:{t['surface2']}; border:none; }}
QListWidget {{ background:{t['surface']}; color:{t['text']}; border:1px solid {t['border']}; border-radius:8px; padding:4px; outline:0; }}
QListWidget::item {{ padding:7px; border-radius:6px; }}
QListWidget::item:hover {{ background:{t['surface2']}; }}
QListWidget::item:selected {{ background:{t['sel']}; color:{t['sel_text']}; }}
QCheckBox, QRadioButton {{ color:{t['text']}; spacing:8px; background:transparent; }}
QCheckBox::indicator, QListWidget::indicator, QTableWidget::indicator, QGroupBox::indicator {{
    width:18px; height:18px; border:2px solid {t['border2']}; border-radius:5px; background:{t['input']}; }}
QCheckBox::indicator:hover, QListWidget::indicator:hover {{ border-color:{t['primary']}; }}
QCheckBox::indicator:checked, QListWidget::indicator:checked, QTableWidget::indicator:checked, QGroupBox::indicator:checked {{
    background:{t['primary']}; border-color:{t['primary']}; image:url("{ic['check.svg']}"); }}
QCheckBox::indicator:disabled {{ background:{t['surface2']}; border-color:{t['border']}; }}
QRadioButton::indicator {{ width:18px; height:18px; border:2px solid {t['border2']}; border-radius:10px; background:{t['input']}; }}
QRadioButton::indicator:checked {{ background:{t['primary']}; border-color:{t['primary']}; image:url("{ic['dot.svg']}"); }}
QGroupBox {{ background:{t['surface']}; border:1px solid {t['border']}; border-radius:10px; margin-top:16px; padding:10px 8px 8px 8px; }}
QGroupBox::title {{ subcontrol-origin:margin; left:12px; padding:0 6px; color:{t['text']}; font-weight:bold; }}
QProgressBar {{ background:{t['track']}; border:none; border-radius:5px; text-align:center; color:{t['text']}; }}
QProgressBar::chunk {{ background:#27ae60; border-radius:5px; }}
QSlider::groove:horizontal {{ height:6px; background:{t['track']}; border-radius:3px; }}
QSlider::sub-page:horizontal {{ background:{t['primary']}; border-radius:3px; }}
QSlider::handle:horizontal {{ background:{t['primary']}; width:18px; height:18px; margin:-7px 0; border-radius:9px; }}
QScrollArea {{ background:transparent; border:none; }}
QScrollArea > QWidget > QWidget {{ background:transparent; }}
QScrollBar:vertical {{ background:transparent; width:12px; margin:2px; }}
QScrollBar::handle:vertical {{ background:{t['border2']}; border-radius:4px; min-height:30px; }}
QScrollBar:horizontal {{ background:transparent; height:12px; margin:2px; }}
QScrollBar::handle:horizontal {{ background:{t['border2']}; border-radius:4px; min-width:30px; }}
QScrollBar::handle:hover {{ background:{t['primary']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
QToolTip {{ color:{t['text']}; background:{t['tooltip_bg']}; border:1px solid {t['border2']}; padding:5px; border-radius:4px; }}
QCalendarWidget QWidget {{ alternate-background-color:{t['surface2']}; }}
QCalendarWidget QAbstractItemView {{ background:{t['surface']}; color:{t['text']};
    selection-background-color:{t['sel']}; selection-color:{t['sel_text']}; }}
QCalendarWidget QToolButton {{ color:{t['text']}; background:transparent; padding:4px; }}
QCalendarWidget #qt_calendar_navigationbar {{ background:{t['surface2']}; }}
"""


def apply_theme(app, mode="auto"):
    """Σκούρο ή φωτεινό θέμα (αυτόματα όπως τα Windows) με σωστή αντίθεση σε όλα τα γράμματα."""
    from PyQt6.QtGui import QPalette
    app.setStyle("Fusion")
    T.clear()
    T.update(THEMES["dark" if theme_is_dark(mode) else "light"])
    pal = QPalette()
    C, G = QPalette.ColorRole, QPalette.ColorGroup
    for role, key in ((C.Window, "bg"), (C.WindowText, "text"), (C.Base, "input"), (C.AlternateBase, "alt"),
                      (C.Text, "text"), (C.Button, "btn"), (C.ButtonText, "text"), (C.ToolTipBase, "tooltip_bg"),
                      (C.ToolTipText, "text"), (C.Highlight, "sel"), (C.HighlightedText, "sel_text"),
                      (C.Link, "primary"), (C.PlaceholderText, "faint"), (C.Light, "surface2"), (C.Midlight, "border"),
                      (C.Mid, "border2"), (C.Dark, "faint"), (C.Shadow, "bg")):
        pal.setColor(role, QColor(T[key]))
    for role in (C.WindowText, C.Text, C.ButtonText):
        pal.setColor(G.Disabled, role, QColor(T["disabled"]))
    app.setPalette(pal)
    app.setStyleSheet(app_qss())


def theme_fig(fig):
    """Διαγράμματα οθόνης στα χρώματα του θέματος (τα PDF μένουν πάντα φωτεινά)."""
    if not T.get("dark"):
        return
    from matplotlib.colors import to_rgb, to_hex
    bg, txt, mut = T["chart_bg"], T["text"], T["muted"]

    def dark_col(c):
        try:
            r, g, b = to_rgb(c)
            return 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.45
        except Exception:
            return False

    fig.set_facecolor(bg)
    for t in fig.texts:
        if dark_col(t.get_color()):
            t.set_color(txt)
    for ax in fig.axes:
        ax.set_facecolor(bg)
        ax.title.set_color(txt)
        ax.xaxis.label.set_color(mut)
        ax.yaxis.label.set_color(mut)
        ax.tick_params(colors=mut, which="both")
        for sp in ax.spines.values():
            sp.set_color(T["border2"])
        for t in ax.texts + ax.get_xticklabels() + ax.get_yticklabels():
            if dark_col(t.get_color()):
                t.set_color(txt)
            bb = t.get_bbox_patch()
            if bb is not None:
                bb.set_facecolor(T["surface2"])
                bb.set_edgecolor(T["border2"])
        for p in ax.patches:
            try:
                if to_hex(p.get_facecolor()) in ("#e3e6ea", "#bdc3c7", "#c8d6e5"):
                    p.set_facecolor(T["track"])
                if to_hex(p.get_edgecolor()) == "#ffffff":
                    p.set_edgecolor(bg)
            except Exception:
                pass
        for ln in ax.get_lines():
            if to_hex(ln.get_color()) == "#1e3a5f":
                ln.set_color("#8fb3e8")
        lg = ax.get_legend()
        if lg:
            lg.get_frame().set_facecolor(T["surface2"])
            lg.get_frame().set_edgecolor(T["border2"])
            for t in lg.get_texts():
                t.set_color(txt)
        for g in ax.get_xgridlines() + ax.get_ygridlines():
            g.set_color(T["grid"])

# ════════════════════════════════════════════════════════════════════
#  7. ΔΙΑΓΡΑΜΜΑΤΑ (κοινά για οθόνη και PDF)
# ════════════════════════════════════════════════════════════════════
def _short(s, n=26):
    return s if len(s) <= n else s[:n - 1] + "…"


def _empty(fig, title, msg="Δεν υπάρχουν δεδομένα ακόμα"):
    ax = fig.add_subplot(111)
    ax.axis("off")
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.text(0.5, 0.5, msg, ha="center", va="center", fontsize=10, color="#888")


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)


def draw_progress_donut(fig, c, tasks):
    fig.clear()
    title = "Συνολική πρόοδος (σταθμισμένη)"
    if not tasks:
        return _empty(fig, title)
    ax = fig.add_subplot(111)
    pct = c.overall(tasks)
    ax.pie([pct, max(0.0001, 100 - pct)], colors=["#27ae60", "#e3e6ea"], startangle=90, counterclock=False,
           wedgeprops=dict(width=0.32, edgecolor="white"))
    ax.text(0, 0.08, f"{pct:.1f}%", ha="center", va="center", fontsize=22, fontweight="bold", color="#1e3a5f")
    sc = c.schedule(tasks)
    if sc and sc["planned"] is not None:
        sub = f"προγρ. {sc['planned']:.0f}%"
        if sc["delay"]:
            sub += f"\nκαθυστ. {sc['delay']} ημ."
        ax.text(0, -0.27, sub, ha="center", va="center", fontsize=8,
                color="#e74c3c" if sc["delay"] else "#27ae60")
    else:
        k = c.status_counts(tasks)
        ax.text(0, -0.22, f"✔ {k['done']}   ◐ {k['progress']}   ○ {k['todo']}", ha="center", fontsize=9, color="#555")
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.axis("equal")
    fig.tight_layout()


def draw_status_pie(fig, c, tasks):
    fig.clear()
    title = "Κατάσταση εργασιών (πλήθος)"
    if not tasks:
        return _empty(fig, title)
    ax = fig.add_subplot(111)
    k = c.status_counts(tasks)
    keys = [x for x in ("done", "progress", "todo") if k[x]]
    wedges, _, autot = ax.pie([k[x] for x in keys], colors=[STATUS_COLOR[x] for x in keys], startangle=90,
                              autopct=lambda v: f"{v:.0f}%", wedgeprops=dict(edgecolor="white", linewidth=1.2))
    for a in autot:
        a.set_color("white"); a.set_fontweight("bold"); a.set_fontsize(9)
    ax.legend(wedges, [f"{STATUS_LABEL[x]}: {k[x]}" for x in keys], loc="center left",
              bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.axis("equal")
    fig.tight_layout()


def draw_weight_pie(fig, c, tasks):
    fig.clear()
    title = "Βαρύτητα ανά εργασία"
    if not tasks:
        return _empty(fig, title)
    agg = {}
    for t in tasks:
        agg[t["name"]] = agg.get(t["name"], 0) + wgt(t)
    items = sorted(agg.items(), key=lambda x: -x[1])
    if len(items) > 12:
        items = items[:11] + [("Λοιπές", sum(v for _, v in items[11:]))]
    ax = fig.add_subplot(111)
    wedges, _, autot = ax.pie([v for _, v in items], colors=[PALETTE[i % len(PALETTE)] for i in range(len(items))],
                              startangle=90, autopct="%1.0f%%", pctdistance=0.72,
                              wedgeprops=dict(edgecolor="white", linewidth=1.2))
    for a in autot:
        a.set_fontsize(8); a.set_color("white"); a.set_fontweight("bold")
    ax.legend(wedges, [f"{_short(n, 22)} ({v})" for n, v in items], loc="center left",
              bbox_to_anchor=(1.0, 0.5), fontsize=7.5, frameon=False)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.axis("equal")
    fig.tight_layout()


def draw_days_bar(fig, c, tasks):
    fig.clear()
    if not tasks:
        return _empty(fig, "Ημέρες ανά εργασία")
    multi = len({t.get("unit") for t in tasks}) > 1
    ax = fig.add_subplot(111)
    if multi:
        title = "Μ.Ο. ημερών ανά εργασία"
        names = c.task_names(tasks)
        actual, planned, colors = [], [], []
        for n in names:
            ts = [t for t in tasks if t["name"] == n]
            st = [c.days(t) for t in ts if t.get("start")]
            pl = [c.plan_days(t) for t in ts if c.plan_days(t)]
            actual.append(sum(st) / len(st) if st else 0)
            planned.append(sum(pl) / len(pl) if pl else 0)
            k = c.status_counts(ts)
            colors.append(STATUS_COLOR["done" if k["done"] == len(ts) else "progress" if st else "todo"])
    else:
        title = "Ημέρες ανά εργασία"
        names = [t["name"] for t in tasks]
        actual = [c.days(t) for t in tasks]
        planned = [c.plan_days(t) for t in tasks]
        colors = [STATUS_COLOR[task_status(t)] for t in tasks]
    y = list(range(len(names)))
    has_plan = any(planned)
    h = 0.38 if has_plan else 0.6
    bars = ax.barh([i - (h / 2 if has_plan else 0) for i in y], actual, height=h, color=colors, label="Πραγματικές")
    if has_plan:
        ax.barh([i + h / 2 for i in y], planned, height=h, color="none", edgecolor="#1e3a5f", hatch="///",
                linewidth=1, label="Προγραμματισμένες")
        ax.legend(fontsize=7.5, loc="best", framealpha=0.9)
    for b, v in zip(bars, actual):
        ax.text(b.get_width() + 0.1, b.get_y() + b.get_height() / 2, f"{v:.1f}" if multi else str(int(v)),
                va="center", fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels([_short(n, 30) for n in names], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel(DAY_MODES[c.mode] + (" – χωρίς ημέρες διακοπής" if c.stops else ""), fontsize=8)
    ax.grid(axis="x", alpha=0.3)
    _style(ax)
    ax.set_title(title, fontsize=11, fontweight="bold")
    fig.tight_layout()


def draw_scurve(fig, c, tasks):
    fig.clear()
    title = "Καμπύλη S – σωρευτική πρόοδος"
    cv = c.curve(tasks) if tasks else None
    if not cv:
        return _empty(fig, title, "Χρειάζεται έναρξη ή πρόγραμμα εργασιών")
    ax = fig.add_subplot(111)
    xs = [mdates.date2num(d) for d in cv["dates"]]
    if cv["planned"]:
        ax.plot(xs, cv["planned"], color="#1e3a5f", lw=2, ls="--", label="Προγραμματισμένη")
    act = [(x, v) for x, v in zip(xs, cv["actual"]) if v is not None]
    if act:
        ax.plot([a[0] for a in act], [a[1] for a in act], color="#27ae60", lw=2.4, label="Πραγματική")
        ax.fill_between([a[0] for a in act], [a[1] for a in act], color="#27ae60", alpha=0.12)
    ax.axvline(mdates.date2num(c.today), color="#e74c3c", ls=":", lw=1)
    sc = c.schedule(tasks)
    if sc:
        txt = f"Πραγμ. {sc['actual']:.1f}%  ·  Προγρ. {sc['planned']:.1f}%"
        if sc["spi"]:
            txt += f"  ·  SPI {sc['spi']:.2f}"
        txt += f"\nΚαθυστέρηση: {sc['delay']} ημ." if sc["delay"] else "\nΕντός / μπροστά από το πρόγραμμα"
        ax.text(0.01, 0.97, txt, transform=ax.transAxes, va="top", fontsize=8,
                bbox=dict(boxstyle="round", fc="white", ec="#c9d3df"))
    elif not cv["has_plan"]:
        ax.text(0.01, 0.97, "Ορίστε προγραμματισμένες ημερομηνίες\nγια σύγκριση με το πρόγραμμα",
                transform=ax.transAxes, va="top", fontsize=8, color="#777")
    ax.set_ylim(0, 105)
    ax.set_ylabel("%", fontsize=8)
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    _style(ax)
    ax.set_title(title, fontsize=11, fontweight="bold")
    fig.tight_layout()


def draw_gantt(fig, c, tasks):
    fig.clear()
    title = "Χρονοδιάγραμμα (Gantt)"
    rows = [t for t in tasks if t.get("start") or t.get("plan_start")]
    if not rows:
        return _empty(fig, title, "Καμία εργασία με έναρξη ή πρόγραμμα")
    ax = fig.add_subplot(111)
    today = c.today
    units = {t.get("unit") for t in rows}
    if len(rows) > 30 and len(units) > 1:
        title = "Χρονοδιάγραμμα ανά θεμέλιο / ζώνη"
        data = []
        for u in c.p["units"]:
            ts = [t for t in c.p["tasks"] if t.get("unit") == u["id"] and t in rows]
            if not ts:
                continue
            st = [parse_date(t["start"]) for t in ts if t.get("start")]
            ps = [parse_date(t["plan_start"]) for t in ts if t.get("plan_start")]
            pe = [parse_date(t["plan_end"]) for t in ts if t.get("plan_end")]
            done = all(t.get("end") for t in ts)
            e = max(parse_date(t["end"]) for t in ts) if done else today
            data.append((u["name"], min(st) if st else None, e, min(ps) if ps else None, max(pe) if pe else None,
                         c.overall(ts), "done" if done else "progress" if st else "todo"))
        for i, (nm, s, e, ps, pe, pct, stt) in enumerate(data):
            if ps and pe:
                ax.barh(i, (pe - ps).days + 1, left=mdates.date2num(ps), height=0.8, color="none",
                        edgecolor="#1e3a5f", ls="--", lw=0.8)
            if s:
                ax.barh(i, (e - s).days + 1, left=mdates.date2num(s), height=0.45, color=STATUS_COLOR[stt])
                ax.text(mdates.date2num(e) + 1.6, i, f"{pct:.0f}%", va="center", fontsize=7)
        labels = [d[0] for d in data]
    else:
        idx = {t["id"]: i for i, t in enumerate(rows)}
        multi = len(units) > 1
        for i, t in enumerate(rows):
            ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
            if ps and pe:
                ax.barh(i, (pe - ps).days + 1, left=mdates.date2num(ps), height=0.8, color="none",
                        edgecolor="#1e3a5f", ls="--", lw=0.8)
            s = parse_date(t.get("start"))
            if s:
                e = parse_date(t.get("end")) or today
                ax.barh(i, (e - s).days + 1, left=mdates.date2num(s), height=0.45,
                        color=STATUS_COLOR[task_status(t)], edgecolor="white")
                ax.text(mdates.date2num(e) + 1.2, i, f"{c.progress(t)}%", va="center", fontsize=7, color="#333")
        for t in rows:
            for dep in t.get("deps", []):
                if dep not in idx:
                    continue
                dt_ = c.by_id[dep]
                de = parse_date(dt_.get("end")) or parse_date(dt_.get("plan_end"))
                ts_ = parse_date(t.get("start")) or parse_date(t.get("plan_start"))
                if de and ts_:
                    ax.annotate("", xy=(mdates.date2num(ts_), idx[t["id"]]),
                                xytext=(mdates.date2num(de) + 1, idx[dep]),
                                arrowprops=dict(arrowstyle="->", color="#7f8c8d", lw=0.7,
                                                connectionstyle="angle,angleA=0,angleB=90,rad=0"))
        labels = [(_short(c.unit_of(t), 10) + " · " if multi else "") + _short(t["name"], 28) for t in rows]
    ax.axvline(mdates.date2num(today), color="#e74c3c", ls="--", lw=1)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.invert_yaxis()
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.grid(axis="x", alpha=0.3)
    _style(ax)
    ax.set_title(title + "   (διακεκομμένο = πρόγραμμα)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()


def draw_units_bar(fig, c, tasks):
    fig.clear()
    title = "Πρόοδος ανά θεμέλιο / ζώνη"
    us = [u for u in c.units_summary() if u["n"]]
    if len(us) < 2:
        return _empty(fig, title, "Χρειάζονται 2+ θεμέλια με εργασίες")
    ax = fig.add_subplot(111)
    vals = [u["pct"] for u in us]
    cols = ["#27ae60" if v >= 99.99 else "#f39c12" if v > 0 else "#bdc3c7" for v in vals]
    ax.barh(range(len(us)), vals, color=cols)
    for i, v in enumerate(vals):
        ax.text(v + 1, i, f"{v:.0f}%", va="center", fontsize=7.5)
    ax.set_yticks(range(len(us)))
    ax.set_yticklabels([_short(u["unit"]["name"], 18) for u in us], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.grid(axis="x", alpha=0.3)
    _style(ax)
    ax.set_title(title, fontsize=11, fontweight="bold")
    fig.tight_layout()


def _cell_rgb(t, c):
    if t is None:
        return (0.97, 0.97, 0.97)
    st = task_status(t)
    if st == "done":
        return (0.153, 0.682, 0.376)
    if st == "todo":
        return (0.85, 0.86, 0.87)
    p = c.progress(t) / 100
    return (0.98 - 0.03 * p, 0.80 - 0.25 * p, 0.35 - 0.3 * p)


def draw_matrix(fig, c, tasks=None):
    fig.clear()
    units = [u for u in c.p["units"] if any(t.get("unit") == u["id"] for t in c.p["tasks"])]
    names = c.task_names()
    if not units or not names:
        return _empty(fig, "Θεμέλια × Εργασίες")
    lookup = {(t.get("unit"), t["name"]): t for t in c.p["tasks"]}
    img = [[_cell_rgb(lookup.get((u["id"], n)), c) for n in names] for u in units]
    ax = fig.add_subplot(111)
    ax.imshow(img, aspect="auto", interpolation="nearest")
    if len(units) * len(names) <= 500:
        for i, u in enumerate(units):
            for j, n in enumerate(names):
                t = lookup.get((u["id"], n))
                if t:
                    ax.text(j, i, f"{c.progress(t)}", ha="center", va="center", fontsize=6.5,
                            color="white" if task_status(t) == "done" else "#333")
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([_short(n, 18) for n in names], rotation=35, ha="right", fontsize=7)
    ax.set_yticks(range(len(units)))
    ax.set_yticklabels([_short(u["name"], 14) for u in units], fontsize=7)
    ax.set_xticks([x - 0.5 for x in range(1, len(names))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(units))], minor=True)
    ax.grid(which="minor", color="white", lw=1.2)
    ax.tick_params(which="minor", length=0)
    ax.set_title("Θεμέλια × Εργασίες (% προόδου)", fontsize=11, fontweight="bold")
    fig.tight_layout()


# ════════════════════════════════════════════════════════════════════
#  8. PDF
# ════════════════════════════════════════════════════════════════════
def _register_fonts():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.fonts import addMapping
    if "DejaVu" in pdfmetrics.getRegisteredFontNames():
        return
    fdir = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(fdir, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(fdir, "DejaVuSans-Bold.ttf")))
    addMapping("DejaVu", 0, 0, "DejaVu")
    addMapping("DejaVu", 1, 0, "DejaVu-Bold")


def build_gantt_pdf(path, p, unit=None, per_page=34):
    """📊 Gantt του έργου σε PDF A3 οριζόντιο: ομάδες (πύλη › ζυγός) και εργασίες, πρόγραμμα (διακεκομμένο),
    πραγματικό (χρώμα κατάστασης), πρόβλεψη καθυστέρησης (κόκκινο), σήμερα, αργίες/ρεπό, πολλές σελίδες."""
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Rectangle, Patch
    from matplotlib.lines import Line2D
    c = Calc(p)
    fc = forecast(p)
    mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
    ts = [t for t in p["tasks"] if (not unit or t.get("unit") == unit)
          and (t.get("plan_start") or t.get("start"))]
    rows = []                               # (είδος, όνομα, εργασία ή λίστα εργασιών, βάθος)
    order = []
    for t in ts:
        g = tuple(" ".join(y.split()) for y in c.unit_of(t).split("›") if y.strip()) or ("—",)
        if g not in order:
            order.append(g)
    seen = set()
    for g in order:
        for k in range(1, len(g) + 1):
            if g[:k] not in seen:
                seen.add(g[:k])
                members = [t for t in ts if tuple(" ".join(y.split()) for y in c.unit_of(t).split("›")
                                                  if y.strip())[:k] == g[:k]]
                rows.append(("g", g[k - 1], members, k - 1))
        for t in ts:
            if tuple(" ".join(y.split()) for y in c.unit_of(t).split("›") if y.strip()) == g:
                rows.append(("t", t["name"], t, len(g)))
    if not rows:
        raise ValueError("Δεν υπάρχουν εργασίες με ημερομηνίες για το Gantt.")

    def dates_of(t):
        out = []
        for k in ("plan_start", "plan_end", "start", "end"):
            d = parse_date(t.get(k))
            if d:
                out.append(d)
        if t["id"] in fc:
            out += list(fc[t["id"]])
        return out
    alld = [d for t in ts for d in dates_of(t)] + [c.today]
    x0, x1 = min(alld) - dt.timedelta(days=2), max(alld) + dt.timedelta(days=4)
    n_pages = (len(rows) + per_page - 1) // per_page
    with PdfPages(path) as pdf:
        for pg in range(n_pages):
            chunk = rows[pg * per_page:(pg + 1) * per_page]
            fig = Figure(figsize=(16.54, 11.69))
            ax = fig.add_axes([0.25, 0.08, 0.72, 0.80])
            ax.set_xlim(mdates.date2num(x0), mdates.date2num(x1))
            ax.set_ylim(len(chunk) - 0.5, -0.5)
            d = x0
            while d <= x1:                      # αργίες / ρεπό
                if not is_work(d, mode, hol):
                    ax.axvspan(mdates.date2num(d), mdates.date2num(d) + 1,
                               color="#fde2e2" if d in hol else "#eef1f5", lw=0, zorder=0)
                d += dt.timedelta(days=1)
            labels = []
            for i, (kind, name, obj, depth) in enumerate(chunk):
                if kind == "g":
                    ps = [parse_date(t.get("plan_start")) for t in obj if parse_date(t.get("plan_start"))]
                    pe = [parse_date(t.get("plan_end")) for t in obj if parse_date(t.get("plan_end"))]
                    ax.axhspan(i - 0.5, i + 0.5, color="#dfe9f5" if depth == 0 else "#edf3fa", lw=0, zorder=0.5)
                    if ps and pe:
                        a_, b_ = mdates.date2num(min(ps)), mdates.date2num(max(pe)) + 1
                        ax.add_patch(Rectangle((a_, i - 0.12), b_ - a_, 0.24, color="#1e3a5f", zorder=3))
                    pct = c.overall(obj)
                    labels.append(("  " * depth) + name + f"  ({len(obj)} εργ. · {pct:.0f}%)")
                    continue
                t = obj
                ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
                if ps and pe:
                    ax.add_patch(Rectangle((mdates.date2num(ps), i - 0.36), (pe - ps).days + 1, 0.72, fill=False,
                                           ec="#1e3a5f", ls="--", lw=0.8, zorder=2))
                s_ = parse_date(t.get("start"))
                st = task_status(t)
                if s_:
                    e_ = parse_date(t.get("end")) or c.today
                    ax.add_patch(Rectangle((mdates.date2num(s_), i - 0.2), (e_ - s_).days + 1, 0.4,
                                           color=STATUS_COLOR[st], zorder=4))
                f_ = fc.get(t["id"])
                if f_ and not t.get("end") and pe and f_[1] > pe:
                    ax.add_patch(Rectangle((mdates.date2num(f_[0]), i - 0.3), (f_[1] - f_[0]).days + 1, 0.6,
                                           fill=False, ec="#e74c3c", ls=":", lw=1.2, zorder=3))
                end_ = max([x for x in (pe, parse_date(t.get("end")), f_[1] if f_ else None) if x] or [c.today])
                ax.text(mdates.date2num(end_) + 1.4, i, f"{c.progress(t)}%" + ("  [έλεγχος]" if is_qc(t) else ""),
                        va="center", fontsize=6.5, color="#333", zorder=5)
                labels.append(("  " * depth) + _short(t["name"], 46) +
                              (f"   {ps:%d/%m}–{pe:%d/%m}" if ps and pe else ""))
            ax.set_yticks(range(len(chunk)))
            ax.set_yticklabels(labels, fontsize=7)
            for k, (kind, *_r) in enumerate(chunk):
                if kind == "g":
                    ax.get_yticklabels()[k].set_fontweight("bold")
            ax.axvline(mdates.date2num(c.today) + 0.5, color="#e74c3c", lw=1.2, zorder=6)
            span = (x1 - x0).days
            ax.xaxis_date()
            ax.xaxis.set_major_locator(mdates.DayLocator(interval=1 if span <= 45 else 7 if span <= 200 else 30))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m" if span <= 200 else "%m/%y"))
            ax.tick_params(axis="x", labelsize=6.5, rotation=90 if span <= 45 else 0)
            ax.xaxis.tick_top()
            ax.grid(axis="x", alpha=0.25, zorder=1)
            for sp_ in ("right", "bottom"):
                ax.spines[sp_].set_visible(False)
            fig.text(0.02, 0.965, f"Χρονοδιάγραμμα (Gantt) – {p.get('name', '')}", fontsize=14, fontweight="bold",
                     color="#1e3a5f")
            fig.text(0.02, 0.945, f"{fmt_date(today_iso())} · {DAY_MODES[mode]} · {hours_text(p).replace('⏰ ', 'Ωράριο ')}",
                     fontsize=8.5, color="#555")
            fig.legend(handles=[Patch(fill=False, ec="#1e3a5f", ls="--", label="Πρόγραμμα"),
                                Patch(color=STATUS_COLOR["progress"], label="Σε εξέλιξη"),
                                Patch(color=STATUS_COLOR["done"], label="Ολοκληρώθηκε"),
                                Patch(fill=False, ec="#e74c3c", ls=":", label="Πρόβλεψη (καθυστέρηση)"),
                                Line2D([0], [0], color="#e74c3c", lw=1.2, label="Σήμερα"),
                                Patch(color="#eef1f5", label="Ρεπό"), Patch(color="#fde2e2", label="Αργία / διακοπή")],
                       loc="upper right", ncol=7, fontsize=7.5, frameon=False, bbox_to_anchor=(0.97, 0.953))
            fig.text(0.02, 0.02, f"{APP_NAME} v{APP_VERSION} · {CREDIT} · {TEAM}", fontsize=7, color="#1e3a5f")
            fig.text(0.98, 0.02, f"Σελίδα {pg + 1} / {n_pages}", fontsize=7, color="#1e3a5f", ha="right")
            pdf.savefig(fig)
    return len(rows), n_pages


def _fig_png(draw, c, tasks, w_in, h_in):
    fig = Figure(figsize=(w_in, h_in), dpi=150)
    draw(fig, c, tasks)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, facecolor="white")
    buf.seek(0)
    return buf


def _thumb(path, max_px=700):
    from PIL import Image as PILImage, ImageOps
    im = PILImage.open(path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((max_px, max_px))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=78)
    buf.seek(0)
    return buf, im.size


class PdfKit:
    def __init__(self):
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib import colors
        from reportlab.lib.styles import ParagraphStyle
        _register_fonts()
        self.A4, self.mm, self.colors = A4, mm, colors
        self.W, self.H = A4
        self.FW = self.W - 30 * mm
        self.navy = colors.HexColor("#1e3a5f")
        P = ParagraphStyle
        self.t = P("t", fontName="DejaVu-Bold", fontSize=17, textColor=self.navy, leading=21)
        self.pn = P("pn", fontName="DejaVu-Bold", fontSize=13, leading=16)
        self.s = P("s", fontName="DejaVu", fontSize=9.5, textColor=colors.HexColor("#555"), leading=12)
        self.h = P("h", fontName="DejaVu-Bold", fontSize=12, textColor=self.navy, spaceBefore=8, spaceAfter=5)
        self.n = P("n", fontName="DejaVu", fontSize=9, leading=12)
        self.c = P("c", fontName="DejaVu", fontSize=7.3, leading=9.2)
        self.cb = P("cb", fontName="DejaVu-Bold", fontSize=7, leading=9, textColor=colors.white)
        self.k1 = P("k1", fontName="DejaVu-Bold", fontSize=14, alignment=1, textColor=self.navy, leading=17)
        self.k2 = P("k2", fontName="DejaVu", fontSize=7.2, alignment=1, textColor=colors.HexColor("#666"))
        self.fn = P("fn", fontName="DejaVu", fontSize=7.3, textColor=colors.HexColor("#666"), spaceBefore=3)

    def para(self, txt, st=None):
        from reportlab.platypus import Paragraph
        txt = str(txt).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
        return Paragraph(txt, st or self.c)

    def P(self, html, st=None):
        from reportlab.platypus import Paragraph
        return Paragraph(html, st or self.c)

    def header(self, p, title, subtitle, store=None):
        from reportlab.platypus import Table, TableStyle, Image
        mm = self.mm
        block = [self.P(title, self.t), self.para(p["name"], self.pn), self.P(subtitle, self.s)]
        logo = store.photo_path(p.get("logo")) if (store and p.get("logo")) else p.get("logo")
        if logo and os.path.exists(logo):
            try:
                from reportlab.lib.utils import ImageReader
                iw, ih = ImageReader(logo).getSize()
                lw = min(45 * mm, 22 * mm * iw / ih)
                t = Table([[block, Image(logo, width=lw, height=lw * ih / iw)]], colWidths=[self.FW - 50 * mm, 50 * mm])
                t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (1, 0), "RIGHT")]))
                return [t]
            except Exception:
                pass
        return block

    def info_table(self, rows):
        from reportlab.platypus import Table, TableStyle
        data = [[self.P(f"<b>{k}</b>", self.n), self.para(v or "—", self.n)] for k, v in rows]
        from reportlab.pdfbase.pdfmetrics import stringWidth
        lw = max([stringWidth(str(k), "DejaVu-Bold", self.n.fontSize) for k, _ in rows] or [0]) + 14
        lw = max(30 * self.mm, min(lw, 70 * self.mm))
        t = Table(data, colWidths=[lw, self.FW - lw])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), self.colors.HexColor("#eef2f7")),
                               ("GRID", (0, 0), (-1, -1), 0.4, self.colors.HexColor("#c9d3df")),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
        return t

    def kpis(self, items):
        from reportlab.platypus import Table, TableStyle
        n = len(items)
        t = Table([[self.para(a, self.k1) for a, _ in items], [self.para(b, self.k2) for _, b in items]],
                  colWidths=[self.FW / n] * n)
        t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, self.colors.HexColor("#c9d3df")),
                               ("INNERGRID", (0, 0), (-1, -1), 0.3, self.colors.HexColor("#dde3ea")),
                               ("BACKGROUND", (0, 0), (-1, -1), self.colors.HexColor("#f8fafc")),
                               ("TOPPADDING", (0, 0), (-1, 0), 6), ("BOTTOMPADDING", (0, 1), (-1, 1), 6)]))
        return t

    def bar(self, pct, planned=None):
        from reportlab.platypus import Table, TableStyle
        dw = max(0.5, self.FW * pct / 100)
        t = Table([["", ""]], colWidths=[dw, max(0.5, self.FW - dw)], rowHeights=[5 * self.mm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), self.colors.HexColor("#27ae60")),
                               ("BACKGROUND", (1, 0), (1, 0), self.colors.HexColor("#e3e6ea"))]))
        return t

    def auto_widths(self, data, hint=None):
        """Πλάτη στηλών από το περιεχόμενο (όπως το «αυτόματο πλάτος» του Excel):
        καμία λέξη δεν σπάει στη μέση, οι μικρές στήλες παίρνουν όσο χρειάζονται, οι μεγάλες μοιράζονται τον υπόλοιπο χώρο."""
        import re
        from reportlab.pdfbase.pdfmetrics import stringWidth
        ncol = max(len(r) for r in data)
        pad = 6.5
        nat, mn = [0.0] * ncol, [0.0] * ncol
        for ri, row in enumerate(data):
            for ci, cell in enumerate(row):
                if cell is None or cell == "":
                    continue
                if hasattr(cell, "text") and hasattr(cell, "style"):
                    raw, st = cell.text, cell.style
                    bold = "<b>" in raw or st.fontName.endswith("Bold")
                    size = st.fontSize
                elif isinstance(cell, str):
                    raw, bold, size = cell, False, self.c.fontSize
                else:
                    continue
                raw = re.sub(r"<br\s*/?>", "\n", raw)
                txt = re.sub(r"<[^>]+>", "", raw).replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<") \
                    .replace("&gt;", ">")
                fn = "DejaVu-Bold" if bold else "DejaVu"
                for line in txt.split("\n"):
                    lead = len(line) - len(line.lstrip(" "))
                    w = stringWidth(line, fn, size)
                    nat[ci] = max(nat[ci], w + pad)
                    words = line.split() or [""]
                    ww = max(stringWidth(x, fn, size) for x in words) + stringWidth(" " * lead, fn, size)
                    mn[ci] = max(mn[ci], ww + pad)
        FW = self.FW
        mn = [min(m, FW * 0.35) for m in mn]
        nat = [max(n, m) for n, m in zip(nat, mn)]
        self._last_min = sum(mn)
        if sum(mn) >= FW:
            return [m * FW / sum(mn) for m in mn]
        if sum(nat) <= FW:
            extra = FW - sum(nat)
            # ο επιπλέον χώρος πάει στις στήλες με κείμενο (τις φαρδιές), όχι στους αριθμούς
            big = [i for i in range(ncol) if nat[i] >= 0.12 * FW] or list(range(ncol))
            tot = sum(nat[i] for i in big) or 1
            return [nat[i] + (extra * nat[i] / tot if i in big else 0) for i in range(ncol)]
        rem = FW - sum(mn)
        need = [n - m for n, m in zip(nat, mn)]
        # γεμίζει πρώτα πλήρως όσες στήλες χωράνε, οι μεγάλες μοιράζονται τα υπόλοιπα
        w = list(mn)
        open_ = [i for i in range(ncol) if need[i] > 0]
        while open_ and rem > 0.5:
            share = rem / len(open_)
            small = [i for i in open_ if need[i] <= share]
            if small:
                for i in small:
                    w[i] += need[i]
                    rem -= need[i]
                    open_.remove(i)
                continue
            tot = sum(need[i] for i in open_)
            for i in open_:
                w[i] += rem * need[i] / tot
            rem = 0
        return w

    def _scaled(self, data, f):
        from reportlab.platypus import Paragraph
        from reportlab.lib.styles import ParagraphStyle
        cache = {}

        def sty(st):
            if st.name not in cache:
                cache[st.name] = ParagraphStyle(st.name + "_s", parent=st, fontSize=st.fontSize * f,
                                                leading=st.leading * f)
            return cache[st.name]
        out = []
        for row in data:
            nr = []
            for cell in row:
                if isinstance(cell, Paragraph):
                    import re
                    txt = re.sub(r"size=(['\"]?)(\d+(?:\.\d+)?)\1",
                                 lambda m: f"size={m.group(1)}{float(m.group(2)) * f:.1f}{m.group(1)}", cell.text)
                    nr.append(Paragraph(txt, sty(cell.style)))
                else:
                    nr.append(cell)
            out.append(nr)
        return out

    def table(self, head, rows, widths=None, total_row=False, zebra=True, auto=True):
        from reportlab.platypus import Table, TableStyle
        data = [[self.P(h, self.cb) for h in head]] + rows
        if auto or not widths:
            cw = self.auto_widths(data, widths)
            if self._last_min > self.FW:
                # δεν χωράνε ολόκληρες λέξεις → μικραίνουν λίγο τα γράμματα του πίνακα (όχι κάτω από 75%)
                f = max(0.75, self.FW / self._last_min * 0.98)
                data = self._scaled(data, f)
                cw = self.auto_widths(data, widths)
        else:
            sc = self.FW / sum(widths)
            cw = [w * sc for w in widths]
        t = Table(data, colWidths=cw, repeatRows=1)
        st = [("BACKGROUND", (0, 0), (-1, 0), self.navy),
              ("GRID", (0, 0), (-1, -1), 0.3, self.colors.HexColor("#c9d3df")),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
              ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5)]
        if zebra:
            for r in range(2, len(data), 2):
                st.append(("BACKGROUND", (0, r), (-1, r), self.colors.HexColor("#f8fafc")))
        if total_row:
            st.append(("BACKGROUND", (0, -1), (-1, -1), self.colors.HexColor("#eef2f7")))
        t.setStyle(TableStyle(st))
        return t

    def image(self, buf, w_in, h_in, width=None):
        from reportlab.platypus import Image
        w = width or self.FW
        return Image(buf, width=w, height=w * h_in / w_in)

    def photo_grid(self, store, items, cols=3):
        """items: [(path, caption)]"""
        from reportlab.platypus import Table, TableStyle, Image
        cw = self.FW / cols
        cells, row = [], []
        for path, cap in items:
            full = store.photo_path(path)
            if not os.path.exists(full):
                continue
            try:
                buf, (w, h) = _thumb(full)
            except Exception:
                continue
            iw = cw - 4 * self.mm
            ih = iw * h / w
            if ih > 48 * self.mm:
                ih = 48 * self.mm
                iw = ih * w / h
            row.append([Image(buf, width=iw, height=ih), self.para(cap)])
            if len(row) == cols:
                cells.append(row); row = []
        if row:
            row += [""] * (cols - len(row))
            cells.append(row)
        if not cells:
            return None
        t = Table(cells, colWidths=[cw] * cols)
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        return t

    def build(self, path, story, title):
        from reportlab.platypus import SimpleDocTemplate
        mm, W = self.mm, self.W
        colors = self.colors

        def footer(canv, doc):
            canv.saveState()
            canv.setFont("DejaVu", 7.5)
            canv.setFillColor(colors.HexColor("#777"))
            canv.setStrokeColor(colors.HexColor("#c9d3df"))
            canv.line(15 * mm, 12 * mm, W - 15 * mm, 12 * mm)
            canv.drawString(15 * mm, 8 * mm, f"{APP_NAME} v{APP_VERSION} · {CREDIT} · {TEAM}")
            canv.drawRightString(W - 15 * mm, 8 * mm, f"Σελίδα {doc.page}")
            canv.restoreState()

        doc = SimpleDocTemplate(path, pagesize=self.A4, leftMargin=15 * mm, rightMargin=15 * mm,
                                topMargin=14 * mm, bottomMargin=18 * mm, title=title, author=CREDIT)
        doc.build(story, onFirstPage=footer, onLaterPages=footer)


def _status_html(t):
    s = task_status(t)
    return f'<font color="{STATUS_COLOR[s]}"><b>{STATUS_LABEL[s]}</b></font>'


def _sched_rows(p, c):
    si = sched_info(p, c) if p["tasks"] else None
    if not si:
        return []
    v = f"{si['start']:%d/%m/%Y} – {si['finish']:%d/%m/%Y}"
    if si["done"]:
        v += f"  ·  ολοκληρώθηκε {si['forecast']:%d/%m/%Y}"
    elif si["delay"]:
        v += f"  ·  εκτίμηση λήξης {si['forecast']:%d/%m/%Y} (+{si['delay']} ημ.)"
    rows = [("Χρονοδιάγραμμα", v)]
    if si.get("title"):
        rows.append(("Πηγή χρονοδιαγράμματος", " ".join(si["title"].split())))
    return rows


def _crew_pdf_section(k, story, p, entries, title):
    """👷 Πίνακας προσωπικού ανά εργολάβο → ειδικότητα: ημέρες, ανθρωποημέρες, ανθρωποώρες."""
    sm = crew_summary(p, [x for x in entries if crew_lines(x)])
    if not sm:
        return
    rows = []
    by_sub = {}
    for (sub, trade), r in sm.items():
        by_sub.setdefault(sub, []).append((trade, r))
    for sub in sorted(by_sub, key=_nat_key):
        items = by_sub[sub]
        tn = sum(r["n"] for _t, r in items)
        tmh = sum(r["mh"] for _t, r in items)
        tdays = len(set().union(*[r["days"] for _t, r in items]))
        rows.append([k.P(f"<b>{_h(sub)}</b>"), k.P(f"<b>{tdays}</b>"), k.P(f"<b>{tn}</b>"), k.P(f"<b>{tmh:g}</b>")])
        for trade, r in sorted(items, key=lambda x: _nat_key(x[0])):
            rows.append([k.para("    " + trade), k.para(len(r["days"])), k.para(r["n"]), k.para(f"{r['mh']:g}")])
    tot_n = sum(r["n"] for r in sm.values())
    tot_mh = sum(r["mh"] for r in sm.values())
    rows.append([k.P("<b>ΣΥΝΟΛΟ</b>"), "", k.P(f"<b>{tot_n}</b>"), k.P(f"<b>{tot_mh:g}</b>")])
    story.append(k.P(title, k.h))
    story.append(k.table(["Εργολάβος / ειδικότητα", "Ημέρες", "Ανθρωποημέρες", "Ανθρωποώρες"], rows,
                         [60, 16, 22, 22], total_row=True))
    story.append(k.P(f"Ωράριο: {_h(hours_text(p).replace('⏰ ', ''))}. Ανθρωποώρες = άτομα × ώρες της ημέρας.", k.fn))


def build_full_pdf(path, store, p, opts):
    from reportlab.platypus import Spacer, PageBreak, KeepTogether, Table
    k = PdfKit()
    mm = k.mm
    c = Calc(p)
    unit_id = opts.get("unit")
    tasks = [t for t in p["tasks"] if not unit_id or t.get("unit") == unit_id]
    multi = len(p["units"]) > 1 and not unit_id
    story = []
    sub = f"Ημερομηνία έκθεσης: {dt.datetime.now():%d/%m/%Y %H:%M}"
    if unit_id:
        sub += f"  ·  Θεμέλιο/ζώνη: {c.unit_name.get(unit_id, '')}"
    story += k.header(p, "ΑΝΑΦΟΡΑ ΠΡΟΟΔΟΥ ΕΡΓΑΣΙΩΝ", sub, store)
    story.append(Spacer(1, 4 * mm))
    story.append(k.info_table([("Τοποθεσία", p.get("location")), ("Κύριος έργου", p.get("client")),
                               ("Ανάδοχος", p.get("contractor")), ("Υπεύθυνος", p.get("manager")),
                               ("Μέτρηση ημερών", DAY_MODES[c.mode] +
                                (f" – {len(c.stops)} ημέρες διακοπής εξαιρούνται" if c.stops else ""))] +
                              _sched_rows(p, c)))
    story.append(Spacer(1, 4 * mm))
    pct = c.overall(tasks)
    cnt = c.status_counts(tasks)
    s, e, span = c.span(tasks)
    sc = c.schedule(tasks)
    items = [(f"{pct:.1f}%", "Συνολική πρόοδος"), (f"{cnt['done']}/{len(tasks)}", "Ολοκληρωμένες"),
             (str(cnt["progress"]), "Σε εξέλιξη"), (str(span), "Ημέρες έργου")]
    if sc:
        items += [(f"{sc['planned']:.1f}%", "Προγρ. σήμερα"),
                  (f"{sc['delay']} ημ." if sc["delay"] else "0", "Καθυστέρηση")]
    else:
        items += [(str(cnt["todo"]), "Δεν ξεκίνησαν")]
    story.append(k.kpis(items))
    story.append(Spacer(1, 2 * mm))
    story.append(k.bar(pct))
    if s:
        txt = f"Περίοδος: {s:%d/%m/%Y} – {e:%d/%m/%Y}"
        if sc and sc["spi"]:
            txt += f"   ·   SPI (δείκτης χρονοδιαγράμματος): {sc['spi']:.2f}"
        story.append(Spacer(1, 1.5 * mm))
        story.append(k.P(txt, k.s))

    # Θεμέλια
    if multi:
        story.append(k.P("Πρόοδος ανά θεμέλιο / ζώνη", k.h))
        rows = []
        for u in c.units_summary():
            if not u["n"]:
                continue
            ts = u["tasks"]
            st_ = [parse_date(t["start"]) for t in ts if t.get("start")]
            rows.append([k.para(u["unit"]["name"]), k.para(str(u["n"])), k.para(str(u["done"])),
                         k.para(str(u["progress"])), k.para(f"{min(st_):%d/%m/%Y}" if st_ else "—"),
                         k.P(f"<b>{u['pct']:.1f}%</b>")])
        story.append(k.table(["Θεμέλιο / ζώνη", "Εργασίες", "Ολοκλ.", "Σε εξέλ.", "Έναρξη", "Πρόοδος"],
                             rows, [50, 16, 16, 16, 22, 20]))
        if opts.get("matrix", True):
            nu = len([u for u in c.units_summary() if u["n"]])
            hh = min(9.0, 1.8 + 0.28 * nu)
            story.append(Spacer(1, 3 * mm))
            story.append(KeepTogether(k.image(_fig_png(draw_matrix, c, tasks, 8.4, hh), 8.4, hh)))

    # Εργασίες
    story.append(k.P("Εργασίες", k.h))
    head = (["#"] + (["Θεμέλιο"] if multi else []) +
            ["Εργασία", "Βαρ.", "Ποσότητα", "Έναρξη", "Λήξη", "Ημ.", "Προγρ.", "Πρόοδος", "Συμβ.", "Κατάσταση"])
    rows = []
    for i, t in enumerate(tasks, 1):
        q = float(t.get("qty_total") or 0)
        qty = f"{c.qty_done(t):g}/{q:g} {t.get('uom', '')}" if q else "—"
        pd_ = c.plan_days(t)
        r = [k.para(i)] + ([k.para(c.unit_of(t))] if multi else []) + [
            k.para(t["name"]), k.para(wgt(t)), k.para(qty), k.para(fmt_short(t.get("start"))),
            k.para(fmt_short(t.get("end"))), k.para(c.days(t) if t.get("start") else "—"),
            k.para(pd_ if pd_ else "—"), k.para(f"{c.progress(t)}%"), k.para(f"{c.contribution(t, tasks):.1f}%"),
            k.P(_status_html(t))]
        rows.append(r)
    tot = [k.para("")] + ([k.para("")] if multi else []) + [
        k.P("<b>ΣΥΝΟΛΟ</b>"), k.P(f"<b>{Calc.total_weight(tasks)}</b>"), "", "", "", k.P(f"<b>{span}</b>"), "", "",
        k.P(f"<b>{pct:.1f}%</b>"), ""]
    rows.append(tot)
    widths = [5] + ([12] if multi else []) + [37, 7, 18, 14, 14, 7, 8, 10, 10, 22]
    story.append(k.table(head, rows, widths, total_row=True))
    story.append(k.P("Συμβολή = βαρύτητα × πρόοδος ÷ σύνολο βαρύτητας. Το άθροισμα δίνει τη συνολική πρόοδο. "
                     "Όπου υπάρχει ποσότητα, η πρόοδος βγαίνει από το ημερολόγιο.", k.fn))
    with_parts = [t for t in tasks if parts_of(t)]
    if with_parts:
        story.append(k.P("Ανάλυση εργασιών", k.h))
        rows = []
        for t in with_parts:
            d_, n_ = parts_counts(t)
            rows.append([k.P(f"<b>{_h(t['name'])}</b>" + (f"<br/><font size=7 color='#666'>{_h(c.unit_of(t))}</font>"
                                                            if multi else "")),
                         k.P(f"<b>✔ {d_}/{n_}</b>"), "", "", k.P(f"<b>{c.progress(t)}%</b>")])
            for key, under in path_tree(parts_of(t)):
                tw = sum(max(0.1, float(x.get("weight", 1) or 1)) for x in under) or 1
                pc = sum(part_pct(x) * max(0.1, float(x.get("weight", 1) or 1)) for x in under) / tw
                one = len(under) == 1 and tuple(task_path(under[0])) == key
                dn = sum(1 for x in under if x.get("end"))
                ss = [parse_date(x.get("start")) for x in under if parse_date(x.get("start"))]
                ee = [parse_date(x.get("end")) for x in under if parse_date(x.get("end"))]
                ind = "&nbsp;" * 5 * len(key)
                rows.append([k.P(f"{ind}{'' if one else '<b>'}{_h(key[-1])}{'' if one else '</b>'}"),
                             k.para(STATUS_LABEL[task_status(under[0])] if one else f"{dn}/{len(under)}"),
                             k.para(f"{min(ss):%d/%m/%y}" if ss else "—"),
                             k.para(f"{max(ee):%d/%m/%y}" if ee and dn == len(under) else "—"),
                             k.para(f"{pc:.0f}%")])
        story.append(k.table(["Εργασία / ανάλυση", "Κατάσταση", "Έναρξη", "Τέλος", "Πρόοδος"], rows, [78, 26, 20, 20, 18]))
        story.append(k.P("Η πρόοδος κάθε εργασίας με ανάλυση βγαίνει από τις υπο-εργασίες της (σταθμισμένα με το βάρος τους).",
                         k.fn))

    qcs = [t for t in tasks if is_qc(t)]
    if qcs:
        story.append(k.P("Ποιοτικοί έλεγχοι", k.h))
        rows = []
        for t in qcs:
            q = t["qc"]
            qs = qc_status(t)
            col = {"pass": "#1e8449", "fail": "#c0392b"}.get(qs, "#7d3c98")
            rows.append([k.para(c.unit_of(t)), k.P(f"<b>{_h(q.get('type', ''))}</b><br/><font size=7>{_h(t['name'])}</font>"),
                         k.para(fmt_date(q.get("date")) if qs != "pending" else "—"),
                         k.para(q.get("value", "") or "—"), k.para(q.get("limit", "") or "—"),
                         k.P(f"<font color='{col}'><b>{_h(QC_LABEL[qs].split(' ', 1)[1])}</b></font>")])
        story.append(k.table(["Θεμέλιο", "Έλεγχος", "Ημερ.", "Μέτρηση", "Όριο", "Αποτέλεσμα"], rows,
                             [24, 34, 12, 16, 16, 14], auto=True))
        story.append(k.P("Οι εργασίες μετά από έναν έλεγχο ξεκινούν μόνο όταν ο έλεγχος περάσει.", k.fn))

    # Διαγράμματα
    if tasks:
        story.append(PageBreak())
        story.append(k.P("Διαγράμματα", k.h))
        half = k.FW / 2
        story.append(Table([[k.image(_fig_png(draw_progress_donut, c, tasks, 4.2, 3.3), 4.2, 3.3, half),
                             k.image(_fig_png(draw_status_pie, c, tasks, 4.2, 3.3), 4.2, 3.3, half)]],
                           colWidths=[half, half]))
        story.append(k.image(_fig_png(draw_scurve, c, tasks, 8.4, 3.4), 8.4, 3.4))
        story.append(k.image(_fig_png(draw_weight_pie, c, tasks, 8.4, 3.2), 8.4, 3.2))
        n = len(c.task_names(tasks)) if multi else len(tasks)
        hh = min(6.5, 1.4 + 0.33 * n)
        story.append(KeepTogether(k.image(_fig_png(draw_days_bar, c, tasks, 8.4, hh), 8.4, hh)))
        gr = [t for t in tasks if t.get("start") or t.get("plan_start")]
        if gr:
            nn = len(p["units"]) if (len(gr) > 30 and multi) else len(gr)
            hh = min(9.5, 1.5 + 0.27 * nn)
            story.append(KeepTogether(k.image(_fig_png(draw_gantt, c, tasks, 8.4, hh), 8.4, hh)))

    # Ημέρες διακοπής
    stops = sorted(p.get("stop_days", []), key=lambda x: x.get("date", ""))
    if stops:
        story.append(k.P("Ημέρες διακοπής (δεν μετράνε)", k.h))
        rows = [[k.para(fmt_date(x["date"])), k.para(GR_DAYS[parse_date(x["date"]).weekday()]),
                 k.para(x.get("reason", "")),
                 k.para(weather_short(p.get("weather", {}).get(x["date"])).split("  ", 1)[-1]
                        if p.get("weather", {}).get(x["date"]) else "")] for x in stops if parse_date(x.get("date"))]
        story.append(k.table(["Ημερομηνία", "Ημέρα", "Αιτία", "Καιρός"], rows, [22, 12, 70, 50]))

    # Ημερολόγιο
    if opts.get("log"):
        ids = {t["id"] for t in tasks}
        log = sorted([x for x in p.get("log", []) if x.get("task") in ids], key=lambda x: x.get("date", ""))
        if log:
            story.append(k.P("Ημερήσιο ημερολόγιο", k.h))
            rows = []
            ld = [parse_date(x["date"]) for x in log if parse_date(x.get("date"))]
            nwl = [{"_nw": kd, "date": d_.isoformat(), "reason": why}
                   for d_, kd, why in nonwork_days(p, min(ld), max(ld), weekly=False)] if ld else []
            for x in sorted(log + nwl, key=lambda x: (x.get("date", ""), 0 if x.get("_nw") else 1)):
                if x.get("_nw"):
                    lab = "ΔΙΑΚΟΠΗ" if x["_nw"] == "stop" else "ΑΡΓΙΑ"
                    col_ = "#c0392b" if x["_nw"] == "stop" else "#d35400"
                    rows.append([k.para(fmt_short(x["date"])),
                                 k.P(f"<font color='{col_}'><b>{lab}:</b> {_h(x['reason'])} – δεν μετράει</font>"),
                                 "", "", "", "", "", ""])
                    continue
                t = c.by_id[x["task"]]
                rows.append([k.para(fmt_short(x["date"])), k.para((c.unit_of(t) + " · " if multi else "") + t["name"]),
                             k.para(f"{float(x.get('qty') or 0):g} {t.get('uom', '')}" if x.get("qty") else
                                    (f"{x['pct']}%" if x.get("pct") not in (None, "", -1) else "—")),
                             k.para(crew_text(x)), k.para(entry_workers(x) or ""),
                             k.para(f"{man_hours(p, x):g}" if crew_lines(x) else ""), k.para(x.get("machines", "")),
                             k.para(x.get("notes", ""))])
            story.append(k.table(["Ημερ.", "Εργασία", "Ποσ./%", "Προσωπικό", "Άτ.", "Ανθρ.ώρες", "Μηχανήματα",
                                  "Σημειώσεις"], rows, [14, 44, 16, 36, 7, 10, 22, 30]))
            _crew_pdf_section(k, story, p, log, "Προσωπικό ανά εργολάβο και ειδικότητα")

    # Σημειώσεις
    notes_t = [(t, t.get("notes", "").strip()) for t in tasks if t.get("notes", "").strip()]
    if p.get("notes", "").strip() or notes_t:
        story.append(k.P("Σημειώσεις", k.h))
        if p.get("notes", "").strip():
            story.append(k.para(p["notes"], k.n))
            story.append(Spacer(1, 2 * mm))
        for t, nt in notes_t:
            story.append(k.P(f"<b>{(c.unit_of(t) + ' · ') if multi else ''}{t['name']}:</b> " +
                             nt.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br/>"), k.n))

    # Φωτογραφίες
    if opts.get("photos"):
        ph = [(f["file"], f"{(c.unit_of(t) + ' · ') if multi else ''}{t['name']}\n{fmt_date(f.get('date'))}"
               + (f" – {f['caption']}" if f.get("caption") else ""))
              for t in tasks for f in t.get("photos", [])]
        grid = k.photo_grid(store, ph)
        if grid:
            story.append(PageBreak())
            story.append(k.P("Φωτογραφίες", k.h))
            story.append(grid)

    k.build(path, story, f"Αναφορά προόδου – {p['name']}")


def build_weekly_pdf(path, store, p, d1, d2, opts):
    from reportlab.platypus import Spacer, KeepTogether
    k = PdfKit()
    mm = k.mm
    c = Calc(p)
    tasks = p["tasks"]
    multi = len(p["units"]) > 1
    story = k.header(p, "ΕΒΔΟΜΑΔΙΑΙΑ ΑΝΑΦΟΡΑ ΠΡΟΟΔΟΥ", store=store, subtitle=
                     f"Περίοδος: {d1:%d/%m/%Y} – {d2:%d/%m/%Y}  ·  Έκδοση: {dt.datetime.now():%d/%m/%Y %H:%M}")
    story.append(Spacer(1, 4 * mm))
    before = c.overall_actual_at(tasks, d1 - dt.timedelta(days=1))
    after = c.overall_actual_at(tasks, min(d2, c.today)) if d2 < c.today else c.overall(tasks)
    started = [t for t in tasks if parse_date(t.get("start")) and d1 <= parse_date(t["start"]) <= d2]
    finished = [t for t in tasks if parse_date(t.get("end")) and d1 <= parse_date(t["end"]) <= d2]
    stops_in = sorted(d for d in c.stops if d1 <= d <= d2)
    work = count_days(d1, d2, c.mode, c.stops)
    story.append(k.kpis([(f"{before:.1f}%", f"Πρόοδος {d1 - dt.timedelta(days=1):%d/%m}"),
                         (f"{after:.1f}%", f"Πρόοδος {d2:%d/%m}"), (f"+{after - before:.1f}%", "Μεταβολή"),
                         (str(len(started)), "Ξεκίνησαν"), (str(len(finished)), "Ολοκληρώθηκαν"),
                         (f"{work}", "Εργάσιμες ημ.")]))
    story.append(Spacer(1, 2 * mm))
    story.append(k.bar(after))
    sc = c.schedule(tasks)
    if sc:
        story.append(Spacer(1, 1.5 * mm))
        story.append(k.P(f"Πρόγραμμα σήμερα: {sc['planned']:.1f}%  ·  Πραγματική: {sc['actual']:.1f}%  ·  " +
                         (f"<font color='#e74c3c'><b>Καθυστέρηση {sc['delay']} ημ.</b></font>" if sc["delay"]
                          else "<font color='#27ae60'><b>Εντός προγράμματος</b></font>"), k.s))

    def nm(t):
        return (c.unit_of(t) + " · " if multi else "") + t["name"]

    story.append(k.P("Τι έγινε την περίοδο", k.h))
    rows = []
    for t in tasks:
        s_, e_ = parse_date(t.get("start")), parse_date(t.get("end"))
        if not s_ or s_ > d2 or (e_ and e_ < d1):
            continue
        p0 = c.actual_at(t, d1 - dt.timedelta(days=1))
        p1 = c.actual_at(t, d2) if d2 < c.today else c.progress(t)
        q = float(t.get("qty_total") or 0)
        qw = c.qty_done(t, d2) - c.qty_done(t, d1 - dt.timedelta(days=1))
        note = "Ξεκίνησε & ολοκληρώθηκε" if t in started and t in finished else \
            "Ξεκίνησε" if t in started else "Ολοκληρώθηκε" if t in finished else "Συνέχεια"
        rows.append([k.para(nm(t)), k.para(note), k.para(f"{qw:g} {t.get('uom', '')}" if q else "—"),
                     k.para(f"{p0:.0f}% → {p1:.0f}%"), k.P(_status_html(t))])
    if rows:
        story.append(k.table(["Εργασία", "Γεγονός", "Ποσότητα περιόδου", "Πρόοδος", "Κατάσταση"], rows,
                             [62, 30, 26, 24, 24]))
    else:
        story.append(k.P("Δεν καταγράφηκε εργασία στην περίοδο.", k.n))

    # Ημέρα προς ημέρα
    story.append(k.P("Ημέρα προς ημέρα", k.h))
    rows = []
    d = d1
    while d <= d2:
        iso = d.isoformat()
        ents = [x for x in p.get("log", []) if x.get("date") == iso and x.get("task") in c.by_id]
        w = p.get("weather", {}).get(iso)
        wtxt = f"{wmo_plain(w.get('code'))} {w.get('tmin', 0):.0f}/{w.get('tmax', 0):.0f}°C {w.get('precip', 0):.1f}mm" if w else ""
        stop = next((s for s in p.get("stop_days", []) if s.get("date") == iso), None)
        what = "<br/>".join(
            f"• {nm(c.by_id[x['task']])}" +
            (f" – {float(x['qty']):g} {c.by_id[x['task']].get('uom', '')}" if x.get("qty") else "") +
            (f" – {_h(crew_text(x))} ({man_hours(p, x):g} ανθρ.ώρες)" if crew_lines(x) else "") +
            (f" – {x['notes']}" if x.get("auto") else "")
            for x in ents)
        if stop:
            what = f"<font color='#e74c3c'><b>ΔΙΑΚΟΠΗ:</b> {stop.get('reason', '')}</font>" + ("<br/>" + what if what else "")
        elif d in plan_holidays(p):
            what = "<font color='#d35400'><b>ΑΡΓΙΑ</b> (χρονοδιάγραμμα)</font>" + ("<br/>" + what if what else "")
        rows.append([k.para(f"{GR_DAYS[d.weekday()]} {d:%d/%m}"), k.para(wtxt), k.P(what or "—")])
        d += dt.timedelta(days=1)
    story.append(k.table(["Ημέρα", "Καιρός", "Εργασίες"], rows, [18, 36, 112]))
    wk = [x for x in p.get("log", []) if x.get("task") in c.by_id and parse_date(x.get("date"))
          and d1 <= parse_date(x["date"]) <= d2]
    _crew_pdf_section(k, story, p, wk, "Προσωπικό της εβδομάδας")

    # Επόμενη περίοδος
    n1, n2 = d2 + dt.timedelta(days=1), d2 + dt.timedelta(days=7)
    nxt = []
    for t in tasks:
        if task_status(t) == "done":
            continue
        ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
        if task_status(t) == "progress" or (ps and ps <= n2 and (not pe or pe >= n1)):
            nxt.append(t)
    blk = [k.P(f"Επόμενη εβδομάδα ({n1:%d/%m} – {n2:%d/%m})", k.h)]
    if nxt:
        rows = [[k.para(nm(t)), k.P(_status_html(t)), k.para(f"{c.progress(t)}%"),
                 k.para(f"{fmt_short(t.get('plan_start'))} – {fmt_short(t.get('plan_end'))}" if t.get("plan_start") else "—"),
                 k.para(", ".join(x["name"] for x in c.unfinished_deps(t)) or "—")] for t in nxt]
        blk.append(k.table(["Εργασία", "Κατάσταση", "Πρόοδος", "Πρόγραμμα", "Εκκρεμεί πρώτα"], rows,
                           [56, 24, 16, 34, 40]))
    else:
        blk.append(k.P("Δεν υπάρχουν προγραμματισμένες εργασίες.", k.n))
    story.append(KeepTogether(blk) if len(nxt) < 25 else blk[0])
    if len(nxt) >= 25:
        story.append(blk[1])

    if tasks:
        story.append(Spacer(1, 3 * mm))
        story.append(k.image(_fig_png(draw_scurve, c, tasks, 8.4, 3.2), 8.4, 3.2))

    if opts.get("photos"):
        ph = [(f["file"], f"{nm(t)}\n{fmt_date(f.get('date'))}" + (f" – {f['caption']}" if f.get("caption") else ""))
              for t in tasks for f in t.get("photos", [])
              if parse_date(f.get("date")) and d1 <= parse_date(f["date"]) <= d2]
        grid = k.photo_grid(store, ph)
        if grid:
            story.append(k.P("Φωτογραφίες περιόδου", k.h))
            story.append(grid)
    k.build(path, story, f"Εβδομαδιαία αναφορά – {p['name']}")


# ════════════════════════════════════════════════════════════════════
#  9. EXCEL
# ════════════════════════════════════════════════════════════════════
XL_HEAD = ["Θεμέλιο", "Εργασία", "Κατηγορία", "Βαρύτητα", "Μονάδα", "Ποσότητα",
           "Προγρ. Έναρξη", "Προγρ. Λήξη", "Έναρξη", "Λήξη", "Πρόοδος %"]


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).lower().strip()
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def _xl_key(h):
    h = _norm(h)
    if not h:
        return None
    plan = "προγρ" in h or "plan" in h
    if "θεμελ" in h or "ζων" in h or h == "unit":
        return "unit"
    if "εναρξ" in h or "start" in h:
        return "plan_start" if plan else "start"
    if "ληξ" in h or "end" in h:
        return "plan_end" if plan else "end"
    if "κατηγορ" in h:
        return "category"
    if "βαρ" in h or "weight" in h:
        return "weight"
    if "μοναδ" in h or "uom" in h:
        return "uom"
    if "ποσοτ" in h or "qty" in h:
        return "qty_total"
    if "προοδ" in h or "progress" in h:
        return "progress"
    if "εργασ" in h or "task" in h:
        return "name"
    return None


def excel_template(path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Εργασίες"
    ws.append(XL_HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E3A5F")
    base = dt.date.today()
    for ui in range(1, 3):
        d = base + dt.timedelta(days=(ui - 1) * 2)
        for x in DEFAULT_LIBRARY[:5]:
            e = d + dt.timedelta(days=x["days"] - 1)
            ws.append([f"Θ{ui}", x["name"], x["category"], x["weight"], x["uom"], None, d, e, None, None, None])
            d = e + dt.timedelta(days=1)
    for col, w in zip("ABCDEFGHIJK", [12, 38, 14, 10, 9, 10, 14, 14, 12, 12, 10]):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2, min_col=7, max_col=10):
        for c in row:
            c.number_format = "DD/MM/YYYY"
    wb.save(path)


def excel_import(path, p, chain=True):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Το φύλλο είναι κενό")
    hdr_i = None
    for i, r in enumerate(rows[:10]):
        keys = [_xl_key(x) for x in r]
        if "name" in keys:
            hdr_i, cols = i, keys
            break
    if hdr_i is None:
        raise ValueError("Δεν βρέθηκε στήλη «Εργασία» στις πρώτες 10 γραμμές")
    units = {u["name"]: u["id"] for u in p["units"]}
    added, last_in_unit = 0, {}
    for r in rows[hdr_i + 1:]:
        d = {cols[j]: v for j, v in enumerate(r) if j < len(cols) and cols[j]}
        name = str(d.get("name") or "").strip()
        if not name:
            continue
        un = str(d.get("unit") or "").strip() or p["units"][0]["name"]
        if un not in units:
            u = {"id": new_id(), "name": un}
            p["units"].append(u)
            units[un] = u["id"]
        t = {"id": new_id(), "unit": units[un], "name": nice_name(name),
             "category": str(d.get("category") or ""), "uom": str(d.get("uom") or "")}
        try:
            t["weight"] = max(1, min(10, int(float(d.get("weight") or 5))))
        except Exception:
            t["weight"] = 5
        try:
            t["qty_total"] = float(d.get("qty_total") or 0)
        except Exception:
            t["qty_total"] = 0
        for key in ("plan_start", "plan_end", "start", "end"):
            pd_ = parse_date(d.get(key))
            t[key] = pd_.isoformat() if pd_ else ""
        if t["end"] and not t["start"]:
            t["start"] = t["end"]
        try:
            pr = float(d.get("progress") or 0)
            t["progress"] = int(pr * 100 if 0 < pr <= 1 else pr)
        except Exception:
            t["progress"] = 0
        migrate_task(t, p)
        if chain and units[un] in last_in_unit:
            t["deps"] = [last_in_unit[units[un]]]
        last_in_unit[units[un]] = t["id"]
        p["tasks"].append(t)
        added += 1
    if len(p["units"]) > 1:
        p["units"] = [u for u in p["units"] if any(t.get("unit") == u["id"] for t in p["tasks"])] or p["units"][:1]
    return added


def excel_export(path, p):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    c = Calc(p)
    wb = Workbook()

    def sheet(ws, head, rows, widths):
        ws.append(head)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1E3A5F")
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = "A2"

    ws = wb.active
    ws.title = "Εργασίες"
    rows = []
    for t in p["tasks"]:
        rows.append([c.unit_of(t), t["name"], t.get("category", ""), wgt(t), t.get("uom", ""),
                     float(t.get("qty_total") or 0) or None, parse_date(t.get("plan_start")),
                     parse_date(t.get("plan_end")), parse_date(t.get("start")), parse_date(t.get("end")),
                     c.progress(t), c.days(t) if t.get("start") else None, c.plan_days(t) or None,
                     round(c.contribution(t, p["tasks"]), 2), STATUS_LABEL[task_status(t)], t.get("notes", "")])
    sheet(ws, XL_HEAD + ["Ημέρες", "Προγρ. ημέρες", "Συμβολή %", "Κατάσταση", "Σημειώσεις"], rows,
          [12, 38, 14, 9, 8, 10, 13, 13, 12, 12, 10, 8, 10, 10, 14, 30])
    for row in ws.iter_rows(min_row=2, min_col=7, max_col=10):
        for cell in row:
            cell.number_format = "DD/MM/YYYY"
    wp = [t for t in p["tasks"] if parts_of(t)]
    if wp:
        depth = max(len(task_path(x)) for t in wp for x in parts_of(t)) or 1
        rows_p = []
        for t in wp:
            for x in parts_of(t):
                pth = task_path(x)
                rows_p.append([c.unit_of(t), t["name"]] + [pth[i] if i < len(pth) else "" for i in range(depth)] +
                              [STATUS_LABEL[task_status(x)], round(part_pct(x)), parse_date(x.get("start")),
                               parse_date(x.get("end")), x.get("weight", 1)])
        wsp = wb.create_sheet("Ανάλυση")
        sheet(wsp, ["Θεμέλιο", "Εργασία"] + [f"Επίπεδο {i + 1}" for i in range(depth)] +
              ["Κατάσταση", "Πρόοδος %", "Έναρξη", "Τέλος", "Βάρος"], rows_p,
              [14, 36] + [16] * depth + [14, 10, 12, 12, 8])
        for row in wsp.iter_rows(min_row=2, min_col=depth + 5, max_col=depth + 6):
            for cell in row:
                cell.number_format = "DD/MM/YYYY"
    ws2 = wb.create_sheet("Θεμέλια")
    sheet(ws2, ["Θεμέλιο", "Εργασίες", "Ολοκληρωμένες", "Σε εξέλιξη", "Πρόοδος %"],
          [[u["unit"]["name"], u["n"], u["done"], u["progress"], round(u["pct"], 2)] for u in c.units_summary()],
          [16, 10, 14, 12, 12])
    ws3 = wb.create_sheet("Ημερολόγιο")
    lr = []
    for x in sorted(p.get("log", []), key=lambda x: x.get("date", "")):
        t = c.by_id.get(x.get("task"))
        if not t:
            continue
        lr.append([parse_date(x["date"]), c.unit_of(t), t["name"], x.get("qty") or None, t.get("uom", ""),
                   x.get("pct") if x.get("pct") not in (None, -1, "") else None, crew_text(x),
                   entry_workers(x) or None, entry_hours(p, x) if crew_lines(x) else None,
                   man_hours(p, x) or None, x.get("machines", ""), x.get("notes", "")])
    sheet(ws3, ["Ημερομηνία", "Θεμέλιο", "Εργασία", "Ποσότητα", "Μονάδα", "%", "Προσωπικό", "Άτομα", "Ώρες",
                "Ανθρωποώρες", "Μηχανήματα", "Σημειώσεις"], lr, [12, 12, 36, 10, 8, 6, 34, 7, 7, 11, 20, 30])
    wsc = wb.create_sheet("Προσωπικό")
    cr = []
    for x in sorted(p.get("log", []), key=lambda x: x.get("date", "")):
        t = c.by_id.get(x.get("task"))
        if not t:
            continue
        for y in crew_lines(x):
            hrs = float(y.get("hours") or 0) or entry_hours(p, x)
            cr.append([parse_date(x["date"]), y.get("sub", ""), y.get("trade", ""), int(y.get("n") or 0), hrs,
                       int(y.get("n") or 0) * hrs, c.unit_of(t), t["name"]])
    sheet(wsc, ["Ημερομηνία", "Εργολάβος", "Ειδικότητα", "Άτομα", "Ώρες", "Ανθρωποώρες", "Θεμέλιο", "Εργασία"], cr,
          [12, 24, 22, 8, 8, 12, 16, 36])
    for row in wsc.iter_rows(min_row=2, max_col=1):
        for cell in row:
            cell.number_format = "DD/MM/YYYY"
    for row in ws3.iter_rows(min_row=2, max_col=1):
        for cell in row:
            cell.number_format = "DD/MM/YYYY"
    ws4 = wb.create_sheet("Διακοπές")
    sheet(ws4, ["Ημερομηνία", "Αιτία"], [[parse_date(s["date"]), s.get("reason", "")]
                                        for s in sorted(p.get("stop_days", []), key=lambda x: x["date"])], [12, 40])
    ws5 = wb.create_sheet("Σύνοψη")
    sc = c.schedule(p["tasks"])
    for r in [["Έργο", p["name"]], ["Συνολική πρόοδος %", round(c.overall(p["tasks"]), 2)],
              ["Προγρ. σήμερα %", round(sc["planned"], 2) if sc else None],
              ["Καθυστέρηση (ημ.)", sc["delay"] if sc else None],
              ["Λήξη χρονοδιαγράμματος", (sched_info(p, c) or {}).get("finish")],
              ["Εκτίμηση λήξης", (sched_info(p, c) or {}).get("forecast")],
              ["Ημερομηνία", dt.date.today()], ["Πρόγραμμα", f"{APP_NAME} v{APP_VERSION} – {CREDIT}"]]:
        ws5.append(r)
    ws5.column_dimensions["A"].width = 22
    ws5.column_dimensions["B"].width = 40
    wb.save(path)


# ════════════════════════════════════════════════════════════════════
#  9b. ΧΡΟΝΟΔΙΑΓΡΑΜΜΑ MS PROJECT (.mpp / .xml / .mpx / Primavera …)
#      .xml (MSPDI) διαβάζεται κατευθείαν · .mpp κ.ά. μέσω MPXJ (Java):
#      τα πάντα κατεβαίνουν μόνα τους την 1η φορά (pip mpxj+JPype1, Java runtime).
# ════════════════════════════════════════════════════════════════════
MSP_EXT = ("mpp", "mpt", "mpx", "xml", "xer", "pmxml", "pp", "pod", "gan", "planner", "sdef", "cdpx", "fts", "prx")
MSP_FILTER = ("Χρονοδιάγραμμα (" + " ".join(f"*.{e} *.{e.upper()}" for e in MSP_EXT) +
              ");;MS Project (*.mpp *.xml *.mpx);;Όλα τα αρχεία (*.*)")

_MSP_HELPER = r'''
import sys
import mpxj, jpype
jpype.startJVM(convertStrings=True)
try:
    from org.mpxj.reader import UniversalProjectReader
    from org.mpxj.mspdi import MSPDIWriter
except Exception:
    from net.sf.mpxj.reader import UniversalProjectReader
    from net.sf.mpxj.mspdi import MSPDIWriter
p = None
cs = sys.argv[3] if len(sys.argv) > 3 else ""
if cs and sys.argv[1].lower().endswith(".xer"):
    # Primavera XER: η κωδικοποίηση βρέθηκε αυτόματα (UTF-8 / Windows-1253 ελληνικά / …)
    try:
        try:
            from org.mpxj.primavera import PrimaveraXERFileReader
        except Exception:
            from net.sf.mpxj.primavera import PrimaveraXERFileReader
        from java.nio.charset import Charset
        r = PrimaveraXERFileReader()
        try:
            r.setCharset(Charset.forName(cs))
        except Exception:
            r.setEncoding(cs)
        p = r.read(sys.argv[1])
    except Exception as ex:
        sys.stderr.write("XER charset fallback: %s\n" % ex)
        p = None
elif cs and sys.argv[1].lower().endswith(".mpx"):
    try:
        try:
            from org.mpxj.mpx import MPXReader
        except Exception:
            from net.sf.mpxj.mpx import MPXReader
        from java.nio.charset import Charset
        r = MPXReader()
        r.setCharset(Charset.forName(cs))
        p = r.read(sys.argv[1])
    except Exception as ex:
        sys.stderr.write("MPX charset fallback: %s\n" % ex)
        p = None
if p is None:
    p = UniversalProjectReader().read(sys.argv[1])
if p is None:
    sys.stderr.write("UNSUPPORTED")
    sys.exit(3)
MSPDIWriter().write(p, sys.argv[2])
'''


def detect_text_encoding(path):
    """Αυτόματη αναγνώριση κωδικοποίησης αρχείου κειμένου (XER/MPX/CSV): BOM → UTF-8 → ελληνικά Windows-1253 →
    ISO-8859-7 → Windows-1252. Επιστρέφει όνομα charset για Java/Python."""
    try:
        with open(path, "rb") as fh:
            b = fh.read(4 * 1024 * 1024)
    except Exception:
        return "UTF-8"
    if b.startswith(b"\xef\xbb\xbf"):
        return "UTF-8"
    if b.startswith(b"\xff\xfe") or b.startswith(b"\xfe\xff"):
        return "UTF-16"
    try:
        b.decode("utf-8")
        return "UTF-8"
    except UnicodeDecodeError:
        pass
    hi = sum(1 for c in b if c >= 0x80)
    if not hi:
        return "UTF-8"

    def greek_share(enc):
        try:
            t = b.decode(enc, errors="strict")
        except UnicodeDecodeError:
            t = b.decode(enc, errors="replace")
            bad = t.count("\ufffd")
        else:
            bad = 0
        g = sum(1 for ch in t if "\u0370" <= ch <= "\u03ff")
        return g - 5 * bad
    best = max((("windows-1253", greek_share("cp1253")), ("ISO-8859-7", greek_share("iso-8859-7"))),
               key=lambda x: x[1])
    if best[1] > hi * 0.5:
        return best[0]
    return "windows-1252"


def _msp_dt(s):
    try:
        return dt.datetime.fromisoformat(str(s)[:19]).date() if s else None
    except Exception:
        return parse_date(s)


def _xml_dur_min(s):
    import re
    m = re.match(r"-?PT(\d+(?:\.\d+)?)H(\d+(?:\.\d+)?)M(\d+(?:\.\d+)?)S", s or "")
    return float(m.group(1)) * 60 + float(m.group(2)) + float(m.group(3)) / 60 if m else 0.0


def msp_parse_xml(path):
    """MS Project XML (MSPDI) → dict με εργασίες, ημερομηνίες, ημερολόγιο."""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    tag = root.tag.rsplit("}", 1)[-1]
    if tag != "Project":
        raise ValueError("NOT_MSPDI")
    ns = root.tag[:root.tag.index("}") + 1] if root.tag.startswith("{") else ""

    def g(el, name):
        x = el.find(ns + name)
        return (x.text or "").strip() if x is not None and x.text else ""

    mpd = float(g(root, "MinutesPerDay") or 480) or 480
    out = {"title": g(root, "Title") or g(root, "Name") or os.path.splitext(os.path.basename(path))[0],
           "start": _msp_dt(g(root, "StartDate")), "finish": _msp_dt(g(root, "FinishDate")),
           "status": _msp_dt(g(root, "StatusDate")), "sat": None, "sun": None, "holidays": [], "tasks": []}
    cals = {g(c, "UID"): c for c in root.iter(ns + "Calendar")}

    def week(cal, depth=0):
        sat = sun = None
        for wd in cal.iter(ns + "WeekDay"):
            if wd.find(ns + "TimePeriod") is not None:
                continue
            t, w = g(wd, "DayType"), g(wd, "DayWorking")
            if t == "1":
                sun = w == "1"
            elif t == "7":
                sat = w == "1"
        base = cals.get(g(cal, "BaseCalendarUID"))
        if (sat is None or sun is None) and base is not None and depth < 5:
            bs, bu = week(base, depth + 1)
            sat = bs if sat is None else sat
            sun = bu if sun is None else sun
        return sat, sun

    cal = cals.get(g(root, "CalendarUID"))

    def work_time(c_, depth=0):
        """Ωράριο εργάσιμης ημέρας (π.χ. 08:00–17:00 με 1 ώρα διάλειμμα) από το ημερολόγιο."""
        for wd in c_.iter(ns + "WeekDay"):
            if g(wd, "DayWorking") != "1" or g(wd, "DayType") in ("0", "1", "7"):
                continue
            spans = []
            for wt in wd.iter(ns + "WorkingTime"):
                a_, b_ = g(wt, "FromTime")[:5], g(wt, "ToTime")[:5]
                if a_ and b_:
                    spans.append((a_, b_))
            if spans:
                mins = sum(_hm(b_, "17:00") - _hm(a_, "08:00") for a_, b_ in spans)
                st_, en_ = min(a_ for a_, _ in spans), max(b_ for _, b_ in spans)
                return {"start": st_, "end": en_ if en_ != "00:00" else "24:00",
                        "break": max(0, _hm(en_, "17:00") - _hm(st_, "08:00") - mins)}
        base = cals.get(g(c_, "BaseCalendarUID"))
        return work_time(base, depth + 1) if base is not None and depth < 5 else None
    if cal is not None:
        out["sat"], out["sun"] = week(cal)
        try:
            out["work_time"] = work_time(cal)
        except Exception:
            out["work_time"] = None
        for ex in cal.iter(ns + "Exception"):
            if g(ex, "DayWorking") == "0":
                tp = ex.find(ns + "TimePeriod")
                if tp is not None:
                    d1, d2 = _msp_dt(g(tp, "FromDate")), _msp_dt(g(tp, "ToDate"))
                    if d1 and d2 and (d2 - d1).days < 40:
                        while d1 <= d2:
                            out["holidays"].append((d1, g(ex, "Name")))
                            d1 += dt.timedelta(days=1)
    res = {g(r, "UID"): g(r, "Name") for r in root.iter(ns + "Resource") if g(r, "Name")}
    t_res = {}
    for a in root.iter(ns + "Assignment"):
        rn = res.get(g(a, "ResourceUID"))
        if rn:
            t_res.setdefault(g(a, "TaskUID"), [])
            if rn not in t_res[g(a, "TaskUID")]:
                t_res[g(a, "TaskUID")].append(rn)
    stack = []
    rows = []
    for t in root.iter(ns + "Task"):
        uid = g(t, "UID")
        if not uid or g(t, "IsNull") == "1":
            continue
        rows.append((int(g(t, "ID") or 0), t))
    rows.sort(key=lambda x: x[0])
    for _, t in rows:
        lvl = int(g(t, "OutlineLevel") or 0)
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        uid = g(t, "UID")
        d = {"uid": uid, "id": g(t, "ID"), "wbs": g(t, "WBS") or g(t, "OutlineNumber"),
             "name": " ".join(g(t, "Name").split()), "level": lvl,
             "summary": g(t, "Summary") == "1", "milestone": g(t, "Milestone") == "1",
             "start": _msp_dt(g(t, "Start")), "finish": _msp_dt(g(t, "Finish")),
             "days": round(_xml_dur_min(g(t, "Duration")) / mpd, 2),
             "pct": int(float(g(t, "PercentComplete") or 0)),
             "act_start": _msp_dt(g(t, "ActualStart")), "act_finish": _msp_dt(g(t, "ActualFinish")),
             "preds": [g(pl, "PredecessorUID") for pl in t.findall(ns + "PredecessorLink") if g(pl, "PredecessorUID")],
             "links": [[g(pl, "PredecessorUID"), {"0": "FF", "1": "FS", "2": "SF", "3": "SS"}.get(g(pl, "Type") or "1", "FS"),
                        round(float(g(pl, "LinkLag") or 0) / 10.0 / mpd, 1)]
                       for pl in t.findall(ns + "PredecessorLink") if g(pl, "PredecessorUID")],
             "parents": [s[1] for s in stack], "notes": g(t, "Notes"),
             "critical": g(t, "Critical") == "1", "res": t_res.get(uid, []), "bl_start": None, "bl_finish": None}
        for bl in t.findall(ns + "Baseline"):
            if (g(bl, "Number") or "0") == "0":
                d["bl_start"], d["bl_finish"] = _msp_dt(g(bl, "Start")), _msp_dt(g(bl, "Finish"))
        out["tasks"].append(d)
        stack.append((lvl, uid))
    return out


def _java_major(java):
    try:
        r = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=30,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        import re
        m = re.search(r'version "(\d+)(?:\.(\d+))?', r.stderr + r.stdout)
        if not m:
            return 0
        a = int(m.group(1))
        return int(m.group(2) or 0) if a == 1 else a
    except Exception:
        return 0


def _java_home_of(java):
    try:
        r = subprocess.run([java, "-XshowSettings:properties", "-version"], capture_output=True, text=True, timeout=30,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        for ln in (r.stderr + r.stdout).splitlines():
            if "java.home =" in ln:
                return ln.split("=", 1)[1].strip()
    except Exception:
        pass
    return os.path.dirname(os.path.dirname(os.path.realpath(java)))


def msp_java_home():
    """Java ≥ 11 που υπάρχει ήδη (δικό μας ή του συστήματος) – αλλιώς None."""
    exe = "java.exe" if os.name == "nt" else "java"
    own = os.path.join(local_dir(), "java")
    if os.path.isdir(own):
        for r, _d, files in os.walk(own):
            if exe in files and os.path.basename(r) == "bin":
                return os.path.dirname(r)
    cands = []
    if os.environ.get("JAVA_HOME"):
        cands.append(os.path.join(os.environ["JAVA_HOME"], "bin", exe))
    w = shutil.which("java")
    if w:
        cands.append(w)
    for j in cands:
        if os.path.isfile(j) and _java_major(j) >= 11:
            return _java_home_of(j)
    return None


def msp_download_java(cb=None):
    """Κατεβάζει φορητό Java (Eclipse Temurin JRE 21, ~45 MB) στον φάκελο της εφαρμογής – μία φορά."""
    import platform
    import tarfile
    import zipfile
    osn = {"nt": "windows"}.get(os.name) or ("mac" if sys.platform == "darwin" else "linux")
    mach = platform.machine().lower()
    arch = "aarch64" if mach in ("arm64", "aarch64") else ("arm" if mach.startswith("arm") else "x64")
    urls = [f"https://api.adoptium.net/v3/binary/latest/21/ga/{osn}/{arch}/jre/hotspot/normal/eclipse?project=jdk"]
    try:
        rel = http_json("https://api.github.com/repos/adoptium/temurin21-binaries/releases/latest")
        key = f"jre_{arch}_{osn}_hotspot"
        for a in rel.get("assets", []):
            n = a.get("name", "")
            if key in n and (n.endswith(".zip") or n.endswith(".tar.gz")):
                urls.append(a["browser_download_url"])
    except Exception:
        pass
    dest = os.path.join(local_dir(), "java")
    tmp = os.path.join(local_dir(), "java_download.tmp")
    last = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as fh:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    b = r.read(1 << 16)
                    if not b:
                        break
                    fh.write(b)
                    got += len(b)
                    if cb:
                        cb(f"Κατέβασμα Java… {got / 1e6:.0f}" + (f" / {total / 1e6:.0f} MB" if total else " MB"),
                           int(got * 100 / total) if total else None)
            if cb:
                cb("Αποσυμπίεση Java…", None)
            shutil.rmtree(dest, ignore_errors=True)
            os.makedirs(dest, exist_ok=True)
            if zipfile.is_zipfile(tmp):
                with zipfile.ZipFile(tmp) as z:
                    z.extractall(dest)
            else:
                with tarfile.open(tmp) as z:
                    z.extractall(dest)
            os.remove(tmp)
            if os.name != "nt":
                for r_, _d, files in os.walk(dest):
                    if os.path.basename(r_) == "bin":
                        for f in files:
                            os.chmod(os.path.join(r_, f), 0o755)
            h = msp_java_home()
            if h:
                return h
        except Exception as ex:
            last = ex
    raise RuntimeError(f"Δεν κατέβηκε το Java ({last}). Ελέγξτε τη σύνδεση internet.")


def _py_console():
    py = sys.executable
    if os.name == "nt" and os.path.basename(py).lower() == "pythonw.exe":
        c = os.path.join(os.path.dirname(py), "python.exe")
        if os.path.isfile(c):
            py = c
    return py


def msp_convert(path, cb=None):
    """Οποιοδήποτε χρονοδιάγραμμα → MS Project XML (μέσω MPXJ). Επιστρέφει τη διαδρομή του XML."""
    importlib.invalidate_caches()
    if importlib.util.find_spec("mpxj") is None or importlib.util.find_spec("jpype") is None:
        if cb:
            cb("Εγκατάσταση αναγνώστη MS Project (μία φορά, 1–2 λεπτά)…", None)
        if not _pip_install(["mpxj", "JPype1"]):
            raise RuntimeError("Δεν εγκαταστάθηκε το πακέτο «mpxj». Χρειάζεται internet.")
        try:
            site.addsitedir(site.getusersitepackages())
        except Exception:
            pass
    home = msp_java_home()
    if not home:
        if cb:
            cb("Κατέβασμα Java (μία φορά, ~45 MB)…", 0)
        home = msp_download_java(cb)
    if cb:
        cb("Ανάγνωση χρονοδιαγράμματος…", None)
    import tempfile
    tdir = tempfile.mkdtemp(prefix="siteleader_msp_")
    out = os.path.join(tdir, "schedule.xml")
    env = dict(os.environ, JAVA_HOME=home)
    env["PATH"] = os.path.join(home, "bin") + os.pathsep + env.get("PATH", "")
    cs = detect_text_encoding(path) if path.lower().endswith((".xer", ".mpx")) else ""
    r = subprocess.run([_py_console(), "-c", _MSP_HELPER, os.path.abspath(path), out] + ([cs] if cs else []),
                       capture_output=True, text=True,
                       cwd=tdir, env=env, timeout=300, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode == 3:
        raise RuntimeError("Η μορφή του αρχείου δεν αναγνωρίστηκε.")
    if r.returncode != 0 or not os.path.isfile(out):
        err = [ln for ln in (r.stderr or "").splitlines() if ln.strip() and "Log4j" not in ln]
        if any("password" in ln.lower() for ln in err):
            raise RuntimeError("Το αρχείο έχει κωδικό. Ανοίξτε το στο MS Project και αποθηκεύστε το χωρίς κωδικό.")
        raise RuntimeError("Σφάλμα ανάγνωσης:\n" + "\n".join(err[-6:]))
    return out


def msp_read(path, cb=None):
    """Διαβάζει .mpp/.xml/.mpx/.xer… → dict χρονοδιαγράμματος."""
    if path.lower().endswith(".xml"):
        try:
            return msp_parse_xml(path)
        except ValueError:
            pass
    xmlp = msp_convert(path, cb)
    try:
        return msp_parse_xml(xmlp)
    finally:
        shutil.rmtree(os.path.dirname(xmlp), ignore_errors=True)


_MSP_DATES = ("start", "finish", "status")
_MSP_TDATES = ("start", "finish", "act_start", "act_finish", "bl_start", "bl_finish")


def _msp_dump(s):
    def iso(v):
        return v.isoformat() if isinstance(v, dt.date) else v
    out = {k: iso(v) for k, v in s.items() if k not in ("tasks", "holidays")}
    out["holidays"] = [[iso(d), n] for d, n in s.get("holidays", [])]
    out["tasks"] = [{k: iso(v) for k, v in t.items()} for t in s["tasks"]]
    return out


def _msp_load(d):
    s = dict(d)
    for k in _MSP_DATES:
        s[k] = parse_date(s.get(k))
    s["holidays"] = [(parse_date(a), b) for a, b in d.get("holidays", [])]
    s["tasks"] = []
    for t in d["tasks"]:
        t = dict(t)
        for k in _MSP_TDATES:
            t[k] = parse_date(t.get(k))
        t.setdefault("critical", False)
        t.setdefault("res", [])
        s["tasks"].append(t)
    return s


def msp_read_cached(path, cb=None):
    """Όπως msp_read, αλλά κρατά αντίγραφο: το ίδιο αρχείο ανοίγει αμέσως τη 2η φορά."""
    import hashlib
    ap = os.path.abspath(path)
    st = os.stat(ap)
    key = hashlib.sha1(ap.encode("utf-8")).hexdigest()[:16]
    cdir = os.path.join(local_dir(), "msp_cache")
    cf = os.path.join(cdir, key + ".json")
    sig = [int(st.st_mtime), st.st_size, 5]
    try:
        with open(cf, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        if d.get("sig") == sig:
            return _msp_load(d["s"])
    except Exception:
        pass
    s = msp_read(ap, cb)
    try:
        os.makedirs(cdir, exist_ok=True)
        with open(cf, "w", encoding="utf-8") as fh:
            json.dump({"sig": sig, "path": ap, "s": _msp_dump(s)}, fh, ensure_ascii=False)
    except Exception:
        pass
    return s


def msp_gantt_pdf(path, s, rows, title="", linked=None):
    """Gantt σε PDF A3 οριζόντιο (πολλές σελίδες). rows = λίστα εργασιών με τη σειρά που φαίνονται."""
    import matplotlib
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib.dates as md
    rows = [t for t in rows if t.get("start") and t.get("finish")]
    if not rows:
        raise ValueError("Δεν υπάρχουν εργασίες για εκτύπωση")
    d0 = min(t["start"] for t in rows) - dt.timedelta(days=2)
    d1 = max(t["finish"] for t in rows) + dt.timedelta(days=3)
    per = 42
    n_pages = (len(rows) + per - 1) // per
    sat_off, sun_off = s.get("sat") is False, s.get("sun") is not True
    with PdfPages(path) as pdf:
        for pg in range(n_pages):
            chunk = rows[pg * per:(pg + 1) * per]
            fig = Figure(figsize=(16.54, 11.69))
            fig.subplots_adjust(left=0.36, right=0.985, top=0.9, bottom=0.06)
            ax = fig.add_subplot(111)
            fig.text(0.015, 0.965, " ".join((title or s.get("title") or "").split())[:150], fontsize=13, weight="bold")
            fig.text(0.015, 0.94, f"{s['start']:%d/%m/%Y} → {s['finish']:%d/%m/%Y}   ·   {len(rows)} γραμμές   ·   "
                     f"σελίδα {pg + 1}/{n_pages}   ·   {dt.datetime.now():%d/%m/%Y %H:%M}" if s.get("start") and s.get("finish")
                     else f"σελίδα {pg + 1}/{n_pages}", fontsize=9, color="#555")
            n = len(chunk)
            d = d0
            while d <= d1:
                if (d.weekday() == 5 and sat_off) or (d.weekday() == 6 and sun_off):
                    ax.axvspan(md.date2num(d), md.date2num(d + dt.timedelta(days=1)), color="#eef1f5", lw=0)
                d += dt.timedelta(days=1)
            from matplotlib.transforms import blended_transform_factory
            tf = blended_transform_factory(fig.transFigure, ax.transData)
            for x_, lab, ha in ((0.015, "Εργασία", "left"), (0.262, "Έναρξη – Λήξη", "left"), (0.352, "Διάρκ.", "right")):
                ax.text(x_, per - 0.2, lab, transform=tf, ha=ha, va="bottom", fontsize=7.5, weight="bold", color="#1e3a5f",
                        clip_on=False)
            for i, t in enumerate(chunk):
                y = per - 1 - i
                x1, x2 = md.date2num(t["start"]), md.date2num(t["finish"] + dt.timedelta(days=1))
                ind = "   " * max(0, t["level"] - 1)
                fw = "bold" if t["summary"] else "normal"
                txt = f"{ind}{t.get('wbs', '')}  {t['name']}".rstrip()
                if i % 2 == 0:
                    ax.axhspan(y - 0.5, y + 0.5, color="#f6f8fb", lw=0, zorder=0)
                ax.text(0.015, y, (txt[:70] + "…") if len(txt) > 71 else txt, transform=tf,
                        ha="left", va="center", fontsize=7, weight=fw, color="#222", clip_on=False)
                ax.text(0.262, y, f"{t['start']:%d/%m/%y} – {t['finish']:%d/%m/%y}", transform=tf,
                        ha="left", va="center", fontsize=6.6, color="#555", clip_on=False)
                ax.text(0.352, y, f"{t['days']:g} ημ.", transform=tf, ha="right", va="center", fontsize=6.6,
                        color="#555", clip_on=False)
                if t["milestone"] or (not t["summary"] and t["days"] == 0):
                    ax.scatter([x1], [y], marker="D", s=40, color="#1e3a5f", zorder=3)
                elif t["summary"]:
                    ax.barh(y, x2 - x1, left=x1, height=0.22, color="#34495e", zorder=2)
                    ax.scatter([x1, x2], [y - 0.12, y - 0.12], marker="v", s=18, color="#34495e", zorder=3)
                else:
                    col = "#e74c3c" if t.get("critical") else "#2e86de"
                    ax.barh(y, x2 - x1, left=x1, height=0.55, color=col, alpha=0.85, zorder=2)
                    pct = (linked or {}).get(t["uid"], t.get("pct", 0)) or 0
                    if pct:
                        ax.barh(y, (x2 - x1) * min(100, pct) / 100, left=x1, height=0.22, color="#1e8449", zorder=3)
                    if t.get("bl_start") and t.get("bl_finish") and (t["bl_start"], t["bl_finish"]) != (t["start"], t["finish"]):
                        ax.barh(y - 0.38, md.date2num(t["bl_finish"] + dt.timedelta(days=1)) - md.date2num(t["bl_start"]),
                                left=md.date2num(t["bl_start"]), height=0.12, color="#95a5a6", zorder=2)
            td = dt.date.today()
            if d0 <= td <= d1:
                ax.axvline(md.date2num(td), color="#e74c3c", lw=1.2, ls="--", zorder=4)
            ax.set_ylim(-0.6, per - 0.4)
            ax.set_xlim(md.date2num(d0), md.date2num(d1))
            ax.set_yticks([])
            span = (d1 - d0).days
            ax.xaxis.set_major_locator(md.MonthLocator() if span > 120 else md.WeekdayLocator(byweekday=0))
            ax.xaxis.set_major_formatter(md.DateFormatter("%m/%Y" if span > 120 else "%d/%m"))
            if span <= 60:
                ax.xaxis.set_minor_locator(md.DayLocator())
            ax.xaxis.tick_top()
            ax.tick_params(axis="x", labelsize=7.5)
            ax.grid(axis="x", color="#d5dbe3", lw=0.6)
            for sp in ("right", "left", "bottom"):
                ax.spines[sp].set_visible(False)
            fig.text(0.985, 0.02, f"{APP_NAME} v{APP_VERSION} · {CREDIT}", ha="right", fontsize=7, color="#888")
            pdf.savefig(fig)


def msp_day_mode(s):
    if s.get("sat") is None and s.get("sun") is None:
        return None
    if s.get("sun"):
        return 0
    return 1 if s.get("sat") else 2


def msp_leaves(s, milestones=False):
    return [t for t in s["tasks"] if t["level"] >= 1 and not t["summary"] and t["start"] and t["finish"]
            and t["name"] and (milestones or not (t["milestone"] or t["days"] == 0))]


def _anc_short(name):
    import re
    m = re.search(r"\(([^()]{3,})\)\s*$", name or "")
    return m.group(1).strip() if m else name


def msp_unit_names(s, leaves):
    """Ομάδα (γονικό summary) κάθε εργασίας → όνομα θεμελίου/ζώνης, μοναδικό."""
    by = {t["uid"]: t for t in s["tasks"]}
    chains = {}
    for t in leaves:
        ch = tuple(u for u in t["parents"] if u in by and by[u]["level"] >= 1)
        chains[ch] = [by[u]["name"] for u in ch]
    depth = {k: 1 for k in chains}

    def label(k):
        names = chains[k]
        if not names:
            return "Γενικά"
        n = depth[k]
        parts = names[-n:]
        return " › ".join([_anc_short(x) for x in parts[:-1]] + [parts[-1]])

    for _ in range(8):
        seen = {}
        for k in chains:
            seen.setdefault(label(k), []).append(k)
        clash = [ks for ks in seen.values() if len(ks) > 1]
        if not clash:
            break
        grew = False
        for ks in clash:
            for k in ks:
                if depth[k] < len(chains[k]):
                    depth[k] += 1
                    grew = True
        if not grew:
            break
    return {k: label(k) for k in chains}, {t["uid"]: tuple(u for u in t["parents"] if u in by and by[u]["level"] >= 1)
                                           for t in leaves}


def _lib_tokens(s):
    return {w[:5] for w in _norm(s).replace("/", " ").replace("&", " ").split() if len(w) >= 4}


def msp_lib_match(name, library):
    tk = _lib_tokens(name)
    best, score = None, 0.0
    for x in library:
        lt = _lib_tokens(x["name"])
        if not lt:
            continue
        sc = len(tk & lt) / len(lt)
        if sc > score + 1e-9:
            best, score = x, sc
    if not best:
        return None
    first = _lib_tokens(best["name"].split()[0])
    return best if score >= 0.66 or (score >= 0.5 and first and first <= tk) else None


def msp_weights(leaves, mode="dur"):
    if mode != "dur":
        return {t["uid"]: 5 for t in leaves}
    ds = {t["uid"]: max(t["days"] or 0, 0.5) for t in leaves}
    mx = max(ds.values() or [1])
    return {u: max(1, min(10, int(round(10 * d / mx)))) for u, d in ds.items()}


def msp_apply(p, s, opts, library=()):
    """Περνά το χρονοδιάγραμμα s στο έργο p.
    opts: update(bool), weights('dur'|'equal'), units('groups'|'one'), skip(set uid), unit_names{key:name},
          progress(bool), day_mode(bool), file, mtime"""
    upd = bool(opts.get("update"))
    leaves = [t for t in msp_leaves(s) if t["uid"] not in opts.get("skip", set())]
    if not leaves:
        raise ValueError("Δεν βρέθηκαν εργασίες με ημερομηνίες στο χρονοδιάγραμμα.")
    if not upd:
        if p.get("_placeholder") or not p.get("name") or p["name"] == "Νέο έργο":
            p["name"] = " ".join((s.get("title") or "Έργο").split())
        p.pop("_placeholder", None)
    dm = msp_day_mode(s)
    if dm is not None and opts.get("day_mode", True):
        p["day_mode"] = dm
    mode = int(p.get("day_mode", 0))
    names, keyof = msp_unit_names(s, leaves)
    names.update(opts.get("unit_names") or {})
    names = {k: PATH_SEP.join(nice_name(" ".join(y.split())) for y in v.split("›") if y.strip()) or v
             for k, v in names.items()}
    one = opts.get("units") == "one"
    unit_by_name = {u["name"]: u["id"] for u in p["units"]}
    if not upd:
        empty = [u for u in p["units"] if not any(t.get("unit") == u["id"] for t in p["tasks"])]
        p["units"] = [u for u in p["units"] if u not in empty]
        unit_by_name = {u["name"]: u["id"] for u in p["units"]}

    def unit_id(name):
        if name not in unit_by_name:
            u = {"id": new_id(), "name": name}
            p["units"].append(u)
            unit_by_name[name] = u["id"]
        return unit_by_name[name]

    one_name = " ".join((s.get("title") or "Χρονοδιάγραμμα").split())[:60] if one else ""
    weights = msp_weights(leaves, opts.get("weights", "dur"))
    existing = {t.get("msp_uid"): t for t in p["tasks"] if t.get("msp_uid")} if upd else {}
    by_uid, added, updated, moved = {}, 0, 0, 0
    grp_unit = {}                       # ομάδα χρονοδιαγράμματος → θεμέλιο (ακόμα κι αν το μετονόμασες)
    for L in msp_leaves(s, True):
        if L["uid"] in existing and L["uid"] in keyof:
            grp_unit.setdefault(keyof[L["uid"]], existing[L["uid"]].get("unit"))
    for L in leaves:
        ps, pe = L["start"], L["finish"]
        t = existing.get(L["uid"])
        uname = one_name or names.get(keyof[L["uid"]], "Γενικά")
        if t is None:
            uid_ = grp_unit.get(keyof[L["uid"]]) if upd and not one_name else None
            if uid_ not in {u["id"] for u in p["units"]}:
                uid_ = unit_id(uname)
            t = {"id": new_id(), "msp_uid": L["uid"], "name": nice_name(L["name"]), "weight": weights[L["uid"]],
                 "unit": uid_}
            lib = msp_lib_match(L["name"], library)
            if lib:
                t["category"] = lib.get("category", "")
                t["uom"] = lib.get("uom", "")
                t["checklist"] = [{"text": c, "done": False} for c in lib.get("checklist", [])]
            migrate_task(t, p)
            if upd:                     # ενημέρωση: η νέα εργασία μπαίνει δίπλα στην προηγούμενή της, η σειρά σου μένει
                prev = None
                for L2 in leaves:
                    if L2["uid"] == L["uid"]:
                        break
                    if L2["uid"] in by_uid and by_uid[L2["uid"]].get("unit") == t["unit"]:
                        prev = by_uid[L2["uid"]]
                    elif L2["uid"] in existing and existing[L2["uid"]].get("unit") == t["unit"]:
                        prev = existing[L2["uid"]]
                same = [i for i, x in enumerate(p["tasks"]) if x.get("unit") == t["unit"]]
                k = (p["tasks"].index(prev) + 1) if prev in p["tasks"] else ((same[-1] + 1) if same else len(p["tasks"]))
                p["tasks"].insert(k, t)
            else:
                p["tasks"].append(t)
            added += 1
        else:
            if t.get("plan_start") != ps.isoformat() or t.get("plan_end") != pe.isoformat():
                moved += 1
            if nice_name(L["name"]) != nice_name(t.get("msp_name", L["name"])):   # άλλαξε στο MS Project
                t["name"] = nice_name(L["name"])
            updated += 1
        t["msp_name"] = L["name"]
        t["plan_start"], t["plan_end"] = ps.isoformat(), pe.isoformat()
        t["snet"] = ps.isoformat()          # οι ημερομηνίες του χρονοδιαγράμματος μένουν (οι συνδέσεις μόνο σπρώχνουν αργότερα)
        t["wbs"] = L.get("wbs", "")
        if opts.get("progress", True) and L["pct"] > 0 and not t.get("start"):
            t["start"] = (L["act_start"] or ps).isoformat()
            if L["pct"] >= 100:
                t["end"] = (L["act_finish"] or pe).isoformat()
                t["progress"] = 100
            else:
                t["progress"] = min(99, L["pct"])
        by_uid[L["uid"]] = t
    leaf_of = {}
    by = {x["uid"]: x for x in s["tasks"]}
    for L in leaves:
        for a in L["parents"]:
            leaf_of.setdefault(a, []).append(L["uid"])
    ref = dict(existing)                # για συνδέσεις και με εργασίες που δεν ενημερώθηκαν (ξετσεκαρισμένες)
    ref.update(by_uid)
    for L in leaves:
        deps, links = [], {}
        lk = {u: (ty, lag) for u, ty, lag in L.get("links") or []}
        for u in L["preds"]:
            for v in ([u] if u in ref else leaf_of.get(u, []) if by.get(u, {}).get("summary") else []):
                if v in ref and ref[v]["id"] not in deps and v != L["uid"]:
                    deps.append(ref[v]["id"])
                    ty, lag = lk.get(u, ("FS", 0))
                    if ty != "FS" or lag:
                        links[ref[v]["id"]] = {"t": ty, "lag": int(round(lag))}
        t = by_uid[L["uid"]]
        # οι δικές σου συνδέσεις μένουν· αντικαθίστανται μόνο όσες είχαν έρθει από το χρονοδιάγραμμα
        if "msp_deps" in t:
            old_msp = set(t["msp_deps"])
        else:                           # παλιά εισαγωγή: όσες δείχνουν σε εργασίες του χρονοδιαγράμματος
            msp_ids = {x["id"] for x in p["tasks"] if x.get("msp_uid")}
            old_msp = {d for d in t.get("deps", []) if d in msp_ids}
        mine = [d for d in t.get("deps", []) if d not in old_msp and d not in deps]
        my_links = {d: v for d, v in (t.get("links") or {}).items() if d in mine}
        t["deps"] = deps + mine
        links.update(my_links)
        t["links"] = links
        t["msp_deps"] = deps
    if not upd:
        order = {L["uid"]: i for i, L in enumerate(leaves)}
        p["tasks"].sort(key=lambda t: (0, order[t["msp_uid"]]) if t.get("msp_uid") in order else (1, 0))
    known = {L["uid"] for L in msp_leaves(s, True)}
    gone = sum(1 for t in p["tasks"] if t.get("msp_uid") and t["msp_uid"] not in known)
    used = {t.get("unit") for t in p["tasks"]}
    if len(p["units"]) > 1 and not upd:
        p["units"] = [u for u in p["units"] if u["id"] in used] or p["units"][:1]
    if not p["units"]:
        p["units"] = [{"id": new_id(), "name": "Γενικά"}]
    hol = [d for d, _n in s.get("holidays", [])]
    p["auto_sched"] = True
    if s.get("work_time") and (not upd or not p.get("work_hours")):
        wh = dict(DEFAULT_HOURS)
        wh.update(s["work_time"])
        p["work_hours"] = wh
    if not upd:
        p["auto_weight"] = opts.get("weights", "dur") == "dur"
    p["schedule"] = {"title": s.get("title", ""), "start": (s.get("start") or min(L["start"] for L in leaves)).isoformat(),
                     "finish": (s.get("finish") or max(L["finish"] for L in leaves)).isoformat(),
                     "status": s["status"].isoformat() if s.get("status") else "",
                     "file": opts.get("file", ""), "mtime": opts.get("mtime", 0),
                     "imported": dt.datetime.now().isoformat(timespec="seconds"), "tasks": len(leaves),
                     "holidays": [d.isoformat() for d in hol][:400]}
    return {"added": added, "updated": updated, "moved": moved, "gone": gone, "units": len(p["units"]),
            "tasks": len(leaves), "day_mode": mode}


def sched_info(p, c=None):
    """Αρχή/λήξη χρονοδιαγράμματος + εκτίμηση λήξης βάσει καθυστέρησης."""
    c = c or Calc(p)
    s = p.get("schedule") or {}
    pl = [t for t in p["tasks"] if t.get("plan_start") and t.get("plan_end")]
    ps = parse_date(s.get("start")) or (min(parse_date(t["plan_start"]) for t in pl) if pl else None)
    pe = parse_date(s.get("finish")) or (max(parse_date(t["plan_end"]) for t in pl) if pl else None)
    if not pe:
        return None
    sc = c.schedule(p["tasks"])
    delay = sc["delay"] if sc else 0
    done = p["tasks"] and all(t.get("end") for t in p["tasks"])
    fc = pe
    if done:
        fc = max(parse_date(t["end"]) for t in p["tasks"])
    else:
        fs = forecast(p, c.today)
        if fs:
            fc = max(max(b for _a, b in fs.values()), pe)
            delay = max(delay, count_days(pe + dt.timedelta(days=1), fc, c.mode, c.hol) if fc > pe else 0)
        elif delay:
            fc = add_work_days(next_work(pe + dt.timedelta(days=1), c.mode), delay, c.mode)
    today = c.today
    left = count_days(today, pe, c.mode) if today <= pe else -count_days(pe + dt.timedelta(days=1), today, c.mode)
    return {"start": ps, "finish": pe, "forecast": fc, "delay": delay, "left": left, "done": bool(done),
            "title": s.get("title", ""), "file": s.get("file", ""), "imported": s.get("imported", "")}


# ════════════════════════════════════════════════════════════════════
#  10a. ΕΙΚΟΝΕΣ (όλες οι μορφές → αυτόματη περιστροφή / κόψιμο / σμίκρυνση / μετατροπή)
#       ΤΟΠΟΘΕΣΙΑ με αυτόματες προτάσεις (Open-Meteo)
# ════════════════════════════════════════════════════════════════════
IMG_EXT = ("png", "jpg", "jpeg", "jfif", "svg", "webp", "bmp", "gif", "tif", "tiff", "ico", "heic", "heif", "avif", "tga")
IMG_FILTER = "Όλες οι εικόνες (" + " ".join(f"*.{e} *.{e.upper()}" for e in IMG_EXT) + ");;Όλα τα αρχεία (*.*)"


def load_any_image(path):
    """Ανοίγει οποιαδήποτε εικόνα (και SVG / HEIC) → PIL Image RGBA, σωστά περιστραμμένη."""
    from PIL import Image as PILImage, ImageOps
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext == "svg":
        from PyQt6.QtSvg import QSvgRenderer
        from PyQt6.QtGui import QImage, QPainter
        from PyQt6.QtCore import QBuffer, QIODevice
        r = QSvgRenderer(path)
        if not r.isValid():
            raise ValueError("Μη έγκυρο SVG")
        sz = r.defaultSize()
        w, h = max(1, sz.width()), max(1, sz.height())
        k = 1600 / max(w, h)
        qi = QImage(int(w * k), int(h * k), QImage.Format.Format_ARGB32)
        qi.fill(0)
        pn = QPainter(qi)
        r.render(pn)
        pn.end()
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        qi.save(buf, "PNG")
        im = PILImage.open(io.BytesIO(bytes(buf.data())))
    else:
        if ext in ("heic", "heif", "avif"):
            try:
                import pillow_heif
                pillow_heif.register_heif_opener()
            except Exception:
                pass
        try:
            im = PILImage.open(path)
            im.load()
        except Exception:
            # τελευταία προσπάθεια μέσω Qt (π.χ. ICO / TGA που το Pillow δεν ανοίγει)
            from PyQt6.QtGui import QImage
            from PyQt6.QtCore import QBuffer, QIODevice
            qi = QImage(path)
            if qi.isNull():
                raise ValueError("Η εικόνα δεν αναγνωρίζεται")
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            qi.save(buf, "PNG")
            im = PILImage.open(io.BytesIO(bytes(buf.data())))
        if getattr(im, "n_frames", 1) > 1:
            im.seek(0)
        im = ImageOps.exif_transpose(im)
    return im.convert("RGBA")


def auto_crop(im, tol=18, pad=6):
    """Κόβει διάφανα ή μονόχρωμα (π.χ. λευκά) περιθώρια γύρω από το λογότυπο."""
    from PIL import ImageChops, Image as PILImage
    a = im.getchannel("A")
    if a.getextrema()[0] < 250:                          # έχει διαφάνεια
        box = a.point(lambda v: 255 if v > 10 else 0).getbbox()
    else:
        rgb = im.convert("RGB")
        bgc = rgb.getpixel((0, 0))
        diff = ImageChops.difference(rgb, PILImage.new("RGB", rgb.size, bgc)).convert("L")
        box = diff.point(lambda v: 255 if v > tol else 0).getbbox()
    if not box:
        return im
    l, t, r, b = box
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def prepare_logo(src, store, pid):
    """Λογότυπο → κόψιμο κενών, μέγιστο 900×450, PNG στον φάκελο δεδομένων (συγχρονίζεται κι αυτό)."""
    im = auto_crop(load_any_image(src))
    im.thumbnail((900, 450))
    d = os.path.join(store.dir, "photos", "_logos")
    os.makedirs(d, exist_ok=True)
    name = f"{pid}_{new_id()}.png"
    im.save(os.path.join(d, name), "PNG", optimize=True)
    return f"photos/_logos/{name}"


def prepare_photo(src, dst):
    """Φωτογραφία → σωστή περιστροφή, μέγιστο 2000 px, JPEG."""
    from PIL import Image as PILImage
    im = load_any_image(src)
    if im.mode == "RGBA":
        bg = PILImage.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    im.thumbnail((2000, 2000))
    im.save(dst, "JPEG", quality=88, optimize=True)


def geocode_many(name, n=8):
    q = urllib.parse.urlencode({"name": name, "count": n, "language": "el", "format": "json"})
    d = http_json("https://geocoding-api.open-meteo.com/v1/search?" + q)
    out = []
    for r in d.get("results") or []:
        parts = [r.get("name", ""), r.get("admin2") or "", r.get("admin1") or "", r.get("country") or ""]
        label = ", ".join(x for i, x in enumerate(parts) if x and x not in parts[:i])
        out.append((label, float(r["latitude"]), float(r["longitude"]), r.get("name", "")))
    return out


class PlaceEdit(QLineEdit):
    """Τοποθεσία: γράφεις «Πτολ» → προτείνει «Πτολεμαΐδα, Κοζάνη, Ελλάδα» → διαλέγεις → συντεταγμένες μόνες τους."""
    picked = pyqtSignal(float, float, str)

    def __init__(self, text=""):
        super().__init__(text)
        from PyQt6.QtWidgets import QCompleter
        from PyQt6.QtCore import QStringListModel
        self.setPlaceholderText("γράψτε π.χ. «Πτολ» και διαλέξτε από τη λίστα")
        self.model_ = QStringListModel(self)
        self.comp = QCompleter(self.model_, self)
        self.comp.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setCompleter(self.comp)
        self.results = []
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(350)
        self.timer.timeout.connect(self._search)
        self.textEdited.connect(lambda _t: self.timer.start())
        self.comp.activated[str].connect(self._chosen)
        self._bg = None
        self._seq = 0

    def _search(self):
        q = self.text().strip()
        if len(q) < 2:
            return
        self._seq += 1
        seq = self._seq

        def done(r, e):
            if seq != self._seq or e or r is None:
                return
            self.results = r
            self.model_.setStringList([x[0] for x in r])
            if r and self.hasFocus():
                self.comp.complete()
        self._bg = run_bg(self, lambda: geocode_many(q), done)

    def _chosen(self, label):
        for lab, lat, lon, short in self.results:
            if lab == label:
                QTimer.singleShot(0, lambda s=short: self.setText(s))
                self.picked.emit(lat, lon, lab)
                return


class LogoBox(QLabel):
    """Προεπισκόπηση λογοτύπου – δέχεται και σύρσιμο αρχείου (drag & drop)."""
    dropped = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setFixedSize(260, 110)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"border:2px dashed {T['border2']};border-radius:10px;background:{T['surface2']};"
                           f"color:{T['muted']};")
        self.setText("🖼 Σύρετε εδώ λογότυπο\n(οποιαδήποτε εικόνα)")

    def show_file(self, full):
        pm = QPixmap(full) if full and os.path.exists(full) else QPixmap()
        if pm.isNull():
            self.setPixmap(QPixmap())
            self.setText("🖼 Σύρετε εδώ λογότυπο\n(οποιαδήποτε εικόνα)")
        else:
            self.setPixmap(pm.scaled(240, 96, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if urls:
            self.dropped.emit(urls[0].toLocalFile())


# ════════════════════════════════════════════════════════════════════
#  10. ΔΙΑΛΟΓΟΙ
# ════════════════════════════════════════════════════════════════════
def qdate(d):
    d = parse_date(d) or dt.date.today()
    return QDate(d.year, d.month, d.day)


def make_date_edit(d=None):
    de = QDateEdit()
    de.setCalendarPopup(True)
    de.setDisplayFormat("dd/MM/yyyy")
    de.setDate(qdate(d))
    return de


def ok_cancel(dlg, ok_text="Αποθήκευση"):
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    bb.button(QDialogButtonBox.StandardButton.Ok).setText(ok_text)
    bb.button(QDialogButtonBox.StandardButton.Cancel).setText("Άκυρο")
    bb.rejected.connect(dlg.reject)
    return bb


def ask(parent, title, text):
    return QMessageBox.question(parent, title, text) == QMessageBox.StandardButton.Yes


class TaskDialog(QDialog):
    def __init__(self, win, p, task=None, prefill=None, unit_id=None, readonly=False):
        super().__init__(win)
        self.win, self.p = win, p
        self.store = win.store
        self.calc = Calc(p)
        self.mode = int(p.get("day_mode", 0))
        self.task = task
        t = copy.deepcopy(task) if task else {}
        if prefill and not task:
            t.update({"name": prefill["name"], "category": prefill.get("category", ""),
                      "weight": prefill.get("weight", 5), "uom": prefill.get("uom", ""),
                      "qty_total": prefill.get("qty", 0),
                      "checklist": [{"text": x, "done": False} for x in prefill.get("checklist", [])]})
            self._lib_days = int(prefill.get("days", 1) or 1)
        else:
            self._lib_days = 1
        self.t = t
        self.photos = list(t.get("photos", []))
        self.setWindowTitle("Εργασία" + (" (μόνο ανάγνωση)" if readonly else ""))
        self.setMinimumSize(520, 480)
        _scr = QApplication.primaryScreen().availableGeometry()
        self.resize(min(780, int(_scr.width() * 0.9)), min(600, int(_scr.height() * 0.9)))
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)

        # ── Γενικά
        g = QWidget(); gv = QVBoxLayout(g); f = QFormLayout(); gv.addLayout(f); gv.addStretch()
        self.cb_unit = QComboBox()
        for u in p["units"]:
            self.cb_unit.addItem(u["name"], u["id"])
        uid = t.get("unit") or unit_id or p["units"][0]["id"]
        self.cb_unit.setCurrentIndex(max(0, self.cb_unit.findData(uid)))
        f.addRow("Θεμέλιο / ζώνη:", self.cb_unit)
        self.cb_name = QComboBox(); self.cb_name.setEditable(True)
        self.cb_name.addItems([x["name"] for x in self.store.library])
        self.cb_name.setCurrentText(t.get("name", ""))
        self.cb_name.activated.connect(self._from_library)
        f.addRow("Εργασία:", self.cb_name)
        self.ed_cat = QLineEdit(t.get("category", "")); f.addRow("Κατηγορία:", self.ed_cat)
        self.sp_w = QSpinBox(); self.sp_w.setRange(1, 10); self.sp_w.setValue(wgt(t) if t else 5)
        self._w0 = self.sp_w.value()
        self.sp_w.setToolTip("1 = μικρή σημασία … 10 = πολύ μεγάλη σημασία στο σύνολο" + (
            "\nΒγαίνει αυτόματα από τη διάρκεια. Αν την αλλάξετε, μένει όπως τη βάλατε." if p.get("auto_weight") else ""))
        f.addRow("Βαρύτητα (1–10):", self.sp_w)
        self.cb_qc = QComboBox()
        self.cb_qc.addItem("— Όχι —", "")
        for q_ in QC_TYPES:
            self.cb_qc.addItem("🧪 " + q_, q_)
        q0 = (t.get("qc") or {}).get("type", "")
        if q0 and self.cb_qc.findData(q0) < 0:
            self.cb_qc.addItem("🧪 " + q0, q0)
        self.cb_qc.setCurrentIndex(max(0, self.cb_qc.findData(q0)))
        self.cb_qc.setToolTip("Ποιοτικός έλεγχος = πύλη: οι επόμενες εργασίες δεν ξεκινούν αν δεν περάσει")
        f.addRow("Ποιοτικός έλεγχος:", self.cb_qc)
        self.chk_s = QCheckBox("Ξεκίνησε στις:"); self.de_s = make_date_edit(t.get("start"))
        self.chk_s.setChecked(bool(t.get("start")))
        h = QHBoxLayout(); h.addWidget(self.chk_s); h.addWidget(self.de_s); h.addStretch(); f.addRow("Έναρξη:", h)
        self.chk_e = QCheckBox("Ολοκληρώθηκε στις:"); self.de_e = make_date_edit(t.get("end"))
        self.chk_e.setChecked(bool(t.get("end")))
        h = QHBoxLayout(); h.addWidget(self.chk_e); h.addWidget(self.de_e); h.addStretch(); f.addRow("Λήξη:", h)
        self.sl_p = QSlider(Qt.Orientation.Horizontal); self.sl_p.setRange(0, 99)
        self.sl_p.setValue(int(t.get("progress", 0) or 0))
        self.lbl_p = QLabel()
        h = QHBoxLayout(); h.addWidget(self.sl_p, 1); h.addWidget(self.lbl_p); f.addRow("Πρόοδος:", h)
        self.lbl_days = QLabel(); self.lbl_days.setStyleSheet(f"font-weight:bold;color:{T['primary']};")
        f.addRow("Διάρκεια:", self.lbl_days)
        self.ed_notes = QPlainTextEdit(t.get("notes", "")); self.ed_notes.setFixedHeight(70)
        f.addRow("Σημειώσεις:", self.ed_notes)
        tabs.addTab(g, "Γενικά")

        # ── Ποσότητες & πρόγραμμα
        q = QWidget(); qv = QVBoxLayout(q); f2 = QFormLayout(); qv.addLayout(f2); qv.addStretch()
        self.ed_uom = QComboBox(); self.ed_uom.setEditable(True)
        self.ed_uom.addItems(["", "m³", "m²", "m", "kg", "t", "τεμ."])
        self.ed_uom.setCurrentText(t.get("uom", ""))
        f2.addRow("Μονάδα μέτρησης:", self.ed_uom)
        self.sp_q = QDoubleSpinBox(); self.sp_q.setRange(0, 1e9); self.sp_q.setDecimals(2)
        self.sp_q.setSpecialValueText("— (χωρίς ποσότητα)")
        self.sp_q.setValue(float(t.get("qty_total") or 0))
        f2.addRow("Συνολική ποσότητα:", self.sp_q)
        done_q = self.calc.qty_done(task) if task else 0
        self.lbl_q = QLabel(f"Εκτελεσμένη (από ημερολόγιο): {done_q:g}")
        f2.addRow("", self.lbl_q)
        f2.addRow(QLabel("<i>Με ποσότητα, η πρόοδος βγαίνει αυτόματα από τις εγγραφές του ημερολογίου.</i>"))
        self.chk_plan = QCheckBox("Έχει πρόγραμμα")
        self.chk_plan.setChecked(bool(t.get("plan_start")))
        f2.addRow(self.chk_plan)
        self.de_ps = make_date_edit(t.get("plan_start"))
        f2.addRow("Προγρ. έναρξη:", self.de_ps)
        self.sp_pd = QSpinBox(); self.sp_pd.setRange(1, 3650); self.sp_pd.setSuffix(" ημέρες")
        pdays = self.calc.plan_days(t) if t.get("plan_start") else self._lib_days
        self.sp_pd.setValue(max(1, pdays))
        f2.addRow("Προγρ. διάρκεια:", self.sp_pd)
        self.lbl_pe = QLabel(); f2.addRow("Προγρ. λήξη:", self.lbl_pe)
        tabs.addTab(q, "Ποσότητα && Πρόγραμμα")

        # ── Εξαρτήσεις
        dw = QWidget(); dl = QVBoxLayout(dw)
        dl.addWidget(QLabel("Τσεκάρετε τις εργασίες που πρέπει να ολοκληρωθούν ΠΡΙΝ ξεκινήσει αυτή:"))
        self.chk_all_units = QCheckBox("Εμφάνιση εργασιών από όλα τα θεμέλια")
        dl.addWidget(self.chk_all_units)
        self.lst_deps = QListWidget(); dl.addWidget(self.lst_deps)
        self._deps = set(t.get("deps", []))
        self._links = copy.deepcopy(t.get("links") or {})
        lr = QHBoxLayout()
        self.lbl_link = QLabel("🔗 Σύνδεση με την επιλεγμένη:")
        self.cb_link = QComboBox()
        for k, v in LINK_TYPES.items():
            self.cb_link.addItem(v, k)
        self.cb_link.setToolTip("Τέλος → Έναρξη: ξεκινά όταν τελειώσει η άλλη (το συνηθισμένο)\n"
                                "Έναρξη → Έναρξη: ξεκινά μαζί (ή λίγες ημέρες μετά) την έναρξη της άλλης\n"
                                "Τέλος → Τέλος: τελειώνει μαζί με την άλλη\n"
                                "Έναρξη → Τέλος: τελειώνει όταν ξεκινά η άλλη")
        self.sp_lag = QSpinBox(); self.sp_lag.setRange(-60, 365); self.sp_lag.setSuffix(" εργάσιμες")
        self.sp_lag.setPrefix("+ ")
        self.sp_lag.setToolTip("Καθυστέρηση (ή επικάλυψη με αρνητικό) σε εργάσιμες ημέρες")
        lr.addWidget(self.lbl_link); lr.addWidget(self.cb_link, 1); lr.addWidget(self.sp_lag)
        dl.addLayout(lr)
        self.lbl_auto = WrapLabel("📅 Οι ημερομηνίες προγράμματος υπολογίζονται αυτόματα από τις συνδέσεις "
                                  "(μπορείτε να το κλείσετε από ⚙ Στοιχεία έργου).") if p.get("auto_sched") else None
        if self.lbl_auto:
            self.lbl_auto.setStyleSheet(f"color:{T['muted']};")
            dl.addWidget(self.lbl_auto)
        self.lst_deps.currentItemChanged.connect(self._link_load)
        self.cb_link.currentIndexChanged.connect(self._link_store)
        self.sp_lag.valueChanged.connect(self._link_store)
        self._link_load()
        self.chk_all_units.toggled.connect(self._fill_deps)
        self.cb_unit.currentIndexChanged.connect(self._fill_deps)
        tabs.addTab(dw, "Εξαρτήσεις")

        # ── Λίστα ελέγχου
        cw = QWidget(); cl = QVBoxLayout(cw)
        cl.addWidget(QLabel("Όλα τα σημεία πρέπει να είναι τσεκαρισμένα για να κλείσει η εργασία."))
        self.lst_chk = QListWidget(); cl.addWidget(self.lst_chk)
        for it in t.get("checklist", []):
            self._add_chk(it["text"], it.get("done"))
        h = QHBoxLayout()
        self.ed_newchk = QLineEdit(); self.ed_newchk.setPlaceholderText("Νέο σημείο ελέγχου…")
        self.ed_newchk.returnPressed.connect(self._new_chk)
        b1 = QPushButton("➕"); b1.clicked.connect(self._new_chk)
        b2 = QPushButton("🗑"); b2.clicked.connect(lambda: self.lst_chk.takeItem(self.lst_chk.currentRow()))
        b3 = QPushButton("✔ Όλα"); b3.clicked.connect(lambda: [self.lst_chk.item(i).setCheckState(Qt.CheckState.Checked)
                                                              for i in range(self.lst_chk.count())])
        for w in (self.ed_newchk, b1, b2, b3):
            h.addWidget(w)
        cl.addLayout(h)
        tabs.addTab(cw, "Λίστα ελέγχου")

        # ── Φωτογραφίες
        pw = QWidget(); pl = QVBoxLayout(pw)
        self.lst_ph = QListWidget(); self.lst_ph.setViewMode(QListView.ViewMode.IconMode)
        self.lst_ph.setIconSize(QSize(140, 105)); self.lst_ph.setResizeMode(QListView.ResizeMode.Adjust)
        self.lst_ph.setSpacing(6)
        self.lst_ph.itemDoubleClicked.connect(self._open_photo)
        pl.addWidget(self.lst_ph)
        h = QHBoxLayout()
        for txt, fn in (("📷 Προσθήκη φωτογραφιών", self._add_photos), ("✏️ Λεζάντα", self._caption),
                        ("🔍 Άνοιγμα", lambda: self._open_photo(self.lst_ph.currentItem())),
                        ("🗑 Αφαίρεση", self._del_photo)):
            b = QPushButton(txt); b.clicked.connect(fn); h.addWidget(b)
        pl.addLayout(h)
        tabs.addTab(pw, "Φωτογραφίες")
        self._fill_photos()

        bb = ok_cancel(self)
        bb.accepted.connect(self._ok)
        if readonly:
            bb.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        lay.addWidget(bb)

        for w in (self.chk_s, self.chk_e, self.chk_plan):
            w.toggled.connect(self._update)
        for w in (self.de_s, self.de_e, self.de_ps):
            w.dateChanged.connect(self._update)
        self.sl_p.valueChanged.connect(self._update)
        self.sp_q.valueChanged.connect(self._update)
        self.sp_pd.valueChanged.connect(self._update)
        if not task and not prefill:
            self._from_library()
        self._fill_deps()
        self._update()

    # deps
    def _fill_deps(self, *_):
        for i in range(self.lst_deps.count()):
            it = self.lst_deps.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                self._deps.add(it.data(Qt.ItemDataRole.UserRole))
            else:
                self._deps.discard(it.data(Qt.ItemDataRole.UserRole))
        self.lst_deps.clear()
        uid = self.cb_unit.currentData()
        my = self.task["id"] if self.task else None
        for t in self.p["tasks"]:
            if t["id"] == my:
                continue
            if not self.chk_all_units.isChecked() and t.get("unit") != uid and t["id"] not in self._deps:
                continue
            it = QListWidgetItem(f"{self.calc.unit_of(t)} · {t['name']}   [{STATUS_LABEL[task_status(t)]}]" +
                                 (self._link_txt(t["id"]) if t["id"] in self._links else ""))
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if t["id"] in self._deps else Qt.CheckState.Unchecked)
            self.lst_deps.addItem(it)

    def _sel_deps(self):
        self._fill_deps()
        return [i for i in self._deps if i in self.calc.by_id]

    def _link_txt(self, i):
        x = self._links.get(i) or {}
        ty, lag = x.get("t", "FS"), int(x.get("lag", 0) or 0)
        return f"   🔗 {LINK_TYPES.get(ty, ty)}" + (f" {lag:+d} ημ." if lag else "")

    def _link_load(self, *_):
        it = self.lst_deps.currentItem()
        on = it is not None
        for w in (self.cb_link, self.sp_lag):
            w.setEnabled(on)
            w.blockSignals(True)
        x = self._links.get(it.data(Qt.ItemDataRole.UserRole)) if on else None
        x = x or {}
        self.cb_link.setCurrentIndex(max(0, self.cb_link.findData(x.get("t", "FS"))))
        self.sp_lag.setValue(int(x.get("lag", 0) or 0))
        for w in (self.cb_link, self.sp_lag):
            w.blockSignals(False)

    def _link_store(self, *_):
        it = self.lst_deps.currentItem()
        if it is None:
            return
        i = it.data(Qt.ItemDataRole.UserRole)
        ty, lag = self.cb_link.currentData(), self.sp_lag.value()
        if ty == "FS" and not lag:
            self._links.pop(i, None)
        else:
            self._links[i] = {"t": ty, "lag": lag}
        if it.checkState() != Qt.CheckState.Checked:
            it.setCheckState(Qt.CheckState.Checked)
        base = it.text().split("   🔗")[0]
        it.setText(base + (self._link_txt(i) if i in self._links else ""))

    # checklist
    def _add_chk(self, text, done=False):
        it = QListWidgetItem(text)
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
        it.setCheckState(Qt.CheckState.Checked if done else Qt.CheckState.Unchecked)
        self.lst_chk.addItem(it)

    def _new_chk(self):
        if self.ed_newchk.text().strip():
            self._add_chk(self.ed_newchk.text().strip())
            self.ed_newchk.clear()

    def _checklist(self):
        return [{"text": self.lst_chk.item(i).text(),
                 "done": self.lst_chk.item(i).checkState() == Qt.CheckState.Checked}
                for i in range(self.lst_chk.count()) if self.lst_chk.item(i).text().strip()]

    # photos
    def _fill_photos(self):
        self.lst_ph.clear()
        for ph in self.photos:
            full = self.store.photo_path(ph["file"])
            pm = QPixmap(full)
            it = QListWidgetItem(QIcon(pm.scaled(140, 105, Qt.AspectRatioMode.KeepAspectRatio,
                                                 Qt.TransformationMode.SmoothTransformation)) if not pm.isNull()
                                 else QIcon(), f"{fmt_date(ph.get('date'))}\n{ph.get('caption', '')}")
            self.lst_ph.addItem(it)

    def _add_photos(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Φωτογραφίες", "", IMG_FILTER)
        if not files:
            return
        pid = self.p["id"]
        dst_dir = self.store.photo_dir(pid)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        for fpath in files:
            name = new_id() + ".jpg"
            try:
                prepare_photo(fpath, os.path.join(dst_dir, name))     # περιστροφή, σμίκρυνση, JPEG
            except Exception as ex:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self, "Φωτογραφία", f"Η εικόνα δεν ανοίγει:\n{fpath}\n{ex}")
                QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
                continue
            d = self._photo_date(fpath)
            self.photos.append({"file": f"photos/{pid}/{name}", "date": d.isoformat(), "caption": ""})
        QApplication.restoreOverrideCursor()
        self._fill_photos()

    @staticmethod
    def _photo_date(path):
        try:
            from PIL import Image as PILImage
            ex = PILImage.open(path).getexif()
            v = ex.get(36867) or ex.get(306)
            if not v:
                v = ex.get_ifd(0x8769).get(36867)
            if v:
                return dt.datetime.strptime(str(v)[:10], "%Y:%m:%d").date()
        except Exception:
            pass
        return dt.date.fromtimestamp(os.path.getmtime(path))

    def _caption(self):
        r = self.lst_ph.currentRow()
        if r < 0:
            return
        txt, ok = QInputDialog.getText(self, "Λεζάντα", "Λεζάντα φωτογραφίας:", text=self.photos[r].get("caption", ""))
        if ok:
            self.photos[r]["caption"] = txt.strip()
            self._fill_photos()

    def _open_photo(self, item):
        if item is None:
            return
        r = self.lst_ph.row(item)
        self.win.open_file(self.store.photo_path(self.photos[r]["file"]))

    def _del_photo(self):
        r = self.lst_ph.currentRow()
        if r >= 0 and ask(self, "Φωτογραφία", "Αφαίρεση της φωτογραφίας από την εργασία;"):
            self.photos.pop(r)
            self._fill_photos()

    # general
    def _from_library(self, *_):
        nm = self.cb_name.currentText()
        for x in self.store.library:
            if x["name"] == nm:
                self.ed_cat.setText(x.get("category", ""))
                self.sp_w.setValue(int(x.get("weight", 5)))
                self.ed_uom.setCurrentText(x.get("uom", ""))
                if not self.task:
                    self.sp_q.setValue(float(x.get("qty", 0) or 0))
                    self.sp_pd.setValue(int(x.get("days", 1) or 1))
                    if self.lst_chk.count() == 0:
                        for c in x.get("checklist", []):
                            self._add_chk(c)
                break

    def _update(self, *_):
        if self.chk_e.isChecked() and not self.chk_s.isChecked():
            self.chk_s.setChecked(True)
        started, done = self.chk_s.isChecked(), self.chk_e.isChecked()
        qty = self.sp_q.value() > 0
        self.de_s.setEnabled(started)
        self.de_e.setEnabled(done)
        self.sl_p.setEnabled(started and not done and not qty and not parts_of(self.t))
        if parts_of(self.t):
            self.sl_p.setToolTip("Η πρόοδος βγαίνει αυτόματα από την 🧩 ανάλυση της εργασίας")
        if done:
            self.lbl_p.setText("100% (ολοκληρώθηκε)")
        elif not started:
            self.lbl_p.setText("0% (δεν ξεκίνησε)")
        elif qty:
            dq = self.calc.qty_done(self.task) if self.task else 0
            self.lbl_p.setText(f"{min(99, int(dq / self.sp_q.value() * 100))}% (από ποσότητες)")
        else:
            self.lbl_p.setText(f"{self.sl_p.value()}%")
        if started:
            s = self.de_s.date().toPyDate()
            e = self.de_e.date().toPyDate() if done else dt.date.today()
            self.lbl_days.setText(f"{count_days(s, e, self.mode, self.calc.stops)} ημέρες"
                                  + ("" if done else " (μέχρι σήμερα)"))
        else:
            self.lbl_days.setText("—")
        on = self.chk_plan.isChecked()
        self.de_ps.setEnabled(on)
        self.sp_pd.setEnabled(on)
        if on:
            pe = add_work_days(next_work(self.de_ps.date().toPyDate(), self.mode), self.sp_pd.value(), self.mode)
            self.lbl_pe.setText(pe.strftime("%d/%m/%Y"))
        else:
            self.lbl_pe.setText("—")

    def _ok(self):
        if not self.cb_name.currentText().strip():
            QMessageBox.warning(self, "Εργασία", "Γράψτε ή διαλέξτε όνομα εργασίας.")
            return
        if self.chk_e.isChecked() and self.de_e.date() < self.de_s.date():
            QMessageBox.warning(self, "Ημερομηνίες", "Η λήξη δεν μπορεί να είναι πριν την έναρξη.")
            return
        was_done = bool(self.task and self.task.get("end"))
        if self.chk_e.isChecked() and not was_done:
            open_ = [c["text"] for c in self._checklist() if not c["done"]]
            if open_:
                QMessageBox.warning(self, "Λίστα ελέγχου",
                                    "Η εργασία δεν μπορεί να κλείσει – εκκρεμούν σημεία ελέγχου:\n\n• " +
                                    "\n• ".join(open_) + "\n\nΤσεκάρετέ τα στην καρτέλα «Λίστα ελέγχου».")
                return
        was_started = bool(self.task and self.task.get("start"))
        if self.chk_s.isChecked() and not was_started:
            pend = [self.calc.by_id[i] for i in self._sel_deps() if task_status(self.calc.by_id[i]) != "done"]
            if pend and not ask(self, "Εξαρτήσεις", "Δεν έχουν ολοκληρωθεί οι προαπαιτούμενες εργασίες:\n\n• " +
                                "\n• ".join(f"{self.calc.unit_of(t)} · {t['name']}" for t in pend) +
                                "\n\nΣυνέχεια παρ' όλα αυτά;"):
                return
        self.accept()

    def result_task(self):
        t = dict(self.task or {"id": new_id()})
        t["unit"] = self.cb_unit.currentData()
        t["name"] = nice_name(self.cb_name.currentText().strip())
        t["category"] = self.ed_cat.text().strip()
        t["weight"] = self.sp_w.value()
        t["start"] = self.de_s.date().toString(Qt.DateFormat.ISODate) if self.chk_s.isChecked() else ""
        t["end"] = self.de_e.date().toString(Qt.DateFormat.ISODate) if self.chk_e.isChecked() else ""
        t["progress"] = self.sl_p.value()
        t["uom"] = self.ed_uom.currentText().strip()
        t["qty_total"] = self.sp_q.value()
        if self.chk_plan.isChecked():
            ps = next_work(self.de_ps.date().toPyDate(), self.mode)
            t["plan_start"] = ps.isoformat()
            t["plan_end"] = add_work_days(ps, self.sp_pd.value(), self.mode).isoformat()
        else:
            t["plan_start"] = t["plan_end"] = ""
        t["deps"] = self._sel_deps()
        t["links"] = {i: v for i, v in self._links.items() if i in t["deps"]}
        qt_ = self.cb_qc.currentData()
        if qt_:
            q_ = dict(t.get("qc") or {})
            if q_.get("type") != qt_:
                q_ = {"type": qt_, "status": "pending", "history": q_.get("history", [])}
            t["qc"] = q_
        else:
            t.pop("qc", None)
        if self.sp_w.value() != self._w0:
            t["w_manual"] = True
        t["checklist"] = self._checklist()
        t["photos"] = self.photos
        t["notes"] = self.ed_notes.toPlainText()
        return t


class ProjectDialog(QDialog):
    def __init__(self, parent, p):
        super().__init__(parent)
        self.setWindowTitle("⚙ Στοιχεία έργου")
        self.setMinimumWidth(760)
        self.p = p
        self.store = getattr(parent, "store", None)
        self.logo_rel = p.get("logo", "")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("<h2>⚙ Στοιχεία έργου</h2>"))
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.ed_name = QPlainTextEdit(p.get("name", ""))
        self.ed_name.setPlaceholderText("π.χ. ΚΑΤΑΣΚΕΥΗ ΥΠΟΓΕΙΩΝ ΒΑΣΕΩΝ ΑΠΟ ΟΠΛΙΣΜΕΝΟ ΣΚΥΡΟΔΕΜΑ …")
        self.ed_name.setFixedHeight(68)
        self.ed_name.setStyleSheet("font-size:14px;font-weight:bold;")
        form.addRow("Όνομα έργου *:", self.ed_name)
        self.ed_loc = PlaceEdit(p.get("location", ""))
        self.ed_loc.picked.connect(self._picked)
        form.addRow("📍 Τοποθεσία:", self.ed_loc)
        self.lbl_coord = QLabel()
        self.lbl_coord.setStyleSheet(f"color:{T['muted']};")
        self.ed_lat = QLineEdit(str(p.get("lat", ""))); self.ed_lon = QLineEdit(str(p.get("lon", "")))
        self.ed_lat.setPlaceholderText("αυτόματα"); self.ed_lon.setPlaceholderText("αυτόματα")
        self.ed_lat.setMaximumWidth(110); self.ed_lon.setMaximumWidth(110)
        h = QHBoxLayout(); h.addWidget(QLabel("Πλ.")); h.addWidget(self.ed_lat); h.addWidget(QLabel("Μήκ."))
        h.addWidget(self.ed_lon); h.addWidget(self.lbl_coord, 1)
        form.addRow("Συντεταγμένες:", h)
        self.ed = {}
        for key, lbl in [("client", "Κύριος έργου:"), ("contractor", "Ανάδοχος:"), ("manager", "Υπεύθυνος:")]:
            e = QLineEdit(p.get(key, ""))
            self.ed[key] = e
            form.addRow(lbl, e)
        self.cb_mode = QComboBox(); self.cb_mode.addItems(DAY_MODES)
        self.cb_mode.setCurrentIndex(int(p.get("day_mode", 0)))
        form.addRow("Μέτρηση ημερών:", self.cb_mode)
        from PyQt6.QtWidgets import QTimeEdit
        from PyQt6.QtCore import QTime
        wh = work_hours_cfg(p)

        def tedit(v):
            te = QTimeEdit(QTime.fromString(v, "HH:mm")); te.setDisplayFormat("HH:mm")
            te.timeChanged.connect(self._wh_upd)
            return te
        self.te_s, self.te_e = tedit(wh["start"]), tedit(wh["end"])
        self.sp_brk = QSpinBox(); self.sp_brk.setRange(0, 240); self.sp_brk.setSuffix(" λεπτά διάλειμμα")
        self.sp_brk.setValue(int(wh.get("break") or 0)); self.sp_brk.valueChanged.connect(self._wh_upd)
        self.lbl_wh = QLabel(); self.lbl_wh.setStyleSheet(f"font-weight:bold;color:{T['primary']};")
        h = QHBoxLayout(); h.addWidget(self.te_s); h.addWidget(QLabel("έως")); h.addWidget(self.te_e)
        h.addWidget(self.sp_brk); h.addWidget(self.lbl_wh); h.addStretch()
        form.addRow("⏰ Ωράριο εργασίας:", h)
        self.ck_sat = QCheckBox("Διαφορετικό ωράριο το Σάββατο:")
        self.ck_sat.setChecked(bool(wh.get("sat"))); self.ck_sat.toggled.connect(self._wh_upd)
        self.te_ss, self.te_se = tedit(wh["sat_start"]), tedit(wh["sat_end"])
        h = QHBoxLayout(); h.addWidget(self.ck_sat); h.addWidget(self.te_ss); h.addWidget(QLabel("έως"))
        h.addWidget(self.te_se); h.addStretch()
        form.addRow("", h)
        self._wh_upd()
        self.ck_auto = QCheckBox("📅 Αυτόματες ημερομηνίες από τις συνδέσεις (όπως στο MS Project)")
        self.ck_auto.setChecked(bool(p.get("auto_sched")))
        self.ck_autow = QCheckBox("⚖ Αυτόματη βαρύτητα από τη διάρκεια")
        self.ck_autow.setChecked(bool(p.get("auto_weight")))
        form.addRow("Χρονοδιάγραμμα:", self.ck_auto)
        form.addRow("", self.ck_autow)
        self.sp_rain = QDoubleSpinBox(); self.sp_rain.setRange(0, 500); self.sp_rain.setSuffix(" mm")
        self.sp_rain.setValue(float(p.get("rain_mm", 10)))
        self.sp_frost = QDoubleSpinBox(); self.sp_frost.setRange(-40, 20); self.sp_frost.setSuffix(" °C")
        self.sp_frost.setValue(float(p.get("frost_c", -3)))
        h = QHBoxLayout(); h.addWidget(QLabel("Βροχή ≥")); h.addWidget(self.sp_rain)
        h.addWidget(QLabel("  ή ελάχιστη ≤")); h.addWidget(self.sp_frost); h.addStretch()
        form.addRow("Πρόταση διακοπής:", h)
        self.logo = LogoBox()
        self.logo.dropped.connect(self._set_logo)
        bl = QPushButton("🖼 Επιλογή λογοτύπου…"); bl.clicked.connect(self._logo)
        bx = QPushButton("✕ Αφαίρεση"); bx.clicked.connect(lambda: self._clear_logo())
        v = QVBoxLayout(); v.addWidget(bl); v.addWidget(bx)
        v.addWidget(QLabel(f"<small style='color:{T['muted']}'>PNG, JPG, SVG, WEBP, HEIC…<br>"
                           "κόβονται αυτόματα τα κενά<br>και μικραίνει για το PDF</small>"))
        v.addStretch()
        h = QHBoxLayout(); h.addWidget(self.logo); h.addLayout(v); h.addStretch()
        form.addRow("Λογότυπο (PDF):", h)
        self.ed_notes = QPlainTextEdit(p.get("notes", "")); self.ed_notes.setFixedHeight(64)
        form.addRow("Σημειώσεις έργου:", self.ed_notes)
        lay.addLayout(form)
        bb = ok_cancel(self); bb.accepted.connect(self._ok); lay.addWidget(bb)
        self._show_logo()
        self._coord_label()
        self.ed_name.textChanged.connect(self._fit_name)
        QTimer.singleShot(0, self._fit)

    def _wh(self):
        return {"start": self.te_s.time().toString("HH:mm"), "end": self.te_e.time().toString("HH:mm"),
                "break": self.sp_brk.value(), "sat": self.ck_sat.isChecked(),
                "sat_start": self.te_ss.time().toString("HH:mm"), "sat_end": self.te_se.time().toString("HH:mm")}

    def _wh_upd(self, *_):
        if not hasattr(self, "ck_sat"):
            return
        self.te_ss.setEnabled(self.ck_sat.isChecked()); self.te_se.setEnabled(self.ck_sat.isChecked())
        tmp = {"work_hours": self._wh()}
        sat = dt.date(2026, 1, 3)
        self.lbl_wh.setText(f"= {work_hours(tmp):g} ώρες/ημέρα" +
                            (f" · Σάββατο {work_hours(tmp, sat):g}" if self.ck_sat.isChecked() else ""))

    def _fit(self):
        """Το παράθυρο μεγαλώνει ανάλογα με τον τίτλο (έως 90% της οθόνης)."""
        fm = self.ed_name.fontMetrics()
        w = fm.horizontalAdvance(" ".join(self.ed_name.toPlainText().split())) + 300
        scr = self.screen().availableGeometry() if self.screen() else None
        maxw = int(scr.width() * 0.9) if scr else 1600
        self.resize(max(780, min(w, maxw)), self.height())
        self._fit_name()

    def _fit_name(self):
        """Το κουτί του ονόματος ψηλώνει όσες γραμμές χρειάζεται ο τίτλος (έως 4)."""
        fm = self.ed_name.fontMetrics()
        avail = max(100, self.ed_name.viewport().width() - 12)
        words, lines, cur = " ".join(self.ed_name.toPlainText().split()).split(" "), 1, 0
        for wd in words:
            ww = fm.horizontalAdvance(wd + " ")
            if cur and cur + ww > avail:
                lines += 1
                cur = 0
            cur += ww
        self.ed_name.setFixedHeight(min(4, max(1, lines)) * fm.lineSpacing() + 22)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._fit_name()

    def _coord_label(self, txt=""):
        if txt:
            self.lbl_coord.setText("✔ " + txt)
        elif self.ed_lat.text() and self.ed_lon.text():
            self.lbl_coord.setText("✔ ο καιρός θα κατεβαίνει αυτόματα")
        else:
            self.lbl_coord.setText("γράψτε τοποθεσία και διαλέξτε από τη λίστα")

    def _picked(self, lat, lon, label):
        self.ed_lat.setText(f"{lat:.4f}")
        self.ed_lon.setText(f"{lon:.4f}")
        self._coord_label(label)

    def _show_logo(self):
        full = self.store.photo_path(self.logo_rel) if (self.store and self.logo_rel) else self.logo_rel
        self.logo.show_file(full)

    def _set_logo(self, path):
        if not path or not os.path.isfile(path):
            return
        if not self.store:
            self.logo_rel = path
            self._show_logo()
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.logo_rel = prepare_logo(path, self.store, self.p.get("id", "p"))
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Λογότυπο", f"Η εικόνα δεν ανοίγει:\n{ex}")
            return
        QApplication.restoreOverrideCursor()
        self._show_logo()

    def _clear_logo(self):
        self.logo_rel = ""
        self._show_logo()

    def _logo(self):
        f, _ = QFileDialog.getOpenFileName(self, "Λογότυπο", "", IMG_FILTER)
        if f:
            self._set_logo(f)

    def _ok(self):
        name = " ".join(self.ed_name.toPlainText().split())
        if not name:
            QMessageBox.warning(self, "Έργο", "Δώστε όνομα έργου.")
            return
        loc = " ".join(self.ed_loc.text().split())
        if loc and loc != self.p.get("location") and not self.ed_lat.text().strip():
            try:                                         # δεν διάλεξε από τη λίστα → πρώτο αποτέλεσμα
                r = geocode(loc)
                if r:
                    self.ed_lat.setText(f"{r[0]:.4f}"); self.ed_lon.setText(f"{r[1]:.4f}")
            except Exception:
                pass
        self.p["name"] = name
        self.p["location"] = loc
        for k, e in self.ed.items():
            self.p[k] = " ".join(e.text().split())
        self.p["day_mode"] = self.cb_mode.currentIndex()
        self.p["work_hours"] = self._wh()
        self.p["auto_sched"] = self.ck_auto.isChecked()
        self.p["auto_weight"] = self.ck_autow.isChecked()
        self.p["lat"] = self.ed_lat.text().strip().replace(",", ".")
        self.p["lon"] = self.ed_lon.text().strip().replace(",", ".")
        self.p["rain_mm"] = self.sp_rain.value()
        self.p["frost_c"] = self.sp_frost.value()
        self.p["logo"] = self.logo_rel
        self.p["notes"] = self.ed_notes.toPlainText()
        self.accept()


class UnitsDialog(QDialog):
    """Μαζική δημιουργία θεμελίων: πρόθεμα + αρίθμηση."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Νέα θεμέλια / ζώνες")
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.ed_pre = QLineEdit("Θ"); f.addRow("Πρόθεμα:", self.ed_pre)
        self.sp_from = QSpinBox(); self.sp_from.setRange(0, 9999); self.sp_from.setValue(1); f.addRow("Από:", self.sp_from)
        self.sp_to = QSpinBox(); self.sp_to.setRange(0, 9999); self.sp_to.setValue(10); f.addRow("Έως:", self.sp_to)
        self.ed_suf = QLineEdit(); f.addRow("Κατάληξη (προαιρ.):", self.ed_suf)
        self.lbl = QLabel(); f.addRow("Παράδειγμα:", self.lbl)
        lay.addLayout(f)
        lay.addWidget(QLabel("<i>π.χ. «Θ» 1–24 → Θ1 … Θ24, ή «Container » 1–20</i>"))
        for w in (self.ed_pre, self.ed_suf):
            w.textChanged.connect(self._upd)
        for w in (self.sp_from, self.sp_to):
            w.valueChanged.connect(self._upd)
        bb = ok_cancel(self, "Δημιουργία"); bb.accepted.connect(self.accept); lay.addWidget(bb)
        self._upd()

    def names(self):
        a, b = sorted((self.sp_from.value(), self.sp_to.value()))
        return [f"{self.ed_pre.text()}{i}{self.ed_suf.text()}" for i in range(a, b + 1)]

    def _upd(self):
        n = self.names()
        self.lbl.setText(f"{n[0]} … {n[-1]}  ({len(n)} τεμ.)" if n else "—")


class MultiAddDialog(QDialog):
    """Προσθήκη εργασιών βιβλιοθήκης σε πολλά θεμέλια, με αλυσίδα και αυτόματο πρόγραμμα."""

    def __init__(self, parent, store, p, preselect_cat=None, preselect_unit=None):
        super().__init__(parent)
        self.setWindowTitle("Προσθήκη εργασιών σε θεμέλια")
        self.resize(760, 560)
        self.p = p
        lay = QVBoxLayout(self)
        h = QHBoxLayout()
        g1 = QGroupBox("1. Εργασίες (με τη σειρά εκτέλεσης)"); l1 = QVBoxLayout(g1)
        self.lst_t = QListWidget(); self.lst_t.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        for x in store.library:
            it = QListWidgetItem(f"{x['name']}   [{x.get('category', '')}, βαρ. {x.get('weight', 5)}, "
                                 f"{x.get('days', 1)} ημ.]")
            it.setData(Qt.ItemDataRole.UserRole, x)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if preselect_cat and x.get("category") == preselect_cat
                             else Qt.CheckState.Unchecked)
            self.lst_t.addItem(it)
        l1.addWidget(self.lst_t)
        l1.addWidget(QLabel("<i>Σύρετε για να αλλάξετε τη σειρά.</i>"))
        h.addWidget(g1, 3)
        g2 = QGroupBox("2. Θεμέλια / ζώνες"); l2 = QVBoxLayout(g2)
        self.lst_u = QListWidget()
        for u in p["units"]:
            it = QListWidgetItem(u["name"]); it.setData(Qt.ItemDataRole.UserRole, u["id"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if (preselect_unit in (None, u["id"])) else Qt.CheckState.Unchecked)
            self.lst_u.addItem(it)
        l2.addWidget(self.lst_u)
        hb = QHBoxLayout()
        for txt, st in (("Όλα", Qt.CheckState.Checked), ("Κανένα", Qt.CheckState.Unchecked)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, st=st: [self.lst_u.item(i).setCheckState(st) for i in range(self.lst_u.count())])
            hb.addWidget(b)
        l2.addLayout(hb)
        h.addWidget(g2, 2)
        lay.addLayout(h)
        g3 = QGroupBox("3. Επιλογές"); f = QFormLayout(g3)
        self.chk_chain = QCheckBox("Αλυσίδα εξαρτήσεων: κάθε εργασία περιμένει την προηγούμενη στο ίδιο θεμέλιο")
        self.chk_chain.setChecked(True); f.addRow(self.chk_chain)
        self.chk_skip = QCheckBox("Παράλειψη αν υπάρχει ήδη στο θεμέλιο"); self.chk_skip.setChecked(True); f.addRow(self.chk_skip)
        self.chk_plan = QCheckBox("Αυτόματο πρόγραμμα (ημέρες από τη βιβλιοθήκη)"); self.chk_plan.setChecked(True)
        f.addRow(self.chk_plan)
        self.de_start = make_date_edit()
        f.addRow("Έναρξη 1ου θεμελίου:", self.de_start)
        self.sp_off = QSpinBox(); self.sp_off.setRange(0, 365); self.sp_off.setValue(1); self.sp_off.setSuffix(" εργάσιμες ημ.")
        f.addRow("Κάθε επόμενο θεμέλιο ξεκινά μετά από:", self.sp_off)
        self.chk_plan.toggled.connect(lambda on: (self.de_start.setEnabled(on), self.sp_off.setEnabled(on)))
        lay.addWidget(g3)
        bb = ok_cancel(self, "Προσθήκη"); bb.accepted.connect(self._ok); lay.addWidget(bb)

    def _ok(self):
        if not self.items() or not self.units():
            QMessageBox.warning(self, "Προσθήκη", "Επιλέξτε τουλάχιστον μία εργασία και ένα θεμέλιο.")
            return
        self.accept()

    def items(self):
        return [self.lst_t.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst_t.count())
                if self.lst_t.item(i).checkState() == Qt.CheckState.Checked]

    def units(self):
        return [self.lst_u.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst_u.count())
                if self.lst_u.item(i).checkState() == Qt.CheckState.Checked]

    def apply(self):
        p = self.p
        mode = int(p.get("day_mode", 0))
        added = 0
        base = next_work(self.de_start.date().toPyDate(), mode)
        for k, uid in enumerate(self.units()):
            existing = {t["name"]: t for t in p["tasks"] if t.get("unit") == uid}
            prev = None
            d = base
            if k and self.sp_off.value():
                d = next_work(add_work_days(base, self.sp_off.value() * k + 1, mode), mode)
            for x in self.items():
                if self.chk_skip.isChecked() and x["name"] in existing:
                    prev = existing[x["name"]]
                    continue
                t = {"id": new_id(), "unit": uid, "name": x["name"], "category": x.get("category", ""),
                     "weight": int(x.get("weight", 5)), "uom": x.get("uom", ""), "qty_total": float(x.get("qty", 0) or 0),
                     "checklist": [{"text": c, "done": False} for c in x.get("checklist", [])]}
                migrate_task(t, p)
                if self.chk_chain.isChecked() and prev:
                    t["deps"] = [prev["id"]]
                if self.chk_plan.isChecked():
                    ps = next_work(d, mode)
                    pe = add_work_days(ps, int(x.get("days", 1) or 1), mode)
                    t["plan_start"], t["plan_end"] = ps.isoformat(), pe.isoformat()
                    d = next_work(pe + dt.timedelta(days=1), mode)
                p["tasks"].append(t)
                prev = t
                added += 1
        return added


class LogDialog(QDialog):
    def __init__(self, parent, p, entry=None, task_id=None, part_id=None):
        super().__init__(parent)
        self.setWindowTitle("Εγγραφή ημερολογίου")
        self._part0 = (entry or {}).get("part") or part_id
        _scr = QApplication.primaryScreen().availableGeometry()
        self.resize(min(820, int(_scr.width() * 0.9)), min(760, int(_scr.height() * 0.9)))
        self.setMinimumWidth(560)
        self.p = p
        self.calc = Calc(p)
        e = entry or {}
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.de = make_date_edit(e.get("date")); f.addRow("Ημερομηνία:", self.de)
        self.cb_t = QComboBox()
        for t in p["tasks"]:
            self.cb_t.addItem(f"{self.calc.unit_of(t)} · {t['name']}   [{STATUS_LABEL[task_status(t)]}]", t["id"])
        self.cb_t.setCurrentIndex(max(0, self.cb_t.findData(e.get("task") or task_id)))
        f.addRow("Εργασία:", self.cb_t)
        self.cb_part = QComboBox()
        self.lbl_part = QLabel("🧩 Ανάλυση:")
        f.addRow(self.lbl_part, self.cb_part)
        self.cb_t.currentIndexChanged.connect(self._fill_parts)
        self._fill_parts()
        self.sp_q = QDoubleSpinBox(); self.sp_q.setRange(0, 1e9); self.sp_q.setDecimals(2)
        self.sp_q.setValue(float(e.get("qty") or 0))
        self.lbl_q = QLabel(); hq = QHBoxLayout(); hq.addWidget(self.sp_q); hq.addWidget(self.lbl_q, 1)
        f.addRow("Ποσότητα ημέρας:", hq)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 99)
        pct = e.get("pct")
        self.chk_pct = QCheckBox("Ενημέρωση % προόδου:")
        self.chk_pct.setChecked(pct not in (None, "", -1))
        self.sl.setValue(int(pct) if pct not in (None, "", -1) else 0)
        self.lbl_pct = QLabel()
        hp = QHBoxLayout(); hp.addWidget(self.chk_pct); hp.addWidget(self.sl, 1); hp.addWidget(self.lbl_pct)
        f.addRow("Πρόοδος:", hp)
        # ── 👷 Προσωπικό: εργολάβος → ειδικότητα → άτομα → ώρες
        self.sp_h = QDoubleSpinBox(); self.sp_h.setRange(0, 24); self.sp_h.setSingleStep(0.5); self.sp_h.setDecimals(1)
        self.sp_h.setSuffix(" ώρες")
        self._h_auto = not float(e.get("hours") or 0)
        self.sp_h.setValue(float(e.get("hours") or 0) or work_hours(p, parse_date(e.get("date")) or dt.date.today()))
        self.sp_h.setToolTip("Ώρες εργασίας της ημέρας (από το ωράριο του έργου) – αλλάζει και σε όλες τις γραμμές")
        self._h_prev = self.sp_h.value()
        hh_ = QHBoxLayout(); hh_.addWidget(self.sp_h); hh_.addStretch()
        f.addRow("⏰ Ώρες ημέρας:", hh_)
        self._p_hours = p
        subs = [x["name"] for x in p.get("subs", []) if x.get("name")]
        trades = list(TRADES) + [t_ for t_ in p.get("trades", []) if t_ not in TRADES]
        self._last_lines = []
        for x in sorted(p.get("log", []), key=lambda x: x.get("date", ""), reverse=True):
            for y in crew_lines(x):
                if y.get("sub") and y["sub"] not in subs:
                    subs.append(y["sub"])
                if y.get("trade") and y["trade"] not in trades:
                    trades.append(y["trade"])
        same = [x for x in sorted(p.get("log", []), key=lambda x: x.get("date", ""), reverse=True)
                if crew_lines(x) and x is not entry]
        pref = [x for x in same if x.get("task") == (e.get("task") or task_id)]
        self._last_lines = [dict(y) for y in crew_lines((pref or same or [{}])[0])]
        self._subs, self._trades = subs, trades
        self._subs_info = {x["name"]: x for x in p.get("subs", []) if x.get("name")}
        self.tb_crew = QTableWidget(0, 4)
        self.tb_crew.setHorizontalHeaderLabels(["Εργολάβος / συνεργείο", "Ειδικότητα", "Άτομα", "Ώρες"])
        self.tb_crew.verticalHeader().setVisible(False)
        self.tb_crew.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        hc = self.tb_crew.horizontalHeader()
        hc.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hc.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tb_crew.setColumnWidth(2, 96); self.tb_crew.setColumnWidth(3, 112)
        self.tb_crew.setMinimumHeight(150)
        vc = QVBoxLayout(); vc.setContentsMargins(0, 0, 0, 0)
        vc.addWidget(self.tb_crew)
        hb_ = QHBoxLayout()
        for txt, fn in (("➕ Γραμμή", lambda: self._crew_add()), ("🗑 Αφαίρεση", self._crew_del),
                        ("↺ Όπως την τελευταία φορά", self._crew_last)):
            b_ = QPushButton(txt); b_.clicked.connect(fn); hb_.addWidget(b_)
        hb_.addStretch()
        vc.addLayout(hb_)
        self.lbl_mh = QLabel(); self.lbl_mh.setStyleSheet(f"font-weight:bold;color:{T['primary']};")
        vc.addWidget(self.lbl_mh)
        wc = QWidget(); wc.setLayout(vc)
        f.addRow("👷 Προσωπικό:", wc)
        lines0 = [dict(y) for y in crew_lines(e)] if e else [dict(y) for y in self._last_lines]
        for y in lines0:
            self._crew_add(y)
        if not lines0:
            self._crew_add()
        self.sp_h.valueChanged.connect(self._h_changed)
        self.sp_h.editingFinished.connect(lambda: setattr(self, "_h_auto", False))
        self.de.dateChanged.connect(self._h_date)
        self._mh_upd()
        self.ed_m = QLineEdit(e.get("machines", "")); self.ed_m.setPlaceholderText("π.χ. JCB, αντλία σκυροδέματος")
        f.addRow("Μηχανήματα:", self.ed_m)
        from PyQt6.QtWidgets import QCompleter
        machs = []
        for x in sorted(p.get("log", []), key=lambda x: x.get("date", ""), reverse=True):
            if x.get("machines") and x["machines"] not in machs:
                machs.append(x["machines"])
        cp = QCompleter(machs, self)
        cp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        cp.setFilterMode(Qt.MatchFlag.MatchContains)
        self.ed_m.setCompleter(cp)
        self.ed_n = QPlainTextEdit(e.get("notes", "")); self.ed_n.setFixedHeight(60); f.addRow("Σημειώσεις:", self.ed_n)
        self.chk_done = QCheckBox("Η εργασία ολοκληρώθηκε αυτή την ημέρα")
        self.chk_done.setChecked(bool(e.get("done")))
        f.addRow(self.chk_done)
        self.lbl_w = QLabel(); self.lbl_w.setStyleSheet(f"color:{T['muted']};"); f.addRow("Καιρός:", self.lbl_w)
        lay.addLayout(f)
        bb = ok_cancel(self); bb.accepted.connect(self._ok); lay.addWidget(bb)
        self.cb_t.currentIndexChanged.connect(self._upd)
        self.de.dateChanged.connect(self._upd)
        self.chk_pct.toggled.connect(self._upd)
        self.sl.valueChanged.connect(self._upd)
        self._upd()

    # 👷 γραμμές προσωπικού
    def _crew_add(self, y=None):
        y = y if isinstance(y, dict) else {}
        r = self.tb_crew.rowCount()
        self.tb_crew.insertRow(r)
        cs = QComboBox(); cs.setEditable(True); cs.addItems([""] + self._subs)
        cs.setCurrentText(y.get("sub", "")); cs.lineEdit().setPlaceholderText("π.χ. Ζάχος ΑΤΕ")
        ct = QComboBox(); ct.setEditable(True); ct.addItems([""] + self._trades)
        ct.setCurrentText(y.get("trade", "")); ct.lineEdit().setPlaceholderText("π.χ. Σιδεράδες")
        sn = QSpinBox(); sn.setRange(0, 999); sn.setValue(int(y.get("n") or 0)); sn.setSuffix(" άτ.")
        sh = QDoubleSpinBox(); sh.setRange(0, 24); sh.setSingleStep(0.5); sh.setDecimals(1); sh.setSuffix(" ώρ.")
        sh.setValue(float(y.get("hours") or 0) or self.sp_h.value())

        def sub_changed(txt, ct=ct):
            info = self._subs_info.get(txt)
            if info and info.get("trades") and not ct.currentText():
                ct.setCurrentText(info["trades"][0])
        cs.currentTextChanged.connect(sub_changed)
        for wdg in (sn, sh):
            wdg.valueChanged.connect(self._mh_upd)
        for k, wdg in enumerate((cs, ct, sn, sh)):
            self.tb_crew.setCellWidget(r, k, wdg)
        self.tb_crew.setRowHeight(r, max(34, cs.sizeHint().height() + 4))
        self._mh_upd()

    def _crew_del(self):
        r = self.tb_crew.currentRow()
        if r < 0:
            r = self.tb_crew.rowCount() - 1
        if r >= 0:
            self.tb_crew.removeRow(r)
        self._mh_upd()

    def _crew_last(self):
        self.tb_crew.setRowCount(0)
        for y in self._last_lines:
            self._crew_add(dict(y))
        if not self._last_lines:
            self._crew_add()

    def lines(self):
        out = []
        for r in range(self.tb_crew.rowCount()):
            cs, ct, sn, sh = (self.tb_crew.cellWidget(r, k) for k in range(4))
            if sn.value() <= 0:
                continue
            out.append({"sub": " ".join(cs.currentText().split()), "trade": " ".join(ct.currentText().split()),
                        "n": sn.value(), "hours": sh.value()})
        return out

    def _mh_upd(self, *_):
        if not hasattr(self, "tb_crew"):
            return
        ls = self.lines()
        n = sum(y["n"] for y in ls)
        mh = sum(y["n"] * y["hours"] for y in ls)
        self.lbl_mh.setText(f"Σύνολο: {n} άτομα · {mh:g} ανθρωποώρες" if n else "")

    def _h_changed(self, v):
        old = self._h_prev
        for r in range(self.tb_crew.rowCount()):
            sh = self.tb_crew.cellWidget(r, 3)
            if sh is not None and abs(sh.value() - old) < 1e-6:
                sh.setValue(v)
        self._h_prev = v
        self._mh_upd()

    def _h_date(self, *_):
        if self._h_auto:
            self.sp_h.setValue(work_hours(self._p_hours, self.de.date().toPyDate()))

    def task(self):
        return self.calc.by_id.get(self.cb_t.currentData())

    def _fill_parts(self, *_):
        t = self.task()
        ps = parts_of(t) if t else []
        keep = self.cb_part.currentData() if self.cb_part.count() else self._part0
        self.cb_part.clear()
        self.cb_part.addItem("— όλη η εργασία —", None)
        for x in ps:
            self.cb_part.addItem(("✔ " if x.get("end") else "◐ " if x.get("start") else "○ ") + path_str(x), x["id"])
        self.cb_part.setCurrentIndex(max(0, self.cb_part.findData(keep)) if keep else 0)
        self.cb_part.setVisible(bool(ps))
        self.lbl_part.setVisible(bool(ps))
        if hasattr(self, "chk_done"):
            self.chk_done.setText("Η υπο-εργασία ολοκληρώθηκε αυτή την ημέρα" if ps else
                                  "Η εργασία ολοκληρώθηκε αυτή την ημέρα")

    def _upd(self, *_):
        t = self.task()
        if not t:
            return
        q = float(t.get("qty_total") or 0)
        self.sp_q.setEnabled(q > 0)
        self.sp_q.setSuffix(f" {t.get('uom', '')}")
        self.lbl_q.setText(f"εκτελεσμένη {self.calc.qty_done(t):g} από {q:g} {t.get('uom', '')}" if q
                           else "(η εργασία δεν έχει ποσότητα)")
        self.chk_pct.setEnabled(q <= 0)
        self.sl.setEnabled(q <= 0 and self.chk_pct.isChecked())
        self.lbl_pct.setText(f"{self.sl.value()}%")
        w = self.p.get("weather", {}).get(self.de.date().toString(Qt.DateFormat.ISODate))
        self.lbl_w.setText(weather_short(w) or "— (λήψη από την καρτέλα «Καιρός & Διακοπές»)")

    def _ok(self):
        t = self.task()
        if not t:
            QMessageBox.warning(self, "Ημερολόγιο", "Δεν υπάρχουν εργασίες – προσθέστε πρώτα εργασίες.")
            return
        if self.chk_done.isChecked() and checklist_open(t):
            QMessageBox.warning(self, "Λίστα ελέγχου", "Η εργασία δεν μπορεί να κλείσει – εκκρεμούν:\n\n• " +
                                "\n• ".join(checklist_open(t)))
            return
        if not t.get("start"):
            pend = self.calc.unfinished_deps(t)
            if pend and not ask(self, "Εξαρτήσεις", "Η εργασία ξεκινά αλλά δεν έχουν ολοκληρωθεί:\n\n• " +
                                "\n• ".join(x["name"] for x in pend) + "\n\nΣυνέχεια;"):
                return
        self.accept()

    def result(self, base=None):
        t = self.task()
        e = dict(base or {"id": new_id()})
        e["date"] = self.de.date().toString(Qt.DateFormat.ISODate)
        e["task"] = t["id"]
        e["part"] = self.cb_part.currentData() or ""
        e["qty"] = self.sp_q.value() if float(t.get("qty_total") or 0) > 0 else 0
        e["pct"] = self.sl.value() if (self.chk_pct.isChecked() and self.chk_pct.isEnabled()) else -1
        ls = self.lines()
        e["crew_lines"] = ls
        e["crew"] = ", ".join(dict.fromkeys(y["sub"] for y in ls if y["sub"]))
        e["workers"] = sum(y["n"] for y in ls)
        e["hours"] = self.sp_h.value()
        # νέοι εργολάβοι / ειδικότητες → στο μητρώο του έργου (για επόμενη φορά)
        subs = self.p.setdefault("subs", [])
        for y in ls:
            if y["sub"]:
                s_ = next((x for x in subs if x.get("name") == y["sub"]), None)
                if s_ is None:
                    s_ = {"id": new_id(), "name": y["sub"], "trades": [], "phone": ""}
                    subs.append(s_)
                if y["trade"] and y["trade"] not in s_.setdefault("trades", []):
                    s_["trades"].append(y["trade"])
            if y["trade"] and y["trade"] not in TRADES and y["trade"] not in self.p.setdefault("trades", []):
                self.p["trades"].append(y["trade"])
        e["machines"] = self.ed_m.text().strip()
        e["notes"] = self.ed_n.toPlainText()
        if self.chk_done.isChecked():
            e["done"] = True
        else:
            e.pop("done", None)
        return e, self.chk_done.isChecked()


class LibraryItemDialog(QDialog):
    def __init__(self, parent, item=None, cats=()):
        super().__init__(parent)
        self.setWindowTitle("Εργασία μενού")
        self.setMinimumWidth(480)
        x = item or {}
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.ed_n = QLineEdit(x.get("name", "")); f.addRow("Όνομα:", self.ed_n)
        self.cb_c = QComboBox(); self.cb_c.setEditable(True); self.cb_c.addItems(list(cats))
        self.cb_c.setCurrentText(x.get("category", "")); f.addRow("Κατηγορία:", self.cb_c)
        self.sp_w = QSpinBox(); self.sp_w.setRange(1, 10); self.sp_w.setValue(int(x.get("weight", 5)))
        f.addRow("Βαρύτητα (1–10):", self.sp_w)
        self.cb_u = QComboBox(); self.cb_u.setEditable(True); self.cb_u.addItems(["", "m³", "m²", "m", "kg", "t", "τεμ."])
        self.cb_u.setCurrentText(x.get("uom", "")); f.addRow("Μονάδα:", self.cb_u)
        self.sp_q = QDoubleSpinBox(); self.sp_q.setRange(0, 1e9); self.sp_q.setDecimals(2)
        self.sp_q.setSpecialValueText("—"); self.sp_q.setValue(float(x.get("qty", 0) or 0))
        f.addRow("Ποσότητα ανά θεμέλιο:", self.sp_q)
        self.sp_d = QSpinBox(); self.sp_d.setRange(1, 999); self.sp_d.setValue(int(x.get("days", 1) or 1))
        self.sp_d.setSuffix(" ημέρες"); f.addRow("Τυπική διάρκεια:", self.sp_d)
        self.ed_chk = QPlainTextEdit("\n".join(x.get("checklist", [])))
        self.ed_chk.setPlaceholderText("Ένα σημείο ελέγχου ανά γραμμή")
        f.addRow("Λίστα ελέγχου:", self.ed_chk)
        lay.addLayout(f)
        bb = ok_cancel(self); bb.accepted.connect(self._ok); lay.addWidget(bb)

    def _ok(self):
        if not self.ed_n.text().strip():
            QMessageBox.warning(self, "Εργασία", "Δώστε όνομα.")
            return
        self.accept()

    def result(self):
        return {"name": nice_name(self.ed_n.text().strip()), "category": self.cb_c.currentText().strip(),
                "weight": self.sp_w.value(), "uom": self.cb_u.currentText().strip(), "qty": self.sp_q.value(),
                "days": self.sp_d.value(),
                "checklist": [l.strip() for l in self.ed_chk.toPlainText().splitlines() if l.strip()]}


class SettingsDialog(QDialog):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.setWindowTitle("Ρυθμίσεις")
        self.setMinimumWidth(680)
        self.cfg = dict(cfg)
        lay = QVBoxLayout(self)
        # ── server & κινητά
        g0 = QGroupBox("📡 Server && κινητά (συγχρονισμός)")
        v0 = QVBoxLayout(g0)
        from PyQt6.QtWidgets import QRadioButton, QButtonGroup
        self.r_off = QRadioButton("📴 Χωρίς server – μόνο αυτός ο υπολογιστής")
        self.r_cli = QRadioButton("🔗 Σύνδεση σε server (πλακέτα Raspberry Pi / Luckfox, ή άλλος υπολογιστής) – προτείνεται")
        self.r_host = QRadioButton("🖥 Αυτός ο υπολογιστής είναι ο server (τα κινητά συνδέονται όσο είναι ανοιχτός)")
        grp = QButtonGroup(self)
        for r in (self.r_off, self.r_cli, self.r_host):
            grp.addButton(r)
            v0.addWidget(r)
        mode = cfg.get("sync_mode", "off")
        {"off": self.r_off, "client": self.r_cli, "host": self.r_host}.get(mode, self.r_off).setChecked(True)
        self.box_cli = QWidget()
        fc = QFormLayout(self.box_cli)
        self.ed_url = QLineEdit(cfg.get("server_url", ""))
        self.ed_url.setPlaceholderText("π.χ. siteleader.local  ή  192.168.1.50  (θύρα 8766)")
        bf = QPushButton("🔍 Εύρεση αυτόματα")
        bf.clicked.connect(self._find)
        bt = QPushButton("✔ Δοκιμή")
        bt.clicked.connect(self._test)
        h = QHBoxLayout(); h.addWidget(self.ed_url, 1); h.addWidget(bf); h.addWidget(bt)
        fc.addRow("Διεύθυνση server:", h)
        self.ed_pin = QLineEdit(cfg.get("server_pin", ""))
        self.ed_pin.setPlaceholderText("αν ο server έχει PIN")
        fc.addRow("PIN:", self.ed_pin)
        self.lbl_test = QLabel()
        fc.addRow("", self.lbl_test)
        v0.addWidget(self.box_cli)
        self.box_host = QWidget()
        fh = QFormLayout(self.box_host)
        self.sp_port = QSpinBox(); self.sp_port.setRange(1024, 65535); self.sp_port.setValue(int(cfg.get("host_port") or SERVER_PORT))
        fh.addRow("Θύρα:", self.sp_port)
        self.ed_hpin = QLineEdit(cfg.get("host_pin", ""))
        self.ed_hpin.setPlaceholderText("προαιρετικό PIN για τα κινητά (π.χ. 1234)")
        fh.addRow("PIN κινητών:", self.ed_hpin)
        fh.addRow(QLabel("<i>Τα Windows θα ρωτήσουν για το τείχος προστασίας → «Να επιτρέπεται».</i>"))
        v0.addWidget(self.box_host)
        for r in (self.r_off, self.r_cli, self.r_host):
            r.toggled.connect(self._vis)
        lay.addWidget(g0)
        # ── φάκελος
        g = QGroupBox("📁 Φάκελος δεδομένων (και κοινόχρηστος: OneDrive / δίκτυο)")
        f = QFormLayout(g)
        self.ed_dir = QLineEdit(cfg["data_dir"])
        b = QPushButton("…"); b.setFixedWidth(32); b.clicked.connect(self._browse)
        b2 = QPushButton("Τοπικός"); b2.clicked.connect(lambda: self.ed_dir.setText(local_dir()))
        h = QHBoxLayout(); h.addWidget(self.ed_dir); h.addWidget(b); h.addWidget(b2)
        f.addRow("Φάκελος:", h)
        lay.addWidget(g)
        # ── χρήστης
        g2 = QGroupBox("👤 Χρήστης, πρόσβαση && ενημερώσεις"); f2 = QFormLayout(g2)
        self.ed_user = QLineEdit(cfg.get("user", "")); f2.addRow("Όνομα χρήστη:", self.ed_user)
        self.chk_ro = QCheckBox("Λειτουργία μόνο ανάγνωσης σε αυτόν τον υπολογιστή (π.χ. επιβλέπων)")
        self.chk_ro.setChecked(bool(cfg.get("readonly"))); f2.addRow(self.chk_ro)
        self.cb_theme = QComboBox()
        for k, l in (("auto", "🌓 Αυτόματο (όπως τα Windows)"), ("dark", "🌙 Σκούρο"), ("light", "☀ Φωτεινό")):
            self.cb_theme.addItem(l, k)
        self.cb_theme.setCurrentIndex(max(0, self.cb_theme.findData(cfg.get("theme", "auto"))))
        f2.addRow("Εμφάνιση:", self.cb_theme)
        self.cb_lang = QComboBox()
        for k, l in LANGS:
            self.cb_lang.addItem(l, k)
        self.cb_lang.setCurrentIndex(max(0, self.cb_lang.findData(cfg.get("lang", "el"))))
        f2.addRow("🌐 Γλώσσα / Language:", self.cb_lang)
        self.chk_upd = QCheckBox("🔄 Αυτόματος έλεγχος για νέα έκδοση (GitHub)")
        self.chk_upd.setChecked(bool(cfg.get("auto_update", True))); f2.addRow(self.chk_upd)
        lay.addWidget(g2)
        bb = ok_cancel(self); bb.accepted.connect(self._ok); lay.addWidget(bb)
        self._vis()

    def _vis(self, *_):
        self.box_cli.setVisible(self.r_cli.isChecked())
        self.box_host.setVisible(self.r_host.isChecked())
        self.adjustSize()

    def _find(self):
        self.lbl_test.setText("🔍 Ψάχνω στο δίκτυο… (έως 20 δευτερόλεπτα)")

        def done(r, e):
            if e or not r:
                self.lbl_test.setText("✖ Δεν βρέθηκε server. Είναι η πλακέτα ανοιχτή και στο ίδιο WiFi;")
                return
            url, j = r[0]
            self.ed_url.setText(url)
            self.lbl_test.setText(f"✔ Βρέθηκε: {j.get('host')} (v{j.get('version')})" +
                                  ("  ·  🔒 θέλει PIN" if j.get("pin") else "") +
                                  (f"  ·  και άλλοι {len(r) - 1}" if len(r) > 1 else ""))
        self._bg = run_bg(self, discover_servers, done)

    def _test(self):
        url, pin = norm_url(self.ed_url.text()), self.ed_pin.text().strip()
        self.lbl_test.setText("… δοκιμή")

        def work():
            st = json.loads(http_call(url + "/api/status", timeout=6).decode("utf-8"))
            http_call(url + "/api/view", pin=pin, timeout=6)
            return st

        def done(st, e):
            if e:
                self.lbl_test.setText("✖ Λάθος PIN" if getattr(e, "code", 0) == 401 else f"✖ Δεν απαντά: {e}")
            else:
                self.lbl_test.setText(f"✔ OK: {st.get('host')} · v{st.get('version')} · {st.get('projects')} έργα")
        self._bg = run_bg(self, work, done)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Φάκελος δεδομένων", self.ed_dir.text())
        if d:
            self.ed_dir.setText(d)

    def _ok(self):
        d = self.ed_dir.text().strip()
        if not os.path.isdir(d):
            QMessageBox.warning(self, "Φάκελος", "Ο φάκελος δεν υπάρχει.")
            return
        if self.r_cli.isChecked() and not self.ed_url.text().strip():
            QMessageBox.warning(self, "Server", "Γράψτε τη διεύθυνση του server ή πατήστε «🔍 Εύρεση αυτόματα».")
            return
        self.cfg.update(data_dir=d, user=self.ed_user.text().strip() or getpass.getuser(),
                        readonly=self.chk_ro.isChecked(), auto_update=self.chk_upd.isChecked(),
                        theme=self.cb_theme.currentData(), lang=self.cb_lang.currentData() or "el",
                        sync_mode="client" if self.r_cli.isChecked() else "host" if self.r_host.isChecked() else "off",
                        server_url=norm_url(self.ed_url.text()), server_pin=self.ed_pin.text().strip(),
                        host_port=self.sp_port.value(), host_pin=self.ed_hpin.text().strip())
        self.accept()


class PdfOptionsDialog(QDialog):
    def __init__(self, parent, p, unit_id):
        super().__init__(parent)
        self.setWindowTitle("PDF Report – επιλογές")
        lay = QVBoxLayout(self)
        self.chk_unit = QCheckBox("Μόνο το επιλεγμένο θεμέλιο / ζώνη")
        self.chk_unit.setEnabled(bool(unit_id)); self.chk_unit.setChecked(bool(unit_id))
        self.chk_matrix = QCheckBox("Πίνακας θεμέλια × εργασίες"); self.chk_matrix.setChecked(True)
        self.chk_log = QCheckBox("Ημερήσιο ημερολόγιο"); self.chk_log.setChecked(bool(p.get("log")))
        self.chk_ph = QCheckBox("Φωτογραφίες"); self.chk_ph.setChecked(any(t.get("photos") for t in p["tasks"]))
        for w in (self.chk_unit, self.chk_matrix, self.chk_log, self.chk_ph):
            lay.addWidget(w)
        bb = ok_cancel(self, "Δημιουργία PDF"); bb.accepted.connect(self.accept); lay.addWidget(bb)


class WeeklyDialog(QDialog):
    def __init__(self, parent, p):
        super().__init__(parent)
        self.setWindowTitle("Εβδομαδιαία αναφορά")
        lay = QVBoxLayout(self)
        today = dt.date.today()
        self.d1 = make_date_edit(today - dt.timedelta(days=6)); self.d2 = make_date_edit(today)
        f = QFormLayout(); f.addRow("Από:", self.d1); f.addRow("Έως:", self.d2); lay.addLayout(f)
        h = QHBoxLayout()
        mon = today - dt.timedelta(days=today.weekday())
        for txt, a, b in (("Τελευταίες 7 ημέρες", today - dt.timedelta(days=6), today),
                          ("Τρέχουσα εβδομάδα", mon, today),
                          ("Προηγούμενη εβδομάδα", mon - dt.timedelta(days=7), mon - dt.timedelta(days=1))):
            bt = QPushButton(txt)
            bt.clicked.connect(lambda _=False, a=a, b=b: (self.d1.setDate(qdate(a)), self.d2.setDate(qdate(b))))
            h.addWidget(bt)
        lay.addLayout(h)
        self.chk_ph = QCheckBox("Φωτογραφίες της περιόδου"); self.chk_ph.setChecked(True); lay.addWidget(self.chk_ph)
        bb = ok_cancel(self, "Δημιουργία PDF"); bb.accepted.connect(self._ok); lay.addWidget(bb)

    def _ok(self):
        if self.d2.date() < self.d1.date():
            QMessageBox.warning(self, "Ημερομηνίες", "Το «Έως» είναι πριν το «Από».")
            return
        self.accept()


class CheckListDialog(QDialog):
    def __init__(self, parent, title, text, rows):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(560, 440)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(text))
        self.lst = QListWidget()
        for label, data in rows:
            it = QListWidgetItem(label); it.setData(Qt.ItemDataRole.UserRole, data)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable); it.setCheckState(Qt.CheckState.Checked)
            self.lst.addItem(it)
        lay.addWidget(self.lst)
        bb = ok_cancel(self, "Προσθήκη"); bb.accepted.connect(self.accept); lay.addWidget(bb)

    def selected(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
                if self.lst.item(i).checkState() == Qt.CheckState.Checked]


# ════════════════════════════════════════════════════════════════════
#  10b. ΕΥΚΟΛΗ ΧΡΗΣΗ: Σήμερα, πλακίδια, οδηγός, λίστα ελέγχου, OTA, συγχρονισμός
# ════════════════════════════════════════════════════════════════════
class _BigBtn:
    def __mod__(self, cols):
        c, h = cols
        return ("QPushButton{font-size:15px;font-weight:bold;padding:14px 10px;border-radius:10px;color:white;border:none;"
                f"background:{c};}} QPushButton:hover{{background:{h};}} "
                f"QPushButton:disabled{{background:{T['btn']};color:{T['disabled']};}}")


BIG_BTN = _BigBtn()
C_BLUE, C_GREEN, C_ORANGE, C_RED, C_GREY, C_NAVY = "#2e86de", "#27ae60", "#f39c12", "#e74c3c", "#7f8c8d", "#1e3a5f"


def toggle_item(text, checked, data=None):
    """Γραμμή λίστας που τσεκάρεται με κλικ οπουδήποτε (όχι μόνο στο κουτάκι)."""
    it = QListWidgetItem(text)
    it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
    it.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
    if data is not None:
        it.setData(Qt.ItemDataRole.UserRole, data)
    return it


def big_button(text, color, hover, fn, tip=""):
    b = QPushButton(text)
    b.setStyleSheet(BIG_BTN % (color, hover))
    b.setMinimumHeight(58)
    b.setToolTip(tip)
    b.clicked.connect(fn)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class ChecklistDialog(QDialog):
    """Πριν κλείσει μια εργασία: τσεκάρεις τα σημεία ελέγχου. Κλείνει μόνο όταν είναι όλα ✔."""

    def __init__(self, parent, t, unit_name=""):
        super().__init__(parent)
        self.t = t
        self.setWindowTitle("Λίστα ελέγχου πριν το κλείσιμο")
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        h = QLabel(f"<h3>✔ {unit_name + ' · ' if unit_name else ''}{t['name']}</h3>"
                   "Τσεκάρετε ό,τι ελέγχθηκε. Η εργασία κλείνει όταν είναι <b>όλα</b> τσεκαρισμένα.")
        h.setWordWrap(True)
        lay.addWidget(h)
        self.lst = QListWidget()
        self.lst.setStyleSheet("QListWidget{font-size:14px;} QListWidget::item{padding:8px;}")
        for c in t.get("checklist", []):
            self.lst.addItem(toggle_item(c["text"], c.get("done"), True))
        self.lst.itemChanged.connect(self._upd)
        self.lst.itemClicked.connect(lambda it: it.setCheckState(
            Qt.CheckState.Unchecked if it.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked))
        lay.addWidget(self.lst)
        h2 = QHBoxLayout()
        b = QPushButton("✔ Όλα ελέγχθηκαν")
        b.clicked.connect(lambda: [self.lst.item(i).setCheckState(Qt.CheckState.Checked) for i in range(self.lst.count())])
        h2.addWidget(b)
        h2.addStretch()
        lay.addLayout(h2)
        self.bb = ok_cancel(self, "✔ Κλείσιμο εργασίας")
        self.bb.accepted.connect(self._ok)
        lay.addWidget(self.bb)
        self._upd()

    def _all(self):
        return all(self.lst.item(i).checkState() == Qt.CheckState.Checked for i in range(self.lst.count()))

    def _upd(self, *_):
        self.bb.button(QDialogButtonBox.StandardButton.Ok).setEnabled(self._all())

    def _ok(self):
        for i, c in enumerate(self.t.get("checklist", [])):
            c["done"] = self.lst.item(i).checkState() == Qt.CheckState.Checked
        self.accept()


class PickTasksDialog(QDialog):
    """▶ Ξεκινάει κάτι / ✔ Τελείωσε κάτι: τσεκάρεις εργασίες από λίστα, διαλέγεις μέρα, ΟΚ."""

    def __init__(self, parent, p, mode):
        super().__init__(parent)
        self.p = p
        self.mode = mode
        c = Calc(p)
        start = mode == "start"
        self.setWindowTitle("▶ Τι ξεκινάει;" if start else "✔ Τι τελείωσε;")
        self.resize(620, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"<h2>{'▶ Τι ξεκινάει;' if start else '✔ Τι τελείωσε;'}</h2>"
                             + ("Τσεκάρετε τις εργασίες που ξεκινούν. Πάνω-πάνω όσες είναι <b>έτοιμες</b> "
                                "(έχει τελειώσει ό,τι προηγείται)." if start else
                                "Τσεκάρετε τις εργασίες που τελείωσαν. Αν έχουν λίστα ελέγχου, θα σας ζητηθεί.")))
        h = QHBoxLayout()
        h.addWidget(QLabel("Ημερομηνία:"))
        self.de = make_date_edit()
        h.addWidget(self.de)
        for txt, off in (("Σήμερα", 0), ("Χθες", 1)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, off=off: self.de.setDate(qdate(dt.date.today() - dt.timedelta(days=off))))
            h.addWidget(b)
        h.addStretch()
        lay.addLayout(h)
        self.lst = QListWidget()
        self.lst.setStyleSheet("QListWidget{font-size:14px;} QListWidget::item{padding:7px;}")
        if start:
            cand = [t for t in p["tasks"] if task_status(t) == "todo"]
            ready = [t for t in cand if not c.unfinished_deps(t)]
            wait = [t for t in cand if c.unfinished_deps(t)]
            rows = [(t, f"✅  {c.unit_of(t)} · {t['name']}", True) for t in ready] + \
                   [(t, f"⏳  {c.unit_of(t)} · {t['name']}   (περιμένει: {', '.join(x['name'] for x in c.unfinished_deps(t))})",
                     False) for t in wait]
        else:
            rows = [(t, f"◐  {c.unit_of(t)} · {t['name']}   ({c.progress(t)}%, από {fmt_date(t.get('start'))})"
                     + ("   📋" if checklist_open(t) else ""), True)
                    for t in p["tasks"] if task_status(t) == "progress"]
        for t, txt, ok in rows:
            it = toggle_item(txt, False, t["id"])
            if not ok:
                it.setForeground(QBrush(QColor(C_GREY)))
            self.lst.addItem(it)
        self.lst.itemClicked.connect(lambda it: it.setCheckState(
            Qt.CheckState.Unchecked if it.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked))
        if not rows:
            it = QListWidgetItem("— Δεν υπάρχει εργασία " + ("που να μπορεί να ξεκινήσει" if start else "σε εξέλιξη") + " —")
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.lst.addItem(it)
        lay.addWidget(self.lst, 1)
        bb = ok_cancel(self, "▶ Έναρξη" if start else "✔ Ολοκλήρωση")
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)

    def selected(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
                if self.lst.item(i).data(Qt.ItemDataRole.UserRole)
                and self.lst.item(i).checkState() == Qt.CheckState.Checked]

    def date(self):
        return self.de.date().toString(Qt.DateFormat.ISODate)


class StopQuickDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("⛔ Δεν δουλέψαμε")
        self.reason = ""
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("<h2>⛔ Δεν δουλέψαμε</h2>Η ημέρα δεν θα μετράει στις ημέρες των εργασιών."))
        h = QHBoxLayout()
        h.addWidget(QLabel("Ημερομηνία:"))
        self.de = make_date_edit()
        h.addWidget(self.de)
        h.addStretch()
        lay.addLayout(h)
        g = QGridLayout()
        for i, (txt, col) in enumerate((("🌧 Βροχή", C_BLUE), ("❄ Παγετός / χιόνι", "#8e44ad"),
                                        ("🎉 Αργία", C_GREEN), ("🚚 Δεν ήρθαν υλικά", C_ORANGE),
                                        ("👷 Χωρίς συνεργείο", C_GREY), ("✏️ Άλλο…", C_NAVY))):
            b = big_button(txt, col, col, lambda _=False, txt=txt: self._pick(txt))
            g.addWidget(b, i // 2, i % 2)
        lay.addLayout(g)
        b = QPushButton("Άκυρο")
        b.clicked.connect(self.reject)
        lay.addWidget(b)

    def _pick(self, txt):
        if txt.startswith("✏️"):
            r, ok = QInputDialog.getText(self, "Αιτία", "Γιατί δεν δουλέψατε;")
            if not ok or not r.strip():
                return
            self.reason = r.strip()
        else:
            self.reason = txt.split(" ", 1)[1]
        self.accept()


class UnitDialog(QDialog):
    """Ένα θεμέλιο: όλες οι εργασίες του με μεγάλα κουμπιά ▶ ✔."""

    def __init__(self, win, uid):
        super().__init__(win)
        self.win, self.uid = win, uid
        self.resize(720, 520)
        self.lay = QVBoxLayout(self)
        self.body = QWidget()
        self.lay.addWidget(self.body, 1)
        bh = QHBoxLayout()
        self.b_next = big_button("➡ Επόμενο", C_BLUE, "#1b6fc2", self._next)
        bh.addWidget(self.b_next, 2)
        bh.addWidget(big_button("📓 Γράψε τι έγινε", C_NAVY, "#16304e", self._log), 1)
        b = QPushButton("Κλείσιμο")
        b.clicked.connect(self.accept)
        bh.addWidget(b)
        self.lay.addLayout(bh)
        self.render()

    def render(self):
        p = self.win.project
        u = next((x for x in p["units"] if x["id"] == self.uid), None)
        if not u:
            self.accept()
            return
        c = Calc(p)
        ts = unit_tasks(p, self.uid)
        self.setWindowTitle(f"🧱 {u['name']}")
        old = self.body
        self.body = QWidget()
        v = QVBoxLayout(self.body)
        v.addWidget(QLabel(f"<h2>🧱 {u['name']} — {c.overall(ts):.0f}%</h2>"))
        cur = unit_current(p, self.uid)
        for t in ts:
            st = task_status(t)
            row = QFrame()
            row.setObjectName("row")
            row.setStyleSheet(f"QLabel{{color:{T['text']};background:transparent;}}")
            row.setStyleSheet(row.styleSheet() + f"QFrame#row{{background:{T['done_bg'] if st == 'done' else T['prog_bg'] if st == 'progress' else T['todo_bg']};"
                              f"border-left:6px solid {STATUS_COLOR[st]};border-radius:6px;"
                              + (f"border-top:2px solid {T['primary']};border-right:2px solid {T['primary']};border-bottom:2px solid {T['primary']};"
                                 if cur is t else "") + "}")
            h = QHBoxLayout(row)
            icon = {"done": "✔", "progress": "◐", "todo": "○"}[st]
            info = f"<b style='font-size:14px'>{icon} {t['name']}</b><br><small>{STATUS_LABEL[st]}"
            if t.get("start"):
                info += f" · {fmt_date(t.get('start'))}" + (f" – {fmt_date(t['end'])}" if t.get("end") else "")
                info += f" · {c.days(t)} ημ."
            if st != "done" and c.unfinished_deps(t):
                info += " · ⏳ περιμένει " + ", ".join(x["name"] for x in c.unfinished_deps(t))
            info += "</small>"
            lb = QLabel(info)
            h.addWidget(lb, 1)
            pb = QProgressBar()
            pb.setRange(0, 100)
            pb.setValue(c.progress(t))
            pb.setFixedWidth(110)
            pb.setStyleSheet(f"QProgressBar{{border:1px solid {T['border2']};border-radius:4px;background:{T['input']};text-align:center;color:{T['text']};}}"
                             f"QProgressBar::chunk{{background:{STATUS_COLOR[st]};}}")
            h.addWidget(pb)
            if st == "todo":
                b = QPushButton("▶ Έναρξη")
                b.setStyleSheet(BIG_BTN % (C_BLUE, "#1b6fc2"))
                b.clicked.connect(lambda _=False, t=t: self._do(self.win.do_start, t))
                h.addWidget(b)
            elif st == "progress":
                b = QPushButton("✔ Τέλος")
                b.setStyleSheet(BIG_BTN % (C_GREEN, "#1e8a4c"))
                b.clicked.connect(lambda _=False, t=t: self._do(self.win.do_finish, t))
                h.addWidget(b)
            e = QPushButton("✏️")
            e.setToolTip("Λεπτομέρειες / φωτογραφίες / λίστα ελέγχου")
            e.clicked.connect(lambda _=False, t=t: (self.win._edit(t), self.render()))
            h.addWidget(e)
            for w in (b if st != "done" else None, e):
                if w is not None and self.win.readonly:
                    w.setEnabled(False)
            v.addWidget(row)
        v.addStretch()
        self.lay.replaceWidget(old, self.body)
        old.deleteLater()
        done = all(task_status(t) == "done" for t in ts)
        self.b_next.setEnabled(not done and not self.win.readonly)
        if cur:
            self.b_next.setText(("✔ Τέλος «%s» → επόμενο" if task_status(cur) == "progress" else "▶ Έναρξη «%s»")
                                % _short(cur["name"], 28))
        else:
            self.b_next.setText("🎉 Ολοκληρώθηκε")

    def _do(self, fn, t):
        fn(t)
        self.render()

    def _next(self):
        self.win.do_next(self.uid)
        self.render()

    def _log(self):
        cur = unit_current(self.win.project, self.uid)
        self.win.log_add(cur["id"] if cur else None)
        self.render()


class UnitTile(QFrame):
    def __init__(self, win, p, u, c):
        super().__init__()
        self.win, self.uid = win, u["id"]
        ts = unit_tasks(p, u["id"])
        pct = c.overall(ts)
        done = ts and all(task_status(t) == "done" for t in ts)
        cur = unit_current(p, u["id"])
        col = C_GREEN if done else (C_ORANGE if pct > 0 else C_GREY)
        late = any(c.plan_days(t) and c.days(t) > c.plan_days(t) and task_status(t) == "progress" for t in ts)
        self.setStyleSheet(f"UnitTile QLabel{{color:{T['text']};background:transparent;}} "
                           f"UnitTile{{background:{T['surface']};border:1px solid {T['border']};border-top:6px solid {col};"
                           f"border-radius:12px;}} UnitTile:hover{{border-color:{T['primary']};}}")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(168)
        self.setMinimumWidth(200)
        v = QVBoxLayout(self)
        v.setContentsMargins(10, 8, 10, 8)
        h = QHBoxLayout()
        n = QLabel(f"<b style='font-size:15px'>{u['name']}</b>" + ("  ⚠" if late else ""))
        if late:
            n.setToolTip("Κάποια εργασία ξεπέρασε τις προγραμματισμένες ημέρες")
        h.addWidget(n)
        h.addStretch()
        pl = QLabel(f"<b style='font-size:20px;color:{col}'>{pct:.0f}%</b>")
        h.addWidget(pl)
        v.addLayout(h)
        pb = QProgressBar()
        pb.setRange(0, 100)
        pb.setValue(int(pct))
        pb.setTextVisible(False)
        pb.setFixedHeight(8)
        pb.setStyleSheet(f"QProgressBar{{border:none;background:{T['track']};border-radius:4px;}}"
                         f"QProgressBar::chunk{{background:{col};border-radius:4px;}}")
        v.addWidget(pb)
        if done:
            txt = "🎉 Όλα ολοκληρώθηκαν"
        elif cur and task_status(cur) == "progress":
            txt = f"◐ <b>{_short(cur['name'], 26)}</b> · {c.progress(cur)}%"
        elif cur:
            txt = f"○ Επόμενο: <b>{_short(cur['name'], 22)}</b>"
        else:
            txt = "—"
        lb = QLabel(txt)
        lb.setWordWrap(True)
        v.addWidget(lb)
        k = c.status_counts(ts)
        v.addWidget(QLabel(f"<small style='color:{T['muted']}'>✔ {k['done']} · ◐ {k['progress']} · ○ {k['todo']}</small>"))
        b = QPushButton("🎉 Έτοιμο" if done else ("✔ Τέλος → επόμενο" if cur and task_status(cur) == "progress"
                                                 else "▶ Έναρξη"))
        b.setStyleSheet(BIG_BTN % ((C_GREEN, "#1e8a4c") if cur and task_status(cur) == "progress" else (C_BLUE, "#1b6fc2"))
                        if not done else BIG_BTN % (T['btn'], T['btn']))
        b.setMinimumHeight(38)
        b.setEnabled(bool(not done and not win.readonly))
        b.clicked.connect(lambda: win.do_next(self.uid))
        v.addWidget(b)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            UnitDialog(self.win, self.uid).exec()
        super().mouseReleaseEvent(ev)


class TilesArea(QWidget):
    def __init__(self):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setSpacing(10)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.tiles = []
        self._cols = 0

    def set_tiles(self, tiles):
        for t in self.tiles:
            t.setParent(None)
            t.deleteLater()
        self.tiles = tiles
        self._cols = 0
        self._layout()

    def _layout(self):
        cols = max(1, self.width() // 230)
        if cols == self._cols and all(self.grid.indexOf(t) >= 0 for t in self.tiles):
            return
        self._cols = cols
        for t in self.tiles:
            self.grid.removeWidget(t)
        for i, t in enumerate(self.tiles):
            self.grid.addWidget(t, i // cols, i % cols)
        self.grid.setRowStretch(max(1, (len(self.tiles) + cols - 1) // cols), 1)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._layout()


class TodayPanel(QWidget):
    """🏠 Σήμερα: οδηγός επόμενου βήματος, μεγάλα κουμπιά, πλακίδια θεμελίων, τι γράφτηκε σήμερα."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.dismissed = set()
        v = QVBoxLayout(self)
        v.setSpacing(10)
        # μπάρα οδηγού
        self.guide = QFrame()
        self.guide.setStyleSheet(f"QFrame{{background:{T['guide_bg']};border:1px solid {T['guide_border']};border-radius:12px;}}")
        gh = QHBoxLayout(self.guide)
        self.g_text = QLabel()
        self.g_text.setWordWrap(True)
        self.g_text.setStyleSheet(f"border:none;font-size:14px;color:{T['guide_text']};background:transparent;")
        gh.addWidget(self.g_text, 1)
        self.g_btn = QPushButton()
        self.g_btn.setStyleSheet(BIG_BTN % (C_ORANGE, "#d68910"))
        self.g_btn.setMinimumHeight(44)
        gh.addWidget(self.g_btn)
        x = QPushButton("✕")
        x.setFlat(True)
        x.setToolTip("Απόκρυψη")
        x.setStyleSheet(f"border:none;font-size:16px;color:{T['guide_text']};background:transparent;")
        x.clicked.connect(self._dismiss)
        gh.addWidget(x)
        v.addWidget(self.guide)
        # κεφαλίδα
        head = QFrame()
        head.setStyleSheet(f"QFrame{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {T['header']},stop:1 {T['header2']});"
                           f"border-radius:14px;}} QLabel{{color:{T['header_text']};border:none;background:transparent;}}")
        hh = QHBoxLayout(head)
        hh.setContentsMargins(18, 12, 18, 12)
        self.h_pct = QLabel()
        self.h_pct.setStyleSheet("font-size:40px;font-weight:800;color:white;")
        hh.addWidget(self.h_pct)
        vv = QVBoxLayout()
        self.h_name = QLabel()
        self.h_name.setWordWrap(True)
        self.h_name.setStyleSheet("font-size:16px;font-weight:bold;color:white;")
        self.h_bar = QProgressBar()
        self.h_bar.setRange(0, 1000)
        self.h_bar.setTextVisible(False)
        self.h_bar.setFixedHeight(12)
        self.h_bar.setStyleSheet("QProgressBar{border:none;background:rgba(255,255,255,0.16);border-radius:6px;}"
                                 "QProgressBar::chunk{background:#2ecc71;border-radius:6px;}")
        self.h_info = QLabel()
        self.h_info.setStyleSheet(f"font-size:13px;color:{T['header_muted']};")
        vv.addWidget(self.h_name)
        vv.addWidget(self.h_bar)
        vv.addWidget(self.h_info)
        hh.addLayout(vv, 1)
        self.h_light = QLabel()
        self.h_light.setStyleSheet("font-size:15px;font-weight:bold;padding:8px 14px;border-radius:10px;color:white;background:#5d6d7e;")
        hh.addWidget(self.h_light)
        v.addWidget(head)
        # μεγάλα κουμπιά
        bh = QHBoxLayout()
        self.big = [big_button("▶ Ξεκινάει κάτι", C_BLUE, "#1b6fc2", lambda: win.pick_tasks("start"),
                               "Διάλεξε τις εργασίες που ξεκινούν σήμερα"),
                    big_button("✔ Τελείωσε κάτι", C_GREEN, "#1e8a4c", lambda: win.pick_tasks("finish"),
                               "Διάλεξε τις εργασίες που τελείωσαν"),
                    big_button("📓 Γράψε τι έγινε", C_NAVY, "#16304e", lambda: win.log_add(),
                               "Ποσότητα, συνεργείο, άτομα, μηχανήματα"),
                    big_button("⛔ Δεν δουλέψαμε", C_RED, "#c0392b", win.quick_stop,
                               "Βροχή, παγετός, αργία… – η μέρα δεν μετράει")]
        for b in self.big:
            bh.addWidget(b)
            win.edit_widgets.append(b)
        self.b_undo = big_button("↶ Αναίρεση", C_GREY, "#636e72", win.undo, "Ακύρωση της τελευταίας ενέργειας (Ctrl+Z)")
        self.b_undo.setMaximumWidth(150)
        bh.addWidget(self.b_undo)
        v.addLayout(bh)
        # πλακίδια
        tl = QHBoxLayout()
        self.t_title = QLabel("<b style='font-size:15px'>🧱 Θεμέλια / ζώνες</b>  "
                              f"<span style='color:{T['muted']}'>— πάτησε ένα πλακίδιο για λεπτομέρειες, ή το κουμπί για το επόμενο βήμα</span>")
        tl.addWidget(self.t_title, 1)
        v.addLayout(tl)
        self.tiles = TilesArea()
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setFrameShape(QFrame.Shape.NoFrame)
        sa.setWidget(self.tiles)
        v.addWidget(sa, 1)
        # σήμερα
        self.today = QLabel()
        self.today.setWordWrap(True)
        self.today.setStyleSheet(f"background:{T['surface']};border:1px solid {T['border']};border-radius:10px;padding:10px;color:{T['text']};")
        v.addWidget(self.today)
        self._guide_key = None

    def _dismiss(self):
        if self._guide_key:
            self.dismissed.add(self._guide_key)
        self.refresh()

    def guide_step(self):
        """→ (key, κείμενο, κουμπί, ενέργεια) – το επόμενο βήμα που προτείνεται."""
        w = self.win
        p = w.project
        c = w.calc
        today = dt.date.today()
        if getattr(w, "update_info", None):
            u = w.update_info
            return ("upd", f"🆕 <b>Νέα έκδοση v{u['version']}</b> είναι διαθέσιμη. Η ενημέρωση γίνεται με ένα κλικ "
                           "(τα δεδομένα σας μένουν ως έχουν).", "⬇ Ενημέρωση τώρα", w.do_update)
        sch = p.get("schedule") or {}
        f = sch.get("file")
        if f and not w.readonly:
            try:
                mt = os.path.getmtime(f) if os.path.isfile(f) else 0
            except Exception:
                mt = 0
            if mt > float(sch.get("mtime") or 0) + 2:
                return (f"msp{int(mt)}", f"📅 Το χρονοδιάγραμμα <b>{_h(os.path.basename(f))}</b> άλλαξε. "
                                         "Να περάσουν οι νέες ημερομηνίες; (η πρόοδος που έχετε γράψει μένει)",
                        "🔄 Ενημέρωση χρονοδιαγράμματος", lambda: w.import_msp(f, True))
        if not p["tasks"]:
            if p.get("_placeholder") or len(p["units"]) <= 1:
                return ("wiz", "👋 <b>Καλωσήρθες!</b> Ο οδηγός σε βάζει σε λειτουργία σε 1 λεπτό: "
                               "όνομα έργου → πόσα θεμέλια → ποιες εργασίες → πότε ξεκινάτε. "
                               "Έχεις χρονοδιάγραμμα <b>MS Project</b>; Σύρε το .mpp μέσα στο παράθυρο.",
                        "🧙 Ξεκίνα τον οδηγό", w.new_project)
            return ("tasks", "<b>Βήμα 2:</b> Πρόσθεσε εργασίες στα θεμέλια (π.χ. όλη τη Θεμελίωση).",
                    "➕ Εργασίες σε θεμέλια", lambda: w.multi_add(preselect_cat="Θεμελίωση", unit_id=None))
        if not any(t.get("start") for t in p["tasks"]):
            return ("first", "<b>Βήμα 3:</b> Όταν ξεκινήσει η πρώτη εργασία, πάτησε <b>▶</b> στο πλακίδιο του θεμελίου "
                             "ή «▶ Ξεκινάει κάτι». Η εφαρμογή γράφει μόνη της το ημερολόγιο.",
                    "▶ Ξεκινάει κάτι", lambda: w.pick_tasks("start"))
        if not p.get("lat") and not p.get("location"):
            return ("loc", "📍 Γράψε την <b>τοποθεσία</b> του έργου (π.χ. «Πτολ» → διάλεξε): ο καιρός όλου του έργου βγαίνει αυτόματα.",
                    "⚙ Στοιχεία έργου", w.edit_project)
        logged = any(e.get("date") == today.isoformat() for e in p.get("log", []))
        stopped = any(s.get("date") == today.isoformat() for s in p.get("stop_days", []))
        if not logged and not stopped and is_work(today, c.mode) and dt.datetime.now().hour >= 14:
            return (f"log{today}", "📓 Σήμερα δεν έχει γραφτεί τίποτα ακόμα. Τι έγινε; (ή «⛔ Δεν δουλέψαμε»)",
                    "📓 Γράψε τι έγινε", lambda: w.log_add())
        sc = c.schedule(p["tasks"])
        if sc and sc["delay"]:
            return ("delay", f"⚠ <b>Καθυστέρηση {sc['delay']} ημέρες</b> σε σχέση με το πρόγραμμα. "
                             "Δες την καμπύλη S για το πού χάνεται χρόνος.",
                    "📊 Διαγράμματα", lambda: w.tabs.setCurrentWidget(w.tab_charts))
        if today.weekday() in (4, 5):
            return (f"week{today}", "📅 Τέλος εβδομάδας: βγάλε την <b>εβδομαδιαία αναφορά</b> για τον εργοδότη.",
                    "📅 Εβδομαδιαία αναφορά", w.export_weekly)
        if w.cfg.get("sync_mode", "off") == "off":
            return ("sync", "📱 Θες να γράφουν και τα συνεργεία από το <b>κινητό</b>; Σύνδεσε server "
                            "(Raspberry Pi / Luckfox, ή αυτός ο υπολογιστής).",
                    "📡 Σύνδεση κινητών", w.settings)
        return ("ok", "✅ <b>Όλα ενημερωμένα.</b> Καλή δουλειά!", "", None)

    @staticmethod
    def _sched_txt(p, c):
        si = sched_info(p, c) if p["tasks"] else None
        if not si:
            return ""
        if si["done"]:
            return f"  ·  🏁 Τέλος {si['forecast']:%d/%m/%Y}"
        s = f"  ·  📅 Λήξη {si['finish']:%d/%m/%Y}"
        s += f" (σε {si['left']} ημ.)" if si["left"] >= 0 else f" (πέρασε {-si['left']} ημ.)"
        if si["delay"]:
            s += f" → εκτίμηση {si['forecast']:%d/%m/%Y}"
        return s

    def refresh(self):
        w = self.win
        p, c = w.project, w.calc
        key, text, btn, fn = self.guide_step()
        self._guide_key = key
        show = key not in self.dismissed
        self.guide.setVisible(show)
        if show:
            self.g_text.setText(text)
            self.g_btn.setVisible(bool(btn))
            self.g_btn.setText(btn)
            try:
                self.g_btn.clicked.disconnect()
            except Exception:
                pass
            if fn:
                self.g_btn.clicked.connect(fn)
            self.g_btn.setEnabled(not w.readonly or key == "upd")
        pct = c.overall(p["tasks"])
        self.h_pct.setText(f"{pct:.0f}%")
        nm = " ".join(p["name"].split())
        self.h_name.setText(nm)
        self.h_name.setToolTip(nm)
        self.h_bar.setValue(int(pct * 10))
        k = c.status_counts(p["tasks"])
        td = dt.date.today()
        wx = p.get("weather", {}).get(td.isoformat())
        self.h_info.setText(f"{GR_DAYS[td.weekday()]} {td:%d/%m/%Y}" + (f"  ·  {weather_short(wx)}" if wx else "")
                            + f"  ·  ✔ {k['done']}  ◐ {k['progress']}  ○ {k['todo']} εργασίες" + self._sched_txt(p, c))
        sc = c.schedule(p["tasks"])
        if not p["tasks"]:
            self.h_light.setText("⚪ Χωρίς εργασίες")
            self.h_light.setStyleSheet("font-size:15px;font-weight:bold;padding:8px 14px;border-radius:10px;color:white;background:#5d6d7e;")
        elif sc and sc["delay"]:
            self.h_light.setText(f"🔴 Καθυστέρηση {sc['delay']} ημ.")
            self.h_light.setStyleSheet("font-size:15px;font-weight:bold;padding:8px 14px;border-radius:10px;color:white;background:#c0392b;")
        elif sc:
            self.h_light.setText("🟢 Εντός προγράμματος")
            self.h_light.setStyleSheet("font-size:15px;font-weight:bold;padding:8px 14px;border-radius:10px;color:white;background:#1e8449;")
        else:
            self.h_light.setText("🟡 Χωρίς πρόγραμμα")
            self.h_light.setStyleSheet("font-size:15px;font-weight:bold;padding:8px 14px;border-radius:10px;color:white;background:#9a7d0a;")
        self.b_undo.setEnabled(bool(w.undo_stack) and not w.readonly)
        tiles = [UnitTile(w, p, u, c) for u in p["units"] if unit_tasks(p, u["id"])]
        if not tiles:
            ph = QLabel(f"<div style='font-size:16px;color:{T['muted']};padding:40px'>🧱 Δεν υπάρχουν ακόμα θεμέλια με εργασίες.<br><br>"
                        "Πάτα <b>🧙 Ξεκίνα τον οδηγό</b> στην κίτρινη μπάρα – σε 1 λεπτό είναι όλα έτοιμα.</div>")
            ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tiles = [ph]
        self.tiles.set_tiles(tiles)
        self.t_title.setVisible(any(unit_tasks(p, u["id"]) for u in p["units"]))
        lines = []
        for e in sorted([e for e in p.get("log", []) if e.get("date") == td.isoformat()], key=lambda x: x.get("id")):
            t = c.by_id.get(e.get("task"))
            if not t:
                continue
            s = f"{c.unit_of(t)} · {t['name']}"
            if e.get("auto"):
                s = f"{e.get('notes', '')} — {s}"
            else:
                s = "📓 " + s + (f" — {float(e['qty']):g} {t.get('uom', '')}" if e.get("qty") else "") + \
                    (f" — {e['crew']}" if e.get("crew") else "")
            lines.append(s)
        if any(s.get("date") == td.isoformat() for s in p.get("stop_days", [])):
            lines.insert(0, "⛔ Σήμερα: ημέρα διακοπής")
        self.today.setText(tr("<b>📋 Σήμερα:</b> ") + ("<br>".join(tr(x) for x in lines[-8:]) if lines else
                                                   tr(f"<span style='color:{T['faint']}'>τίποτα ακόμα</span>")))


class PathEdit(QWidget):
    """🏷 Κατηγορία σε επίπεδα: ΕΚΣΚΑΦΗ › ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α
    Κάθε επίπεδο είναι λίστα με ό,τι υπάρχει ήδη (ή γράφεις νέο) – το επόμενο κουτί εμφανίζεται μόνο του."""
    MAX = 8

    def __init__(self, tasks, path=None, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.h = QHBoxLayout()
        self.h.setSpacing(4)
        outer.addLayout(self.h, 1)
        self.boxes = []
        self._busy = False
        for v in (path or []):
            self._add(v)
        self._add("")

    def _add(self, text):
        if len(self.boxes) >= self.MAX:
            return
        if self.boxes:
            a = QLabel("›")
            a.setStyleSheet(f"color:{T['muted']};font-size:16px;font-weight:bold;")
            self.h.addWidget(a)
        cb = QComboBox()
        cb.setEditable(True)
        cb.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        cb.setMinimumWidth(110)
        cb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        cb.lineEdit().setPlaceholderText("επίπεδο %d…" % (len(self.boxes) + 1) if self.boxes else "π.χ. ΕΚΣΚΑΦΗ")
        idx = len(self.boxes)
        self.boxes.append(cb)
        self._fill(idx)
        cb.setCurrentText(text)
        cb.editTextChanged.connect(lambda *_: self._changed(idx))
        cb.activated.connect(lambda *_: self._changed(idx))
        self.h.addWidget(cb)
        if getattr(self, "changed_hook", None):
            self.changed_hook(cb)

    def _fill(self, i):
        cb = self.boxes[i]
        cur = cb.currentText()
        pref = tuple(self.value()[:i]) if i else ()
        self._busy = True
        cb.blockSignals(True)
        cb.clear()
        cb.addItems(path_children(self.tasks, pref))
        cb.setCurrentText(cur)
        cb.blockSignals(False)
        self._busy = False

    def _changed(self, i):
        if self._busy:
            return
        for j in range(i + 1, len(self.boxes)):
            self._fill(j)
        if self.boxes[-1].currentText().strip():
            self._add("")

    def value(self):
        out = []
        for cb in self.boxes:
            v = " ".join(cb.currentText().split())
            if not v:
                break
            out.append(v)
        return out

    def set_value(self, path):
        for i, cb in enumerate(self.boxes):
            cb.setCurrentText(path[i] if i < len(path) else "")
        while len(self.boxes) <= len(path):
            self._add(path[len(self.boxes)] if len(self.boxes) < len(path) else "")


def _multi_paths(raw_levels):
    """['ΠΥΛΗ 830, ΠΥΛΗ 870', 'ΖΥΓΟΣ 3', 'ΦΑΣΗ Α, ΦΑΣΗ Β'] → 4 διαδρομές (όλοι οι συνδυασμοί)."""
    import itertools
    lv = [[" ".join(v.split()) for v in str(x).split(",") if v.strip()] for x in raw_levels]
    lv = [x for x in lv if x]
    return [list(c) for c in itertools.product(*lv)] if lv else []


class PartDialog(QDialog):
    """➕ Νέα ανάλυση (μία ή πολλές μαζί) ή ✏ διόρθωση υπο-εργασίας."""

    def __init__(self, win, t, prefix=(), part=None):
        super().__init__(win)
        self.t, self.part = t, part
        self.setWindowTitle("🧩 " + ("Διόρθωση υπο-εργασίας" if part else "Ανάλυση εργασίας"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"<b style='font-size:15px'>{_h(t['name'])}</b>"))
        if not part:
            lay.addWidget(WrapLabel(
                f"<span style='color:{T['muted']}'>➡ <b>Επόμενο κουτί = ένα επίπεδο πιο μέσα</b> "
                "(π.χ. ΠΥΛΗ 830 › ΖΥΓΟΣ 3).<br>"
                "↔ <b>Δίπλα-δίπλα (ίδιο επίπεδο) = με κόμμα στο ίδιο κουτί</b>, π.χ. "
                "<b>ΠΥΛΗ 830</b> › <b>ΖΥΓΟΣ 3</b> › <b>ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ</b> = 3 θέσεις.</span>"))
        all_parts = [x for tt in win.project["tasks"] for x in parts_of(tt)]
        start = task_path(part) if part else list(prefix)
        self.pe = PathEdit(all_parts, start)
        lay.addWidget(self.pe)
        f = QFormLayout()
        self.sp_w = QDoubleSpinBox()
        self.sp_w.setRange(0.1, 100)
        self.sp_w.setDecimals(1)
        self.sp_w.setValue(float((part or {}).get("weight", 1) or 1))
        self.sp_w.setToolTip("Πόσο «μετράει» στην πρόοδο της εργασίας (1 = όλες ίσες)")
        f.addRow("Βάρος:", self.sp_w)
        lay.addLayout(f)
        self.lbl = QLabel()
        self.lbl.setStyleSheet(f"color:{C_GREEN};font-weight:bold;")
        lay.addWidget(self.lbl)
        self.prev = QLabel()
        self.prev.setStyleSheet(f"color:{T['text']};background:{T['surface2']};border:1px solid {T['border']};"
                                "border-radius:8px;padding:6px 10px;")
        self.prev.setVisible(not part)
        lay.addWidget(self.prev)
        for cb in self.pe.boxes:
            cb.editTextChanged.connect(self._count)
        self.pe.changed_hook = self._hook
        bb = ok_cancel(self)
        bb.accepted.connect(self._ok)
        lay.addWidget(bb)
        self.resize(820, 260)
        self._count()

    def _hook(self, cb):
        cb.editTextChanged.connect(self._count)

    def raw(self):
        return [cb.currentText() for cb in self.pe.boxes if cb.currentText().strip()]

    def paths(self):
        if self.part:
            v = [" ".join(x.split()) for x in self.raw()]
            return [v] if v else []
        return _multi_paths(self.raw())

    def _count(self, *_):
        n = len(self.paths())
        if self.part:
            self.lbl.setText("")
            return
        have = {tuple(task_path(x)) for x in parts_of(self.t)}
        dup = sum(1 for pth in self.paths() if tuple(pth) in have)
        self.lbl.setText((f"➕ Θα δημιουργηθ{'εί' if n == 1 else 'ούν'} {n - dup} υπο-εργασί{'α' if n - dup == 1 else 'ες'}"
                          if n else "") + (f"  (οι {dup} υπάρχουν ήδη)" if dup else ""))
        # προεπισκόπηση σαν δέντρο: έτσι φαίνεται αμέσως αν μπήκαν «μέσα» ή «δίπλα»
        lines, seen = [], set()
        for pth in self.paths()[:40]:
            for i in range(len(pth)):
                k = tuple(pth[:i + 1])
                if k not in seen:
                    seen.add(k)
                    lines.append("&nbsp;" * 6 * i + ("▸ " if i < len(pth) - 1 else "• ") + _h(pth[i]))
        self.prev.setText("<b>Προεπισκόπηση:</b><br>" + "<br>".join(lines[:24]) + ("<br>…" if len(lines) > 24 else "")
                          if lines else "")
        self.prev.setVisible(bool(lines) and not self.part)
        QTimer.singleShot(0, lambda: self.resize(max(self.width(), 820), self.sizeHint().height()))

    def _ok(self):
        if not self.paths():
            QMessageBox.information(self, "Ανάλυση", "Γράψτε τουλάχιστον το πρώτο επίπεδο.")
            return
        if len(self.paths()) > 300:
            QMessageBox.warning(self, "Ανάλυση", "Πάρα πολλοί συνδυασμοί (>300). Χωρίστε τους σε λιγότερους.")
            return
        self.accept()


class PartsCopyDialog(QDialog):
    """📋 Η ίδια ανάλυση και σε άλλες εργασίες."""

    def __init__(self, win, src):
        super().__init__(win)
        self.setWindowTitle("📋 Αντιγραφή ανάλυσης")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Η ανάλυση της <b>{_h(src['name'])}</b> ({len(parts_of(src))} υπο-εργασίες) "
                             "να μπει και σε:<br><span style='color:" + T['muted'] + "'>(χωρίς πρόοδο · όσες υπάρχουν ήδη "
                             "δεν διπλασιάζονται)</span>"))
        self.lst = QListWidget()
        c = win.calc or Calc(win.project)
        for t in win.project["tasks"]:
            if t is src:
                continue
            d, n = parts_counts(t)
            it = QListWidgetItem(f"{c.unit_of(t)} · {t['name']}" + (f"   🧩 {n}" if n else ""))
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked)
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            self.lst.addItem(it)
        lay.addWidget(self.lst, 1)
        h = QHBoxLayout()
        for txt, st in (("Όλες", Qt.CheckState.Checked), ("Καμία", Qt.CheckState.Unchecked)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _=False, st=st: [self.lst.item(i).setCheckState(st) for i in range(self.lst.count())])
            h.addWidget(b)
        h.addStretch()
        lay.addLayout(h)
        bb = ok_cancel(self)
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)
        self.resize(620, 520)

    def ids(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
                if self.lst.item(i).checkState() == Qt.CheckState.Checked]


SORT_ROLE = Qt.ItemDataRole.UserRole + 7


def _nat_key(s):
    """Φυσική ταξινόμηση: «ΦΑΣΗ 2» πριν από «ΦΑΣΗ 10», χωρίς τόνους/κεφαλαία."""
    import re
    out = []
    for part in re.split(r"(\d+)", _norm(s or "")):
        if not part:
            continue
        out.append((0, int(part), "") if part.isdigit() else (1, 0, part))
    return tuple(out)


class SortItem(QTreeWidgetItem):
    """Γραμμή δέντρου που ταξινομείται σωστά (αριθμοί, ημερομηνίες, ποσοστά)."""

    def __lt__(self, other):
        tw = self.treeWidget()
        col = tw.sortColumn() if tw else 0
        a, b = self.data(col, SORT_ROLE), other.data(col, SORT_ROLE)
        a = _nat_key(self.text(col)) if a is None else a
        b = _nat_key(other.text(col)) if b is None else b
        try:
            return a < b
        except TypeError:
            return str(a) < str(b)


class _RowDelegate(QStyledItemDelegate):
    """Γραμμές λίστας με σωστό ύψος σε κάθε οθόνη/κλίμακα Windows (κουτάκι + κείμενο δεν πατάνε το ένα πάνω στο άλλο)."""

    def sizeHint(self, opt, idx):
        s = super().sizeHint(opt, idx)
        fm = opt.fontMetrics
        return QSize(s.width(), max(s.height() + 6, fm.height() + 14, 30))


class _TreeDelegate(QStyledItemDelegate):
    """Δέντρα/πίνακες: άνετο ύψος γραμμής και καθαρό πεδίο επεξεργασίας που γεμίζει όλο το κελί."""

    def sizeHint(self, opt, idx):
        s = super().sizeHint(opt, idx)
        fm = opt.fontMetrics
        return QSize(s.width(), max(s.height() + 6, fm.height() + 12, 26))

    def createEditor(self, parent, opt, idx):
        ed = super().createEditor(parent, opt, idx)
        if isinstance(ed, QLineEdit):
            ed.setProperty("sl_inline", True)
            ed.setFrame(False)
            ed.setStyleSheet(f"QLineEdit, QLineEdit:focus{{background:{T['input']};color:{T['text']};"
                             f"border:2px solid {T['primary']};border-radius:4px;padding:2px 6px;margin:0;"
                             f"selection-background-color:{T['primary']};selection-color:white;}}")
            fo = QFont(opt.font)
            fo.setBold(False)
            ed.setFont(fo)
        return ed

    def updateEditorGeometry(self, ed, opt, idx):
        # το πεδίο παίρνει όσο ύψος χρειάζεται η γραμματοσειρά (σε κάθε κλίμακα Windows) – ποτέ κομμένα γράμματα
        r = opt.rect
        if not isinstance(ed, QLineEdit) or not ed.property("sl_inline"):
            ed.setGeometry(r)                    # κουτιά μέσα σε κελιά (combo / spin): ακριβώς στο κελί
            return
        fm = ed.fontMetrics()
        h = max(r.height(), ed.sizeHint().height(), fm.height() + 14)
        ed.setMinimumHeight(h)
        ed.setGeometry(r.x(), r.y() + (r.height() - h) // 2, max(r.width(), 160), h)

    def setEditorData(self, ed, idx):
        super().setEditorData(ed, idx)
        if isinstance(ed, QLineEdit):
            QTimer.singleShot(0, ed.selectAll)


class UiFix(QObject):
    """Προσαρμογή όλης της εφαρμογής σε μικρές/μεγάλες οθόνες και κλίμακες Windows:
    • λίστες: σωστό ύψος γραμμής, αναδίπλωση μεγάλων κειμένων αντί για οριζόντια κύλιση
    • λίστες επιλογής (combo): δεν φαρδαίνουν το παράθυρο· η αναδυόμενη λίστα ανοίγει όσο χρειάζεται για να διαβάζεται
    • παράθυρα διαλόγου: ποτέ μεγαλύτερα από την οθόνη, πάντα μέσα σε αυτή"""

    def eventFilter(self, obj, ev):
        t = ev.type()
        try:
            if t == ev.Type.Polish:
                if isinstance(obj, (QTreeWidget, QTableWidget)) and not obj.property("sl_fix"):
                    obj.setProperty("sl_fix", True)
                    if type(obj.itemDelegate()) is QStyledItemDelegate:
                        obj.setItemDelegate(_TreeDelegate(obj))
                elif isinstance(obj, QListWidget) and not obj.property("sl_fix"):
                    obj.setProperty("sl_fix", True)
                    obj.setItemDelegate(_RowDelegate(obj))
                    if not obj.property("sl_nowrap"):
                        obj.setWordWrap(True)
                        obj.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                        obj.setResizeMode(QListWidget.ResizeMode.Adjust)
                        obj.setTextElideMode(Qt.TextElideMode.ElideNone)
                elif isinstance(obj, QComboBox) and not obj.property("sl_fix"):
                    obj.setProperty("sl_fix", True)
                    if obj.sizeAdjustPolicy() == QComboBox.SizeAdjustPolicy.AdjustToContentsOnFirstShow:
                        obj.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                        if obj.minimumContentsLength() == 0:
                            obj.setMinimumContentsLength(10)
                    obj.installEventFilter(self)
            elif t in (ev.Type.MouseButtonPress, ev.Type.KeyPress) and isinstance(obj, QComboBox):
                v = obj.view()
                need = v.sizeHintForColumn(0) + 36
                scr = (obj.screen() or QApplication.primaryScreen()).availableGeometry()
                v.setMinimumWidth(int(min(max(need, obj.width()), scr.width() * 0.85)))
            elif t == ev.Type.Show and isinstance(obj, QDialog) and obj.isWindow():
                QTimer.singleShot(0, lambda o=obj: self._fit(o))
        except RuntimeError:
            pass
        return False

    @staticmethod
    def _fit(d):
        try:
            scr = (d.screen() or QApplication.primaryScreen()).availableGeometry()
        except RuntimeError:
            return
        mw, mh = int(scr.width() * 0.96), int(scr.height() * 0.94)
        w, h = min(d.width(), mw), min(d.height(), mh)
        if (w, h) != (d.width(), d.height()):
            d.setMaximumSize(max(mw, d.minimumWidth()), max(mh, d.minimumHeight()))
            d.resize(w, h)
        g = d.frameGeometry()
        x = min(max(g.x(), scr.x()), scr.right() - g.width())
        y = min(max(g.y(), scr.y()), scr.bottom() - g.height())
        if (x, y) != (g.x(), g.y()):
            d.move(max(scr.x(), x), max(scr.y(), y))


def WrapLabel(html=""):
    lb = QLabel(html)
    lb.setWordWrap(True)
    lb.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
    return lb


class ElideLabel(QLabel):
    """Ετικέτα που κόβεται με «…» όταν στενεύει το παράθυρο (ολόκληρο το κείμενο στο tooltip)."""

    def __init__(self, *a):
        super().__init__(*a)
        self._full = ""
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(40)

    def setText(self, txt):
        self._full = tr(txt or "")
        self.setToolTip(self._full)
        self._elide()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._elide()

    def _elide(self):
        fm = self.fontMetrics()
        QLabel.setText(self, fm.elidedText(self._full, Qt.TextElideMode.ElideRight, max(20, self.width() - 4)))


class _ResizeHook(QObject):
    def __init__(self, w, fn):
        super().__init__(w)
        self.fn = fn
        w.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() == ev.Type.Resize:
            QTimer.singleShot(0, self.fn)
        return False


class _TreeSorter(QObject):
    """Ταξινόμηση/πλάτη τύπου Excel για ένα QTreeWidget (QObject-παιδί του δέντρου → σίγουρη διάρκεια ζωής)."""

    def __init__(self, tree, rebuild=None):
        super().__init__(tree)
        self.tree, self.rebuild = tree, rebuild
        hh = tree.header()
        hh.sectionClicked.connect(self.clicked)
        hh.sectionHandleDoubleClicked.connect(self.autosize)
        hh.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh.customContextMenuRequested.connect(self.menu)

    def apply(self, col, order=None):
        tree, hh = self.tree, self.tree.header()
        if col is None or col < 0:
            tree._sort = None
            hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
            if self.rebuild:
                self.rebuild()
            return
        tree._sort = (col, order)
        hh.setSortIndicator(col, order)
        tree.sortItems(col, order)

    def clicked(self, col):
        QTimer.singleShot(0, lambda: self._cycle(col))

    def _cycle(self, col):
        cur = getattr(self.tree, "_sort", None)
        if not cur or cur[0] != col:
            self.apply(col, Qt.SortOrder.AscendingOrder)
        elif cur[1] == Qt.SortOrder.AscendingOrder:
            self.apply(col, Qt.SortOrder.DescendingOrder)
        else:
            self.apply(-1)

    def autosize(self, col):
        self.tree.resizeColumnToContents(col)

    def menu(self, pos):
        tree, hh = self.tree, self.tree.header()
        col = hh.logicalIndexAt(pos)
        m = QMenu(tree)
        if col >= 0:
            name = tree.headerItem().text(col)
            m.addAction(f"🔼 Α → Ω  ({name})", lambda: self.apply(col, Qt.SortOrder.AscendingOrder))
            m.addAction(f"🔽 Ω → Α  ({name})", lambda: self.apply(col, Qt.SortOrder.DescendingOrder))
        m.addAction("↩ Αρχική σειρά", lambda: self.apply(-1))
        m.addSeparator()
        if col >= 0:
            m.addAction("↔ Αυτόματο πλάτος στήλης", lambda: tree.resizeColumnToContents(col))
        m.addAction("↔ Αυτόματο πλάτος σε όλες", lambda: [tree.resizeColumnToContents(i) for i in range(tree.columnCount())])
        m.addSeparator()
        m.addAction("⊞ Ανάπτυξη όλων", tree.expandAll)
        m.addAction("⊟ Σύμπτυξη όλων", tree.collapseAll)
        m.exec(hh.mapToGlobal(pos))


def tree_excel(tree, rebuild=None, stretch=True):
    """Δέντρο σαν Excel: κλικ στον τίτλο = Α→Ω → Ω→Α → αρχική σειρά · διπλό κλικ στο διαχωριστικό = αυτόματο πλάτος ·
    δεξί κλικ στους τίτλους = μενού."""
    tree.setSortingEnabled(False)          # (πρώτα: το setSortingEnabled αλλάζει το «clickable» του τίτλου)
    hh = tree.header()
    hh.setSectionsClickable(True)
    hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    hh.setStretchLastSection(stretch)
    hh.setSortIndicatorShown(True)
    hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
    hh.setMinimumSectionSize(36)
    hh.setToolTip("Κλικ: ταξινόμηση Α→Ω / Ω→Α / αρχική σειρά  ·  διπλό κλικ στο διαχωριστικό: αυτόματο πλάτος  ·  "
                  "δεξί κλικ: μενού")
    tree._sort = None
    tree._sorter = _TreeSorter(tree, rebuild)


# ── Πίνακες (QTableWidget) σαν Excel: ίδια συμπεριφορά παντού (Ημερολόγιο, Θεμέλια, Καιρός, εισαγωγή…)
ORIG_ROLE = Qt.ItemDataRole.UserRole + 9
_QTWI = QTableWidgetItem


def _cell_key(it):
    import re
    v = it.data(SORT_ROLE)
    if v is not None:
        return (0, 1, v) if isinstance(v, (int, float)) else (0, 2, str(v))
    t = (it.text() or "").strip()
    if not t or t in ("—", "-"):
        if it.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            return (0, 1, 1 if it.checkState() == Qt.CheckState.Checked else 0)
        return (9,)
    m = re.search(r"(?:^|\s)(\d{1,2})/(\d{1,2})/(\d{2,4})\b", t)
    if m and len(t) <= 16:
        y = int(m.group(3))
        return (0, 0, (y + 2000 if y < 100 else y, int(m.group(2)), int(m.group(1))))
    m = re.match(r"^[+-]?\d+(?:[.,]\d+)?", t)
    if m and not re.match(r"^\d+\s*[A-Za-zΑ-Ωα-ω]{3,}", t):
        return (0, 1, float(m.group(0).replace(",", ".")))
    return (1, _nat_key(t))


class QTableWidgetItem(_QTWI):
    """Κελί πίνακα που ταξινομείται σωστά: ημερομηνίες, αριθμοί, ποσοστά, κείμενο χωρίς τόνους."""

    def __lt__(self, other):
        a, b = _cell_key(self), _cell_key(other)
        try:
            return a < b
        except TypeError:
            return str(a) < str(b)


def table_excel(tbl, rebuild=None, stretch=True):
    """Πίνακας σαν Excel: κλικ στον τίτλο = Α→Ω → Ω→Α → αρχική σειρά · διπλό κλικ στο διαχωριστικό = αυτόματο
    πλάτος · δεξί κλικ στους τίτλους = μενού. Οι γραμμές θυμούνται τη θέση τους (orig_row)."""
    tbl.setSortingEnabled(False)
    hh = tbl.horizontalHeader()
    hh.setSectionsClickable(True)
    hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    hh.setStretchLastSection(stretch)
    hh.setSortIndicatorShown(True)
    hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
    hh.setMinimumSectionSize(34)
    hh.setToolTip("Κλικ: ταξινόμηση Α→Ω / Ω→Α / αρχική σειρά  ·  διπλό κλικ στο διαχωριστικό: αυτόματο πλάτος  ·  "
                  "δεξί κλικ: μενού")
    tbl._sort = None
    tbl._sorter = _TableSorter(tbl, rebuild)


def _stamp_rows(tbl):
    for r in range(tbl.rowCount()):
        it = tbl.item(r, 0)
        if it is None:
            it = QTableWidgetItem("")
            it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            tbl.setItem(r, 0, it)
        if it.data(ORIG_ROLE) is None:
            it.setData(ORIG_ROLE, r)


def orig_row(tbl, r):
    """Γραμμή του πίνακα → θέση στα αρχικά δεδομένα (ίδια αν δεν έχει γίνει ταξινόμηση)."""
    if r is None or r < 0:
        return -1
    it = tbl.item(r, 0)
    v = it.data(ORIG_ROLE) if it is not None else None
    return v if isinstance(v, int) else r


def table_resort(tbl):
    s = getattr(tbl, "_sort", None)
    if s:
        bs = tbl.signalsBlocked()
        tbl.blockSignals(True)
        _stamp_rows(tbl)
        tbl.sortItems(s[0], s[1])
        tbl.blockSignals(bs)


def table_autosize_once(tbl):
    if not getattr(tbl, "_sized", False) and tbl.rowCount():
        tbl._sized = True
        tbl.resizeColumnsToContents()
        for k in range(tbl.columnCount()):
            if tbl.columnWidth(k) > 420:
                tbl.setColumnWidth(k, 420)


class _TableSorter(QObject):
    def __init__(self, tbl, rebuild=None):
        super().__init__(tbl)
        self.tbl, self.rebuild = tbl, rebuild
        hh = tbl.horizontalHeader()
        hh.sectionClicked.connect(self.clicked)
        hh.sectionHandleDoubleClicked.connect(self.autosize)
        hh.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh.customContextMenuRequested.connect(self.menu)

    def apply(self, col, order=None):
        tbl, hh = self.tbl, self.tbl.horizontalHeader()
        if col is None or col < 0:
            tbl._sort = None
            hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
            if self.rebuild:
                self.rebuild()
            else:
                _stamp_rows(tbl)
                bs = tbl.signalsBlocked()
                tbl.blockSignals(True)
                rows = sorted(range(tbl.rowCount()), key=lambda r: orig_row(tbl, r))
                data = [[tbl.takeItem(r, c) for c in range(tbl.columnCount())] for r in rows]
                for r, line in enumerate(data):
                    for c, it in enumerate(line):
                        if it is not None:
                            tbl.setItem(r, c, it)
                tbl.blockSignals(bs)
            return
        tbl._sort = (col, order)
        hh.setSortIndicator(col, order)
        table_resort(tbl)

    def clicked(self, col):
        QTimer.singleShot(0, lambda: self._cycle(col))

    def _cycle(self, col):
        cur = getattr(self.tbl, "_sort", None)
        if not cur or cur[0] != col:
            self.apply(col, Qt.SortOrder.AscendingOrder)
        elif cur[1] == Qt.SortOrder.AscendingOrder:
            self.apply(col, Qt.SortOrder.DescendingOrder)
        else:
            self.apply(-1)

    def autosize(self, col):
        self.tbl.resizeColumnToContents(col)

    def menu(self, pos):
        tbl, hh = self.tbl, self.tbl.horizontalHeader()
        col = hh.logicalIndexAt(pos)
        m = QMenu(tbl)
        if col >= 0:
            hi = tbl.horizontalHeaderItem(col)
            name = hi.text() if hi else str(col + 1)
            m.addAction(f"🔼 Α → Ω  ({name})", lambda: self.apply(col, Qt.SortOrder.AscendingOrder))
            m.addAction(f"🔽 Ω → Α  ({name})", lambda: self.apply(col, Qt.SortOrder.DescendingOrder))
        m.addAction("↩ Αρχική σειρά", lambda: self.apply(-1))
        m.addSeparator()
        if col >= 0:
            m.addAction("↔ Αυτόματο πλάτος στήλης", lambda: tbl.resizeColumnToContents(col))
        m.addAction("↔ Αυτόματο πλάτος σε όλες", tbl.resizeColumnsToContents)
        m.exec(hh.mapToGlobal(pos))


def tree_resort(tree):
    """Μετά από ξαναγέμισμα: κρατά την ταξινόμηση που διάλεξε ο χρήστης."""
    s = getattr(tree, "_sort", None)
    if s:
        tree.sortItems(s[0], s[1])


def tree_style(tree):
    tree.setStyleSheet(
        f"QTreeWidget{{background:{T['surface']};color:{T['text']};border:1px solid {T['border']};border-radius:8px;}}"
        f"QTreeWidget::item{{height:28px;}}"
        f"QTreeWidget::item:selected{{background:{T['sel']};color:{T['sel_text']};}}"
        f"QTreeWidget::item:hover:!selected{{background:{T['surface2']};}}")


def _bd_entry_weight(t, x):
    """Βάρος μιας υπο-εργασίας μέσα στο έργο = βαρύτητα εργασίας × μερίδιο στην εργασία."""
    if x is None:
        return float(wgt(t))
    ps = parts_of(t)
    tw = sum(max(0.1, float(y.get("weight", 1) or 1)) for y in ps) or 1
    return float(wgt(t)) * max(0.1, float(x.get("weight", 1) or 1)) / tw


def _bd_summary(entries, calc):
    """entries = [(task, part|None)] → (pct, status, done, n, min_start, max_end)."""
    if not entries:
        return 0.0, "todo", 0, 0, None, None
    tw = sum(_bd_entry_weight(t, x) for t, x in entries) or 1
    pc = sum(_bd_entry_weight(t, x) * (part_pct(x) if x is not None else calc.progress(t)) for t, x in entries) / tw
    objs = [x if x is not None else t for t, x in entries]
    dn = sum(1 for o in objs if o.get("end"))
    st = "done" if dn == len(objs) else ("progress" if any(o.get("start") for o in objs) else "todo")
    ss = [parse_date(o.get("start")) for o in objs if parse_date(o.get("start"))]
    ee = [parse_date(o.get("end")) for o in objs if parse_date(o.get("end"))]
    return pc, st, dn, len(objs), (min(ss) if ss else None), (max(ee) if ee and dn == len(objs) else None)


STATUS_ICON = {"done": "✔", "progress": "◐", "todo": "○"}


class BulkPartsDialog(QDialog):
    """➕ Η ίδια ανάλυση σε πολλές εργασίες μαζί (ή σε όλο το έργο)."""

    def __init__(self, win, preselect=None):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("🧩 Ανάλυση σε όλο το έργο")
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel(
            f"<b style='font-size:15px'>1. Γράψτε την ανάλυση</b><br><span style='color:{T['muted']}'>"
            "➡ Επόμενο κουτί = ένα επίπεδο πιο μέσα · ↔ δίπλα-δίπλα = με <b>κόμμα</b> στο ίδιο κουτί, π.χ. "
            "<b>ΠΥΛΗ 830, ΠΥΛΗ 870</b> › <b>ΖΥΓΟΣ 3</b> › <b>ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ</b></span>"))
        all_parts = [x for t in win.project["tasks"] for x in parts_of(t)]
        self.pe = PathEdit(all_parts, [])
        self.pe.changed_hook = lambda cb: cb.editTextChanged.connect(self._count)
        for cb in self.pe.boxes:
            cb.editTextChanged.connect(self._count)
        lay.addWidget(self.pe)
        h = QHBoxLayout()
        h.addWidget(QLabel("Βάρος κάθε υπο-εργασίας:"))
        self.sp_w = QDoubleSpinBox()
        self.sp_w.setRange(0.1, 100)
        self.sp_w.setDecimals(1)
        self.sp_w.setValue(1)
        h.addWidget(self.sp_w)
        h.addStretch()
        lay.addLayout(h)
        lay.addWidget(QLabel("<b style='font-size:15px'>2. Σε ποιες εργασίες;</b>"))
        self.lst = QListWidget()
        c = win.calc or Calc(win.project)
        pre = set(preselect or [])
        for t in win.project["tasks"]:
            d, n = parts_counts(t)
            it = QListWidgetItem(f"{t['name']}   ·   {c.unit_of(t)}" + (f"   🧩 {n}" if n else ""))
            it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            on = (t["id"] in pre) if pre else not n
            it.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            self.lst.addItem(it)
        self.lst.itemChanged.connect(self._count)
        lay.addWidget(self.lst, 1)
        h = QHBoxLayout()
        for txt, fn in (("✅ Όλες", lambda: self._set(lambda t: True)), ("⬜ Καμία", lambda: self._set(lambda t: False)),
                        ("🆕 Μόνο όσες δεν έχουν ανάλυση", lambda: self._set(lambda t: not parts_of(t)))):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch()
        lay.addLayout(h)
        self.lbl = QLabel()
        self.lbl.setStyleSheet(f"color:{C_GREEN};font-weight:bold;font-size:14px;")
        lay.addWidget(self.lbl)
        h = QHBoxLayout()
        h.addStretch()
        c_ = QPushButton("Άκυρο")
        c_.clicked.connect(self.reject)
        ok = QPushButton("✔ Εφαρμογή")
        ok.setStyleSheet(BIG_BTN % (C_GREEN, "#1e8449"))
        ok.setMinimumHeight(42)
        ok.clicked.connect(self._ok)
        h.addWidget(c_)
        h.addWidget(ok)
        lay.addLayout(h)
        scr = QApplication.primaryScreen().availableGeometry()
        self.resize(min(900, int(scr.width() * 0.9)), min(680, int(scr.height() * 0.85)))
        self._count()

    def _set(self, fn):
        by = {t["id"]: t for t in self.win.project["tasks"]}
        self.lst.blockSignals(True)
        for i in range(self.lst.count()):
            it = self.lst.item(i)
            it.setCheckState(Qt.CheckState.Checked if fn(by[it.data(Qt.ItemDataRole.UserRole)]) else Qt.CheckState.Unchecked)
        self.lst.blockSignals(False)
        self._count()

    def ids(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
                if self.lst.item(i).checkState() == Qt.CheckState.Checked]

    def paths(self):
        return _multi_paths([cb.currentText() for cb in self.pe.boxes if cb.currentText().strip()])

    def plan(self):
        by = {t["id"]: t for t in self.win.project["tasks"]}
        out = []
        for tid in self.ids():
            have = {tuple(task_path(x)) for x in parts_of(by[tid])}
            new = [p for p in self.paths() if tuple(p) not in have]
            if new:
                out.append((by[tid], new))
        return out

    def _count(self, *_):
        pl = self.plan()
        n = sum(len(x[1]) for x in pl)
        self.lbl.setText(f"➕ Θα δημιουργηθούν {n} υπο-εργασίες σε {len(pl)} εργασίες" if n else
                         "Γράψτε την ανάλυση και τσεκάρετε εργασίες")

    def _ok(self):
        if not self.plan():
            QMessageBox.information(self, "Ανάλυση", "Δεν υπάρχει κάτι νέο να προστεθεί.")
            return
        if len(self.paths()) > 300:
            QMessageBox.warning(self, "Ανάλυση", "Πάρα πολλοί συνδυασμοί (>300).")
            return
        self.accept()


class BDTree(QTreeWidget):
    """Δέντρο ανάλυσης με drag & drop: σύρε ένα επίπεδο πάνω σε άλλο (μέσα) ή ανάμεσα (πριν/μετά)."""

    def __init__(self, view):
        super().__init__()
        self.view = view
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    def _movable(self):
        its = self.selectedItems()
        return bool(its) and all((it.data(0, Qt.ItemDataRole.UserRole) or {}).get("kind") in ("part", "path")
                                 for it in its) and not self.view.win.readonly

    def startDrag(self, actions):
        if self._movable():
            super().startDrag(actions)

    def dragMoveEvent(self, e):
        super().dragMoveEvent(e)
        it = self.itemAt(e.position().toPoint())
        kind = (it.data(0, Qt.ItemDataRole.UserRole) or {}).get("kind") if it else None
        if kind in ("unit", "none") or not self._movable():
            e.ignore()

    def dropEvent(self, e):
        it = self.itemAt(e.position().toPoint())
        pos = self.dropIndicatorPosition()
        e.setDropAction(Qt.DropAction.IgnoreAction)
        e.accept()
        info = (it.data(0, Qt.ItemDataRole.UserRole) or {}) if it else None
        P = QAbstractItemView.DropIndicatorPosition
        where = {P.OnItem: "on", P.AboveItem: "above", P.BelowItem: "below"}.get(pos, "root")
        srcs = [x.data(0, Qt.ItemDataRole.UserRole) or {} for x in self.selectedItems()]
        QTimer.singleShot(0, lambda: self.view.drop_move(srcs, info, where))


class BreakdownView(QWidget):
    """🧩 Δέντρο ανάλυσης.
    compact=True : πάνελ δίπλα στον πίνακα εργασιών (μόνο η επιλεγμένη εργασία).
    compact=False: καρτέλα «Ανάλυση έργου» – όλο το έργο, με προβολή «Εργασία ▸ Ανάλυση» ή «Ανάλυση ▸ Εργασία»."""

    def __init__(self, win, compact=False):
        super().__init__()
        self.win, self.compact = win, compact
        self.t = None
        self.mode = 0
        v = QVBoxLayout(self)
        v.setContentsMargins(4 if compact else 8, 0 if compact else 8, 0 if compact else 8, 0 if compact else 8)
        v.setSpacing(6)
        self.title = QLabel()
        self.title.setWordWrap(True)
        v.addWidget(self.title)
        self.btns = []
        if compact:
            b = QPushButton("➕  Ανάλυση εργασίας")
            b.setStyleSheet(BIG_BTN % (C_BLUE, "#1b6fc2"))
            b.setMinimumHeight(38)
            b.setToolTip("Σπάστε την εργασία σε κομμάτια, π.χ. ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α")
            b.clicked.connect(self.add)
            v.addWidget(b)
            self.btns.append(b)
            row = QHBoxLayout()
            row.setSpacing(3)
            for txt, tip, fn in self._actions():
                bb = QPushButton(txt.split(" ", 1)[0])
                bb.setToolTip(f"<b>{_h(txt)}</b><br>{_h(tip)}")
                bb.setMinimumWidth(34)
                bb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                bb.clicked.connect(fn)
                row.addWidget(bb)
                self.btns.append(bb)
            v.addLayout(row)
        else:
            row = QHBoxLayout()
            b = QPushButton("➕  Ανάλυση σε πολλές εργασίες")
            b.setStyleSheet(BIG_BTN % (C_BLUE, "#1b6fc2"))
            b.setMinimumHeight(40)
            b.clicked.connect(self.add)
            row.addWidget(b)
            self.btns.append(b)
            for txt, tip, fn in self._actions():
                bb = QPushButton(txt)
                bb.setToolTip(tip)
                bb.setMinimumHeight(40)
                bb.clicked.connect(fn)
                row.addWidget(bb)
                self.btns.append(bb)
            row.addStretch()
            v.addLayout(row)
            row2 = QHBoxLayout()
            row2.addWidget(QLabel("Προβολή:"))
            self.cb_mode = QComboBox()
            self.cb_mode.addItems(["📋 Εργασία ▸ Ανάλυση", "🧩 Ανάλυση ▸ Εργασία (π.χ. όλη η ΠΥΛΗ 830)"])
            self.cb_mode.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
            self.cb_mode.currentIndexChanged.connect(lambda i: (setattr(self, "mode", i), self.refresh()))
            row2.addWidget(self.cb_mode)
            self.ed_find = QLineEdit()
            self.ed_find.setPlaceholderText("🔍 Αναζήτηση (π.χ. ΦΑΣΗ Α)…")
            self.ed_find.setClearButtonEnabled(True)
            self.ed_find.setMaximumWidth(300)
            self.ed_find.textChanged.connect(self._filter)
            row2.addWidget(self.ed_find)
            self.cb_hide = QCheckBox("Κρύψε τα ολοκληρωμένα")
            self.cb_hide.toggled.connect(lambda *_: self.refresh())
            row2.addWidget(self.cb_hide)
            for txt, fn in (("⊞", lambda: self.tree.expandAll()), ("⊟", lambda: self._collapse())):
                bb = QPushButton(txt)
                bb.setToolTip("Ανάπτυξη όλων" if txt == "⊞" else "Σύμπτυξη σε 1ο επίπεδο")
                bb.clicked.connect(fn)
                row2.addWidget(bb)
            row2.addStretch()
            v.addLayout(row2)
        self.tree = BDTree(self)
        heads = ["Ανάλυση" if compact else "Εργασία / ανάλυση", "Πρόοδος", "Έναρξη", "Τέλος"] + ([] if compact else ["Υπο-εργ."])
        self.tree.setHeaderLabels(heads)
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        tree_style(self.tree)
        tree_excel(self.tree, self.refresh, stretch=compact)
        self.tree.itemDoubleClicked.connect(lambda *_: self.edit())
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._menu)
        v.addWidget(self.tree, 1)
        self.empty = QLabel()
        self.empty.setWordWrap(True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.empty)
        self.summary = QLabel()
        self.summary.setStyleSheet(f"color:{T['muted']};")
        self.summary.setWordWrap(True)
        if not compact:
            v.addWidget(self.summary)
        v.addStretch(0)          # όταν δεν υπάρχει δέντρο, το κείμενο μένει επάνω (όχι στη μέση)
        self.setMinimumWidth(300 if compact else 400)
        self._widths = None

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.compact:
            w = self.width()
            self.tree.setColumnHidden(3, w < 440)
            self.tree.setColumnHidden(2, w < 340)

    def _actions(self):
        return [("▶ Έναρξη", "Ξεκινά σήμερα (σε ομάδα: όλες από κάτω)", lambda: self.mark("start")),
                ("✔ Τέλος", "Τελείωσε σήμερα (σε ομάδα: όλες από κάτω)", lambda: self.mark("end")),
                ("◐ %", "Ποσοστό προόδου", self.set_pct),
                ("📓 Ημέρα", "Εγγραφή ημερολογίου", self.log),
                ("✏ Διόρθωση", "Μετονομασία / βάρος (ή διπλό κλικ)", self.edit),
                ("⬆ Ένα επίπεδο πάνω", "Ανεβαίνει ένα επίπεδο (π.χ. η ΦΑΣΗ Γ από μέσα στη ΦΑΣΗ Β πάει δίπλα της) – "
                                       "ή σύρετε με το ποντίκι", self.promote),
                ("↺ Επαναφορά", "Σβήνει έναρξη / τέλος / πρόοδο", lambda: self.mark("reset")),
                ("🗑 Διαγραφή", "Διαγραφή υπο-εργασιών (οι εργασίες μένουν)", self.delete)] + (
            [("📋 Αντιγραφή", "Η ίδια ανάλυση και σε άλλες εργασίες", self.copy_to)] if self.compact else [])

    # ── γέμισμα δέντρου
    def show_task(self, t):
        self.t = t
        self.refresh()

    def _entries(self):
        if self.compact:
            return [(self.t, x) for x in parts_of(self.t)] if self.t else []
        out = []
        for t in self.win.filtered():
            ps = parts_of(t)
            out += [(t, x) for x in ps] if ps else [(t, None)]
        if not self.compact and getattr(self, "cb_hide", None) and self.cb_hide.isChecked():
            out = [(t, x) for t, x in out if not (x if x is not None else t).get("end")]
        return out

    def _node(self, parent, name, entries, info, bold=False):
        c = self.win.calc or Calc(self.win.project)
        pc, st, dn, n, s, e = _bd_summary(entries, c)
        vals = [name, f"{STATUS_ICON[st]} {pc:.0f}%", f"{s:%d/%m/%y}" if s else "", f"{e:%d/%m/%y}" if e else ""]
        if not self.compact:
            vals.append(f"{dn}/{n}" if n > 1 or info.get("kind") != "part" else "")
        it = SortItem(parent, vals)
        info = dict(info)
        info["targets"] = [(t["id"], x["id"] if x is not None else None) for t, x in entries]
        it.setData(0, Qt.ItemDataRole.UserRole, info)
        it.setData(1, SORT_ROLE, pc)
        it.setData(2, SORT_ROLE, s.isoformat() if s else "9999")
        it.setData(3, SORT_ROLE, e.isoformat() if e else "9999")
        if not self.compact:
            it.setData(4, SORT_ROLE, (dn / n if n else 0, n))
        col = QColor(STATUS_COLOR[st])
        it.setForeground(1, QBrush(col))
        if bold:
            f = it.font(0)
            f.setBold(True)
            it.setFont(0, f)
        for k in range(1, len(vals)):
            it.setTextAlignment(k, int(Qt.AlignmentFlag.AlignCenter))
        it.setToolTip(0, info.get("tip") or name)
        return it

    def refresh(self):
        c = self.win.calc or Calc(self.win.project)
        ro = self.win.readonly
        if self.compact:
            for b in self.btns:
                b.setEnabled(bool(self.t) and not ro)
        else:
            for b in self.btns:
                b.setEnabled(not ro)
        sel = {tuple(map(tuple, (it.data(0, Qt.ItemDataRole.UserRole) or {}).get("targets", [])))
               for it in self.tree.selectedItems()}
        expanded_off = set()
        it_ = QTreeWidgetItemIterator(self.tree)
        while it_.value():
            x = it_.value()
            if x.childCount() and not x.isExpanded():
                expanded_off.add((x.data(0, Qt.ItemDataRole.UserRole) or {}).get("key"))
            it_ += 1
        first = self.tree.topLevelItemCount() == 0
        self.tree.clear()
        entries = self._entries()
        if self.compact:
            t = self.t
            if not t:
                self.title.setText(f"<span style='color:{T['muted']}'>🧩 <b>Ανάλυση εργασίας</b> · διαλέξτε μια εργασία "
                                   "από τον πίνακα</span>")
                self.tree.hide()
                self.empty.hide()
                return
            d, n = parts_counts(t)
            self.title.setText(f"<span style='font-size:14px;color:{T['text']}'>🧩 <b>{_h(t['name'])}</b></span>"
                               + (f"<br><span style='color:{T['muted']}'>✔ {d}/{n}  ·  <b style='color:{T['text']}'>"
                                  f"{c.progress(t)}%</b></span>" if n else ""))
            if not n:
                self.tree.hide()
                self.empty.setText(f"<span style='color:{T['muted']}'>Χωρίς ανάλυση ακόμα.<br><br>Πατήστε <b>➕ Ανάλυση "
                                   "εργασίας</b>, π.χ.<br><b>ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α</b><br><br>ή <b>📋</b> για να "
                                   "πάρετε έτοιμη ανάλυση σε πολλές εργασίες από την καρτέλα <b>🧩 Ανάλυση έργου</b>.</span>")
                self.empty.show()
                return
        elif not entries:
            self.title.setText("")
            self.tree.hide()
            self.empty.setText(f"<span style='color:{T['muted']};font-size:14px'>Δεν υπάρχουν εργασίες.</span>")
            self.empty.show()
            return
        self.empty.hide()
        self.tree.show()
        self.tree.setUpdatesEnabled(False)
        if self.compact:
            self._build_paths(self.tree, entries, ("t", self.t["id"]))
        elif self.mode == 0:
            multi = len(self.win.project["units"]) > 1 and not self.win.cur_unit()
            groups = {}
            for t, x in entries:
                groups.setdefault(t.get("unit") if multi else "", []).append((t, x))
            for uid, ents in groups.items():
                parent = self.tree
                if multi:
                    un = next((u["name"] for u in self.win.project["units"] if u["id"] == uid), "")
                    parent = self._node(self.tree, "🧱 " + un, ents, {"kind": "unit", "key": ("u", uid)}, True)
                by_t = {}
                for t, x in ents:
                    by_t.setdefault(t["id"], (t, []))[1].append((t, x))
                for tid, (t, tents) in by_t.items():
                    has = any(x is not None for _, x in tents)
                    tn = self._node(parent, ("🧩 " if has else "") + t["name"], tents,
                                    {"kind": "task", "tid": tid, "key": ("t", tid),
                                     "tip": f"{t['name']}\n{c.unit_of(t)}"}, has)
                    if has:
                        self._build_paths(tn, [e for e in tents if e[1] is not None], ("t", tid))
        else:
            with_p = [(t, x) for t, x in entries if x is not None]
            without = [(t, x) for t, x in entries if x is None]
            self._build_paths(self.tree, with_p, ("all",), leaf_tasks=True)
            if without:
                g = self._node(self.tree, "— χωρίς ανάλυση", without, {"kind": "none", "key": ("none",)}, True)
                for t, x in without:
                    self._node(g, t["name"], [(t, None)], {"kind": "task", "tid": t["id"], "key": ("nt", t["id"]),
                                                          "tip": f"{t['name']}\n{c.unit_of(t)}"})
        # επαναφορά ανάπτυξης/επιλογής
        it_ = QTreeWidgetItemIterator(self.tree)
        while it_.value():
            x = it_.value()
            inf = x.data(0, Qt.ItemDataRole.UserRole) or {}
            x.setExpanded(inf.get("key") not in expanded_off)
            if tuple(map(tuple, inf.get("targets", []))) in sel:
                x.setSelected(True)
            it_ += 1
        tree_resort(self.tree)
        self.tree.setUpdatesEnabled(True)
        if first or self._widths != self.tree.columnCount():
            for k in range(self.tree.columnCount()):
                self.tree.resizeColumnToContents(k)
            self.tree.setColumnWidth(0, min(max(self.tree.columnWidth(0) + 10, 150), 420 if not self.compact else 240))
            self._widths = self.tree.columnCount()
        if not self.compact:
            pc, st, dn, n, s, e = _bd_summary(entries, c)
            np_ = sum(1 for t, x in entries if x is not None)
            nt = len({t["id"] for t, x in entries})
            self.title.setText(f"<span style='font-size:15px;color:{T['text']}'>🧩 <b>Ανάλυση έργου</b></span>  "
                               f"<span style='color:{T['muted']}'>· {nt} εργασίες · {np_} υπο-εργασίες · "
                               f"✔ {dn}/{n} · <b style='color:{T['text']}'>{pc:.1f}%</b></span>")
            self.summary.setText("💡 Διαλέξτε γραμμές (Ctrl/Shift) και πατήστε ▶ / ✔ / ◐ – σε ομάδα εφαρμόζεται σε όλα από κάτω · "
                                 "σύρετε ένα επίπεδο για να το μετακινήσετε · δεξί κλικ για μενού · κλικ στους τίτλους = ταξινόμηση")
            self._filter(self.ed_find.text())

    def _build_paths(self, parent, entries, keybase, leaf_tasks=False):
        """Δέντρο από τις διαδρομές των υπο-εργασιών. leaf_tasks: στο τέλος κάθε διαδρομής, μία γραμμή ανά εργασία."""
        c = self.win.calc or Calc(self.win.project)
        nodes = {}
        order = []
        for t, x in entries:
            pth = tuple(task_path(x))
            for i in range(1, len(pth) + 1):
                if pth[:i] not in nodes:
                    nodes[pth[:i]] = []
                    order.append(pth[:i])
                nodes[pth[:i]].append((t, x))
        items = {}
        for key in order:
            ents = nodes[key]
            par = items.get(key[:-1], parent)
            exact = [(t, x) for t, x in ents if tuple(task_path(x)) == key]
            is_leaf = not leaf_tasks and len(ents) == 1 and len(exact) == 1
            info = {"kind": "part" if is_leaf else "path", "path": list(key), "key": keybase + key,
                    "tip": PATH_SEP.join(key)}
            if is_leaf:
                info["tid"], info["pid"] = ents[0][0]["id"], ents[0][1]["id"]
            items[key] = self._node(par, key[-1], ents, info, bold=not is_leaf)
            if leaf_tasks and exact:
                multi = len(self.win.project["units"]) > 1
                for t, x in exact:
                    un = c.unit_of(t).split(" › ")[0] if multi else ""
                    self._node(items[key], t["name"] + (f"   · {un}" if un else ""), [(t, x)],
                               {"kind": "part", "tid": t["id"], "pid": x["id"], "key": keybase + key + (t["id"],),
                                "path": list(key), "tip": f"{t['name']}\n{c.unit_of(t)}\n{PATH_SEP.join(key)}"})

    def _collapse(self):
        """Δείχνει μόνο το 1ο επίπεδο (θεμέλια ή εργασίες / ομάδες)."""
        self.tree.collapseAll()
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            if (top.data(0, Qt.ItemDataRole.UserRole) or {}).get("kind") == "unit":
                top.setExpanded(True)

    def _filter(self, txt):
        q = _norm(txt or "")

        def walk(it, anc_hit):
            hit = bool(q) and q in _norm(it.text(0))
            kids = False
            for k in range(it.childCount()):
                kids = walk(it.child(k), anc_hit or hit) or kids
            show = not q or hit or kids or anc_hit
            it.setHidden(not show)
            return hit or kids
        for k in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(k), False)
        if q:
            self.tree.expandAll()

    # ── επιλογή → στόχοι
    def _sel_infos(self):
        return [it.data(0, Qt.ItemDataRole.UserRole) or {} for it in self.tree.selectedItems()]

    def _targets(self):
        by = {t["id"]: t for t in self.win.project["tasks"]}
        out, seen = [], set()
        for inf in self._sel_infos():
            for tid, pid in inf.get("targets", []):
                if (tid, pid) in seen or tid not in by:
                    continue
                t = by[tid]
                x = next((y for y in parts_of(t) if y["id"] == pid), None) if pid else None
                if pid and x is None:
                    continue
                seen.add((tid, pid))
                out.append((t, x))
        return out

    def _need(self):
        xs = self._targets()
        if not xs:
            QMessageBox.information(self, "Ανάλυση", "Διαλέξτε πρώτα μία ή περισσότερες γραμμές από το δέντρο.")
        return xs

    def _commit(self, tasks, msg=""):
        for t in {id(t): t for t in tasks}.values():
            sync_parts(t)
        w = self.win
        w._save()
        w.refresh(self.t if self.compact else None)
        if not self.compact:
            self.refresh()
        if msg:
            w.statusBar().showMessage(msg, 6000)

    # ── ενέργειες
    def add(self):
        w = self.win
        if w._ro():
            return
        if self.compact:
            if not self.t:
                return
            infos = self._sel_infos()
            pref = tuple(infos[0].get("path", [])) if len(infos) == 1 else ()
            d = PartDialog(w, self.t, pref)
            if not d.exec():
                return
            plan = [(self.t, d.paths())]
            wv = d.sp_w.value()
        else:
            pre = list({tid for tid, _ in (tg for inf in self._sel_infos() for tg in inf.get("targets", []))})
            d = BulkPartsDialog(w, pre)
            if not d.exec():
                return
            plan = d.plan()
            wv = d.sp_w.value()
        n = 0
        for t, paths in plan:
            have = {tuple(task_path(x)) for x in parts_of(t)}
            t.setdefault("parts", [])
            for pth in paths:
                if tuple(pth) in have:
                    continue
                t["parts"].append({"id": new_id(), "path": list(pth), "weight": wv, "start": "", "end": "", "progress": 0})
                have.add(tuple(pth))
                n += 1
            if t.get("end") and not all(x.get("end") for x in t["parts"]):
                t["end"] = ""
        self._commit([t for t, _ in plan], f"➕ {n} υπο-εργασίες σε {len(plan)} εργασί{'α' if len(plan) == 1 else 'ες'}")

    def edit(self):
        w = self.win
        if w._ro():
            return
        infos = self._sel_infos()
        if len(infos) != 1:
            return
        inf = infos[0]
        by = {t["id"]: t for t in w.project["tasks"]}
        if inf.get("kind") == "task":
            t = by.get(inf.get("tid"))
            if t:
                w._edit(t)
                self.refresh()
            return
        if inf.get("kind") == "part":
            t = by.get(inf["tid"])
            x = next((y for y in parts_of(t) if y["id"] == inf["pid"]), None) if t else None
            if x is None:
                return
            d = PartDialog(w, t, part=x)
            if d.exec() and d.paths():
                x["path"] = d.paths()[0]
                x["weight"] = d.sp_w.value()
                self._commit([t], "✏ Διορθώθηκε")
            return
        if inf.get("kind") == "path":
            key = inf["path"]
            new, ok = QInputDialog.getText(self, "Μετονομασία", f"Νέο όνομα για «{key[-1]}»\n"
                                                              f"(αλλάζει σε όλες τις υπο-εργασίες από κάτω):", text=key[-1])
            new = " ".join((new or "").split())
            if not ok or not new or new == key[-1]:
                return
            tasks = []
            for t, x in self._targets():
                if x is None:
                    continue
                pth = task_path(x)
                if pth[:len(key)] == list(key):
                    pth[len(key) - 1] = new
                    x["path"] = pth
                    tasks.append(t)
            self._commit(tasks, f"✏ «{key[-1]}» → «{new}»")

    # ── μετακίνηση επιπέδων (drag & drop / ⬆)
    def promote(self):
        if self.win._ro():
            return
        srcs = [i for i in self._sel_infos() if i.get("kind") in ("part", "path")]
        if not srcs:
            QMessageBox.information(self, "Ανάλυση", "Διαλέξτε ένα επίπεδο της ανάλυσης (όχι εργασία).")
            return
        self._touched = []
        for inf in srcs:
            if len(inf.get("path", [])) < 2:
                continue
            self._move([inf], tuple(inf["path"][:-2]))
        self._commit(self._touched, "⬆ Ανέβηκε ένα επίπεδο")

    def drop_move(self, srcs, target, where):
        if self.win._ro():
            return
        srcs = [i for i in srcs if i.get("kind") in ("part", "path")]
        if not srcs:
            return
        if target is None or where == "root":
            parent, anchor = (), None
        elif target.get("kind") in ("part", "path"):
            tp = tuple(target.get("path", []))
            parent, anchor = (tp, None) if where == "on" else (tp[:-1], (target, where))
        elif target.get("kind") == "task":
            parent, anchor = (), None
            if not all(tid == target.get("tid") for i in srcs for tid, _ in i.get("targets", [])):
                self.win.statusBar().showMessage("Η ανάλυση μετακινείται μόνο μέσα στην ίδια εργασία", 6000)
                return
        else:
            return
        self._touched = []
        self._move(srcs, parent, anchor)
        self._commit(self._touched, "↕ Μετακινήθηκε")

    def _move(self, srcs, parent, anchor=None):
        """Κάθε επιλεγμένο επίπεδο (με ό,τι έχει από κάτω) πάει κάτω από το parent.
        Όσα επίπεδα αδειάζουν μένουν ως θέσεις (δεν χάνονται)."""
        by = {t["id"]: t for t in self.win.project["tasks"]}
        if not hasattr(self, "_touched"):
            self._touched = []
        for inf in srcs:
            P = tuple(inf.get("path", []))
            if not P or tuple(parent[:len(P)]) == P:
                continue                       # όχι μέσα στον εαυτό του
            tasks = {}
            for tid, pid in inf.get("targets", []):
                t = by.get(tid)
                if t is None:
                    continue
                x = next((y for y in parts_of(t) if y["id"] == pid), None)
                if x is not None and tuple(task_path(x)[:len(P)]) == P:
                    tasks.setdefault(tid, (t, []))[1].append(x)
            for tid, (t, moved) in tasks.items():
                mids = {x["id"] for x in moved}
                ps = parts_of(t)
                first = min(i for i, y in enumerate(ps) if y["id"] in mids)
                for x in moved:
                    x["path"] = list(parent) + task_path(x)[len(P) - 1:]
                # τα επίπεδα που άδειασαν μένουν ως θέσεις (π.χ. ΦΑΣΗ Β όταν φύγει από μέσα της η ΦΑΣΗ Γ)
                keep = []
                for k in range(1, len(P)):
                    A = P[:k]
                    if not any(tuple(task_path(y)[:k]) == A for y in ps):
                        keep.append({"id": new_id(), "path": list(A), "weight": 1, "start": "", "end": "", "progress": 0})
                ps = ps[:first] + keep + ps[first:]
                rest = [y for y in ps if y["id"] not in mids]

                def last_under(prefix):
                    n = len(prefix)
                    idx = [i for i, y in enumerate(rest) if tuple(task_path(y)[:n]) == tuple(prefix)]
                    return idx[-1] + 1 if idx else None
                at = None
                if anchor is not None:
                    a_inf, where = anchor
                    a_ids = {pid for atid, pid in a_inf.get("targets", []) if atid == tid}
                    idx = [i for i, y in enumerate(rest) if y["id"] in a_ids]
                    if idx:
                        at = idx[0] if where == "above" else idx[-1] + 1
                if at is None and len(P) > len(parent) + 1 and tuple(P[:len(parent)]) == tuple(parent):
                    at = last_under(P[:len(parent) + 1])     # ακριβώς μετά από εκεί που ήταν (π.χ. Α, Β, Γ)
                if at is None and parent:
                    at = last_under(parent)
                if at is None:
                    at = len(rest)
                t["parts"] = rest[:at] + moved + rest[at:]
                if not any(x is t for x in self._touched):
                    self._touched.append(t)

    def mark(self, what):
        w = self.win
        if w._ro():
            return
        xs = self._need()
        if not xs:
            return
        today = today_iso()
        objs = [(t, x) for t, x in xs]
        if what == "end":
            todo = [(t, x) for t, x in objs if not (x if x is not None else t).get("end")]
            if len(todo) > 1 and not ask(self, "Τέλος", f"Να κλείσουν {len(todo)} γραμμές με ημερομηνία σήμερα;"):
                return
            for t, x in todo:
                if x is not None:
                    x["start"] = x.get("start") or today
                    x["end"] = today
                else:
                    w.do_finish(t, commit=False)
            self._commit([t for t, _ in todo], f"✔ {len(todo)} τελείωσαν")
        elif what == "start":
            todo = [(t, x) for t, x in objs if not (x if x is not None else t).get("start")]
            if len(todo) > 1 and not ask(self, "Έναρξη", f"Να ξεκινήσουν {len(todo)} γραμμές σήμερα;"):
                return
            for t, x in todo:
                if x is not None:
                    x["start"] = today
                else:
                    w.do_start(t, commit=False)
            self._commit([t for t, _ in todo], f"▶ {len(todo)} ξεκίνησαν")
        else:
            if not ask(self, "Επαναφορά", f"Να σβηστούν έναρξη / τέλος / πρόοδος σε {len(objs)} γραμμές;"):
                return
            for t, x in objs:
                o = x if x is not None else t
                o["start"] = o["end"] = ""
                o["progress"] = 0
                if x is not None and not any(y.get("start") for y in parts_of(t)):
                    t["start"] = t["end"] = ""
            self._commit([t for t, _ in objs], "↺ Επαναφορά")

    def set_pct(self):
        w = self.win
        if w._ro():
            return
        xs = self._need()
        if not xs:
            return
        t0, x0 = xs[0]
        cur = int(part_pct(x0)) if x0 is not None else (w.calc.progress(t0) if w.calc else 0)
        v, ok = QInputDialog.getInt(self, "Πρόοδος", f"Ποσοστό για {len(xs)} γραμμ{'ή' if len(xs) == 1 else 'ές'} (0–100):",
                                    cur, 0, 100, 5)
        if not ok:
            return
        today = today_iso()
        for t, x in xs:
            o = x if x is not None else t
            if v <= 0:
                o["progress"] = 0
                o["end"] = ""
            elif v >= 100:
                o["start"] = o.get("start") or today
                o["end"] = o.get("end") or today
            else:
                o["start"] = o.get("start") or today
                o["end"] = ""
                o["progress"] = v
        self._commit([t for t, _ in xs], f"◐ {v}%")

    def log(self):
        w = self.win
        if w._ro():
            return
        xs = self._targets()
        if not xs and self.compact and self.t:
            xs = [(self.t, None)]
        if not xs:
            self._need()
            return
        t = xs[0][0]
        same = all(tt is t for tt, _ in xs)
        w.log_add(t["id"], part_id=xs[0][1]["id"] if len(xs) == 1 and xs[0][1] is not None and same else None)
        self.refresh()

    def delete(self):
        w = self.win
        if w._ro():
            return
        xs = [(t, x) for t, x in self._need() if x is not None]
        if not xs:
            return
        if not ask(self, "Διαγραφή", f"Να διαγραφούν {len(xs)} υπο-εργασίες;\n(Οι εργασίες του χρονοδιαγράμματος μένουν.)"):
            return
        ids = {x["id"] for _, x in xs}
        tasks = []
        for t, _ in xs:
            if t in tasks:
                continue
            t["parts"] = [y for y in parts_of(t) if y["id"] not in ids]
            if not t["parts"]:
                t.pop("parts")
            tasks.append(t)
        self._commit(tasks, f"🗑 {len(xs)} υπο-εργασίες")

    def copy_to(self):
        w = self.win
        if not self.t or w._ro():
            return
        if not parts_of(self.t):
            QMessageBox.information(self, "Ανάλυση", "Η εργασία δεν έχει ανάλυση για αντιγραφή.")
            return
        d = PartsCopyDialog(w, self.t)
        if not d.exec():
            return
        by = {t["id"]: t for t in w.project["tasks"]}
        done = []
        for tid in d.ids():
            tt = by.get(tid)
            if not tt:
                continue
            have = {tuple(task_path(x)) for x in parts_of(tt)}
            tt.setdefault("parts", [])
            for x in parts_of(self.t):
                if tuple(task_path(x)) not in have:
                    tt["parts"].append({"id": new_id(), "path": task_path(x), "weight": x.get("weight", 1),
                                        "start": "", "end": "", "progress": 0})
            if tt.get("end") and not all(x.get("end") for x in tt["parts"]):
                tt["end"] = ""
            done.append(tt)
        self._commit(done + [self.t], f"📋 Η ανάλυση μπήκε σε {len(done)} εργασίες")

    def _menu(self, pos):
        if not self.tree.itemAt(pos):
            return
        m = QMenu(self)
        for txt, tip, fn in self._actions():
            a = m.addAction(txt, fn)
            a.setToolTip(tip)
            a.setEnabled(not self.win.readonly)
        m.addSeparator()
        m.addAction("➕ Ανάλυση εδώ…", self.add).setEnabled(not self.win.readonly)
        m.addAction("💡 Σύρετε ένα επίπεδο με το ποντίκι για να το βάλετε αλλού").setEnabled(False)
        m.addSeparator()
        m.addAction("⊞ Ανάπτυξη όλων", self.tree.expandAll)
        m.addAction("⊟ Σύμπτυξη όλων", self.tree.collapseAll)
        m.exec(self.tree.viewport().mapToGlobal(pos))


def parse_user_date(txt, ref=None):
    """Ημερομηνία όπως τη γράφει ο χρήστης: 1/12 · 01/12/2026 · 1-12-26 · 2026-12-01 · σήμερα / χθες.
    Κενό → None (σβήσιμο). Λάθος → ValueError."""
    import re
    t = _norm(txt or "").strip()
    ref = ref or dt.date.today()
    if not t:
        return None
    if t in ("σημερα", "today", "τωρα"):
        return dt.date.today()
    if t in ("χθες", "yesterday"):
        return dt.date.today() - dt.timedelta(days=1)
    if t in ("αυριο", "tomorrow"):
        return dt.date.today() + dt.timedelta(days=1)
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", t)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})(?:[/.\-](\d{2,4}))?$", t)
    if not m:
        raise ValueError(txt)
    y = int(m.group(3)) if m.group(3) else ref.year
    if y < 100:
        y += 2000
    return dt.date(y, int(m.group(2)), int(m.group(1)))


class TaskTree(QTreeWidget):
    """Πίνακας εργασιών: σύρετε μια εργασία πάνω/κάτω (ή σε άλλη ομάδα) για να αλλάξει η σειρά."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    @staticmethod
    def _key(it):
        return str(it.data(0, Qt.ItemDataRole.UserRole) or "") if it is not None else ""

    def _task_item(self, it):
        while it is not None and not self._key(it).startswith("t:"):
            if self._key(it).startswith("g:"):
                return it
            it = it.parent()
        return it

    def startDrag(self, actions):
        if not self._key(self.currentItem()).startswith("t:") or self.win.readonly:
            return
        super().startDrag(actions)

    def dragMoveEvent(self, e):
        super().dragMoveEvent(e)
        tgt = self._task_item(self.itemAt(e.position().toPoint()))
        if e.source() is self and tgt is not None and tgt is not self.currentItem():
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        src = self.currentItem()
        tgt_raw = self.itemAt(e.position().toPoint())
        tgt = self._task_item(tgt_raw)
        pos = self.dropIndicatorPosition()
        e.setDropAction(Qt.DropAction.IgnoreAction)
        e.ignore()                              # τη μετακίνηση την κάνει το πρόγραμμα, μετά ξαναχτίζεται ο πίνακας
        if src is None or tgt is None or tgt is src:
            return
        below = pos == QAbstractItemView.DropIndicatorPosition.BelowItem or (
            tgt_raw is not tgt and pos != QAbstractItemView.DropIndicatorPosition.AboveItem)
        QTimer.singleShot(0, lambda: self.win._drop_task(self._key(src)[2:], self._key(tgt), below))


class TaskOrderDialog(QDialog):
    """🔢 Σειρά εργασιών ενός θεμελίου (π.χ. Τοπογράφος → Εκσκαφή → Εξυγίανση → Δοκιμές → Οπλισμός…),
    προαιρετικά σύνδεση στη σειρά και ίδια σειρά σε όλα τα θεμέλια."""

    def __init__(self, win, unit_id=None):
        super().__init__(win)
        self.win, self.p = win, win.project
        self.setWindowTitle("🔢 Σειρά εργασιών")
        self.resize(640, 600)
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel("Βάλτε τις εργασίες με τη σειρά που γίνονται στο εργοτάξιο. Σύρετε με το ποντίκι "
                                "ή χρησιμοποιήστε τα ▲ ▼."))
        f = QFormLayout()
        self.cb_u = QComboBox()
        for u in self.p["units"]:
            if any(t.get("unit") == u["id"] for t in self.p["tasks"]):
                self.cb_u.addItem(u["name"], u["id"])
        if unit_id is not None and self.cb_u.findData(unit_id) >= 0:
            self.cb_u.setCurrentIndex(self.cb_u.findData(unit_id))
        f.addRow("Θεμέλιο / ζώνη:", self.cb_u)
        lay.addLayout(f)
        h = QHBoxLayout()
        self.lst = QListWidget()
        self.lst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.lst.setDefaultDropAction(Qt.DropAction.MoveAction)
        h.addWidget(self.lst, 1)
        v = QVBoxLayout()
        for txt, d in (("▲", -1), ("▼", 1)):
            b = QPushButton(txt); b.setFixedWidth(44); b.clicked.connect(lambda _=False, d=d: self._mv(d)); v.addWidget(b)
        v.addStretch()
        h.addLayout(v)
        lay.addLayout(h, 1)
        self.ck_chain = QCheckBox("🔗 Σύνδεση στη σειρά: η καθεμία ξεκινά όταν τελειώσει η προηγούμενη")
        self.ck_chain.setToolTip("Οι ημερομηνίες προγράμματος ξαναϋπολογίζονται αυτόματα.\n"
                                 "Συνδέσεις με εργασίες άλλων θεμελίων μένουν όπως είναι.")
        self.ck_all = QCheckBox("Ίδια σειρά και σε όλα τα άλλα θεμέλια που έχουν τις ίδιες εργασίες")
        lay.addWidget(self.ck_chain)
        lay.addWidget(self.ck_all)
        hb_ = QHBoxLayout()
        b_ = QPushButton("💾 Αποθήκευση της σειράς ως πρότυπο…")
        b_.setToolTip("Για να τη βάζετε με ένα κλικ σε νέα θεμέλια (📋 Από πρότυπο σειράς)")
        b_.clicked.connect(self._save_tpl)
        hb_.addWidget(b_); hb_.addStretch()
        lay.addLayout(hb_)
        bb = ok_cancel(self, "Εφαρμογή")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.cb_u.currentIndexChanged.connect(self._fill)
        self._fill()

    def _tasks(self, uid):
        return [t for t in self.p["tasks"] if t.get("unit") == uid]

    def _fill(self, *_):
        self.lst.clear()
        ts = self._tasks(self.cb_u.currentData())
        ids = {t["id"] for t in ts}
        for i, t in enumerate(ts):
            it = QListWidgetItem(f"{t['name']}")
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            self.lst.addItem(it)
        has = any(i in ids for t in ts for i in t.get("deps", []))
        self.ck_chain.setChecked(not has)

    def _mv(self, d):
        r = self.lst.currentRow()
        if r < 0 or not (0 <= r + d < self.lst.count()):
            return
        it = self.lst.takeItem(r)
        self.lst.insertItem(r + d, it)
        self.lst.setCurrentRow(r + d)

    def order(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())]

    def _save_tpl(self):
        nm, ok = QInputDialog.getText(self, "Πρότυπο", "Όνομα προτύπου:", text="Θεμέλιο – " +
                                      (self.cb_u.currentText().split("›")[-1].strip() or "σειρά"))
        if not ok or not nm.strip():
            return
        tmp = copy.deepcopy(self.p)
        order = self.order()
        uid = self.cb_u.currentData()
        apply_task_order(tmp, uid, order, self.ck_chain.isChecked(), False)
        tpl = template_from_unit(tmp, uid, " ".join(nm.split()))
        store_templates(self.win.store).append(tpl)
        self.win._save()
        self.win._fill_templates(tpl["id"])
        QMessageBox.information(self, "Πρότυπο", f"Αποθηκεύτηκε το πρότυπο «{tpl['name']}» ({len(tpl['steps'])} εργασίες).\n"
                                                 "Το βρίσκετε στο «➕ Προσθήκη εργασίας ▾ → 📋 Από πρότυπο σειράς».")


def apply_task_order(p, uid, order_ids, chain=False, all_units=False):
    """Νέα σειρά εργασιών σε ένα θεμέλιο (και προαιρετικά σε όσα έχουν τις ίδιες εργασίες)."""
    by = {t["id"]: t for t in p["tasks"]}
    names = [_noacc(by[i]["name"]) for i in order_ids if i in by]
    units = [uid] + ([u["id"] for u in p["units"] if u["id"] != uid] if all_units else [])
    n = 0
    for u in units:
        ts = [t for t in p["tasks"] if t.get("unit") == u]
        if not ts:
            continue
        if u == uid:
            new = [by[i] for i in order_ids if i in by and by[i].get("unit") == u]
            new += [t for t in ts if t not in new]
        else:
            if not any(_noacc(t["name"]) in names for t in ts):
                continue
            rank = {nm: k for k, nm in enumerate(names)}
            new = sorted(ts, key=lambda t: (rank.get(_noacc(t["name"]), len(names)), ts.index(t)))
        slots = [k for k, t in enumerate(p["tasks"]) if t.get("unit") == u]
        for k, t in zip(slots, new):
            p["tasks"][k] = t
        if chain:
            ids = {t["id"] for t in new}
            for k, t in enumerate(new):
                deps = [i for i in t.get("deps", []) if i not in ids]
                lk = {i: v for i, v in (t.get("links") or {}).items() if i in deps}
                if k:
                    prev = new[k - 1]["id"]
                    deps.append(prev)
                    if prev in (t.get("links") or {}):
                        lk[prev] = t["links"][prev]
                t["deps"], t["links"] = deps, lk
        n += 1
    return n


def apply_template(p, tpl, unit_ids, start, stagger=False, skip_existing=True, library=()):
    """📋 Δημιουργεί σε κάθε θεμέλιο τις εργασίες του προτύπου, συνδεδεμένες στη σειρά, με ημερομηνίες.
    stagger: το ίδιο συνεργείο πάει από θεμέλιο σε θεμέλιο (κάθε βήμα μετά το ίδιο βήμα του προηγούμενου)."""
    mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
    start = next_work(start, mode, hol)
    made, prev_unit = [], {}
    for uid in unit_ids:
        have = {_noacc(t["name"]): t for t in p["tasks"] if t.get("unit") == uid}
        by_name, prev = {}, None
        for st in tpl.get("steps", []):
            nm = nice_name(st.get("name", "").strip())
            if not nm:
                continue
            key = _noacc(nm)
            if skip_existing and key in have:
                t = have[key]
            else:
                days = max(1, int(st.get("days", 1) or 1))
                t = {"id": new_id(), "name": nm, "unit": uid, "weight": max(1, int(st.get("weight", 5) or 5)),
                     "plan_start": start.isoformat(), "plan_end": add_work_days(start, days, mode, hol).isoformat(),
                     "deps": [], "links": {}}
                lib = msp_lib_match(nm, library) if library else None
                if lib:
                    t["category"] = lib.get("category", "")
                    t["uom"] = lib.get("uom", "")
                    t["checklist"] = [{"text": c, "done": False} for c in lib.get("checklist", [])]
                if st.get("qc"):
                    t["qc"] = {"type": st["qc"], "status": "pending", "history": []}
                ref = by_name.get(_noacc(nice_name(st["after"]))) if st.get("after") else prev
                if ref is not None:
                    t["deps"].append(ref["id"])
                    ty, lag = st.get("link", "FS") or "FS", int(st.get("lag", 0) or 0)
                    if ty != "FS" or lag:
                        t["links"][ref["id"]] = {"t": ty, "lag": lag}
                pv = prev_unit.get(key)
                if stagger and pv is not None and pv["id"] not in t["deps"]:
                    t["deps"].append(pv["id"])
                migrate_task(t, p)
                idx = [i for i, x in enumerate(p["tasks"]) if x.get("unit") == uid]
                p["tasks"].insert(idx[-1] + 1 if idx else len(p["tasks"]), t)
                made.append(t)
            by_name[key] = t
            prev = t
        prev_unit = by_name
    p["auto_sched"] = True
    reschedule(p)
    return made


def template_from_unit(p, uid, name):
    """Η σειρά ενός θεμελίου → νέο πρότυπο (διάρκειες, συνδέσεις, έλεγχοι)."""
    c = Calc(p)
    ts = [t for t in p["tasks"] if t.get("unit") == uid]
    steps, prev = [], None
    for t in ts:
        lk = dict((i, (ty, lag)) for i, ty, lag in task_links(t))
        st = _tstep(t["name"], max(1, c.plan_days(t) or 1), wgt(t), qc=(t.get("qc") or {}).get("type", ""))
        if prev is not None and prev["id"] in lk:
            st["link"], st["lag"] = lk[prev["id"]]
        else:
            other = next((x for x in ts if x["id"] in lk), None)
            if other is not None:
                st["after"] = other["name"]
                st["link"], st["lag"] = lk[other["id"]]
        steps.append(st)
        prev = t
    return {"id": new_id(), "name": name, "steps": steps}


def store_templates(store):
    d = store.data
    if "templates" not in d:
        d["templates"] = copy.deepcopy(DEFAULT_TEMPLATES)
    return d["templates"]


class TemplateEditDialog(QDialog):
    """✏️ Επεξεργασία προτύπου σειράς: εργασίες, ημέρες, βαρύτητα, σύνδεση, καθυστέρηση, έλεγχος."""
    HEAD = ["Εργασία", "Ημέρες", "Βαρ.", "Σύνδεση", "Καθυστ.", "🧪 Έλεγχος (πύλη)"]

    def __init__(self, win, tpl=None):
        super().__init__(win)
        self.win = win
        self.tpl = copy.deepcopy(tpl or {"id": new_id(), "name": "", "steps": []})
        self.setWindowTitle("📋 Πρότυπο σειράς εργασιών")
        self.resize(1240, 680)
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.ed_name = QLineEdit(self.tpl.get("name", "")); self.ed_name.setPlaceholderText("π.χ. Θεμέλιο αποζεύκτη")
        f.addRow("Όνομα προτύπου:", self.ed_name)
        lay.addLayout(f)
        lay.addWidget(WrapLabel("Οι εργασίες γίνονται με αυτή τη σειρά. Κάθε μία συνδέεται με την προηγούμενη. "
                                "Ένας <b>🧪 έλεγχος</b> λειτουργεί σαν πύλη: η επόμενη εργασία δεν ξεκινά αν δεν περάσει."))
        h = QHBoxLayout()
        self.tbl = QTableWidget(0, len(self.HEAD))
        self.tbl.setHorizontalHeaderLabels(self.HEAD)
        self.tbl.verticalHeader().setVisible(True)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for k, wd in ((1, 92), (2, 70), (3, 175), (4, 80), (5, 250)):
            self.tbl.setColumnWidth(k, wd)
        h.addWidget(self.tbl, 1)
        v = QVBoxLayout()
        for txt, fn in (("➕ Γραμμή", self._add), ("📚 Από βιβλιοθήκη", self._add_lib), ("▲", lambda: self._mv(-1)),
                        ("▼", lambda: self._mv(1)), ("🗑 Αφαίρεση", self._del)):
            b = QPushButton(txt); b.clicked.connect(fn); v.addWidget(b)
        v.addStretch()
        h.addLayout(v)
        lay.addLayout(h, 1)
        bb = ok_cancel(self)
        bb.accepted.connect(self._ok); bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        for st in self.tpl.get("steps", []):
            self._add(st)

    def _row_widgets(self, r):
        return [self.tbl.cellWidget(r, k) for k in range(len(self.HEAD))]

    def _add(self, st=None):
        st = st if isinstance(st, dict) else _tstep("", 1, 5)
        r = self.tbl.currentRow() + 1 if self.tbl.currentRow() >= 0 and st.get("name") == "" else self.tbl.rowCount()
        self.tbl.insertRow(r)
        cb = QComboBox(); cb.setEditable(True)
        cb.addItems([x["name"] for x in self.win.store.library])
        cb.setCurrentText(st.get("name", ""))
        cb.setMinimumContentsLength(24)
        QTimer.singleShot(0, lambda cb=cb: cb.lineEdit() and cb.lineEdit().setCursorPosition(0))
        sp = QSpinBox(); sp.setRange(1, 365); sp.setValue(int(st.get("days", 1) or 1)); sp.setSuffix(" ημ.")
        spw = QSpinBox(); spw.setRange(1, 10); spw.setValue(int(st.get("weight", 5) or 5))
        cl = QComboBox()
        for k_, v_ in LINK_TYPES.items():
            cl.addItem(v_, k_)
        cl.setCurrentIndex(max(0, cl.findData(st.get("link", "FS"))))
        cl.setToolTip("Σύνδεση με την προηγούμενη εργασία" + (f" (εδώ: με «{st['after']}»)" if st.get("after") else ""))
        lag = QSpinBox(); lag.setRange(-60, 365); lag.setValue(int(st.get("lag", 0) or 0))
        qc = QComboBox(); qc.addItem("— Όχι —", ""); [qc.addItem("🧪 " + q, q) for q in QC_TYPES]
        if st.get("qc") and qc.findData(st["qc"]) < 0:
            qc.addItem("🧪 " + st["qc"], st["qc"])
        qc.setCurrentIndex(max(0, qc.findData(st.get("qc", ""))))
        for k, wdg in enumerate((cb, sp, spw, cl, lag, qc)):
            self.tbl.setCellWidget(r, k, wdg)
        self.tbl.setRowHeight(r, max(34, cb.sizeHint().height() + 6))
        self.tbl.setVerticalHeaderItem(r, QTableWidgetItem(str(r + 1)))
        it = QTableWidgetItem(); it.setData(Qt.ItemDataRole.UserRole, st.get("after", ""))
        self.tbl.setItem(r, 0, it)
        self.tbl.setCurrentCell(r, 0)
        self._renum()

    def _add_lib(self):
        m = QMenu(self)
        for x in self.win.store.library:
            m.addAction(x["name"]).triggered.connect(
                lambda _=False, x=x: self._add(_tstep(x["name"], int(x.get("days", 1) or 1), wgt(x))))
        m.exec(QCursor.pos())

    def _renum(self):
        for r in range(self.tbl.rowCount()):
            self.tbl.setVerticalHeaderItem(r, QTableWidgetItem(str(r + 1)))

    def _steps(self):
        out = []
        for r in range(self.tbl.rowCount()):
            cb, sp, spw, cl, lag, qc = self._row_widgets(r)
            nm = " ".join(cb.currentText().split())
            if not nm:
                continue
            it = self.tbl.item(r, 0)
            out.append(_tstep(nice_name(nm), sp.value(), spw.value(), cl.currentData(), lag.value(), qc.currentData(),
                              it.data(Qt.ItemDataRole.UserRole) if it else ""))
        return out

    def _load(self, steps):
        self.tbl.setRowCount(0)
        for st in steps:
            self._add(st)

    def _mv(self, d):
        r = self.tbl.currentRow()
        st = self._steps()
        if r < 0 or not (0 <= r + d < len(st)):
            return
        st[r], st[r + d] = st[r + d], st[r]
        self._load(st)
        self.tbl.setCurrentCell(r + d, 0)

    def _del(self):
        r = self.tbl.currentRow()
        if r >= 0:
            self.tbl.removeRow(r)
            self._renum()

    def _ok(self):
        if not self.ed_name.text().strip():
            QMessageBox.information(self, "Πρότυπο", "Δώστε ένα όνομα στο πρότυπο.")
            return
        if not self._steps():
            QMessageBox.information(self, "Πρότυπο", "Προσθέστε τουλάχιστον μία εργασία.")
            return
        self.accept()

    def result(self):
        self.tpl["name"] = " ".join(self.ed_name.text().split())
        self.tpl["steps"] = self._steps()
        return self.tpl


class TemplateApplyDialog(QDialog):
    """📋 Εφαρμογή προτύπου σε ένα ή πολλά θεμέλια, με ημερομηνία έναρξης."""

    def __init__(self, win, tpl_id=None, unit_id=None):
        super().__init__(win)
        self.win, self.p = win, win.project
        self.setWindowTitle("📋 Εργασίες από πρότυπο σειράς")
        self.resize(720, 640)
        lay = QVBoxLayout(self)
        f = QFormLayout()
        self.cb_t = QComboBox()
        for t in store_templates(win.store):
            self.cb_t.addItem(f"{t['name']}  ({len(t.get('steps', []))} εργασίες)", t["id"])
        if tpl_id:
            self.cb_t.setCurrentIndex(max(0, self.cb_t.findData(tpl_id)))
        f.addRow("1️⃣ Πρότυπο:", self.cb_t)
        lay.addLayout(f)
        self.lbl_steps = WrapLabel()
        self.lbl_steps.setStyleSheet(f"color:{T['muted']};")
        lay.addWidget(self.lbl_steps)
        lay.addWidget(QLabel("2️⃣ Σε ποια θεμέλια:"))
        self.lst = QListWidget()
        for u in self.p["units"]:
            it = QListWidgetItem(u["name"])
            it.setData(Qt.ItemDataRole.UserRole, u["id"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if u["id"] == unit_id else Qt.CheckState.Unchecked)
            self.lst.addItem(it)
        lay.addWidget(self.lst, 1)
        hn = QHBoxLayout()
        self.ed_new = QLineEdit(); self.ed_new.setPlaceholderText("ή νέα θεμέλια, π.χ. Ζυγός 1, Ζυγός 2 (με κόμμα)")
        hn.addWidget(QLabel("➕")); hn.addWidget(self.ed_new, 1)
        lay.addLayout(hn)
        f2 = QFormLayout()
        self.de = make_date_edit(next_work(dt.date.today(), int(self.p.get("day_mode", 0)), plan_holidays(self.p)).isoformat())
        f2.addRow("3️⃣ Έναρξη:", self.de)
        self.cb_mode = QComboBox()
        self.cb_mode.addItems(["Όλα τα θεμέλια ξεκινούν μαζί",
                               "Το ίδιο συνεργείο πάει από θεμέλιο σε θεμέλιο (κλιμακωτά)"])
        f2.addRow("Συνεργεία:", self.cb_mode)
        self.ck_skip = QCheckBox("Παράλειψη εργασιών που υπάρχουν ήδη στο θεμέλιο (μόνο σύνδεση)")
        self.ck_skip.setChecked(True)
        f2.addRow("", self.ck_skip)
        lay.addLayout(f2)
        bb = ok_cancel(self, "📋 Δημιουργία")
        bb.accepted.connect(self._ok); bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.cb_t.currentIndexChanged.connect(self._show)
        self._show()

    def tpl(self):
        tid = self.cb_t.currentData()
        return next((t for t in store_templates(self.win.store) if t["id"] == tid), None)

    def _show(self, *_):
        t = self.tpl()
        if t:
            self.lbl_steps.setText(" → ".join(("🧪 " if st.get("qc") else "") + st["name"] for st in t["steps"]))

    def units(self):
        ids = [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
               if self.lst.item(i).checkState() == Qt.CheckState.Checked]
        new = [" ".join(x.split()) for x in self.ed_new.text().split(",") if x.strip()]
        return ids, new

    def _ok(self):
        ids, new = self.units()
        if not self.tpl():
            return
        if not ids and not new:
            QMessageBox.information(self, "Πρότυπο", "Τσεκάρετε θεμέλια ή γράψτε νέα.")
            return
        self.accept()


class SubsDialog(QDialog):
    """👷 Μητρώο εργολάβων / συνεργείων του έργου με τις ειδικότητές τους."""

    def __init__(self, win, p):
        super().__init__(win)
        self.setWindowTitle("👷 Εργολάβοι & ειδικότητες")
        self.resize(860, 520)
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel("Οι εργολάβοι εμφανίζονται στην εγγραφή ημερολογίου. Οι ειδικότητες (π.χ. Σιδεράδες, "
                                "Καλουπατζήδες) γράφονται με κόμμα· η πρώτη προτείνεται αυτόματα. "
                                "Όποιον γράψετε στο ημερολόγιο προστίθεται και εδώ μόνος του."))
        self.tbl = QTableWidget(0, 3)
        self.tbl.setHorizontalHeaderLabels(["Εργολάβος / συνεργείο", "Ειδικότητες (με κόμμα)", "Τηλέφωνο"])
        self.tbl.verticalHeader().setVisible(False)
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tbl.setColumnWidth(2, 140)
        lay.addWidget(self.tbl, 1)
        self.ids = []
        for x in p.get("subs", []):
            self._add(x)
        h = QHBoxLayout()
        b = QPushButton("➕ Νέος εργολάβος"); b.clicked.connect(lambda: self._add({})); h.addWidget(b)
        b = QPushButton("🗑 Αφαίρεση"); b.clicked.connect(self._del); h.addWidget(b)
        h.addStretch()
        h.addWidget(QLabel("Ειδικότητες: " + ", ".join(TRADES[:6]) + "…"))
        lay.addLayout(h)
        bb = ok_cancel(self)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _add(self, x):
        r = self.tbl.rowCount()
        self.tbl.insertRow(r)
        for k, v in enumerate((x.get("name", ""), ", ".join(x.get("trades", [])), x.get("phone", ""))):
            self.tbl.setItem(r, k, QTableWidgetItem(v))
        self.ids.append(x.get("id") or new_id())
        if not x:
            self.tbl.setCurrentCell(r, 0)
            self.tbl.editItem(self.tbl.item(r, 0))

    def _del(self):
        r = self.tbl.currentRow()
        if r >= 0:
            self.tbl.removeRow(r)
            del self.ids[r]

    def result(self):
        out = []
        for r in range(self.tbl.rowCount()):
            nm = " ".join((self.tbl.item(r, 0).text() if self.tbl.item(r, 0) else "").split())
            if not nm:
                continue
            trs = [" ".join(t_.split()) for t_ in (self.tbl.item(r, 1).text() if self.tbl.item(r, 1) else "").split(",")]
            out.append({"id": self.ids[r], "name": nm, "trades": [t_ for t_ in trs if t_],
                        "phone": (self.tbl.item(r, 2).text() if self.tbl.item(r, 2) else "").strip()})
        return out


class PartDatesDialog(QDialog):
    """📅 Έναρξη / λήξη / πρόοδος για μία φάση (ή για όλες κάτω από ένα επίπεδο)."""

    def __init__(self, win, t, path, under):
        super().__init__(win)
        self.t, self.under = t, under
        one = len(under) == 1
        self.setWindowTitle("📅 Ημερομηνίες φάσης")
        self.resize(520, 330)
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel(f"<b style='font-size:15px'>{_h(PATH_SEP.join(path))}</b><br>"
                                f"{_h(t['name'])} · {_h(win.calc.unit_of(t))}" +
                                ("" if one else f"<br><span style='color:{T['muted']}'>Ισχύει για όλες τις "
                                                f"{len(under)} υπο-εργασίες από κάτω</span>")))
        x = under[0]
        ss = [parse_date(y.get("start")) for y in under if parse_date(y.get("start"))]
        ee = [parse_date(y.get("end")) for y in under if parse_date(y.get("end"))]
        f = QFormLayout()
        self.ck_s = QCheckBox("Ξεκίνησε στις:")
        self.ck_s.setChecked(bool(ss))
        self.de_s = make_date_edit(min(ss).isoformat() if ss else today_iso())
        h = QHBoxLayout(); h.addWidget(self.ck_s); h.addWidget(self.de_s); h.addStretch()
        f.addRow("Έναρξη:", h)
        self.ck_e = QCheckBox("Ολοκληρώθηκε στις:")
        self.ck_e.setChecked(bool(ee) and len(ee) == len(under))
        self.de_e = make_date_edit(max(ee).isoformat() if ee else today_iso())
        h = QHBoxLayout(); h.addWidget(self.ck_e); h.addWidget(self.de_e); h.addStretch()
        f.addRow("Λήξη:", h)
        self.sl = QSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, 99)
        self.sl.setValue(int(x.get("progress", 0) or 0) if one else 0)
        self.lbl = QLabel()
        self.lbl.setMinimumWidth(self.lbl.fontMetrics().horizontalAdvance("100%") + 12)
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        h = QHBoxLayout(); h.addWidget(self.sl, 1); h.addWidget(self.lbl)
        f.addRow("Πρόοδος:", h)
        self.lbl_d = QLabel(); self.lbl_d.setStyleSheet(f"font-weight:bold;color:{T['primary']};")
        f.addRow("Διάρκεια:", self.lbl_d)
        lay.addLayout(f)
        lay.addWidget(WrapLabel(f"<span style='color:{T['muted']}'>Η εργασία παίρνει αυτόματα από την πρώτη έναρξη "
                                "έως την τελευταία λήξη των φάσεων· ολοκληρώνεται όταν κλείσουν όλες.</span>"))
        lay.addStretch()
        bb = ok_cancel(self)
        bb.accepted.connect(self._ok); bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.mode, self.hol = int(win.project.get("day_mode", 0)), plan_holidays(win.project)
        for w_ in (self.ck_s, self.ck_e):
            w_.toggled.connect(self._upd)
        for w_ in (self.de_s, self.de_e):
            w_.dateChanged.connect(self._upd)
        self.sl.valueChanged.connect(self._upd)
        self._upd()

    def _upd(self, *_):
        if self.ck_e.isChecked() and not self.ck_s.isChecked():
            self.ck_s.setChecked(True)
        self.de_s.setEnabled(self.ck_s.isChecked())
        self.de_e.setEnabled(self.ck_e.isChecked())
        self.sl.setEnabled(self.ck_s.isChecked() and not self.ck_e.isChecked())
        if self.ck_e.isChecked():
            self.sl.blockSignals(True); self.sl.setValue(99); self.sl.blockSignals(False)
        self.lbl.setText("100%" if self.ck_e.isChecked() else f"{self.sl.value()}%")
        s, e = self.de_s.date().toPyDate(), self.de_e.date().toPyDate()
        if self.ck_s.isChecked():
            n = count_days(s, e if self.ck_e.isChecked() else dt.date.today(), self.mode, self.hol)
            self.lbl_d.setText(f"{n} ημέρες" + ("" if self.ck_e.isChecked() else " (μέχρι σήμερα)"))
        else:
            self.lbl_d.setText("—")

    def _ok(self):
        if self.ck_e.isChecked() and self.de_e.date() < self.de_s.date():
            QMessageBox.information(self, "Ημερομηνίες", "Η λήξη είναι πριν από την έναρξη.")
            return
        self.accept()

    def apply(self):
        s = self.de_s.date().toString(Qt.DateFormat.ISODate) if self.ck_s.isChecked() else ""
        e = self.de_e.date().toString(Qt.DateFormat.ISODate) if self.ck_e.isChecked() else ""
        for x in self.under:
            x["start"], x["end"] = s, e
            x["progress"] = 100 if e else (self.sl.value() if s else 0)


class QcResultDialog(QDialog):
    """🧪 Αποτέλεσμα ποιοτικού ελέγχου: πέρασε / απέτυχε, μέτρηση, όριο, συνημμένα (PDF/φωτογραφίες)."""

    def __init__(self, win, t, readonly=False):
        super().__init__(win)
        self.win, self.t = win, t
        q = t.get("qc") or {}
        self.files = list(q.get("files", []))
        self.setWindowTitle("🧪 Ποιοτικός έλεγχος")
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel(f"<b style='font-size:15px'>🧪 {_h(q.get('type', ''))}</b><br>"
                                f"{_h(t['name'])} · {_h(win.calc.unit_of(t))}"))
        f = QFormLayout()
        from PyQt6.QtWidgets import QRadioButton
        h = QHBoxLayout()
        self.r_pass = QRadioButton("✅ Πέρασε"); self.r_fail = QRadioButton("❌ Απέτυχε")
        (self.r_fail if q.get("status") == "fail" else self.r_pass).setChecked(True)
        h.addWidget(self.r_pass); h.addWidget(self.r_fail); h.addStretch()
        f.addRow("Αποτέλεσμα:", h)
        self.de = make_date_edit(q.get("date") or today_iso())
        f.addRow("Ημερομηνία:", self.de)
        self.ed_val = QLineEdit(q.get("value", "")); self.ed_val.setPlaceholderText("π.χ. Ev2 = 92 MPa · συμπύκνωση 98%")
        f.addRow("Μέτρηση:", self.ed_val)
        self.ed_lim = QLineEdit(q.get("limit", "")); self.ed_lim.setPlaceholderText("π.χ. ≥ 80 MPa · ≥ 95% Proctor")
        f.addRow("Όριο / απαίτηση:", self.ed_lim)
        self.ed_by = QLineEdit(q.get("by", "")); self.ed_by.setPlaceholderText("Εργαστήριο / επιβλέπων")
        f.addRow("Από:", self.ed_by)
        self.ed_notes = QPlainTextEdit(q.get("notes", "")); self.ed_notes.setMaximumHeight(80)
        f.addRow("Σημειώσεις:", self.ed_notes)
        lay.addLayout(f)
        lay.addWidget(QLabel("📎 Πιστοποιητικά / φωτογραφίες:"))
        self.lst = QListWidget()
        self.lst.itemDoubleClicked.connect(self._open)
        lay.addWidget(self.lst, 1)
        hb = QHBoxLayout()
        for txt, fn in (("📎 Προσθήκη αρχείων…", self._add), ("📂 Άνοιγμα", self._open), ("🗑 Αφαίρεση", self._del)):
            b = QPushButton(txt); b.clicked.connect(fn); hb.addWidget(b)
        hb.addStretch()
        lay.addLayout(hb)
        hist = q.get("history", [])
        if hist:
            lay.addWidget(WrapLabel("<span style='color:%s'>Ιστορικό: %s</span>" % (T["muted"], " · ".join(
                f"{fmt_date(x.get('date'))} {QC_LABEL.get(x.get('status'), '')}" for x in hist[-6:]))))
        bb = ok_cancel(self)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        if readonly:
            bb.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        lay.addWidget(bb)
        self._fill()

    def _fill(self):
        self.lst.clear()
        for x in self.files:
            ok = os.path.exists(self.win.store.photo_path(x["file"]))
            it = QListWidgetItem(("📄 " if x["file"].lower().endswith(".pdf") else "🖼 ") + x.get("name", "") +
                                 ("" if ok else "   (δεν υπάρχει σε αυτόν τον υπολογιστή)"))
            self.lst.addItem(it)

    def _add(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Πιστοποιητικά / φωτογραφίες", "",
                                                "PDF / εικόνες (*.pdf *.PDF " + " ".join(f"*.{e}" for e in IMG_EXT) +
                                                ");;Όλα τα αρχεία (*.*)")
        if not files:
            return
        pid = self.win.project["id"]
        dst = self.win.store.photo_dir(pid)
        for fp in files:
            ext = os.path.splitext(fp)[1].lower() or ".bin"
            name = "qc_" + new_id() + ext
            try:
                shutil.copy2(fp, os.path.join(dst, name))
            except Exception as ex:
                QMessageBox.warning(self, "Αρχείο", f"{fp}\n{ex}")
                continue
            self.files.append({"file": f"photos/{pid}/{name}", "name": os.path.basename(fp)})
        self._fill()

    def _open(self, *_):
        r = self.lst.currentRow()
        if 0 <= r < len(self.files):
            path = self.win.store.photo_path(self.files[r]["file"])
            if os.path.exists(path):
                QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _del(self):
        r = self.lst.currentRow()
        if 0 <= r < len(self.files):
            del self.files[r]
            self._fill()

    def apply(self):
        """Γράφει το αποτέλεσμα στην εργασία. Επιστρέφει 'pass' ή 'fail'."""
        q = self.t.setdefault("qc", {})
        st = "pass" if self.r_pass.isChecked() else "fail"
        d = self.de.date().toString(Qt.DateFormat.ISODate)
        q.update({"status": st, "date": d, "value": self.ed_val.text().strip(), "limit": self.ed_lim.text().strip(),
                  "by": self.ed_by.text().strip(), "notes": self.ed_notes.toPlainText().strip(), "files": self.files})
        q.setdefault("history", []).append({"date": d, "status": st, "value": q["value"], "notes": q["notes"]})
        return st


class GanttPane(QWidget):
    """📊 Gantt δίπλα στον πίνακα εργασιών, γραμμή-γραμμή: πρόγραμμα (γκρι), πραγματικό (χρώμα κατάστασης),
    πρόβλεψη (διακεκομμένο), σήμερα (κόκκινη γραμμή). Σύρσιμο μπάρας = νέα έναρξη · άκρη = νέα διάρκεια."""

    def __init__(self, win):
        super().__init__()
        from PyQt6.QtWidgets import QScrollBar
        self.win, self.tree = win, win.table
        self.dw = int(load_config().get("gantt_dw", 18))
        self.x0 = None
        self.links = True
        self.drag = None
        self.setMouseTracking(True)
        self.setMinimumWidth(220)
        self.hs = QScrollBar(Qt.Orientation.Horizontal, self)
        self.hs.valueChanged.connect(self.update)
        self.tree.verticalScrollBar().valueChanged.connect(self.update)
        self.tree.itemExpanded.connect(lambda *_: QTimer.singleShot(0, self.update))
        self.tree.itemCollapsed.connect(lambda *_: QTimer.singleShot(0, self.update))
        self.tree.itemSelectionChanged.connect(self.update)
        self.span = (dt.date.today(), dt.date.today())

    # ── δεδομένα
    def _range(self):
        p = self.win.project
        ds = [dt.date.today()]
        for t in p["tasks"]:
            for k in ("plan_start", "plan_end", "start", "end"):
                d = parse_date(t.get(k))
                if d:
                    ds.append(d)
        for a, b in getattr(self.win, "_fcast", {}).values():
            ds += [a, b]
        a, b = min(ds) - dt.timedelta(days=3), max(ds) + dt.timedelta(days=7)
        return a, b

    def relayout(self):
        a, b = self._range()
        first = self.span[0] != a or self.x0 is None
        self.span = (a, b)
        total = ((b - a).days + 1) * self.dw
        self.hs.setRange(0, max(0, total - self.width()))
        self.hs.setPageStep(max(1, self.width()))
        if first:                                  # αρχικά: λίγο πριν από σήμερα
            self.hs.setValue(max(0, ((dt.date.today() - a).days - 7) * self.dw))
            self.x0 = 0
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.hs.setGeometry(0, self.height() - 14, self.width(), 14)
        self.relayout()

    def _x(self, d):
        return (d - self.span[0]).days * self.dw - self.hs.value()

    def _date_at(self, x):
        return self.span[0] + dt.timedelta(days=int((x + self.hs.value()) // self.dw))

    def _top(self):
        return self.tree.viewport().mapTo(self.tree, self.tree.viewport().rect().topLeft()).y()

    def _rows(self):
        """[(item, y, h, kind, obj)] για τις ορατές γραμμές του πίνακα."""
        out = []
        tb, top, vh = self.tree, self._top(), self.tree.viewport().height()
        p = self.win.project
        by = {t["id"]: t for t in p["tasks"]}
        it_ = QTreeWidgetItemIterator(tb)
        while it_.value():
            it = it_.value()
            it_ += 1
            r = tb.visualItemRect(it)
            if r.height() <= 0 or r.bottom() < 0 or r.top() > vh:
                continue
            key = str(it.data(0, Qt.ItemDataRole.UserRole) or "")
            obj = by.get(key[2:]) if key.startswith("t:") else None
            out.append((it, top + r.y(), r.height(), key[:1], obj))
        return out

    # ── ζωγραφική
    def paintEvent(self, e):
        from PyQt6.QtGui import QPainter, QPen, QPolygonF
        from PyQt6.QtCore import QRectF, QPointF
        pn = QPainter(self)
        pn.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height() - 14
        top = self._top()
        pn.fillRect(0, 0, W, H, QColor(T["surface"]))
        p = self.win.project
        mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
        a, b = self.span
        d0 = self._date_at(0)
        n = W // max(1, self.dw) + 2
        fm = pn.fontMetrics()
        # εργάσιμες / αργίες
        for k in range(n):
            d = d0 + dt.timedelta(days=k)
            x = self._x(d)
            if not is_work(d, mode, hol):
                wc = QColor(T.get("border", "#555")); wc.setAlpha(110)
                pn.fillRect(QRectF(x, top, self.dw, H - top), wc)
        # επικεφαλίδα: μήνες + ημέρες
        pn.fillRect(0, 0, W, top, QColor(T.get("alt", T["surface"])))
        pn.setPen(QPen(QColor(T["border2"] if "border2" in T else T["border"])))
        pn.drawLine(0, top - 1, W, top - 1)
        hm = max(14, top // 2)
        last_m = None
        for k in range(n):
            d = d0 + dt.timedelta(days=k)
            x = self._x(d)
            if d.day == 1 or last_m is None:
                last_m = d.month
                pn.setPen(QPen(QColor(T["text"])))
                pn.drawText(QRectF(x + 3, 0, 160, hm), Qt.AlignmentFlag.AlignVCenter,
                            f"{GR_MONTHS[d.month - 1]} {d.year}")
                pn.setPen(QPen(QColor(T["muted"])))
                pn.drawLine(int(x), 0, int(x), top)
            step = 1 if self.dw >= 22 else (2 if self.dw >= 12 else 7)
            if (d - a).days % step == 0 and (step != 7 or d.weekday() == 0):
                pn.setPen(QPen(QColor(T["muted"])))
                pn.drawText(QRectF(x, hm, self.dw * step, top - hm), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                            f" {d.day}")
        pn.setClipRect(0, top, W, H - top)
        rows = self._rows()
        fc = getattr(self.win, "_fcast", {})
        sel = self.tree.currentItem()
        pos = {}
        for it, y, h, kind, t in rows:
            if it is sel:
                c_ = QColor(T["primary"]); c_.setAlpha(40)
                pn.fillRect(QRectF(0, y, W, h), c_)
            if kind == "g":
                key = str(it.data(0, Qt.ItemDataRole.UserRole))[2:].split("\u241f")
                ts = [x for x in p["tasks"] if [" ".join(y_.split()) for y_ in
                                                self.win.calc.unit_of(x).split("›") if y_.strip()][:len(key)] == key]
                ps = [parse_date(x.get("plan_start")) for x in ts if parse_date(x.get("plan_start"))]
                pe = [parse_date(x.get("plan_end")) for x in ts if parse_date(x.get("plan_end"))]
                if ps and pe:
                    x1, x2 = self._x(min(ps)), self._x(max(pe)) + self.dw
                    yy = y + h * 0.35
                    pn.setPen(Qt.PenStyle.NoPen)
                    pn.setBrush(QColor(T["text"]))
                    pn.drawRect(QRectF(x1, yy, x2 - x1, h * 0.18))
                    for xx in (x1, x2):
                        pn.drawPolygon(QPolygonF([QPointF(xx - 4, yy), QPointF(xx + 4, yy), QPointF(xx, yy + h * 0.42)]))
                continue
            if kind == "p":
                pk = str(it.data(0, Qt.ItemDataRole.UserRole)).split(":", 2)
                if len(pk) < 3:
                    continue
                tt = next((x for x in p["tasks"] if x["id"] == pk[1]), None)
                if not tt:
                    continue
                path = pk[2].split("\u241f")
                under = [x for x in parts_of(tt) if task_path(x)[:len(path)] == path]
                ss = [parse_date(x.get("start")) for x in under if parse_date(x.get("start"))]
                if ss:
                    ee = [parse_date(x.get("end")) for x in under if parse_date(x.get("end"))]
                    done = len(ee) == len(under)
                    x1 = self._x(min(ss)); x2 = self._x(max(ee) if done else dt.date.today()) + self.dw
                    pn.setPen(Qt.PenStyle.NoPen)
                    pn.setBrush(QColor(STATUS_COLOR["done" if done else "progress"]))
                    pn.drawRoundedRect(QRectF(x1, y + h * 0.35, max(3, x2 - x1), h * 0.3), 2, 2)
                continue
            if t is None:
                continue
            ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
            if self.drag and self.drag["t"] is t:
                ps, pe = self.drag["ps"], self.drag["pe"]
            yb, hb = y + h * 0.18, h * 0.64
            if ps and pe:
                x1, x2 = self._x(ps), self._x(pe) + self.dw
                gc = QColor(T["muted"]); gc.setAlpha(70)
                pn.setPen(QPen(QColor(T["muted"]), 1))
                pn.setBrush(gc)
                pn.drawRoundedRect(QRectF(x1, yb, max(4, x2 - x1), hb), 3, 3)
                pos[t["id"]] = (x1, x2, y + h / 2)
            st = task_status(t)
            a_s, a_e = parse_date(t.get("start")), parse_date(t.get("end"))
            if a_s:
                x1 = self._x(a_s)
                x2 = self._x(a_e or dt.date.today()) + self.dw
                pn.setPen(Qt.PenStyle.NoPen)
                pn.setBrush(QColor(STATUS_COLOR[st]))
                pn.drawRoundedRect(QRectF(x1, yb + hb * 0.22, max(4, x2 - x1), hb * 0.56), 2, 2)
            f_ = fc.get(t["id"])
            if f_ and not a_e and pe and f_[1] > pe:
                x1, x2 = self._x(f_[0]), self._x(f_[1]) + self.dw
                pen = QPen(QColor("#e74c3c"), 1.4, Qt.PenStyle.DashLine)
                pn.setPen(pen); pn.setBrush(Qt.BrushStyle.NoBrush)
                pn.drawRoundedRect(QRectF(x1, yb - 1, max(4, x2 - x1), hb + 2), 3, 3)
            if is_qc(t) and pe:
                qs = qc_status(t)
                xx, yy = self._x(pe) + self.dw + 8, y + h / 2
                pn.setPen(Qt.PenStyle.NoPen)
                pn.setBrush(QColor(QC_COLOR[qs]))
                r_ = min(6, h * 0.3)
                pn.drawPolygon(QPolygonF([QPointF(xx, yy - r_), QPointF(xx + r_, yy), QPointF(xx, yy + r_), QPointF(xx - r_, yy)]))
        # συνδέσεις
        if self.links:
            pen = QPen(QColor(T["muted"]), 1)
            pn.setPen(pen)
            for it, y, h, kind, t in rows:
                if t is None or t["id"] not in pos:
                    continue
                for i, ty, lag in task_links(t):
                    if i not in pos:
                        continue
                    sx1, sx2, sy = pos[i]
                    tx1, tx2, ty_ = pos[t["id"]]
                    fx = sx1 if ty in ("SS", "SF") else sx2
                    txx = tx1 if ty in ("FS", "SS") else tx2
                    mx = max(fx + 6, txx - 8) if ty == "FS" else min(fx, txx) - 8
                    pn.drawPolyline(QPolygonF([QPointF(fx, sy), QPointF(mx, sy), QPointF(mx, ty_), QPointF(txx, ty_)]))
                    pn.setBrush(QColor(T["muted"]))
                    d_ = 4 if txx >= mx else -4
                    pn.drawPolygon(QPolygonF([QPointF(txx, ty_), QPointF(txx - d_, ty_ - 3), QPointF(txx - d_, ty_ + 3)]))
        # σήμερα
        xt = self._x(dt.date.today()) + self.dw / 2
        pn.setClipping(False)
        pn.setPen(QPen(QColor("#e74c3c"), 2))
        pn.drawLine(QPointF(xt, top - 4), QPointF(xt, H))
        pn.end()

    # ── ποντίκι
    def _hit(self, pos):
        for it, y, h, kind, t in self._rows():
            if t is None or not (y <= pos.y() <= y + h):
                continue
            ps, pe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
            if not ps or not pe:
                return it, t, None
            x1, x2 = self._x(ps), self._x(pe) + self.dw
            if abs(pos.x() - x2) <= 6:
                return it, t, "end"
            if x1 - 2 <= pos.x() <= x2:
                return it, t, "move"
            return it, t, None
        return None, None, None

    def mousePressEvent(self, e):
        it, t, part = self._hit(e.position().toPoint())
        if it is not None:
            self.tree.setCurrentItem(it)
        if t is not None and part and not self.win.readonly and e.button() == Qt.MouseButton.LeftButton:
            self.drag = {"t": t, "part": part, "x": e.position().x(), "ps": parse_date(t["plan_start"]),
                         "pe": parse_date(t["plan_end"]), "ps0": parse_date(t["plan_start"]),
                         "pe0": parse_date(t["plan_end"])}

    def mouseMoveEvent(self, e):
        pos = e.position().toPoint()
        if self.drag:
            dd = int(round((e.position().x() - self.drag["x"]) / self.dw))
            if self.drag["part"] == "move":
                self.drag["ps"] = self.drag["ps0"] + dt.timedelta(days=dd)
                self.drag["pe"] = self.drag["pe0"] + dt.timedelta(days=dd)
            else:
                self.drag["pe"] = max(self.drag["ps0"], self.drag["pe0"] + dt.timedelta(days=dd))
            self.setToolTip("")
            self.update()
            return
        it, t, part = self._hit(pos)
        self.setCursor(Qt.CursorShape.SizeHorCursor if part == "end" else
                       Qt.CursorShape.OpenHandCursor if part == "move" else Qt.CursorShape.ArrowCursor)
        if t is not None:
            f_ = getattr(self.win, "_fcast", {}).get(t["id"])
            self.setToolTip(f"<b>{_h(t['name'])}</b><br>Πρόγραμμα: {fmt_date(t.get('plan_start'))} – {fmt_date(t.get('plan_end'))}"
                            + (f"<br>Πραγματικό: {fmt_date(t.get('start'))} – {fmt_date(t.get('end')) if t.get('end') else 'σε εξέλιξη'}"
                               if t.get("start") else "")
                            + (f"<br>Πρόβλεψη λήξης: {f_[1]:%d/%m/%Y}" if f_ else "")
                            + ("<br><i>Σύρετε για νέα έναρξη · την άκρη για νέα διάρκεια</i>" if not self.win.readonly else ""))
        else:
            d = self._date_at(pos.x())
            self.setToolTip(f"{GR_DAYS[d.weekday()]} {d:%d/%m/%Y}")

    def mouseReleaseEvent(self, e):
        dr, self.drag = self.drag, None
        if not dr:
            return
        t = dr["t"]
        if dr["ps"] == dr["ps0"] and dr["pe"] == dr["pe0"]:
            self.update()
            return
        p = self.win.project
        mode, hol = int(p.get("day_mode", 0)), plan_holidays(p)
        ps = next_work(dr["ps"], mode, hol)
        if dr["part"] == "move":
            dur = max(1, count_days(dr["ps0"], dr["pe0"], mode, hol))
            t["plan_start"] = ps.isoformat()
            t["plan_end"] = add_work_days(ps, dur, mode, hol).isoformat()
            if t.get("deps") and p.get("auto_sched"):
                t["snet"] = ps.isoformat()
            msg = f"📊 {t['name']}: νέα έναρξη {ps:%d/%m/%Y}"
        else:
            dur = max(1, count_days(dr["ps0"], dr["pe"], mode, hol))
            t["plan_end"] = add_work_days(dr["ps0"], dur, mode, hol).isoformat()
            msg = f"📊 {t['name']}: διάρκεια {dur} εργάσιμες"
        self.win._save()
        self.win.refresh(t)
        self.win.statusBar().showMessage(msg, 7000)

    def wheelEvent(self, e):
        dy = e.angleDelta().y()
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            d = self._date_at(e.position().x())
            self.dw = max(4, min(60, self.dw + (2 if dy > 0 else -2)))
            cfg = load_config(); cfg["gantt_dw"] = self.dw; save_config(cfg)
            self.relayout()
            self.hs.setValue(int((d - self.span[0]).days * self.dw - e.position().x()))
        elif e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.hs.setValue(self.hs.value() - dy)
        else:
            sb = self.tree.verticalScrollBar()
            sb.setValue(sb.value() - int(dy / 120 * sb.singleStep() * 3))

    def go_today(self):
        self.hs.setValue(max(0, ((dt.date.today() - self.span[0]).days - 7) * self.dw))


class PartsPanel(BreakdownView):
    def __init__(self, win):
        super().__init__(win, compact=True)


class _ProgSig(QObject):
    msg = pyqtSignal(str, object)


class MspImportDialog(QDialog):
    """📅 Προεπισκόπηση χρονοδιαγράμματος MS Project πριν την εισαγωγή."""

    def __init__(self, win, s, path, update_default=False):
        super().__init__(win)
        from PyQt6.QtWidgets import QRadioButton
        self.win, self.s, self.path = win, s, path
        self.setWindowTitle("📅 Εισαγωγή χρονοδιαγράμματος")
        self.leaves = msp_leaves(s)
        self.names, self.keyof = msp_unit_names(s, self.leaves)
        self.over = {}
        cur = win.project
        lay = QVBoxLayout(self)
        dm = msp_day_mode(s)
        groups = len(set(self.keyof.values()))
        title = " ".join((s.get("title") or os.path.basename(path)).split())
        head = QLabel(
            f"<div style='font-size:17px;font-weight:bold;color:{T['text']}'>📅 {_h(title)}</div>"
            f"<div style='font-size:14px;color:{T['muted']};margin-top:4px'>"
            f"Έναρξη <b style='color:{T['text']}'>{fmt_date((s.get('start') or dt.date.today()).isoformat())}</b> → "
            f"Λήξη <b style='color:{C_ORANGE}'>{fmt_date((s.get('finish') or dt.date.today()).isoformat())}</b>"
            f"  ·  <b style='color:{T['text']}'>{len(self.leaves)}</b> εργασίες  ·  <b style='color:{T['text']}'>{groups}</b> ομάδες"
            + (f"  ·  {DAY_MODES[dm]}" if dm is not None else "") + "</div>")
        head.setWordWrap(True)
        lay.addWidget(head)
        box = QGroupBox("Πού να μπει;")
        bl = QVBoxLayout(box)
        self.r_new = QRadioButton("🆕 Νέο έργο")
        nm = " ".join(cur["name"].split())
        self.r_upd = QRadioButton(f"🔄 Ενημέρωση του έργου «{nm[:38] + ('…' if len(nm) > 38 else '')}» "
                                  "(η πρόοδος μένει)")
        self.r_upd.setToolTip(f"Ενημέρωση του έργου «{nm}»: αλλάζουν οι ημερομηνίες, η πρόοδος που έχετε γράψει μένει")
        empty = cur.get("_placeholder") and not cur["tasks"]
        self.r_upd.setVisible(not empty)
        (self.r_upd if update_default and not empty else self.r_new).setChecked(True)
        bl.addWidget(self.r_new)
        bl.addWidget(self.r_upd)
        lay.addWidget(box)
        f = QFormLayout()
        self.cb_w = QComboBox()
        self.cb_w.addItems(["⚖ Ανάλογα με τη διάρκεια (αυτόματα 1–10)", "Ίδια για όλες (5)"])
        self.cb_u = QComboBox()
        self.cb_u.addItems(["🧱 Από τις ομάδες του χρονοδιαγράμματος", "Όλες σε μία ζώνη"])
        self.ck_prog = QCheckBox("Να περάσει και η % ολοκλήρωσης από το χρονοδιάγραμμα")
        self.ck_prog.setChecked(True)
        self.ck_prog.setVisible(any(L["pct"] for L in self.leaves))
        f.addRow("Βαρύτητα:", self.cb_w)
        f.addRow("Θεμέλια / ζώνες:", self.cb_u)
        f.addRow("", self.ck_prog)
        lay.addLayout(f)
        hint = QLabel(f"<span style='color:{T['muted']}'>Ξετσεκάρετε ό,τι δεν θέλετε · διπλό κλικ στη «Ζώνη» για μετονομασία "
                      "(αλλάζει σε όλη την ομάδα)</span>")
        lay.addWidget(hint)
        self.lbl_diff = WrapLabel()
        self.ck_only = QCheckBox("Δείξε μόνο ό,τι αλλάζει (νέες εργασίες / νέες ημερομηνίες / νέα ονόματα)")
        self.ck_only.toggled.connect(self._filter_rows)
        hd = QHBoxLayout(); hd.addWidget(self.lbl_diff, 1); hd.addWidget(self.ck_only)
        lay.addLayout(hd)
        self.tbl = QTableWidget(0, 8)
        self.tbl.setHorizontalHeaderLabels(["✓", "WBS", "Εργασία", "Ζώνη", "Έναρξη", "Λήξη", "Βαρ.", "Αλλαγή στο έργο"])
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setAlternatingRowColors(True)
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        for i, w in ((0, 34), (1, 80), (3, 260), (4, 92), (5, 92), (6, 50), (7, 230)):
            self.tbl.setColumnWidth(i, w)
        table_excel(self.tbl, rebuild=self._fill, stretch=False)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tbl, 1)
        self._fill()
        self.tbl.itemChanged.connect(self._edited)
        self.cb_w.currentIndexChanged.connect(self._fill)
        self.cb_u.currentIndexChanged.connect(self._fill)
        self.r_upd.toggled.connect(self._fill)
        h = QHBoxLayout()
        h.addStretch()
        b = QPushButton("Άκυρο")
        b.clicked.connect(self.reject)
        ok = QPushButton("✔ Εισαγωγή")
        ok.setStyleSheet(BIG_BTN % (C_GREEN, "#1e8449"))
        ok.setMinimumHeight(42)
        ok.clicked.connect(self.accept)
        h.addWidget(b)
        h.addWidget(ok)
        lay.addLayout(h)
        scr = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1100, int(scr.width() * 0.9)), min(720, int(scr.height() * 0.85)))

    def _fill(self, *_):
        self.tbl.blockSignals(True)
        skip = self.skip() if self.tbl.rowCount() else set()
        w = msp_weights(self.leaves, "dur" if self.cb_w.currentIndex() == 0 else "equal")
        one = self.cb_u.currentIndex() == 1
        upd = self.r_upd.isChecked() and not self.r_upd.isHidden()
        ex = {t.get("msp_uid"): t for t in self.win.project["tasks"] if t.get("msp_uid")} if upd else {}
        self.tbl.setColumnHidden(7, not upd)
        self._chg = {}
        cnt = {"new": 0, "date": 0, "name": 0, "same": 0}
        self.tbl.setRowCount(len(self.leaves))
        for r, L in enumerate(self.leaves):
            t0 = ex.get(L["uid"])
            if not upd:
                chg, ch_txt = "", ""
            elif t0 is None:
                chg, ch_txt = "new", "🆕 νέα εργασία"
            else:
                bits = []
                ps0, pe0 = t0.get("plan_start", ""), t0.get("plan_end", "")
                if ps0 != L["start"].isoformat() or pe0 != L["finish"].isoformat():
                    bits.append(f"📅 {fmt_date(ps0) if ps0 else '—'} – {fmt_date(pe0) if pe0 else '—'}  →  "
                                f"{fmt_date(L['start'].isoformat())} – {fmt_date(L['finish'].isoformat())}")
                if nice_name(L["name"]) != nice_name(t0.get("msp_name", L["name"])):
                    bits.append(f"✏️ όνομα: «{t0['name']}» → «{nice_name(L['name'])}»")
                chg = "date" if bits and bits[0].startswith("📅") else ("name" if bits else "same")
                ch_txt = "  ·  ".join(bits) or "= χωρίς αλλαγή"
            if chg:
                cnt[chg] += 1
            self._chg[L["uid"]] = chg
            k = self.keyof[L["uid"]]
            un = " ".join((self.s.get("title") or "").split())[:60] if one else self.over.get(k, self.names[k])
            vals = ["", L.get("wbs", ""), L["name"], un, fmt_date(L["start"].isoformat()),
                    fmt_date(L["finish"].isoformat()), str(w[L["uid"]]), ch_txt]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if c == 0:
                    it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                    it.setCheckState(Qt.CheckState.Unchecked if L["uid"] in skip else Qt.CheckState.Checked)
                elif c == 3 and not one:
                    it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
                    it.setToolTip("Διπλό κλικ για μετονομασία της ζώνης")
                else:
                    it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                if c == 2:
                    it.setToolTip(L["name"])
                if c == 7 and ch_txt:
                    it.setToolTip(ch_txt + ("\n\nΞετσεκάρετε για να μείνει όπως είναι στο έργο." if chg != "same" else ""))
                    it.setForeground(QBrush(QColor({"new": "#27ae60", "date": "#e67e22", "name": "#2e86de"}.get(
                        chg, T["muted"]))))
                self.tbl.setItem(r, c, it)
        table_resort(self.tbl)
        self.tbl.blockSignals(False)
        if upd:
            gone = sum(1 for u_ in ex if u_ not in {L["uid"] for L in msp_leaves(self.s, True)})
            self.lbl_diff.setText(
                f"<b>Ενημέρωση έργου:</b> 🆕 {cnt['new']} νέες · 📅 {cnt['date']} με νέες ημερομηνίες · "
                f"✏️ {cnt['name']} νέα ονόματα · = {cnt['same']} ίδιες" +
                (f" · {gone} δεν υπάρχουν πια στο χρονοδιάγραμμα (μένουν στο έργο)" if gone else "") +
                f"<br><span style='color:{T['muted']}'>Πρόοδος, ημερολόγιο, ανάλυση, φωτογραφίες, δικά σου ονόματα, "
                "βαρύτητες, σειρά και δικές σου συνδέσεις <b>δεν αλλάζουν</b>. Ξετσεκάρετε ό,τι δεν θέλετε να ενημερωθεί.</span>")
        else:
            self.lbl_diff.setText("")
        self.lbl_diff.setVisible(upd)
        self.ck_only.setVisible(upd)
        self._filter_rows()

    def _filter_rows(self, *_):
        only = self.ck_only.isChecked() and self.ck_only.isVisible()
        for r in range(self.tbl.rowCount()):
            uid = self.leaves[orig_row(self.tbl, r)]["uid"]
            self.tbl.setRowHidden(r, only and self._chg.get(uid) == "same")

    def _edited(self, it):
        if it.column() != 3:
            return
        L = self.leaves[orig_row(self.tbl, it.row())]
        txt = " ".join(it.text().split())
        if not txt:
            self._fill()
            return
        self.over[self.keyof[L["uid"]]] = txt
        self._fill()

    def skip(self):
        return {self.leaves[orig_row(self.tbl, r)]["uid"] for r in range(self.tbl.rowCount())
                if self.tbl.item(r, 0) and self.tbl.item(r, 0).checkState() != Qt.CheckState.Checked}

    def opts(self):
        try:
            mt = os.path.getmtime(self.path)
        except Exception:
            mt = 0
        return {"update": self.r_upd.isChecked() and not self.r_upd.isHidden(),
                "weights": "dur" if self.cb_w.currentIndex() == 0 else "equal",
                "units": "one" if self.cb_u.currentIndex() == 1 else "groups",
                "skip": self.skip(), "unit_names": dict(self.over),
                "progress": self.ck_prog.isChecked(), "file": os.path.abspath(self.path), "mtime": mt}


GR_MONTHS = ["Ιαν", "Φεβ", "Μαρ", "Απρ", "Μαΐ", "Ιουν", "Ιουλ", "Αυγ", "Σεπ", "Οκτ", "Νοε", "Δεκ"]


class GanttView(QWidget):
    """Διάγραμμα Gantt δίπλα στο δέντρο εργασιών – οι γραμμές ευθυγραμμίζονται με το δέντρο."""

    def __init__(self, viewer):
        super().__init__()
        from PyQt6.QtWidgets import QScrollBar
        self.v = viewer
        self.ppd = 22.0
        self.d0 = self.d1 = dt.date.today()
        self.hbar = QScrollBar(Qt.Orientation.Horizontal, self)
        self.hbar.valueChanged.connect(self.update)
        self.setMouseTracking(True)
        self.setMinimumWidth(200)

    # ── γεωμετρία
    def set_range(self, d0, d1):
        self.d0, self.d1 = d0 - dt.timedelta(days=3), d1 + dt.timedelta(days=10)
        self._bars()

    def _bars(self):
        total = int(((self.d1 - self.d0).days + 1) * self.ppd)
        self.hbar.setRange(0, max(0, total - self.width()))
        self.hbar.setPageStep(max(1, self.width()))
        self.hbar.setSingleStep(max(4, int(self.ppd)))
        self.update()

    def resizeEvent(self, e):
        h = self.hbar.sizeHint().height()
        self.hbar.setGeometry(0, self.height() - h, self.width(), h)
        self._bars()
        super().resizeEvent(e)

    def x(self, d):
        return (d - self.d0).days * self.ppd - self.hbar.value()

    def date_at(self, x):
        return self.d0 + dt.timedelta(days=int((x + self.hbar.value()) // self.ppd))

    def zoom(self, ppd, keep=None):
        keep = keep or self.date_at(self.width() / 2)
        self.ppd = max(1.5, min(60.0, ppd))
        self._bars()
        self.hbar.setValue(int((keep - self.d0).days * self.ppd - self.width() / 2))

    def goto(self, d):
        self.hbar.setValue(int((d - self.d0).days * self.ppd - self.width() / 3))

    def _top(self):
        tr = self.v.tree
        return tr.viewport().mapTo(tr, tr.viewport().rect().topLeft()).y()

    def _rows(self):
        tr = self.v.tree
        top = self._top()
        out = []
        for it in self.v.items:
            r = tr.visualItemRect(it)
            if r.isEmpty() or it.isHidden():
                continue
            y = top + r.y()
            if y + r.height() < top or y > self.height():
                continue
            out.append((it, it.data(0, Qt.ItemDataRole.UserRole), y, r.height()))
        return out

    # ── ζωγραφική
    def paintEvent(self, e):
        from PyQt6.QtGui import QPainter, QPen, QPolygonF
        from PyQt6.QtCore import QPointF, QRectF
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height() - self.hbar.height()
        top = self._top()
        p.fillRect(0, 0, W, H, QColor(T["surface"]))
        s = self.v.s
        if not s:
            p.end()
            return
        sat_off, sun_off = s.get("sat") is False, s.get("sun") is not True
        hol = {d for d, _n in s.get("holidays", [])}
        first = self.date_at(0)
        n = int(W / self.ppd) + 2
        p.setClipRect(0, top, W, H - top)
        for i in range(n):
            d = first + dt.timedelta(days=i)
            if (d.weekday() == 5 and sat_off) or (d.weekday() == 6 and sun_off) or d in hol:
                x = self.x(d)
                p.fillRect(QRectF(x, top, self.ppd, H - top), QColor(T["alt"]))
            if self.ppd >= 8 or d.weekday() == 0:
                x = self.x(d)
                p.setPen(QPen(QColor(T["grid"]), 1))
                p.drawLine(QPointF(x, top), QPointF(x, H))
        p.setClipping(False)
        # επικεφαλίδα
        hh = top
        p.fillRect(0, 0, W, hh, QColor(T["surface2"]))
        p.setPen(QPen(QColor(T["border"]), 1))
        p.drawLine(0, hh - 1, W, hh - 1)
        p.drawLine(0, hh // 2, W, hh // 2)
        f = p.font()
        f.setPointSizeF(8.5)
        f.setBold(True)
        p.setFont(f)
        d = dt.date(first.year, first.month, 1)
        while self.x(d) < W:
            nx = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
            x1, x2 = max(0, self.x(d)), min(W, self.x(nx))
            p.setPen(QColor(T["text"]))
            if x2 - x1 > 30:
                p.drawText(QRectF(x1 + 4, 0, x2 - x1 - 4, hh / 2), int(Qt.AlignmentFlag.AlignVCenter),
                           f"{GR_MONTHS[d.month - 1]} {d.year}" if x2 - x1 > 70 else GR_MONTHS[d.month - 1])
            p.setPen(QPen(QColor(T["border"]), 1))
            p.drawLine(QPointF(self.x(nx), 0), QPointF(self.x(nx), hh / 2))
            d = nx
        f.setBold(False)
        f.setPointSizeF(7.5)
        p.setFont(f)
        for i in range(n):
            d = first + dt.timedelta(days=i)
            x = self.x(d)
            if self.ppd >= 16:
                lab, w = f"{d.day}", self.ppd
            elif d.weekday() == 0 and self.ppd * 7 >= 34:
                lab, w = f"{d:%d/%m}", self.ppd * 7
            else:
                continue
            weekend = d.weekday() >= 5 and self.ppd >= 16
            p.setPen(QColor(T["faint"] if weekend else T["muted"]))
            p.drawText(QRectF(x, hh / 2, w, hh / 2), int(Qt.AlignmentFlag.AlignCenter), lab)
        # γραμμές εργασιών
        rows = self._rows()
        pos = {}
        p.setClipRect(0, top, W, H - top)
        sel = {id(x) for x in self.v.tree.selectedItems()}
        for it, t, y, h in rows:
            if id(it) in sel:
                sc_ = QColor(T["sel"])
                sc_.setAlpha(70)
                p.fillRect(QRectF(0, y, W, h), sc_)
            if not t or not t.get("start") or not t.get("finish"):
                continue
            x1, x2 = self.x(t["start"]), self.x(t["finish"]) + self.ppd
            cy = y + h / 2
            pos[t["uid"]] = (x1, x2, cy)
            if t.get("bl_start") and t.get("bl_finish") and self.v.ck_bl.isChecked():
                b1, b2 = self.x(t["bl_start"]), self.x(t["bl_finish"]) + self.ppd
                p.fillRect(QRectF(b1, y + h * 0.74, b2 - b1, h * 0.14), QColor("#95a5a6"))
            if t["milestone"] or (not t["summary"] and t["days"] == 0):
                r = h * 0.3
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(T["text"]))
                p.drawPolygon(QPolygonF([QPointF(x1, cy - r), QPointF(x1 + r, cy), QPointF(x1, cy + r), QPointF(x1 - r, cy)]))
                p.setPen(QColor(T["muted"]))
                p.drawText(QPointF(x1 + r + 4, cy + 4), f"{t['start']:%d/%m}")
                continue
            if t["summary"]:
                bh = h * 0.22
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(T["text"]))
                p.drawRect(QRectF(x1, cy - bh, x2 - x1, bh))
                for xx in (x1, x2):
                    p.drawPolygon(QPolygonF([QPointF(xx - 5, cy - bh), QPointF(xx + 5, cy - bh), QPointF(xx, cy + 4)]))
                continue
            col = QColor("#e74c3c" if t.get("critical") and self.v.ck_crit.isChecked() else "#2e86de")
            bh = h * 0.56
            r = QRectF(x1, cy - bh / 2, max(3.0, x2 - x1), bh)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(r, 3, 3)
            pct = self.v.pct_of(t)
            if pct:
                p.setBrush(QColor("#1e8449"))
                p.drawRoundedRect(QRectF(x1, cy - bh / 4, (x2 - x1) * min(100, pct) / 100, bh / 2), 2, 2)
            if self.ppd >= 3:
                p.setPen(QColor(T["muted"]))
                lab = ", ".join(t.get("res") or []) or (f"{pct:.0f}%" if pct else "")
                if lab:
                    p.drawText(QPointF(x2 + 5, cy + 4), lab)
        # βέλη εξαρτήσεων
        if self.v.ck_links.isChecked():
            pen = QPen(QColor(T["muted"]), 1.1)
            for it, t, y, h in rows:
                if not t or t["uid"] not in pos:
                    continue
                tx1, _tx2, ty = pos[t["uid"]]
                for u in t.get("preds", []):
                    if u not in pos:
                        continue
                    px1, px2, py = pos[u]
                    p.setPen(pen)
                    mid = px2 + 6
                    pts = [QPointF(px2, py), QPointF(mid, py)]
                    if tx1 - 6 >= mid:
                        pts += [QPointF(mid, ty), QPointF(tx1 - 1, ty)]
                    else:
                        ym = ty - h / 2 if ty > py else ty + h / 2
                        pts += [QPointF(mid, ym), QPointF(tx1 - 8, ym), QPointF(tx1 - 8, ty), QPointF(tx1 - 1, ty)]
                    for a, b in zip(pts, pts[1:]):
                        p.drawLine(a, b)
                    p.setBrush(QColor(T["muted"]))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.drawPolygon(QPolygonF([QPointF(tx1 - 1, ty), QPointF(tx1 - 6, ty - 3.5), QPointF(tx1 - 6, ty + 3.5)]))
        # σήμερα / ημ. κατάστασης
        td = dt.date.today()
        x = self.x(td) + self.ppd / 2
        p.setPen(QPen(QColor("#e74c3c"), 1.6, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(x, top), QPointF(x, H))
        if s.get("status") and s["status"] != td:
            x = self.x(s["status"]) + self.ppd
            p.setPen(QPen(QColor("#2e86de"), 1.2, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(x, top), QPointF(x, H))
        p.setClipping(False)
        x = self.x(td) + self.ppd / 2
        if 0 <= x <= W:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#e74c3c"))
            p.drawRoundedRect(QRectF(x - 22, hh - 14, 44, 13), 4, 4)
            p.setPen(QColor("white"))
            p.drawText(QRectF(x - 22, hh - 14, 44, 13), int(Qt.AlignmentFlag.AlignCenter), "Σήμερα")
        p.end()

    # ── ποντίκι
    def _row_at(self, y):
        for it, t, yy, h in self._rows():
            if yy <= y < yy + h:
                return it, t
        return None, None

    def mouseMoveEvent(self, e):
        from PyQt6.QtWidgets import QToolTip
        it, t = self._row_at(e.position().y())
        if not t:
            QToolTip.hideText()
            return
        pct = self.v.pct_of(t)
        txt = (f"<b>{_h(t.get('wbs', ''))} {_h(t['name'])}</b><br>"
               f"{t['start']:%d/%m/%Y} → {t['finish']:%d/%m/%Y} · {t['days']:g} ημ."
               + (f"<br>Ολοκλήρωση: {pct:.0f}%" if pct else "")
               + (f"<br>Πόροι: {_h(', '.join(t['res']))}" if t.get("res") else "")
               + ("<br><span style='color:#e74c3c'>Κρίσιμη διαδρομή</span>" if t.get("critical") else "")
               + (f"<br>Βασικό: {t['bl_start']:%d/%m} → {t['bl_finish']:%d/%m}" if t.get("bl_start") and t.get("bl_finish") else ""))
        QToolTip.showText(e.globalPosition().toPoint(), txt, self)

    def mousePressEvent(self, e):
        it, _t = self._row_at(e.position().y())
        if it:
            self.v.tree.setCurrentItem(it)
            self.update()

    def wheelEvent(self, e):
        dy = e.angleDelta().y()
        mods = e.modifiers()
        if mods & Qt.KeyboardModifier.ControlModifier:
            self.zoom(self.ppd * (1.2 if dy > 0 else 1 / 1.2), self.date_at(e.position().x()))
        elif mods & Qt.KeyboardModifier.ShiftModifier or e.angleDelta().x():
            self.hbar.setValue(self.hbar.value() - (dy or e.angleDelta().x()))
        else:
            sb = self.v.tree.verticalScrollBar()
            sb.setValue(sb.value() - int(dy / 120 * 3))
        e.accept()


class MspViewer(QWidget):
    """📅 Προβολή χρονοδιαγράμματος (.mpp κ.ά.) σαν MS Project: δέντρο εργασιών + Gantt."""

    def __init__(self, win):
        super().__init__()
        from PyQt6.QtWidgets import QSplitter, QStackedWidget, QTreeWidget
        self.win = win
        self.s = None
        self.path = ""
        self.items = []
        self.linked = {}
        self.user_opened = False
        v = QVBoxLayout(self)
        v.setContentsMargins(6, 6, 6, 6)
        bar = QHBoxLayout()

        def btn(txt, fn, tip=""):
            b = QPushButton(txt)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            bar.addWidget(b)
            return b
        btn("📂 Άνοιγμα…", self.open_dialog, "Άνοιγμα .mpp / .xml / .mpx / .xer (ή σύρετε το αρχείο εδώ)")
        self.b_reload = btn("🔄", lambda: self.load(self.path, force=True), "Ξαναδιάβασμα του αρχείου")
        self.b_imp = btn("📥 Στο έργο…", self.to_project, "Εισαγωγή / ενημέρωση του έργου από αυτό το χρονοδιάγραμμα")
        bar.addSpacing(10)
        self.ed_find = QLineEdit()
        self.ed_find.setPlaceholderText("🔍 Αναζήτηση εργασίας…")
        self.ed_find.setClearButtonEnabled(True)
        self.ed_find.setMaximumWidth(260)
        self.ed_find.textChanged.connect(self._filter)
        bar.addWidget(self.ed_find)
        btn("⊞", lambda: self.tree.expandAll(), "Ανάπτυξη όλων")
        btn("⊟", lambda: self._collapse(), "Σύμπτυξη σε ομάδες")
        self.cb_zoom = QComboBox()
        self.cb_zoom.addItems(["Ημέρες", "Εβδομάδες", "Μήνες", "Όλο το έργο"])
        self.cb_zoom.setToolTip("Κλίμακα (ή Ctrl + ροδέλα πάνω στο Gantt)")
        self.cb_zoom.currentIndexChanged.connect(self._zoom)
        bar.addWidget(self.cb_zoom)
        btn("🎯 Σήμερα", lambda: self.gantt.goto(dt.date.today()))
        self.ck_crit = QCheckBox("Κρίσιμη")
        self.ck_crit.setToolTip("Κόκκινες οι εργασίες της κρίσιμης διαδρομής")
        self.ck_links = QCheckBox("Εξαρτήσεις")
        self.ck_bl = QCheckBox("Βασικό")
        self.ck_bl.setToolTip("Γκρι γραμμή: το αρχικό (βασικό) χρονοδιάγραμμα, αν υπάρχει στο αρχείο")
        for c in (self.ck_crit, self.ck_links, self.ck_bl):
            c.setChecked(True)
            c.toggled.connect(lambda *_: self.gantt.update())
            bar.addWidget(c)
        bar.addStretch()
        btn("📄 PDF", self.export_pdf, "Gantt σε PDF (A3 οριζόντιο) – ό,τι φαίνεται στο δέντρο")
        v.addLayout(bar)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setStyleSheet(f"color:{T['muted']};padding:2px 4px;")
        v.addWidget(self.info)
        self.stack = QStackedWidget()
        v.addWidget(self.stack, 1)
        empty = QWidget()
        el = QVBoxLayout(empty)
        el.addStretch()
        lab = QLabel(f"<div style='font-size:18px;color:{T['text']}'>📅 Προβολή χρονοδιαγράμματος</div>"
                     f"<div style='font-size:14px;color:{T['muted']};margin-top:8px'>Ανοίξτε ένα αρχείο MS Project "
                     "(.mpp, .xml, .mpx) ή Primavera (.xer)<br>– ή απλώς σύρετέ το εδώ.</div>")
        lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        el.addWidget(lab)
        b = QPushButton("📂  Άνοιγμα χρονοδιαγράμματος")
        b.setStyleSheet(BIG_BTN % (C_BLUE, "#1b6fc2"))
        b.setMinimumHeight(48)
        b.setMaximumWidth(380)
        b.clicked.connect(self.open_dialog)
        h = QHBoxLayout()
        h.addStretch()
        h.addWidget(b)
        h.addStretch()
        el.addLayout(h)
        el.addStretch()
        self.stack.addWidget(empty)
        sp = QSplitter(Qt.Orientation.Horizontal)
        self.tree = QTreeWidget()
        self.tree.setUniformRowHeights(True)
        self.tree.setAlternatingRowColors(False)
        self.tree.setIndentation(14)
        self.tree.setStyleSheet(
            f"QTreeWidget{{background:{T['surface']};color:{T['text']};border:1px solid {T['border']};border-radius:8px;}}"
            f"QTreeWidget::item{{height:26px;}}"
            f"QTreeWidget::item:selected{{background:{T['sel']};color:{T['sel_text']};}}")
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.gantt = GanttView(self)
        tree_excel(self.tree, lambda: self.s and self.show_schedule(self.s, self.path))
        self.tree.header().sortIndicatorChanged.connect(self._gupd)
        self.tree.header().sectionClicked.connect(self._gupd_later)
        sb = self.tree.verticalScrollBar()
        sb.valueChanged.connect(self._gupd)
        self.tree.itemExpanded.connect(lambda *_: self.gantt.update())
        self.tree.itemCollapsed.connect(lambda *_: self.gantt.update())
        self.tree.itemSelectionChanged.connect(self.gantt.update)
        self.tree.itemDoubleClicked.connect(lambda it, *_: self._jump(it))
        sp.addWidget(self.tree)
        sp.addWidget(self.gantt)
        sp.setStretchFactor(0, 0)
        sp.setStretchFactor(1, 1)
        sp.setSizes([760, 840])
        self.stack.addWidget(sp)
        self.busy = QProgressBar()
        self.busy.setRange(0, 0)
        self.busy.setMaximumHeight(6)
        self.busy.setTextVisible(False)
        self.busy.hide()
        v.addWidget(self.busy)
        self.setAcceptDrops(True)
        self._sig = _ProgSig(self)
        self._sig.msg.connect(lambda m, _p: self.info.setText("⏳ " + m))

    def _gupd(self, *_):
        self.gantt.update()

    def _gupd_later(self, *_):
        QTimer.singleShot(0, self.gantt.update)

    # ── φόρτωμα
    def open_dialog(self):
        last = self.path or (self.win.project.get("schedule") or {}).get("file", "")
        start = os.path.dirname(last) if last and os.path.isdir(os.path.dirname(last)) else self.win._docs("")
        f, _ = QFileDialog.getOpenFileName(self, "📅 Άνοιγμα χρονοδιαγράμματος", start, MSP_FILTER)
        if f:
            self.user_opened = True
            self.load(f)

    def auto_load(self):
        """Όταν ανοίγει η καρτέλα: δείχνει μόνο του το χρονοδιάγραμμα του τρέχοντος έργου."""
        f = (self.win.project.get("schedule") or {}).get("file", "")
        if self.busy.isVisible():
            return
        if f and os.path.isfile(f) and (not self.user_opened or not self.s) and os.path.abspath(f) != os.path.abspath(self.path or "."):
            self.load(f)
        elif self.s:
            self._link()
            self.gantt.update()
        elif not f:
            self.info.setText("")

    def load(self, path, force=False):
        if not path or not os.path.isfile(path):
            return
        if force:
            try:
                import hashlib
                key = hashlib.sha1(os.path.abspath(path).encode("utf-8")).hexdigest()[:16]
                os.remove(os.path.join(local_dir(), "msp_cache", key + ".json"))
            except Exception:
                pass
        self.busy.show()
        self.info.setText(f"⏳ Άνοιγμα {os.path.basename(path)}…")
        sig = self._sig

        def done(s, ex):
            self.busy.hide()
            if ex:
                self.info.setText(f"<span style='color:#e74c3c'>✖ {_h(str(ex))}</span>")
                return
            self.show_schedule(s, path)
        self._w = run_bg(self, lambda: msp_read_cached(path, lambda m, pc=None: sig.msg.emit(m, pc)), done)

    def show_schedule(self, s, path):
        from PyQt6.QtWidgets import QTreeWidgetItem
        self.s, self.path = s, os.path.abspath(path)
        self._link()
        tasks = [t for t in s["tasks"] if t["level"] >= 1]
        idmap = {t["uid"]: t.get("id", "") for t in s["tasks"]}
        heads = ["#", "Εργασία", "Διάρκεια", "Έναρξη", "Λήξη", "%", "Προκάτοχοι", "Πόροι"]
        if self.linked:
            heads.append("SiteLeader")
        self.tree.clear()
        self.tree.setColumnCount(len(heads))
        self.tree.setHeaderLabels(heads)
        nodes, self.items = {}, []
        bold = QFont()
        bold.setBold(True)
        for t in tasks:
            pct = t.get("pct", 0)
            vals = [str(t.get("id", "")), ("◆ " if t["milestone"] else "") + t["name"],
                    f"{t['days']:g} ημ." if t.get("days") is not None else "",
                    f"{t['start']:%d/%m/%y}" if t.get("start") else "", f"{t['finish']:%d/%m/%y}" if t.get("finish") else "",
                    f"{pct}%" if pct else "", ", ".join(str(idmap.get(u, u)) for u in t.get("preds", [])),
                    ", ".join(t.get("res") or [])]
            if self.linked:
                lt = self.linked.get(t["uid"])
                vals.append("" if not lt else {"done": "✔ Τέλος", "progress": f"◐ {self.win.calc.progress(lt) if self.win.calc else 0}%",
                                                 "todo": "○"}[task_status(lt)])
            par = next((nodes[u] for u in reversed(t["parents"]) if u in nodes), None)
            it = SortItem(par or self.tree, vals)
            try:
                it.setData(0, SORT_ROLE, int(t.get("id") or 0))
            except ValueError:
                pass
            it.setData(2, SORT_ROLE, float(t.get("days") or 0))
            it.setData(3, SORT_ROLE, t["start"].isoformat() if t.get("start") else "9999")
            it.setData(4, SORT_ROLE, t["finish"].isoformat() if t.get("finish") else "9999")
            it.setData(5, SORT_ROLE, float(pct or 0))
            it.setData(0, Qt.ItemDataRole.UserRole, t)
            it.setToolTip(1, t["name"] + (f"\n\n{t['notes']}" if t.get("notes") else ""))
            if t["summary"]:
                for c in range(len(vals)):
                    it.setFont(c, bold)
            if t.get("critical") and not t["summary"]:
                it.setForeground(1, QBrush(QColor("#e74c3c")))
            for c in (0, 2, 3, 4, 5):
                it.setTextAlignment(c, int(Qt.AlignmentFlag.AlignCenter))
            nodes[t["uid"]] = it
            self.items.append(it)
            lt = self.linked.get(t["uid"])
            if lt is not None and parts_of(lt):
                pn = {}
                for key, under in path_tree(parts_of(lt)):
                    tw = sum(max(0.1, float(x.get("weight", 1) or 1)) for x in under) or 1
                    pc = sum(part_pct(x) * max(0.1, float(x.get("weight", 1) or 1)) for x in under) / tw
                    dn = sum(1 for x in under if x.get("end"))
                    ch = SortItem(pn.get(key[:-1], it), ["", "🧩 " + key[-1], "", "", "", f"{pc:.0f}%"] +
                                         [""] * (len(heads) - 7) + [f"{dn}/{len(under)}"])
                    ch.setData(0, Qt.ItemDataRole.UserRole, None)
                    for k_ in range(len(heads)):
                        ch.setForeground(k_, QBrush(QColor(T["muted"])))
                    pn[key] = ch
                    self.items.append(ch)
        self.tree.expandAll()
        tree_resort(self.tree)
        hdr = self.tree.header()
        for c in range(len(heads)):
            self.tree.resizeColumnToContents(c)
        self.tree.setColumnWidth(1, min(max(self.tree.columnWidth(1), 220), 340))
        self.tree.setColumnWidth(6, min(self.tree.columnWidth(6), 90))
        self.tree.setColumnWidth(7, min(self.tree.columnWidth(7), 140))
        hdr.setStretchLastSection(False)
        ds = [t["start"] for t in tasks if t.get("start")]
        de = [t["finish"] for t in tasks if t.get("finish")]
        if ds:
            self.gantt.set_range(min(ds), max(de))
        self.stack.setCurrentIndex(1)
        self._zoom()
        self._filter(self.ed_find.text())
        dm = msp_day_mode(s)
        leaves = [t for t in tasks if not t["summary"]]
        crit = sum(1 for t in leaves if t.get("critical"))
        self.info.setText(
            f"<b style='color:{T['text']};font-size:14px'>{_h(' '.join((s.get('title') or '').split()))}</b>"
            f"  ·  {s['start']:%d/%m/%Y} → <b style='color:{C_ORANGE}'>{s['finish']:%d/%m/%Y}</b>" if s.get("start") and s.get("finish") else "")
        self.info.setText(self.info.text() +
                          f"  ·  {len(leaves)} εργασίες" + (f" ({crit} κρίσιμες)" if crit else "") +
                          (f"  ·  {DAY_MODES[dm]}" if dm is not None else "") +
                          (f"  ·  κατάσταση {s['status']:%d/%m/%Y}" if s.get("status") else "") +
                          f"  ·  <span style='color:{T['faint']}'>{_h(os.path.basename(path))}</span>" +
                          ("  ·  🔗 συνδεδεμένο με το έργο" if self.linked else ""))
        QTimer.singleShot(50, lambda: self.gantt.goto(min(max(dt.date.today(), min(ds)), max(de)) if ds else dt.date.today()))

    def _link(self):
        p = self.win.project
        uids = {t["uid"] for t in (self.s or {}).get("tasks", [])}
        same = os.path.abspath((p.get("schedule") or {}).get("file", "") or ".") == os.path.abspath(self.path or "..")
        self.linked = {t["msp_uid"]: t for t in p["tasks"] if t.get("msp_uid") in uids} if same or any(
            t.get("msp_uid") in uids for t in p["tasks"]) else {}

    def pct_of(self, t):
        lt = self.linked.get(t["uid"])
        if lt is not None and self.win.calc:
            return self.win.calc.progress(lt)
        return t.get("pct", 0) or 0

    # ── εργαλεία
    def _zoom(self, *_):
        i = self.cb_zoom.currentIndex()
        if i == 3:
            days = max(1, (self.gantt.d1 - self.gantt.d0).days + 1)
            self.gantt.zoom(max(1.5, (self.gantt.width() - 10) / days), self.gantt.d0 + dt.timedelta(days=days // 2))
        else:
            self.gantt.zoom([24.0, 7.0, 2.2][i])

    def _collapse(self):
        self.tree.expandAll()
        for it in self.items:
            if it.childCount() and any(it.child(k).childCount() == 0 for k in range(it.childCount())):
                it.setExpanded(False)

    def _filter(self, txt):
        q = _norm(txt)

        def walk(it):
            t = it.data(0, Qt.ItemDataRole.UserRole)
            hit = not q or (q in _norm(t["name"]) or q in _norm(t.get("wbs", "")) if t else q in _norm(it.text(1)))
            kids = any([walk(it.child(k)) for k in range(it.childCount())])
            it.setHidden(not (hit or kids))
            return hit or kids
        for k in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(k))
        if q:
            self.tree.expandAll()
        self.gantt.update()

    def _jump(self, it):
        t = it.data(0, Qt.ItemDataRole.UserRole)
        if t and t.get("start"):
            self.gantt.goto(t["start"])
        elif t is None and self.linked:
            self.win.tabs.setCurrentWidget(self.win.tab_tasks)

    def to_project(self):
        if not self.s:
            self.open_dialog()
            return
        if self.win._ro():
            return
        self.win._msp_preview(self.s, self.path, bool(self.linked))
        self._link()
        self.show_schedule(self.s, self.path)

    def visible_tasks(self):
        out = []
        for it in self.items:
            if it.isHidden():
                continue
            par, ok = it.parent(), True
            while par is not None:
                if not par.isExpanded() or par.isHidden():
                    ok = False
                    break
                par = par.parent()
            if ok and it.data(0, Qt.ItemDataRole.UserRole):
                out.append(it.data(0, Qt.ItemDataRole.UserRole))
        return out

    def export_pdf(self):
        if not self.s:
            return
        nm = os.path.splitext(os.path.basename(self.path))[0]
        f, _ = QFileDialog.getSaveFileName(self, "Gantt σε PDF", self.win._docs(f"{nm}_Gantt.pdf"), "PDF (*.pdf)")
        if not f:
            return
        f = f if f.lower().endswith(".pdf") else f + ".pdf"
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            msp_gantt_pdf(f, self.s, self.visible_tasks(),
                          linked={u: self.pct_of({"uid": u}) for u in self.linked} if self.linked else None)
        except PermissionError:
            QMessageBox.critical(self, "PDF", "Το αρχείο είναι ανοιχτό. Κλείστε το και ξαναδοκιμάστε.")
            return
        except Exception as ex:
            QMessageBox.critical(self, "PDF", f"Σφάλμα:\n{ex}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.win.open_file(f)

    def dragEnterEvent(self, e):
        u = [x.toLocalFile() for x in e.mimeData().urls()] if e.mimeData().hasUrls() else []
        if u and os.path.splitext(u[0])[1].lower().lstrip(".") in MSP_EXT:
            e.acceptProposedAction()

    def dropEvent(self, e):
        u = [x.toLocalFile() for x in e.mimeData().urls()]
        if u:
            self.user_opened = True
            self.load(u[0])


class NewProjectWizard(QDialog):
    """🧙 Οδηγός νέου έργου – 5 απλές ερωτήσεις, μετά όλα έτοιμα."""

    STEPS = ["Έργο", "Θεμέλια", "Εργασίες", "Πρόγραμμα", "Έτοιμο"]

    def __init__(self, win, p=None):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("🧙 Οδηγός νέου έργου")
        self.resize(720, 560)
        lay = QVBoxLayout(self)
        self.dots = QLabel()
        self.dots.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.dots)
        from PyQt6.QtWidgets import QStackedWidget
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)
        big = "font-size:15px;padding:6px;"

        # 1. έργο
        w = QWidget(); f = QFormLayout(w)
        self.msp = False
        bm = QPushButton("📅  Έχω ήδη χρονοδιάγραμμα MS Project (.mpp / .xml) – φέρ' το έτοιμο")
        bm.setStyleSheet(BIG_BTN % (C_GREEN, "#1e8449"))
        bm.setMinimumHeight(46)
        bm.setToolTip("Εργασίες, ομάδες/θεμέλια, ημερομηνίες έναρξης-λήξης και εξαρτήσεις περνούν αυτόματα")
        bm.clicked.connect(lambda: (setattr(self, "msp", True), self.accept()))
        f.addRow(bm)
        f.addRow(QLabel(f"<span style='color:{T['muted']}'>— ή φτιάξ' το από την αρχή σε 5 βήματα: —</span>"))
        f.addRow(QLabel("<h2>1. Πώς λέγεται το έργο;</h2>"))
        self.ed_name = QLineEdit(p["name"] if p and not p.get("_placeholder") else "")
        self.ed_name.setPlaceholderText("π.χ. BESS Αμύνταιο II – Θεμέλια")
        self.ed_loc = PlaceEdit((p or {}).get("location", ""))
        self.coords = None
        self.ed_loc.picked.connect(lambda la, lo, lab: setattr(self, "coords", (la, lo)))
        self.ed_cli = QLineEdit((p or {}).get("client", ""))
        self.ed_con = QLineEdit((p or {}).get("contractor", ""))
        for e in (self.ed_name, self.ed_loc, self.ed_cli, self.ed_con):
            e.setStyleSheet(big)
        f.addRow("Όνομα έργου *:", self.ed_name)
        f.addRow("Τοποθεσία:", self.ed_loc)
        f.addRow("Κύριος έργου:", self.ed_cli)
        f.addRow("Ανάδοχος:", self.ed_con)
        self.stack.addWidget(w)

        # 2. θεμέλια
        w = QWidget(); f = QFormLayout(w)
        f.addRow(QLabel("<h2>2. Πόσα θεμέλια / ζώνες έχει;</h2>Κάθε θεμέλιο θα έχει τις ίδιες εργασίες."))
        self.sp_n = QSpinBox(); self.sp_n.setRange(1, 500); self.sp_n.setValue(10); self.sp_n.setStyleSheet(big)
        self.ed_pre = QLineEdit("Θ"); self.ed_pre.setStyleSheet(big)
        self.sp_first = QSpinBox(); self.sp_first.setRange(0, 9999); self.sp_first.setValue(1)
        self.lbl_units = QLabel()
        f.addRow("Πόσα:", self.sp_n)
        f.addRow("Όνομα (πρόθεμα):", self.ed_pre)
        f.addRow("Αρίθμηση από:", self.sp_first)
        f.addRow("Θα γίνουν:", self.lbl_units)
        for x in (self.sp_n, self.sp_first):
            x.valueChanged.connect(self._upd)
        self.ed_pre.textChanged.connect(self._upd)
        self.stack.addWidget(w)

        # 3. εργασίες
        w = QWidget(); v = QVBoxLayout(w)
        v.addWidget(QLabel("<h2>3. Ποιες εργασίες γίνονται σε κάθε θεμέλιο;</h2>"
                           "Τσεκάρετε, και σύρετε για να αλλάξει η σειρά εκτέλεσης."))
        self.lst = QListWidget()
        self.lst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.lst.setStyleSheet("QListWidget{font-size:14px;} QListWidget::item{padding:6px;}")
        for x in win.store.library:
            it = QListWidgetItem(f"{x['name']}   ·  βαρ. {x.get('weight', 5)}  ·  {x.get('days', 1)} ημ.")
            it.setData(Qt.ItemDataRole.UserRole, x)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if x["name"] in (
                "ΕΞΥΓΙΑΝΣΗ ΑΔΡΑΝΗ", "ΤΟΠΟΘΕΤΗΣΗ ΞΥΛΟΤΥΠΟΥ", "ΤΟΠΟΘΕΤΗΣΗ ΟΠΛΙΣΜΟΥ",
                "ΤΟΠΟΘΕΤΗΣΗ ΑΓΚΥΡΙΩΝ & ΓΕΙΩΣΕΩΝ", "ΣΚΥΡΟΔΕΤΗΣΗ") else Qt.CheckState.Unchecked)
            self.lst.addItem(it)
        self.lst.itemChanged.connect(self._upd)
        v.addWidget(self.lst)
        v.addWidget(QLabel("<i>Βαρύτητα, διάρκεια και λίστες ελέγχου αλλάζουν αργότερα στη «📚 Βιβλιοθήκη».</i>"))
        self.stack.addWidget(w)

        # 4. πρόγραμμα
        w = QWidget(); f = QFormLayout(w)
        f.addRow(QLabel("<h2>4. Πότε ξεκινάτε;</h2>Με αυτά βγαίνει το πρόγραμμα και η καμπύλη S."))
        self.de = make_date_edit()
        self.de.setStyleSheet(big)
        self.sp_off = QSpinBox(); self.sp_off.setRange(0, 60); self.sp_off.setValue(1); self.sp_off.setSuffix(" ημέρες")
        self.cb_mode = QComboBox(); self.cb_mode.addItems(DAY_MODES); self.cb_mode.setCurrentIndex(1)
        f.addRow("Έναρξη 1ου θεμελίου:", self.de)
        f.addRow("Κάθε επόμενο θεμέλιο ξεκινά μετά από:", self.sp_off)
        f.addRow("Ποιες ημέρες δουλεύετε:", self.cb_mode)
        self.stack.addWidget(w)

        # 5. έτοιμο
        w = QWidget(); v = QVBoxLayout(w)
        self.lbl_sum = QLabel()
        self.lbl_sum.setWordWrap(True)
        v.addWidget(self.lbl_sum)
        v.addStretch()
        self.stack.addWidget(w)

        h = QHBoxLayout()
        self.b_back = QPushButton("◀ Πίσω")
        self.b_back.clicked.connect(lambda: self._go(-1))
        self.b_next = QPushButton("Επόμενο ▶")
        self.b_next.setStyleSheet(BIG_BTN % (C_BLUE, "#1b6fc2"))
        self.b_next.clicked.connect(lambda: self._go(1))
        b = QPushButton("Άκυρο")
        b.clicked.connect(self.reject)
        h.addWidget(b)
        h.addStretch()
        h.addWidget(self.b_back)
        h.addWidget(self.b_next)
        lay.addLayout(h)
        self._upd()
        self._go(0)

    def items(self):
        return [self.lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.lst.count())
                if self.lst.item(i).checkState() == Qt.CheckState.Checked]

    def unit_names(self):
        a = self.sp_first.value()
        return [f"{self.ed_pre.text()}{i}" for i in range(a, a + self.sp_n.value())]

    def _upd(self, *_):
        n = self.unit_names()
        self.lbl_units.setText(f"<b>{n[0]}</b> … <b>{n[-1]}</b>  ({len(n)})" if len(n) > 1 else f"<b>{n[0]}</b>")

    def _go(self, d):
        i = self.stack.currentIndex()
        if d > 0 and i == 0 and not self.ed_name.text().strip():
            QMessageBox.information(self, "Οδηγός", "Γράψτε ένα όνομα για το έργο.")
            return
        if d > 0 and i == 2 and not self.items():
            QMessageBox.information(self, "Οδηγός", "Τσεκάρετε τουλάχιστον μία εργασία.")
            return
        if d > 0 and i == len(self.STEPS) - 1:
            self.accept()
            return
        i = max(0, min(len(self.STEPS) - 1, i + d))
        self.stack.setCurrentIndex(i)
        self.dots.setText("   ".join(
            (f"<b style='color:{C_BLUE};font-size:15px'>● {s}</b>" if k == i else
             f"<span style='color:{'#27ae60' if k < i else T['faint']}'>{'✔' if k < i else '○'} {s}</span>")
            for k, s in enumerate(self.STEPS)))
        self.b_back.setEnabled(i > 0)
        self.b_next.setText("✔ Δημιουργία έργου" if i == len(self.STEPS) - 1 else "Επόμενο ▶")
        if i == len(self.STEPS) - 1:
            it = self.items()
            n = self.unit_names()
            self.lbl_sum.setText(
                f"<h2>5. Έτοιμο!</h2><p style='font-size:14px'>Θα δημιουργηθεί το έργο <b>{self.ed_name.text()}</b> με "
                f"<b>{len(n)}</b> θεμέλια × <b>{len(it)}</b> εργασίες = <b>{len(n) * len(it)}</b> εργασίες, "
                f"με αυτόματο πρόγραμμα από <b>{self.de.date().toString('dd/MM/yyyy')}</b>.</p>"
                "<p style='font-size:14px'>Μετά:<br>• πατάς <b>▶ / ✔</b> στα πλακίδια όταν ξεκινά ή τελειώνει κάτι,<br>"
                "• γράφεις <b>📓 τι έγινε</b> (ποσότητες, συνεργείο),<br>• βγάζεις <b>📄 PDF</b> με ένα κλικ.</p>")

    def build(self, p):
        """Γεμίζει το έργο p."""
        p["name"] = self.ed_name.text().strip()
        p["name"] = " ".join(p["name"].split())
        p["location"] = " ".join(self.ed_loc.text().split())
        if self.coords:
            p["lat"], p["lon"] = f"{self.coords[0]:.4f}", f"{self.coords[1]:.4f}"
        p["client"] = self.ed_cli.text().strip()
        p["contractor"] = self.ed_con.text().strip()
        p["day_mode"] = self.cb_mode.currentIndex()
        p.pop("_placeholder", None)
        mode = p["day_mode"]
        p["units"] = [{"id": new_id(), "name": n} for n in self.unit_names()]
        p["tasks"] = []
        base = next_work(self.de.date().toPyDate(), mode)
        for k, u in enumerate(p["units"]):
            d = base if not k or not self.sp_off.value() else next_work(add_work_days(base, self.sp_off.value() * k + 1, mode), mode)
            prev = None
            for x in self.items():
                t = {"id": new_id(), "unit": u["id"], "name": x["name"], "category": x.get("category", ""),
                     "weight": int(x.get("weight", 5)), "uom": x.get("uom", ""), "qty_total": float(x.get("qty", 0) or 0),
                     "checklist": [{"text": c, "done": False} for c in x.get("checklist", [])]}
                migrate_task(t, p)
                if prev:
                    t["deps"] = [prev["id"]]
                ps = next_work(d, mode)
                pe = add_work_days(ps, int(x.get("days", 1) or 1), mode)
                t["plan_start"], t["plan_end"] = ps.isoformat(), pe.isoformat()
                d = next_work(pe + dt.timedelta(days=1), mode)
                p["tasks"].append(t)
                prev = t
        if p["location"] and not p.get("lat"):
            try:
                r = geocode(p["location"])
                if r:
                    p["lat"], p["lon"] = f"{r[0]:.4f}", f"{r[1]:.4f}"
            except Exception:
                pass


# ── OTA (GitHub Releases) ────────────────────────────────────────────
def ver_key(v):
    import re
    return [int(x) for x in re.findall(r"\d+", v or "0")]


def check_latest_release():
    j = http_json(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest")
    tag = (j.get("tag_name") or "").lstrip("v")
    asset = next((a for a in j.get("assets", []) if a.get("name", "").startswith("SiteLeader_v")
                  and a["name"].endswith(".pyw")), None)
    return {"version": tag, "notes": (j.get("body") or "")[:1500], "page": j.get("html_url", ""),
            "url": asset.get("browser_download_url") if asset else "", "name": asset.get("name") if asset else ""}


def cleanup_old_versions():
    """Μετακινεί παλιότερα SiteLeader_vX.pyw του ίδιου φακέλου στον υποφάκελο «παλιές εκδόσεις»."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        me = os.path.abspath(__file__)
        for f in os.listdir(here):
            if f.startswith("SiteLeader_v") and f.endswith(".pyw") and os.path.join(here, f) != me:
                v = f[len("SiteLeader_v"):-4]
                if ver_key(v) < ver_key(APP_VERSION):
                    dst = os.path.join(here, "παλιές εκδόσεις")
                    os.makedirs(dst, exist_ok=True)
                    shutil.move(os.path.join(here, f), os.path.join(dst, f))
    except Exception:
        pass


# ── Γέφυρα: ο server (άλλο νήμα) εκτελεί αλλαγές στο κύριο νήμα του παραθύρου ──
from PyQt6.QtCore import QObject, pyqtSignal


class GuiBridge(QObject):
    sig = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.sig.connect(self._exec)

    def _exec(self, job):
        fn, write, box, ev = job
        try:
            if write and QApplication.activeModalWidget() is not None:
                raise RuntimeError("Ο υπολογιστής έχει ανοιχτό παράθυρο – θα ξαναδοκιμάσει σε λίγο")
            box["r"] = fn()
        except Exception as ex:
            box["e"] = ex
        finally:
            ev.set()

    def run(self, fn, write=False):
        if threading.current_thread() is threading.main_thread():
            return fn()
        box, ev = {}, threading.Event()
        self.sig.emit((fn, write, box, ev))
        if not ev.wait(30):
            raise RuntimeError("timeout")
        if "e" in box:
            raise box["e"]
        return box["r"]


class Worker(QObject):
    """Τρέχει μια συνάρτηση σε νήμα και επιστρέφει το αποτέλεσμα στο κύριο νήμα."""
    done = pyqtSignal(object, object)

    def start(self, fn, cb):
        self._cb = cb
        self.done.connect(lambda r, e: cb(r, e))

        def run():
            try:
                r = fn()
                self.done.emit(r, None)
            except Exception as ex:
                self.done.emit(None, ex)
        threading.Thread(target=run, daemon=True).start()


def run_bg(parent, fn, cb):
    w = Worker(parent)
    w.start(fn, cb)
    return w


def http_call(url, method="GET", body=None, pin="", device="", timeout=25, ctype="application/json"):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}", "X-PIN": pin or "",
                                          "X-Device": device or "", "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return raw


def norm_url(u):
    u = (u or "").strip().rstrip("/")
    if not u:
        return ""
    if not u.startswith("http"):
        u = "http://" + u
    if u.count(":") < 2:
        u += f":{SERVER_PORT}"
    return u


def discover_servers(timeout=0.6):
    """Ψάχνει SiteLeader servers στο τοπικό δίκτυο (θύρα 8766) + siteleader.local."""
    from concurrent.futures import ThreadPoolExecutor
    found = []
    nets = sorted({ip.rsplit(".", 1)[0] for ip in local_ips() if ip.count(".") == 3 and not ip.startswith("100.")})
    hosts = [f"{n}.{i}" for n in nets for i in range(1, 255)] + ["siteleader.local"]

    def probe(h):
        try:
            if h[0].isdigit():
                s = socket.socket()
                s.settimeout(timeout)
                if s.connect_ex((h, SERVER_PORT)) != 0:
                    s.close()
                    return None
                s.close()
            j = json.loads(http_call(f"http://{h}:{SERVER_PORT}/api/status", timeout=2).decode("utf-8"))
            if j.get("app") == APP_NAME:
                return (f"http://{h}:{SERVER_PORT}", j)
        except Exception:
            return None
        return None

    with ThreadPoolExecutor(64) as ex:
        for r in ex.map(probe, hosts):
            if r and r[0] not in [x[0] for x in found]:
                found.append(r)
    return found


def qr_pixmap(text, size=240):
    try:
        import qrcode
        img = qrcode.make(text)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        pm = QPixmap()
        pm.loadFromData(buf.getvalue(), "PNG")
        return pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
    except Exception:
        return None


class PhoneDialog(QDialog):
    """📱 Σύνδεση κινητού: QR + διευθύνσεις + λήψη εφαρμογής."""

    def __init__(self, parent, urls, pin):
        super().__init__(parent)
        self.setWindowTitle("📱 Σύνδεση κινητού")
        lay = QVBoxLayout(self)
        lay.addWidget(WrapLabel("<h2>📱 Σύνδεση κινητού</h2>"
                                "<b>1.</b> Κατεβάστε την εφαρμογή (QR αριστερά) · <b>2.</b> Στην εφαρμογή «📷 Σκανάρισμα QR» "
                                "→ σκανάρετε το QR δεξιά. Τέλος."))
        h = QHBoxLayout()
        apk = f"https://github.com/{GITHUB_REPO}/releases/latest"
        url = urls[0] if urls else ""
        link = f"siteleader://connect?url={urllib.parse.quote(url)}&pin={urllib.parse.quote(pin or '')}"
        for title, txt in (("1. Εφαρμογή Android", apk), ("2. Σύνδεση με τον server", link)):
            v = QVBoxLayout()
            v.addWidget(QLabel(f"<b>{title}</b>"))
            q = QLabel()
            pm = qr_pixmap(txt)
            if pm:
                q.setPixmap(pm)
            else:
                q.setText("(QR μη διαθέσιμο)")
            q.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.addWidget(q)
            h.addLayout(v)
        lay.addLayout(h)
        tb = QTextBrowser()
        tb.setOpenExternalLinks(True)
        tb.setMaximumHeight(130)
        tb.setHtml("<b>Διευθύνσεις:</b><br>" + "<br>".join(urls or ["—"]) + (f"<br><b>PIN:</b> {pin}" if pin else "")
                   + f"<br><a href='{apk}'>{apk}</a>")
        lay.addWidget(tb)
        b = QPushButton("Κλείσιμο")
        b.clicked.connect(self.accept)
        lay.addWidget(b)


HELP_HTML = f"""
<h2>{APP_NAME} v{APP_VERSION} – Οδηγός χρήσης</h2>
<h3>Η καθημερινή δουλειά (καρτέλα 🏠 Σήμερα)</h3>
<ol style="line-height:160%">
<li><b>Ξεκινάει κάτι;</b> Πάτα <b>▶</b> στο πλακίδιο του θεμελίου, ή «▶ Ξεκινάει κάτι» και τσέκαρε.</li>
<li><b>Τελείωσε κάτι;</b> Πάτα <b>✔ Τέλος → επόμενο</b> στο πλακίδιο: κλείνει η εργασία και ξεκινά η επόμενη.
    Αν έχει λίστα ελέγχου, σου τη δείχνει πρώτα.</li>
<li><b>📓 Γράψε τι έγινε:</b> ποσότητα (m³, kg…), συνεργείο, άτομα, μηχανήματα. Τα προηγούμενα συνεργεία προτείνονται μόνα τους.</li>
<li><b>⛔ Δεν δουλέψαμε:</b> βροχή, παγετός, αργία – η μέρα δεν μετράει.</li>
<li><b>↶ Αναίρεση</b> (Ctrl+Z) / <b>↷ Επανάληψη</b> (Ctrl+Y): κάθε λάθος πάτημα διορθώνεται με ένα κλικ · Επεξεργασία → Ιστορικό αλλαγών για επιστροφή σε προηγούμενο σημείο.</li>
</ol>
<p>Η κίτρινη μπάρα πάνω-πάνω σου λέει πάντα <b>το επόμενο βήμα</b>. Κάθε έναρξη/ολοκλήρωση γράφεται <b>αυτόματα</b> στο ημερολόγιο.</p>
<h3>Νέο έργο</h3>
<p><b>🧙 Νέο έργο</b> → 5 ερωτήσεις (όνομα, πόσα θεμέλια, ποιες εργασίες, πότε ξεκινάτε) → όλα έτοιμα με πρόγραμμα.</p>
<h3>🧩 Ανάλυση εργασίας (καθημερινή δουλειά)</h3>
<p>Οι εργασίες του χρονοδιαγράμματος (π.χ. <b>ΕΚΣΚΑΦΗ</b>) σπάνε σε υπο-εργασίες με επίπεδα, π.χ.
<b>ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α</b>. Στην καρτέλα <b>📋 Εργασίες</b> διαλέξτε εργασία → δεξιά <b>➕ Ανάλυση</b>.
Πολλά μαζί με κόμμα: «ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ». Μετά ▶ / ✔ / % σε κάθε υπο-εργασία (ή σε ολόκληρη ομάδα).
Η πρόοδος της εργασίας βγαίνει αυτόματα από την ανάλυση · 📋 η ίδια ανάλυση περνάει με ένα κλικ και σε άλλες εργασίες.</p>
<p><b>🧩 Ανάλυση έργου</b> (καρτέλα): όλο το έργο σε ένα δέντρο · «➕ Ανάλυση σε πολλές εργασίες» για να μπει η ίδια
ανάλυση παντού · προβολή «Ανάλυση ▸ Εργασία» για να δείτε π.χ. όλη την ΠΥΛΗ 830 · κλικ στους τίτλους = ταξινόμηση,
διπλό κλικ στο διαχωριστικό = αυτόματο πλάτος.</p>
<h3>🗄 Αποθήκευση</h3>
<p>Κάθε αλλαγή σώζεται <b>αμέσως</b> (δεν υπάρχει κουμπί «Αποθήκευση»). Κάθε έργο έχει τη <b>δική του βάση</b>
(<code>projects/&lt;id&gt;.sqlite</code>). Από «Αρχείο → 🗄 Βάση έργου» βγάζετε αντίγραφο ή ανοίγετε βάση από αλλού.</p>
<h3>📅 Χρονοδιάγραμμα MS Project</h3>
<p>Πάτα <b>📅 MS Project</b> ή απλώς <b>σύρε το .mpp</b> μέσα στο παράθυρο. Περνούν αυτόματα: εργασίες, ομάδες → θεμέλια/ζώνες,
ημερομηνίες έναρξης-λήξης, εξαρτήσεις, ημέρες εργασίας (π.χ. Δευ–Σαβ) και η <b>λήξη του χρονοδιαγράμματος</b>.
Βαρύτητα αυτόματα ανάλογα με τη διάρκεια. Όταν αλλάξει το αρχείο (νέα αναθεώρηση), η κίτρινη μπάρα προτείνει
<b>🔄 Ενημέρωση</b>: αλλάζουν μόνο οι ημερομηνίες, η πρόοδος μένει. Δέχεται .mpp, .xml, .mpx, Primavera .xer κ.ά.
(την 1η φορά κατεβαίνει μόνο του ό,τι χρειάζεται).</p>
<p><b>📅 Καρτέλα «Χρονοδιάγραμμα»</b>: προβολή του .mpp σαν MS Project (δέντρο + Gantt, κρίσιμη διαδρομή, εξαρτήσεις,
βασικό). Ctrl + ροδέλα = ζουμ · Shift + ροδέλα = οριζόντια κύλιση · 📄 PDF για εκτύπωση.</p>
<h3>Κινητά & server</h3>
<ul style="line-height:160%">
<li><b>Πλακέτα</b> (Raspberry Pi Zero 2 W / Luckfox Pico): μία εντολή εγκατάστασης – δες το README στο GitHub. Μένει ανοιχτή 24/7.</li>
<li>Ρυθμίσεις → <b>🔗 Σύνδεση σε server</b> → «🔍 Εύρεση αυτόματα». Ο συγχρονισμός γίνεται μόνος του κάθε 30″.</li>
<li>Χωρίς πλακέτα: <b>🖥 Αυτός ο υπολογιστής είναι ο server</b>.</li>
<li><b>📱 Κινητά</b> → QR: κατεβάζεις την εφαρμογή και σκανάρεις τη σύνδεση.</li>
</ul>
<h3>Αναφορές</h3>
<p><b>📄 PDF Report</b> · <b>📅 Εβδομαδιαία</b> · <b>📊 Excel</b> – με ένα κλικ.</p>
<h3>Τύπος προόδου</h3>
<p>Συνολική πρόοδος = Σ(βαρύτητα × πρόοδος) ÷ Σ(βαρύτητα). SPI = πραγματική ÷ προγραμματισμένη (κάτω από 1 = καθυστέρηση).</p>
<p>🔄 Οι ενημερώσεις έρχονται αυτόματα από το GitHub (Βοήθεια → Έλεγχος για ενημερώσεις).</p>
<hr><p>{CREDIT}<br>{TEAM}</p>
"""


# ════════════════════════════════════════════════════════════════════
#  11. ΚΥΡΙΟ ΠΑΡΑΘΥΡΟ
# ════════════════════════════════════════════════════════════════════
COLS = ["#", "Θεμέλιο", "Εργασία", "Βαρ.", "Ποσότητα", "Έναρξη", "Λήξη", "Ημέρες", "Προγρ.", "Πρόοδος",
        "Συμβολή", "Κατάσταση", "✓", "📷", "Πρόγραμμα", "Πρόβλεψη"]


class Canvas(FigureCanvas):
    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        try:
            self.figure.tight_layout()
        except Exception:
            pass
        self.draw_idle()


class ChartBox(QFrame):
    def __init__(self, draw, w=5, h=3.6, min_h=330):
        super().__init__()
        self.draw = draw
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.fig = Figure(figsize=(w, h), dpi=100)
        self.canvas = Canvas(self.fig)
        self.canvas.setMinimumSize(120, 120)
        self.setMinimumHeight(min_h)
        self.setMinimumWidth(380)
        l = QVBoxLayout(self); l.setContentsMargins(2, 2, 2, 2); l.addWidget(self.canvas)

    def refresh(self, c, tasks):
        try:
            self.draw(self.fig, c, tasks)
            theme_fig(self.fig)
        except Exception as ex:
            self.fig.clear()
            self.fig.text(0.5, 0.5, f"Σφάλμα διαγράμματος:\n{ex}", ha="center")
        self.canvas.draw_idle()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.me = me_str(self.cfg)
        self.store = Store(self.cfg["data_dir"])
        self.readonly = bool(self.cfg.get("readonly"))
        self.ro_reason = "ρύθμιση χρήστη" if self.readonly else ""
        if not self.readonly:
            lk = read_lock(self.cfg["data_dir"])
            if lk and lk.get("who") != self.me and time.time() - float(lk.get("beat", 0)) < 180:
                self.readonly = True
                self.ro_reason = f"ανοιχτό για επεξεργασία από {lk.get('who')}"
        if not self.readonly:
            write_lock(self.cfg["data_dir"], self.me)
        self.edit_widgets = []
        self.calc = None
        self.row_tasks = []
        self.undo_stack = []                 # [(κατάσταση json, ώρα)] – ↶ αναίρεση
        self.redo_stack = []                 # ↷ επανάληψη
        self.update_info = None
        self.cur_pid = None
        store_templates(self.store)
        self._last_state = json.dumps(self.store.data, sort_keys=True, default=str)
        cleanup_old_versions()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} – Πρόοδος εργασιών εργοταξίου" +
                            ("   [ΜΟΝΟ ΑΝΑΓΝΩΣΗ]" if self.readonly else ""))
        self.resize(1360, 860)
        self.setAcceptDrops(True)
        self._build_ui()
        last = self.store.data.get("last_project")
        idx = next((i for i, p in enumerate(self.store.projects) if p["id"] == last), 0)
        self._fill_projects(idx)
        self._build_add_menu()
        self._fill_library()
        self._apply_ro()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(20000)
        if self.readonly and "από" in self.ro_reason:
            QTimer.singleShot(300, lambda: QMessageBox.information(
                self, "Μόνο ανάγνωση", f"Τα δεδομένα είναι {self.ro_reason}.\n\n"
                "Ανοίξατε σε λειτουργία ΜΟΝΟ ΑΝΑΓΝΩΣΗΣ – η οθόνη ανανεώνεται αυτόματα με τις αλλαγές."))
        self._sync_setup()
        QTimer.singleShot(2500, lambda: self.weather_fetch(True))
        self.wx_timer = QTimer(self)
        self.wx_timer.timeout.connect(lambda: self.weather_fetch(True))
        self.wx_timer.start(3 * 3600 * 1000)
        if self.cfg.get("auto_update", True) and time.time() - float(self.cfg.get("last_update_check", 0)) > 6 * 3600:
            QTimer.singleShot(4000, self.check_updates)
        if self.store.data.get("first_run", True) and not self.readonly:
            self.store.data["first_run"] = False
            self._save()
            if self.project.get("_placeholder") and not self.project["tasks"]:
                QTimer.singleShot(500, self.new_project)

    # ── UI
    def _act(self, menu_or_tb, txt, fn, edit=False):
        a = QAction(txt, self)
        a.triggered.connect(fn)
        menu_or_tb.addAction(a)
        if edit:
            self.edit_widgets.append(a)
        return a

    def _btn(self, layout, txt, fn, tip="", edit=True, style=""):
        b = QPushButton(txt)
        b.setToolTip(tip)
        b.clicked.connect(fn)
        b.setStyleSheet(style)
        layout.addWidget(b)
        if edit:
            self.edit_widgets.append(b)
        return b

    def _build_ui(self):
        tb = self.tb_main = QToolBar("Κύρια"); tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(tb)
        self._act(tb, "🧙 Νέο έργο", self.new_project, True)
        self._act(tb, "⚙ Στοιχεία έργου", self.edit_project, True)
        tb.addSeparator()
        self._act(tb, "📓 Γράψε τι έγινε", lambda: self.log_add(), True)
        a = self.a_undo = self._act(tb, "↶ Αναίρεση", lambda: self.undo(), True)
        a.setShortcuts([QKeySequence.StandardKey.Undo])
        a.setToolTip("Ακύρωση της τελευταίας ενέργειας (Ctrl+Z)")
        a = self.a_redo = self._act(tb, "↷ Επανάληψη", self.redo, True)
        a.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        a.setToolTip("Επανάληψη ό,τι αναιρέθηκε (Ctrl+Y)")
        tb.addSeparator()
        for txt_, builder in (("📤 Εξαγωγή ▾", self._menu_export), ("📥 Εισαγωγή ▾", self._menu_import)):
            bt = QToolButton()
            bt.setText(txt_)
            bt.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            mm = QMenu(bt)
            builder(mm)
            bt.setMenu(mm)
            bt.setStyleSheet("QToolButton::menu-indicator{image:none;}")
            tb.addWidget(bt)
            if txt_.startswith("📥"):
                self.edit_widgets.append(bt)
        tb.addSeparator()
        self._act(tb, "📱 Κινητά", self.phone_dialog)
        a = self._act(tb, "🔄 Συγχρονισμός", self.sync_all)
        a.setToolTip("Γίνεται και μόνο του (κάθε 20″, όταν γυρίζεις στο παράθυρο και σε κάθε αλλαγή):\n"
                     "αποθήκευση · server/κινητά · αλλαγές από άλλο PC · καιρός · ημερολόγιο → εργασίες · χρονοδιάγραμμα")
        a.setShortcut(QKeySequence("F5"))
        self._act(tb, "❓ Βοήθεια", self.show_help)
        tb.addSeparator()
        self.act_update = self._act(tb, "🆕 Ενημέρωση", self.do_update)
        self.act_update.setVisible(False)

        mb = self.menuBar()
        m = mb.addMenu("Αρχείο")
        self._act(m, "🧙 Νέο έργο (οδηγός)", self.new_project, True)
        self._act(m, "Νέο κενό έργο (χωρίς οδηγό)", self.new_project_blank, True)
        self._act(m, "Στοιχεία έργου", self.edit_project, True)
        self._act(m, "Διπλότυπο έργου", self.duplicate_project, True)
        self._act(m, "Διαγραφή έργου", self.delete_project, True)
        m.addSeparator()
        self._act(m, "📂 Φάκελος με τις βάσεις των έργων", lambda: self.open_file(self.store.pdir))
        m.addSeparator()
        self._act(m, "Ρυθμίσεις (φάκελος / μόνο ανάγνωση)…", self.settings)
        self._act(m, "Άνοιγμα φακέλου δεδομένων", lambda: self.open_file(self.store.dir))
        m.addSeparator()
        self._act(m, "Έξοδος", self.close)
        self._menu_export(mb.addMenu("Εξαγωγή"))
        self._menu_import(mb.addMenu("Εισαγωγή"))
        self.m_view = mb.addMenu("Προβολή")          # γεμίζει στο τέλος (χρειάζεται τις καρτέλες)
        me = mb.addMenu("Επεξεργασία")
        self.m_undo = QAction("↶ Αναίρεση\tCtrl+Z", self); self.m_undo.triggered.connect(lambda: self.undo())
        self.m_redo = QAction("↷ Επανάληψη\tCtrl+Y", self); self.m_redo.triggered.connect(self.redo)
        me.addAction(self.m_undo); me.addAction(self.m_redo)
        self.edit_widgets += [self.m_undo, self.m_redo]
        me.addSeparator()
        self.m_hist = me.addMenu("🕘 Ιστορικό αλλαγών (επιστροφή σε προηγούμενο σημείο)")
        self.m_hist.aboutToShow.connect(self._fill_history)
        mh = mb.addMenu("Βοήθεια")
        self._act(mh, "Οδηγός χρήσης", self.show_help)
        self._act(mh, "🔄 Έλεγχος για ενημερώσεις", lambda: self.check_updates(True))
        self._act(mh, "📱 Σύνδεση κινητού", self.phone_dialog)
        self._act(mh, "Σχετικά", self.show_about)

        cw = QWidget(); self.setCentralWidget(cw)
        v = QVBoxLayout(cw)
        hp = QHBoxLayout()
        l = QLabel("Έργο:"); l.setStyleSheet(f"font-weight:bold;font-size:14px;color:{T['text']};")
        self.cb_proj = QComboBox(); self.cb_proj.setMinimumWidth(300); self.cb_proj.setMaximumWidth(520)
        self.cb_proj.setStyleSheet("font-size:14px;")
        self.cb_proj.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cb_proj.setMinimumContentsLength(22)
        self.cb_proj.currentIndexChanged.connect(self._project_changed)
        l2 = QLabel("Θεμέλιο / ζώνη:"); l2.setStyleSheet(f"font-weight:bold;color:{T['text']};")
        self.cb_unit = QComboBox(); self.cb_unit.setMinimumWidth(180)
        self.cb_unit.currentIndexChanged.connect(lambda *_: self.refresh())
        self.cb_proj.view().setMinimumWidth(700)
        self.cb_proj.currentTextChanged.connect(lambda *_: self._fit_proj_combo())
        hp.addWidget(l); hp.addWidget(self.cb_proj, 0); hp.addSpacing(16); hp.addWidget(l2); hp.addWidget(self.cb_unit)
        hp.addSpacing(14)
        self.lbl_info = ElideLabel(); self.lbl_info.setStyleSheet(f"color:{T['muted']};")
        hp.addWidget(self.lbl_info, 1)
        v.addLayout(hp)

        self.tabs = QTabWidget()
        v.addWidget(self.tabs, 1)
        self.tabs.currentChanged.connect(lambda *_: self._refresh_tab())

        # ── Tab Σήμερα
        self.today = TodayPanel(self)
        self.tab_today = self.today
        self.tabs.addTab(self.today, "🏠 Σήμερα")

        # ── Tab εργασίες
        w1 = QWidget(); l1 = QVBoxLayout(w1)
        hb = QHBoxLayout()
        self.btn_add = QToolButton(); self.btn_add.setText("➕ Προσθήκη εργασίας ▾")
        self.btn_add.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.btn_add.setStyleSheet("QToolButton{padding:7px 14px;font-weight:bold;background:#2e86de;color:white;border:none;"
                                   "border-radius:4px;} QToolButton::menu-indicator{image:none;}")
        hb.addWidget(self.btn_add); self.edit_widgets.append(self.btn_add)
        self._btn(hb, "✏️ Επεξεργασία", self.edit_task, "Ή διπλό κλικ στη γραμμή", edit=False)
        self._btn(hb, "▶ Έναρξη σήμερα", self.start_today)
        self._btn(hb, "✔ Ολοκλήρωση σήμερα", self.finish_today)
        self._btn(hb, "📓 Εγγραφή ημέρας", self.log_add_selected, "Νέα εγγραφή ημερολογίου για την επιλεγμένη εργασία")
        self._btn(hb, "📋 Αντιγραφή", self.copy_task, "Αντίγραφο ολόκληρης της εργασίας (με ανάλυση & checklist) με νέο όνομα")
        self._btn(hb, "↺ Επαναφορά", self.reset_task, "Σβήνει έναρξη/λήξη/πρόοδο")
        self._btn(hb, "▲", lambda: self.move_task(-1))
        self._btn(hb, "▼", lambda: self.move_task(1))
        self._btn(hb, "🔢 Σειρά", self.order_tasks, "Σειρά εργασιών του θεμελίου (π.χ. Τοπογράφος → Εκσκαφή → Εξυγίανση…) "
                  "με σύνδεση στη σειρά. Ή σύρετε μια εργασία με το ποντίκι μέσα στον πίνακα.")
        self._btn(hb, "🗑 Διαγραφή", self.delete_task)
        hb.addStretch()
        self.btn_gantt = self._btn(hb, "📊 Gantt", self.toggle_gantt, "Διάγραμμα Gantt δίπλα στις εργασίες: σύρετε μια μπάρα "
                                   "για νέα έναρξη, την άκρη της για νέα διάρκεια · Ctrl+ροδέλα: ζουμ", edit=False)
        self.btn_gantt.setCheckable(True)
        self.btn_gantt.setChecked(bool(load_config().get("gantt_on", False)))
        self._btn(hb, "⊞", lambda: self._tasks_expand(True), "Άνοιγμα όλης της ανάλυσης (όλα τα επίπεδα)", edit=False)
        self._btn(hb, "⊟", lambda: self._tasks_expand(False), "Κλείσιμο της ανάλυσης", edit=False)
        l1.addLayout(hb)
        # 🧩 Πίνακας εργασιών σε μορφή δέντρου: ▸ ανοίγει την ανάλυση της εργασίας σε επίπεδα (όπως στην αναφορά PDF)
        self.table = TaskTree(self)
        self.table.setColumnCount(len(COLS))
        self.table.setHeaderLabels(COLS)
        self.table.setTreePosition(2)
        self.table.setRootIsDecorated(True)
        self.table.setIndentation(18)
        self.table.setUniformRowHeights(False)
        self.table.setExpandsOnDoubleClick(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self._exp = set()
        self.table.itemExpanded.connect(self._task_item_exp)
        self.table.itemCollapsed.connect(self._task_item_exp)
        hh = self.table.header()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        hh.setStretchLastSection(False)
        hh.setMinimumSectionSize(30)
        self.table.setColumnWidth(9, 130)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setWordWrap(False)
        hh.sectionHandleDoubleClicked.connect(self.table.resizeColumnToContents)
        hh.setSectionsClickable(True)
        hh.setSortIndicatorShown(True)
        hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        hh.sectionClicked.connect(lambda c: QTimer.singleShot(0, lambda: self._sort_cycle(c)))
        self.table._sort = None
        hh.setToolTip("Διπλό κλικ στο διαχωριστικό: αυτόματο πλάτος · δεξί κλικ: εμφάνιση/απόκρυψη στηλών")
        hh.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hh.customContextMenuRequested.connect(self._cols_menu)
        self._cols_fit_key = None
        self._tbl_hook = _ResizeHook(self.table, self._fit_task_cols)
        self.table.itemDoubleClicked.connect(self._task_dbl)
        self.table.itemChanged.connect(self._task_item_edited)
        self.table.setItemDelegate(_TreeDelegate(self.table))
        self.table.itemDelegate().closeEditor.connect(lambda *_: QTimer.singleShot(0, self._task_edit_closed))
        self._editing = None
        from PyQt6.QtWidgets import QSplitter
        self.parts = PartsPanel(self)
        sp1 = self.sp_tasks = QSplitter(Qt.Orientation.Horizontal)
        sp1.setChildrenCollapsible(False)
        self.sp_gantt = QSplitter(Qt.Orientation.Horizontal)
        self.sp_gantt.setChildrenCollapsible(False)
        self.sp_gantt.addWidget(self.table)
        self.gantt = GanttPane(self)
        self.sp_gantt.addWidget(self.gantt)
        self.gantt.setVisible(bool(load_config().get("gantt_on", False)))
        sp1.addWidget(self.sp_gantt)
        sp1.addWidget(self.parts)
        sp1.setStretchFactor(0, 3)
        sp1.setStretchFactor(1, 1)
        sp1.setSizes([1100, 440])
        self.table.itemSelectionChanged.connect(lambda: self.parts.show_task(self.selected_task(quiet=True)))
        l1.addWidget(sp1, 1)
        sm = QFrame(); sm.setStyleSheet(f"QFrame{{background:{T['surface']};border:1px solid {T['border']};border-radius:10px;}} QLabel{{color:{T['text']};}}")
        hs = QHBoxLayout(sm)
        t = QLabel("Συνολική\nπρόοδος"); t.setStyleSheet(f"border:none;color:{T['muted']};")
        self.lbl_pct = QLabel("0%"); self.lbl_pct.setStyleSheet(f"font-size:30px;font-weight:bold;color:{T['primary']};border:none;")
        self.pb_total = QProgressBar(); self.pb_total.setRange(0, 1000); self.pb_total.setTextVisible(False)
        self.pb_total.setFixedHeight(22)
        self.pb_total.setStyleSheet(f"QProgressBar{{border:none;border-radius:6px;background:{T['track']};}}"
                                    "QProgressBar::chunk{background:#27ae60;border-radius:4px;}")
        self.lbl_stats = QLabel(); self.lbl_stats.setStyleSheet(f"border:none;color:{T['text']};")
        self.lbl_sched = QLabel(); self.lbl_sched.setStyleSheet(f"border:none;font-weight:bold;color:{T['text']};")
        vv = QVBoxLayout(); vv.addWidget(self.pb_total); vv.addWidget(self.lbl_stats); vv.addWidget(self.lbl_sched)
        hs.addWidget(t); hs.addWidget(self.lbl_pct); hs.addLayout(vv, 1)
        l1.addWidget(sm)
        self.tab_tasks = w1
        self.tabs.addTab(w1, "📋 Εργασίες")
        self.bd = BreakdownView(self, compact=False)
        self.tab_bd = self.bd
        self.tabs.addTab(self.bd, "🧩 Ανάλυση έργου")

        # ── Tab θεμέλια
        w2 = QWidget(); l2 = QVBoxLayout(w2)
        hb = QHBoxLayout()
        self._btn(hb, "🧱 Νέα θεμέλια (μαζικά)", self.units_add,
                  style="QPushButton{padding:7px 14px;font-weight:bold;background:#2e86de;color:white;border:none;border-radius:7px;} QPushButton:hover{background:#1b6fc2;} QPushButton:disabled{background:#7f8c8d;}")
        self._btn(hb, "➕ Εργασίες σε θεμέλια", lambda: self.multi_add())
        self._btn(hb, "✏️ Μετονομασία", self.unit_rename)
        self._btn(hb, "📋 Αντιγραφή θεμελίου", self.unit_clone, "Νέο θεμέλιο με τις ίδιες εργασίες (χωρίς πρόοδο)")
        self._btn(hb, "🗑 Διαγραφή θεμελίου", self.unit_delete)
        hb.addStretch()
        l2.addLayout(hb)
        l2.addWidget(QLabel("Κάθε κελί = μία εργασία ενός θεμελίου (% προόδου). Διπλό κλικ για επεξεργασία. "
                            "🟩 ολοκληρώθηκε · 🟧 σε εξέλιξη · ⬜ δεν ξεκίνησε"))
        self.mtx = QTableWidget()
        self.mtx.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.mtx.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.mtx.cellDoubleClicked.connect(self._mtx_dbl)
        table_excel(self.mtx, rebuild=lambda: self.refresh_matrix(), stretch=False)
        l2.addWidget(self.mtx, 1)
        self.tab_units = w2
        self.tabs.addTab(w2, "🧱 Θεμέλια")

        # ── Tab ημερολόγιο
        w3 = QWidget(); l3 = QVBoxLayout(w3)
        hb = QHBoxLayout()
        self._btn(hb, "📓 Νέα εγγραφή", self.log_add,
                  style="QPushButton{padding:7px 14px;font-weight:bold;background:#2e86de;color:white;border:none;border-radius:7px;} QPushButton:hover{background:#1b6fc2;} QPushButton:disabled{background:#7f8c8d;}")
        self._btn(hb, "✏️ Επεξεργασία", self.log_edit)
        b_ = self._btn(hb, "📋 Αντιγραφή", self.log_copy, "Αντίγραφο της επιλεγμένης εγγραφής (ίδια εργασία, προσωπικό, "
                       "μηχανήματα) – αλλάζετε ό,τι θέλετε και αποθηκεύετε (Ctrl+D)")
        self._btn(hb, "🗑 Διαγραφή", self.log_delete)
        hb.addSpacing(20)
        hb.addWidget(QLabel("Από:")); self.log_d1 = make_date_edit(dt.date.today() - dt.timedelta(days=30))
        hb.addWidget(self.log_d1)
        hb.addWidget(QLabel("Έως:")); self.log_d2 = make_date_edit(dt.date.today()); hb.addWidget(self.log_d2)
        self.log_d1.dateChanged.connect(lambda *_: self.refresh_log())
        self.log_d2.dateChanged.connect(lambda *_: self.refresh_log())
        b = QPushButton("Όλες"); b.clicked.connect(self._log_all); hb.addWidget(b)
        hb.addSpacing(12)
        self.ck_log_nw = QCheckBox("⛔ Μη εργάσιμες ημέρες")
        self.ck_log_nw.setToolTip("Δείχνει μέσα στο ημερολόγιο τις διακοπές («Δεν δουλέψαμε»), τις αργίες του "
                                  "χρονοδιαγράμματος και τα ρεπό (Κυριακές) – πάντα ενημερωμένα αυτόματα.\n"
                                  "Δεξί κλικ σε μια μέρα: δήλωση / αλλαγή / αφαίρεση διακοπής.")
        self.ck_log_nw.setChecked(bool(load_config().get("log_nonwork", True)))
        self.ck_log_nw.toggled.connect(self._log_nw_toggled)
        hb.addWidget(self.ck_log_nw)
        hb.addStretch()
        l3.addLayout(hb)
        self.log_tbl = QTableWidget(0, 12)
        self.log_tbl.setHorizontalHeaderLabels(["Ημερομηνία", "Θεμέλιο", "Εργασία", "Ποσότητα", "%", "👷 Προσωπικό",
                                                "Άτομα", "Ώρες", "Ανθρ.ώρες", "Μηχανήματα", "Καιρός", "Σημειώσεις"])
        self.log_tbl.verticalHeader().setVisible(False)
        self.log_tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.log_tbl.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked |
                                     QAbstractItemView.EditTrigger.EditKeyPressed |
                                     QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.log_tbl.setAlternatingRowColors(True)
        table_excel(self.log_tbl, rebuild=lambda: self.refresh_log(), stretch=True)
        self.log_tbl.doubleClicked.connect(self._log_dbl)
        from PyQt6.QtGui import QShortcut
        QShortcut(QKeySequence("Ctrl+D"), self.log_tbl, activated=self.log_copy)
        self.log_tbl.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.log_tbl.customContextMenuRequested.connect(self._log_menu)
        self.log_tbl.itemChanged.connect(self._log_cell_edited)
        l3.addWidget(self.log_tbl, 1)
        self.lbl_log = QLabel(); l3.addWidget(self.lbl_log)
        self.tab_log = w3
        self.tabs.addTab(w3, "📓 Ημερολόγιο")

        # ── Tab 👷 προσωπικό ανά εργολάβο / ειδικότητα
        w7 = QWidget(); l7 = QVBoxLayout(w7)
        hb = QHBoxLayout()
        self._btn(hb, "👷 Εργολάβοι && ειδικότητες…", self.subs_dialog)
        hb.addSpacing(16)
        hb.addWidget(QLabel("Από:")); self.crew_d1 = make_date_edit(dt.date.today() - dt.timedelta(days=30))
        hb.addWidget(self.crew_d1)
        hb.addWidget(QLabel("Έως:")); self.crew_d2 = make_date_edit(dt.date.today()); hb.addWidget(self.crew_d2)
        b = QPushButton("Όλες"); b.clicked.connect(self._crew_all); hb.addWidget(b)
        hb.addSpacing(16)
        hb.addWidget(QLabel("Ομαδοποίηση:"))
        self.cb_crew_mode = QComboBox()
        self.cb_crew_mode.addItems(["Εργολάβος ▸ Ειδικότητα", "Ειδικότητα ▸ Εργολάβος", "Ημέρα ▸ Εργολάβος",
                                    "Εργασία ▸ Εργολάβος"])
        hb.addWidget(self.cb_crew_mode)
        hb.addStretch()
        l7.addLayout(hb)
        for w_ in (self.crew_d1, self.crew_d2):
            w_.dateChanged.connect(lambda *_: self.refresh_crew())
        self.cb_crew_mode.currentIndexChanged.connect(lambda *_: self.refresh_crew())
        self.crew_tree = QTreeWidget()
        self.crew_tree.setColumnCount(7)
        self.crew_tree.setHeaderLabels(["👷 Προσωπικό", "Ημέρες", "Ανθρωποημέρες", "Ανθρωποώρες", "Μ.Ο. άτομα / ημέρα",
                                        "Από", "Έως"])
        self.crew_tree.setAlternatingRowColors(True)
        tree_excel(self.crew_tree, rebuild=lambda: self.refresh_crew(), stretch=False)
        l7.addWidget(self.crew_tree, 1)
        self.lbl_crew = QLabel(); l7.addWidget(self.lbl_crew)
        self.tab_crew = w7
        self.tabs.addTab(w7, "👷 Προσωπικό")

        # ── Tab διαγράμματα
        sa = QScrollArea(); sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        w4 = QWidget(); g = QGridLayout(w4)
        self.charts = {
            "donut": ChartBox(draw_progress_donut), "status": ChartBox(draw_status_pie),
            "weight": ChartBox(draw_weight_pie), "scurve": ChartBox(draw_scurve, 8, 3.6),
            "days": ChartBox(draw_days_bar), "gantt": ChartBox(draw_gantt, 10, 4.5, 420),
            "units": ChartBox(draw_units_bar, 5, 4.5, 420)}
        g.addWidget(self.charts["donut"], 0, 0); g.addWidget(self.charts["status"], 0, 1)
        g.addWidget(self.charts["weight"], 0, 2)
        g.addWidget(self.charts["scurve"], 1, 0, 1, 2); g.addWidget(self.charts["days"], 1, 2)
        g.addWidget(self.charts["gantt"], 2, 0, 1, 2); g.addWidget(self.charts["units"], 2, 2)
        sa.setWidget(w4)
        self.tab_charts = sa
        self.tabs.addTab(sa, "📊 Διαγράμματα")

        # ── Tab καιρός
        w5 = QWidget(); l5 = QVBoxLayout(w5)
        hb = QHBoxLayout()
        self._btn(hb, "🌦 Ενημέρωση καιρού (όλο το έργο)", lambda: self.weather_fetch(False),
                  "Αναδρομικά από την πρώτη ημέρα του έργου έως σήμερα – γίνεται και αυτόματα",
                  style="QPushButton{padding:7px 14px;font-weight:bold;background:#2e86de;color:white;border:none;border-radius:7px;} QPushButton:hover{background:#1b6fc2;} QPushButton:disabled{background:#7f8c8d;}")
        self._btn(hb, "💡 Πρόταση ημερών διακοπής", self.stop_suggest)
        self._btn(hb, "➕ Ημέρα διακοπής", self.stop_add)
        self._btn(hb, "🗑 Αφαίρεση διακοπής", self.stop_remove)
        hb.addStretch()
        l5.addLayout(hb)
        l5.addWidget(QLabel("🌦 Ο καιρός κατεβαίνει <b>αυτόματα</b> για όλη την περίοδο του έργου (και αναδρομικά). "
                            "Τσεκάρετε «Διακοπή» για ημέρες που ΔΕΝ δουλέψατε – δεν μετράνε στις ημέρες εργασιών."))
        self.w_tbl = QTableWidget(0, 8)
        self.w_tbl.setHorizontalHeaderLabels(["Ημερομηνία", "Ημέρα", "Καιρός", "Max °C", "Min °C", "Βροχή mm",
                                              "Διακοπή", "Αιτία"])
        self.w_tbl.verticalHeader().setVisible(False)
        table_excel(self.w_tbl, rebuild=lambda: self.refresh_weather(), stretch=True)
        self.w_tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.w_tbl.itemChanged.connect(self._w_changed)
        l5.addWidget(self.w_tbl, 1)
        self.tab_weather = w5
        self.tabs.addTab(w5, "🌦 Καιρός && Διακοπές")

        # ── Tab βιβλιοθήκη
        w6 = QWidget(); l6 = QVBoxLayout(w6)
        l6.addWidget(QLabel("Αυτές οι εργασίες εμφανίζονται στο μενού «➕ Προσθήκη εργασίας». Διπλό κλικ για αλλαγή "
                            "(βαρύτητα, μονάδα, ποσότητα ανά θεμέλιο, διάρκεια, λίστα ελέγχου)."))
        hl = QHBoxLayout()
        self._btn(hl, "➕ Νέα εργασία μενού", self.lib_add)
        self._btn(hl, "✏️ Επεξεργασία", self.lib_edit)
        self._btn(hl, "🗑 Διαγραφή", self.lib_delete)
        self._btn(hl, "▲", lambda: self.lib_move(-1))
        self._btn(hl, "▼", lambda: self.lib_move(1))
        self._btn(hl, "↺ Προεπιλογές", self.lib_reset)
        hl.addStretch()
        l6.addLayout(hl)
        self.lib_table = QTreeWidget()
        self.lib_table.setColumnCount(7)
        self.lib_table.setHeaderLabels(["Εργασία", "Κατηγορία", "Βαρύτητα", "Μονάδα", "Ποσ./θεμέλιο",
                                        "Διάρκεια", "Λίστα ελέγχου"])
        self.lib_table.setRootIsDecorated(False)
        self.lib_table.setAlternatingRowColors(True)
        self.lib_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.lib_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.lib_table.itemDoubleClicked.connect(lambda *_: self.lib_edit())
        tree_excel(self.lib_table, rebuild=lambda: self._fill_library(), stretch=True)
        l6.addWidget(self.lib_table, 3)
        gt = QGroupBox("📋 Πρότυπα σειράς εργασιών (ολόκληρη η σειρά ενός θεμελίου με συνδέσεις και 🧪 ελέγχους)")
        lt = QVBoxLayout(gt)
        ht = QHBoxLayout()
        self._btn(ht, "📋 Εφαρμογή σε θεμέλια…", lambda: self.template_apply(self._tpl_sel()))
        self._btn(ht, "➕ Νέο πρότυπο", self.template_new)
        self._btn(ht, "✏️ Επεξεργασία", self.template_edit)
        self._btn(ht, "⧉ Αντίγραφο", self.template_copy)
        self._btn(ht, "🗑 Διαγραφή", self.template_delete)
        ht.addStretch()
        lt.addLayout(ht)
        self.tpl_list = QListWidget()
        self.tpl_list.setProperty("sl_nowrap", False)
        self.tpl_list.itemDoubleClicked.connect(lambda *_: self.template_edit())
        lt.addWidget(self.tpl_list)
        l6.addWidget(gt, 2)
        self.tabs.addTab(w6, "📚 Βιβλιοθήκη εργασιών")
        self.viewer = MspViewer(self)
        self.tab_msp = self.viewer
        self.tabs.addTab(self.viewer, "📅 Χρονοδιάγραμμα")
        # προς το παρόν κρυφές (ο κώδικας μένει): «Ανάλυση έργου» και «Θεμέλια» – η ανάλυση και οι ομάδες
        # θεμελίων φαίνονται ήδη μέσα στον πίνακα Εργασίες. Επαναφορά: "show_all_tabs": true στο config.
        self._tab_ids = {"today": self.tab_today, "tasks": self.tab_tasks, "bd": self.bd, "units": self.tab_units,
                         "log": self.tab_log, "crew": self.tab_crew, "charts": self.tab_charts,
                         "weather": self.tab_weather, "library": w6, "schedule": self.viewer}
        # σειρά καρτελών: Σήμερα · Χρονοδιάγραμμα · Ημερολόγιο · Καιρός · Προσωπικό · Εργασίες (· Ανάλυση · Θεμέλια)
        #                 · Διαγράμματα · Βιβλιοθήκη
        for pos, k_ in enumerate(("today", "schedule", "log", "weather", "crew", "tasks", "bd", "units", "charts",
                                  "library")):
            self.tabs.tabBar().moveTab(self.tabs.indexOf(self._tab_ids[k_]), pos)
        self.tabs.setCurrentWidget(self.tab_today)
        cfgv = load_config()
        hidden = cfgv.get("tabs_hidden", [] if cfgv.get("show_all_tabs") else ["bd", "units"])
        for k_, w_ in self._tab_ids.items():
            self.tabs.setTabVisible(self.tabs.indexOf(w_), k_ not in hidden)
        if hasattr(self, "m_view"):
            self._build_view_menu(self.m_view)

        self.setStatusBar(QStatusBar())
        self.btn_sync = QPushButton("📴 Χωρίς server")
        self.btn_sync.setFlat(True)
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.setToolTip("Συγχρονισμός με server / κινητά – πατήστε για ρυθμίσεις")
        self.btn_sync.clicked.connect(self.settings)
        self.statusBar().addPermanentWidget(self.btn_sync)
        self.lbl_saved = QLabel()
        self.lbl_saved.setStyleSheet(f"color:{T['muted']};")
        self.statusBar().addPermanentWidget(self.lbl_saved)
        self.lbl_mode = QLabel()
        self.statusBar().addPermanentWidget(self.lbl_mode)
        self._autosave = QTimer(self)
        self._autosave.timeout.connect(self._autosave_tick)
        self._autosave.start(15000)
        cr = QLabel(f"{CREDIT} · {TEAM}"); cr.setStyleSheet(f"color:{T['faint']};")
        self.statusBar().addPermanentWidget(cr)

    def _apply_ro(self):
        for w in self.edit_widgets:
            w.setEnabled(not self.readonly)
        self.w_tbl.setEnabled(True)
        self._undo_ui()
        if self.readonly:
            self.lbl_mode.setText(f"🔒 ΜΟΝΟ ΑΝΑΓΝΩΣΗ ({self.ro_reason})")
            self.lbl_mode.setStyleSheet("color:#c0392b;font-weight:bold;")
        else:
            self.lbl_mode.setText(f"✏️ Επεξεργασία · {self.me} · {self.store.dir}")
            self.lbl_mode.setStyleSheet("color:#27ae60;")

    def _ro(self):
        if self.readonly:
            QMessageBox.information(self, "Μόνο ανάγνωση", "Η εφαρμογή είναι σε λειτουργία μόνο ανάγνωσης.")
            return True
        return False

    def _tick(self):
        """🔄 Αυτόματος συγχρονισμός κάθε 20″."""
        if self.readonly:
            if self.store.changed_on_disk():
                self.reload(silent=True)
            return
        write_lock(self.store.dir, self.me)
        self._auto_pull()
        today = dt.date.today()
        if getattr(self, "_tick_day", today) != today:      # άλλαξε η μέρα: «σήμερα», πρόβλεψη, Gantt
            self._save()
            self.refresh()
        self._tick_day = today

    def _auto_pull(self):
        """Αλλαγές από άλλο PC / φάκελο δικτύου → φόρτωση μόνες τους (αν δεν γράφεις κάτι εκείνη τη στιγμή)."""
        if QApplication.activeModalWidget() is not None or getattr(self, "_editing", None):
            return False
        try:
            if not self.store.changed_on_disk():
                return False
            cur = json.dumps(self.store.data, sort_keys=True, default=str)
        except Exception:
            return False
        if cur != self._last_state:
            self._save()                    # πρώτα τα δικά σου (συγχώνευση με ό,τι έγραψε ο άλλος)
            return False
        self.reload(silent=True)
        self._last_state = json.dumps(self.store.data, sort_keys=True, default=str)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._undo_ui()
        return True

    def sync_all(self):
        """🔄 Όλα μαζί τώρα: αποθήκευση, server/κινητά, αλλαγές από άλλο PC, καιρός, υπολογισμοί, οθόνες."""
        if not self.readonly:
            self._save()
        pulled = self._auto_pull() if not self.readonly else (self.reload(silent=True) or True)
        if self.cfg.get("sync_mode") == "client" and self.cfg.get("server_url"):
            self.sync_now()
        try:
            self.weather_fetch(True)
        except Exception:
            pass
        self.refresh()
        self._refresh_tab()
        mode = self.cfg.get("sync_mode", "off")
        self.statusBar().showMessage(
            "🔄 Όλα συγχρονίστηκαν" + (" · φορτώθηκαν αλλαγές από άλλον υπολογιστή" if pulled is True else "") +
            (" · server/κινητά" if mode in ("client", "host") else "") + " · γίνεται και αυτόματα κάθε 20″", 6000)

    def changeEvent(self, e):
        super().changeEvent(e)
        try:
            if e.type() == e.Type.ActivationChange and self.isActiveWindow() and not self.readonly:
                QTimer.singleShot(200, self._auto_pull)
                self.sync_soon()
        except Exception:
            pass

    # ── βοηθητικά
    @property
    def project(self):
        i = self.cb_proj.currentIndex()
        return self.store.projects[i] if 0 <= i < len(self.store.projects) else self.store.projects[0]

    def cur_unit(self):
        return self.cb_unit.currentData() or None

    def filtered(self):
        u = self.cur_unit()
        return [t for t in self.project["tasks"] if not u or t.get("unit") == u]

    def _save(self):
        if self.readonly:
            return
        prev = self._last_state
        try:
            sl_ = sync_log_to_tasks(self.project)  # 🔁 ημερολόγιο → εργασίες
            mv = reschedule(self.project)          # 📅 οι συνδέσεις μετακινούν αυτόματα τις επόμενες εργασίες
            aw = auto_weights(self.project)
            if mv or aw or sl_:
                self.statusBar().showMessage(
                    "📅 Αυτόματα: " + ", ".join(x for x in (
                        f"🔁 {len(sl_)} εργασ{'ία' if len(sl_) == 1 else 'ίες'} από το ημερολόγιο" if sl_ else "",
                        f"{len(mv)} εργασ{'ία' if len(mv) == 1 else 'ίες'} μετακινήθηκ{'ε' if len(mv) == 1 else 'αν'} "
                        f"(λόγω συνδέσεων)" if mv else "",
                        f"βαρύτητα σε {len(aw)}" if aw else "") if x), 8000)
                if mv and hasattr(self, "row_tasks"):
                    QTimer.singleShot(0, self.refresh)
        except Exception:
            pass
        try:
            self.store.save()
        except Exception as ex:
            QMessageBox.critical(self, "Αποθήκευση", f"Σφάλμα αποθήκευσης:\n{ex}")
            return
        cur = json.dumps(self.store.data, sort_keys=True, default=str)
        if cur != prev:
            self.undo_stack.append((prev, dt.datetime.now()))
            del self.undo_stack[:-100]
            self.redo_stack.clear()
        self._last_state = cur
        self._undo_ui()
        self._show_saved()
        self.sync_soon()

    def _show_saved(self):
        st = self.store
        if not getattr(self, "lbl_saved", None) or not st.last_saved:
            return
        self.lbl_saved.setText(f"💾 {st.last_saved:%H:%M:%S}")
        try:
            path = st.db_path(self.project["id"])
            kb = os.path.getsize(path) / 1024
        except Exception:
            path, kb = "", 0
        self.lbl_saved.setToolTip(f"Αποθηκεύτηκε αυτόματα {st.last_saved:%d/%m/%Y %H:%M:%S}"
                                  f" ({st.last_changes} αλλαγές)\nΒάση του έργου: {path} ({kb:.0f} KB)")

    def _autosave_tick(self):
        """Δίχτυ ασφαλείας: αν κάτι άλλαξε χωρίς να σωθεί, σώζεται μόνο του."""
        if self.readonly or QApplication.activeModalWidget() is not None:
            return
        try:
            cur = json.dumps(self.store.data, sort_keys=True, default=str)
        except Exception:
            return
        if cur != self._last_state:
            self._save()

    def db_export(self):
        p = self.project
        self._save()
        src = self.store.db_path(p["id"])
        safe = "".join(ch for ch in " ".join(p["name"].split())[:60] if ch not in '\\/:*?"<>|').strip() or "έργο"
        f, _ = QFileDialog.getSaveFileName(self, "Αντίγραφο βάσης έργου", self._docs(f"{safe}_{dt.date.today():%Y%m%d}.sqlite"),
                                           "Βάση έργου SiteLeader (*.sqlite)")
        if not f:
            return
        f = f if f.lower().endswith(".sqlite") else f + ".sqlite"
        try:
            import sqlite3
            a, b = sqlite3.connect(src), sqlite3.connect(f)
            with b:
                a.backup(b)
            a.close()
            b.close()
        except Exception as ex:
            QMessageBox.critical(self, "Βάση έργου", f"Σφάλμα:\n{ex}")
            return
        QMessageBox.information(self, "Βάση έργου", f"✔ Αντίγραφο της βάσης:\n{f}\n\n"
                                "Ανοίγει σε άλλον υπολογιστή από «Αρχείο → Βάση έργου → Άνοιγμα βάσης έργου». "
                                "(Οι φωτογραφίες δεν περιλαμβάνονται.)")

    def db_import(self):
        if self._ro():
            return
        f, _ = QFileDialog.getOpenFileName(self, "Άνοιγμα βάσης έργου", self._docs(""), "Βάση έργου SiteLeader (*.sqlite)")
        if not f:
            return
        try:
            p0 = db_read_project(f)
        except Exception as ex:
            QMessageBox.critical(self, "Βάση έργου", f"Δεν διαβάζεται:\n{ex}")
            return
        if not p0.get("id") or not isinstance(p0.get("tasks"), list):
            QMessageBox.warning(self, "Βάση έργου", "Το αρχείο δεν είναι βάση έργου SiteLeader.")
            return
        as_copy = False
        if any(x["id"] == p0["id"] for x in self.store.projects):
            b = QMessageBox.question(self, "Βάση έργου",
                                     f"Το έργο «{p0.get('name', '')}» υπάρχει ήδη.\n\n"
                                     "Ναι = αντικατάσταση με αυτό το αρχείο\nΌχι = να μπει ως νέο αντίγραφο",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No |
                                     QMessageBox.StandardButton.Cancel)
            if b == QMessageBox.StandardButton.Cancel:
                return
            as_copy = b == QMessageBox.StandardButton.No
        try:
            p = self.store.import_db(f, as_copy)
        except Exception as ex:
            QMessageBox.critical(self, "Βάση έργου", f"Σφάλμα:\n{ex}")
            return
        self._save()
        self._fill_projects(next(i for i, x in enumerate(self.store.projects) if x is p))
        self.statusBar().showMessage(f"📥 Άνοιξε η βάση «{p['name']}»", 6000)

    def open_file(self, path):
        try:
            if os.name == "nt":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass

    def _fill_projects(self, idx=0):
        self.cb_proj.blockSignals(True)
        self.cb_proj.clear()
        for p in self.store.projects:
            self.cb_proj.addItem(" ".join(p["name"].split()))
            self.cb_proj.setItemData(self.cb_proj.count() - 1, " ".join(p["name"].split()), Qt.ItemDataRole.ToolTipRole)
        self.cb_proj.setCurrentIndex(max(0, min(idx, len(self.store.projects) - 1)))
        self.cb_proj.blockSignals(False)
        self._fit_proj_combo()
        self._project_changed()

    def _fill_units(self, keep=None):
        self.cb_unit.blockSignals(True)
        self.cb_unit.clear()
        self.cb_unit.addItem("— Όλα —", "")
        for u in self.project["units"]:
            n = sum(1 for t in self.project["tasks"] if t.get("unit") == u["id"])
            self.cb_unit.addItem(f"{u['name']}  ({n})", u["id"])
        i = self.cb_unit.findData(keep) if keep else 0
        self.cb_unit.setCurrentIndex(max(0, i))
        self.cb_unit.blockSignals(False)

    def _project_changed(self, *_):
        self.store.data["last_project"] = self.project["id"]
        if self.cur_pid and self.cur_pid != self.project["id"]:
            QTimer.singleShot(800, lambda: self.weather_fetch(True))
        self.cur_pid = self.project["id"]
        self._fill_units()
        self.refresh()

    def fit_layout(self):
        """Αρχικά μεγέθη ανάλογα με την οθόνη (μικρό laptop ή μεγάλη οθόνη)."""
        W = self.width()
        side = 300 if W < 1150 else (360 if W < 1500 else 440)
        g = self.gantt.isVisible() or self.btn_gantt.isChecked()
        self.parts.setVisible(not g)
        if g:
            self.sp_tasks.setSizes([W - 40, 0])
            self.sp_gantt.setSizes([int((W - 40) * 0.52), int((W - 40) * 0.48)])
        else:
            self.sp_tasks.setSizes([max(400, W - side - 40), side])

    def toggle_gantt(self, on=None):
        on = self.btn_gantt.isChecked()
        cfg = load_config(); cfg["gantt_on"] = on; save_config(cfg)
        self.gantt.setVisible(on)
        self.fit_layout()
        self.gantt.relayout()
        if on:
            QTimer.singleShot(0, self.gantt.go_today)

    # ── στήλες πίνακα εργασιών: να χωράει πάντα το όνομα της εργασίας
    def _fit_task_cols(self, auto=False):
        if getattr(self, "calc", None) is None or not hasattr(self, "row_tasks"):
            return
        tb = self.table
        if not hasattr(self, "_hidden_cols"):
            self._hidden_cols = set(load_config().get("hidden_cols", []))
        hidden = self._hidden_cols
        for k in range(tb.columnCount()):
            if k != 1:
                tb.setColumnHidden(k, k in hidden and k not in (0, 2))
        key = (self.project["id"], len(self.row_tasks), tb.viewport().width() // 40)
        if auto and key == self._cols_fit_key:
            return
        self._cols_fit_key = key
        for k in range(tb.columnCount()):
            if k not in (2, 9) and not tb.isColumnHidden(k):
                tb.resizeColumnToContents(k)
        if not tb.isColumnHidden(1):
            tb.setColumnWidth(1, min(tb.columnWidth(1), 210))
        others = sum(tb.columnWidth(k) for k in range(tb.columnCount()) if k != 2 and not tb.isColumnHidden(k))
        free = tb.viewport().width() - others - 2
        need = min(tb.sizeHintForColumn(2) + 24, 460)
        tb.setColumnWidth(2, max(260, need, free))

    def _sort_tasks(self, col, order=None):
        tb, hh = self.table, self.table.header()
        if col is None or col < 0:
            tb._sort = None
            hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
            self.refresh()
            self.statusBar().showMessage("↩ Σειρά εργασιών όπως στο εργοτάξιο", 4000)
            return
        tb._sort = (col, order)
        hh.setSortIndicator(col, order)
        self.refresh()
        self.statusBar().showMessage(f"{'🔼 Α→Ω' if order == Qt.SortOrder.AscendingOrder else '🔽 Ω→Α'} «{COLS[col]}» "
                                     "· 3ο κλικ: πίσω στη σειρά του εργοταξίου", 5000)

    def _sort_cycle(self, col):
        cur = self.table._sort
        if not cur or cur[0] != col:
            self._sort_tasks(col, Qt.SortOrder.AscendingOrder)
        elif cur[1] == Qt.SortOrder.AscendingOrder:
            self._sort_tasks(col, Qt.SortOrder.DescendingOrder)
        else:
            self._sort_tasks(-1)

    def _cols_menu(self, pos):
        hidden = getattr(self, "_hidden_cols", set())
        m = QMenu(self)
        col = self.table.header().logicalIndexAt(pos)
        if col >= 0:
            m.addAction(f"🔼 Α → Ω  ({COLS[col]})", lambda: self._sort_tasks(col, Qt.SortOrder.AscendingOrder))
            m.addAction(f"🔽 Ω → Α  ({COLS[col]})", lambda: self._sort_tasks(col, Qt.SortOrder.DescendingOrder))
        m.addAction("↩ Σειρά εργοταξίου", lambda: self._sort_tasks(-1))
        m.addSeparator()
        if col >= 0:
            m.addAction("↔ Αυτόματο πλάτος στήλης", lambda: self.table.resizeColumnToContents(col))
        m.addAction("↔ Αυτόματο πλάτος σε όλες", lambda: (setattr(self, "_cols_fit_key", None), self._fit_task_cols()))
        m.addSeparator()
        for k, name in enumerate(COLS):
            if k in (0, 1, 2):
                continue
            a = m.addAction(name)
            a.setCheckable(True)
            a.setChecked(k not in hidden)
            a.toggled.connect(lambda on, k=k: self._toggle_col(k, on))
        m.exec(self.table.header().mapToGlobal(pos))

    def _toggle_col(self, k, on):
        cfg = load_config()
        hidden = set(cfg.get("hidden_cols", []))
        (hidden.discard if on else hidden.add)(k)
        cfg["hidden_cols"] = sorted(hidden)
        save_config(cfg)
        self._hidden_cols = hidden
        self._cols_fit_key = None
        self._fit_task_cols()

    def _add_part_rows(self, row, t, c):
        """Η ανάλυση της εργασίας σε επίπεδα κάτω από τη γραμμή της (ίδια μορφή με την αναφορά PDF)."""
        ps = parts_of(t)
        if not ps:
            return
        nodes = {(): row}
        for key, under in path_tree(ps):
            par = nodes.get(key[:-1], row)
            it = SortItem(par)
            nodes[key] = it
            it.setData(0, Qt.ItemDataRole.UserRole, "p:" + t["id"] + ":" + "\u241f".join(key))
            tw = sum(max(0.1, float(x.get("weight", 1) or 1)) for x in under) or 1
            pc = sum(part_pct(x) * max(0.1, float(x.get("weight", 1) or 1)) for x in under) / tw
            one = len(under) == 1 and tuple(task_path(under[0])) == key
            dn = sum(1 for x in under if x.get("end"))
            ss = [parse_date(x.get("start")) for x in under if parse_date(x.get("start"))]
            ee = [parse_date(x.get("end")) for x in under if parse_date(x.get("end"))]
            st = task_status(under[0]) if one else ("done" if dn == len(under) else
                                                    ("progress" if ss else "todo"))
            it.setText(2, key[-1] + ("" if one else f"   ({dn}/{len(under)})"))
            it.setToolTip(2, PATH_SEP.join(key))
            if not one:
                fo = it.font(2); fo.setBold(True); it.setFont(2, fo)
            it.setText(5, f"{min(ss):%d/%m/%Y}" if ss else "—")
            it.setText(6, f"{max(ee):%d/%m/%Y}" if ee and dn == len(under) else "—")
            if one and ss:
                it.setText(7, str(c.days(under[0])))
            it.setText(11, STATUS_LABEL[st] if one else f"✔ {dn}/{len(under)}")
            it.setForeground(11, QBrush(QColor(STATUS_COLOR[st])))
            it.setData(9, Qt.ItemDataRole.UserRole + 1, (int(round(pc)), STATUS_COLOR[st]))
            it.setData(9, SORT_ROLE, pc)
            it.setData(5, SORT_ROLE, min(ss).isoformat() if ss else "9")
            it.setData(6, SORT_ROLE, max(ee).isoformat() if ee else "9")
            for col in (5, 6, 7, 11):
                it.setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
            mut = QBrush(QColor(T["muted"]))
            for col in (5, 6, 7):
                it.setForeground(col, mut)

    def _restore_exp(self, it):
        k = it.data(0, Qt.ItemDataRole.UserRole) or ""
        if it.childCount():
            if k.startswith("g:"):          # οι ομάδες (πύλη / ζυγός) ανοιχτές εκτός αν τις έκλεισες
                it.setExpanded(k not in getattr(self, "_gcol", set()))
            else:
                it.setExpanded(k in self._exp)
        for i in range(it.childCount()):
            self._restore_exp(it.child(i))

    def _bar(self, it):
        v = it.data(9, Qt.ItemDataRole.UserRole + 1)
        if v:
            pct, col = v
            pb = QProgressBar(); pb.setRange(0, 100); pb.setValue(int(pct)); pb.setFormat("%p%")
            pb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if it.parent() is not None:
                pb.setMaximumHeight(18)
            pb.setStyleSheet(f"QProgressBar{{border:1px solid {T['border2']};border-radius:4px;background:{T['input']};"
                             f"color:{T['text']};}} QProgressBar::chunk{{background:{col};}}")
            self.table.setItemWidget(it, 9, pb)
        for i in range(it.childCount()):
            self._bar(it.child(i))

    def part_dates(self, key):
        """📅 Ημερομηνίες μιας φάσης (ή όλων κάτω από ένα επίπεδο): έναρξη, λήξη, πρόοδος.
        Η εργασία παίρνει αυτόματα από την πρώτη έναρξη έως την τελευταία λήξη."""
        _p, tid, path = key.split(":", 2)
        t = next((x for x in self.project["tasks"] if x["id"] == tid), None)
        if t is None:
            return
        path = path.split("\u241f")
        under = [x for x in parts_of(t) if task_path(x)[:len(path)] == path]
        if not under:
            return
        d = PartDatesDialog(self, t, path, under)
        if not d.exec():
            return
        d.apply()
        sync_parts(t)
        self._save()
        self.refresh(t)
        c = Calc(self.project)
        self.statusBar().showMessage(
            f"📅 {PATH_SEP.join(path)}: ενημερώθηκε · {t['name']}: " +
            (f"{fmt_date(t.get('start'))} – {fmt_date(t.get('end'))} ({c.days(t)} ημ.)" if t.get("end") else
             f"από {fmt_date(t.get('start'))} · {c.progress(t)}%" if t.get("start") else "δεν ξεκίνησε"), 9000)

    def qc_result(self, t):
        """🧪 Καταχώριση/αλλαγή αποτελέσματος ελέγχου."""
        if not t.get("end") and not self.readonly:
            self.do_finish(t)
            return
        d = QcResultDialog(self, t, self.readonly)
        if d.exec() and not self.readonly:
            st = d.apply()
            if st == "fail":
                t["end"] = ""
                t["progress"] = min(int(t.get("progress", 0) or 0), 90)
                auto_log(self.project, t, t["qc"]["date"], f"❌ Ο έλεγχος απέτυχε: {t['qc']['type']}")
            self._after_action(f"🧪 {t['name']}: {QC_LABEL[st]}", t)

    def _task_item_edited(self, it, col):
        ed = self._editing
        if not ed or ed[2] is not it or ed[1] != col:
            return
        self._editing = None
        t = ed[0]
        txt = it.text(col).strip()
        if col == 2:
            if txt:
                t["name"] = nice_name(txt)
        elif col == 3:
            try:
                t["weight"] = max(0, int(float(txt.replace(",", "."))))
                t["w_manual"] = True
            except ValueError:
                pass
        elif col == 8:
            try:
                n = max(1, int(float(txt.replace(",", "."))))
                c = self.calc
                ps = parse_date(t.get("plan_start")) or next_work(dt.date.today(), c.mode, c.hol)
                t["plan_start"] = ps.isoformat()
                t["plan_end"] = add_work_days(ps, n, c.mode, c.hol).isoformat()
            except ValueError:
                pass
        elif col == 4:
            try:
                t["qty_total"] = max(0.0, float(txt.replace(",", "."))) if txt else 0
            except ValueError:
                pass
        elif col in (5, 6):
            try:
                d = parse_user_date(txt)
            except ValueError:
                QMessageBox.information(self, "Ημερομηνία", f"Δεν κατάλαβα την ημερομηνία «{txt}».\n"
                                                            "Γράψτε π.χ. 1/12, 01/12/2026 ή σήμερα.")
                QTimer.singleShot(0, lambda: self.refresh(t))
                return
            t.pop("_log_start", None) if col == 5 else t.pop("_log_end", None)
            if col == 5:
                if d is None:
                    t["start"] = t["end"] = ""
                    t["progress"] = 0
                else:
                    t["start"] = d.isoformat()
                    if t.get("end") and parse_date(t["end"]) < d:
                        t["end"] = d.isoformat()
            else:
                if d is None:
                    t["end"] = ""
                    t["progress"] = min(int(t.get("progress", 0) or 0), 99)
                else:
                    if checklist_open(t) and not ask(self, "Λίστα ελέγχου", "Εκκρεμούν σημεία της λίστας ελέγχου:\n\n• " +
                                                    "\n• ".join(checklist_open(t)) + "\n\nΝα κλείσει παρ' όλα αυτά;"):
                        QTimer.singleShot(0, lambda: self.refresh(t))
                        return
                    if not t.get("start") or parse_date(t["start"]) > d:
                        t["start"] = d.isoformat()
                    t["end"] = d.isoformat()
                    t["progress"] = 100
        elif col == 9:
            try:
                v = max(0, min(100, int(round(float(txt.replace("%", "").replace(",", ".")))))) if txt else 0
            except ValueError:
                v = None
            if v is not None:
                today = today_iso()
                if v >= 100:
                    t["start"] = t.get("start") or today
                    t["end"] = t.get("end") or today
                    t["progress"] = 100
                elif v > 0:
                    t["start"] = t.get("start") or today
                    t["end"] = ""
                    t["progress"] = v
                else:
                    t["progress"] = 0
                    t["end"] = ""
        self._save()
        QTimer.singleShot(0, lambda: self.refresh(t))

    def _task_edit_closed(self):
        if self._editing:                    # Esc: τίποτα δεν άλλαξε
            t = self._editing[0]
            self._editing = None
            self.refresh(t)

    def _rename_group(self, key):
        old = key[-1]
        new, ok = QInputDialog.getText(self, "Μετονομασία ομάδας",
                                       f"Νέο όνομα για «{old}»\n(αλλάζει σε όλα τα θεμέλια που ανήκουν εδώ):", text=old)
        new = nice_name(" ".join((new or "").split()))
        if not ok or not new or new == old:
            return
        n = 0
        for u in self.project["units"]:
            lv = [" ".join(y.split()) for y in u["name"].split("›") if y.strip()]
            if lv[:len(key)] == list(key):
                lv[len(key) - 1] = new
                u["name"] = PATH_SEP.join(lv)
                n += 1
        if n:
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh()
            self.statusBar().showMessage(f"✏️ «{old}» → «{new}» ({n} θεμέλι{'ο' if n == 1 else 'α'})", 6000)

    def _task_row(self):
        it = self.table.currentItem()
        while it is not None and not str(it.data(0, Qt.ItemDataRole.UserRole) or "").startswith("t:"):
            it = it.parent()
        if it is None:
            return -1
        for r, x in enumerate(getattr(self, "_titems", [])):
            if x is it:
                return r if r < len(self.row_tasks) else -1
        return -1

    def selected_task(self, quiet=False):
        r = self._task_row()
        if r < 0:
            if not quiet:
                QMessageBox.information(self, "Εργασίες", "Επιλέξτε πρώτα μια εργασία από τον πίνακα.")
            return None
        return self.row_tasks[r]

    def _task_item_exp(self, it):
        k = it.data(0, Qt.ItemDataRole.UserRole)
        if k and k.startswith("g:"):
            if not hasattr(self, "_gcol"):
                self._gcol = set()
            (self._gcol.discard if it.isExpanded() else self._gcol.add)(k)
        elif k:
            (self._exp.add if it.isExpanded() else self._exp.discard)(k)
        self._cols_fit_key = None
        QTimer.singleShot(0, lambda: self._fit_task_cols(auto=True))

    def _tasks_expand(self, on):
        tb = self.table
        tb.blockSignals(True)
        if on:
            tb.expandAll()
        else:                               # κλείνει την ανάλυση, οι ομάδες πύλη / ζυγός μένουν ανοιχτές
            def shut(it):
                k = it.data(0, Qt.ItemDataRole.UserRole) or ""
                it.setExpanded(k.startswith("g:"))
                for i in range(it.childCount()):
                    shut(it.child(i))
            for i in range(tb.topLevelItemCount()):
                shut(tb.topLevelItem(i))
        tb.blockSignals(False)
        self._exp = set()
        self._gcol = set()
        if on:
            def walk(it):
                k = it.data(0, Qt.ItemDataRole.UserRole)
                if k and it.childCount() and not k.startswith("g:"):
                    self._exp.add(k)
                for i in range(it.childCount()):
                    walk(it.child(i))
            for i in range(tb.topLevelItemCount()):
                walk(tb.topLevelItem(i))
        self._cols_fit_key = None
        self._fit_task_cols()

    def _task_dbl(self, it, col):
        key = str(it.data(0, Qt.ItemDataRole.UserRole) or "")
        if key.startswith("t:"):
            t = self.selected_task(quiet=True)
            if t and col == 11 and is_qc(t):
                self.qc_result(t)
                return
            if t and col in (5, 6, 9) and parts_of(t) and not self.readonly:
                self.statusBar().showMessage("Η εργασία έχει φάσεις: έναρξη, λήξη και πρόοδος βγαίνουν από τις φάσεις "
                                             "(διπλό κλικ σε κάθε φάση)", 7000)
                it.setExpanded(True)
                return
            if t and is_qc(t) and (col == 6 or col == 9) and not self.readonly:
                self.qc_result(t)
                return
            if t and col in (2, 3, 4, 5, 6, 8, 9) and not self.readonly:
                # ✏️ γράφεις κατευθείαν στον πίνακα: όνομα, βαρύτητα, ποσότητα, έναρξη, λήξη, ημέρες προγρ., πρόοδος %
                raw = {2: t["name"], 3: str(wgt(t)), 4: f"{float(t.get('qty_total') or 0):g}" if t.get("qty_total") else "",
                       5: fmt_date(t.get("start")) if t.get("start") else "",
                       6: fmt_date(t.get("end")) if t.get("end") else "",
                       8: str(self.calc.plan_days(t) or ""), 9: str(self.calc.progress(t))}[col]
                if col == 9:
                    self.table.setItemWidget(it, 9, None)
                tips = {5: "Έναρξη: π.χ. 1/12 ή σήμερα · κενό = δεν ξεκίνησε", 6: "Λήξη: π.χ. 5/12 ή σήμερα · κενό = σε εξέλιξη",
                        9: "Πρόοδος 0–100 (100 = ολοκληρώθηκε σήμερα)", 4: "Συνολική ποσότητα της εργασίας"}
                if col in tips:
                    self.statusBar().showMessage("✏️ " + tips[col] + "  ·  Enter = αποθήκευση, Esc = ακύρωση", 8000)
                self.table.blockSignals(True)
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
                it.setText(col, raw)
                self.table.blockSignals(False)
                self._editing = (t, col, it)
                self.table.scrollTo(self.table.indexFromItem(it, col))
                self.table.editItem(it, col)
                return
            self.edit_task()
        elif key.startswith("p:") and not self.readonly and (col != 2 or not it.childCount()):
            self.part_dates(key)
        elif key.startswith("g:") and col == 2 and not self.readonly:
            self._rename_group(key[2:].split("\u241f"))
        elif it.childCount():
            it.setExpanded(not it.isExpanded())
        else:
            self.parts.show_task(self.selected_task(quiet=True))
            self.statusBar().showMessage("Οι αλλαγές στην ανάλυση γίνονται από το πάνελ «🧩 Ανάλυση» δεξιά", 5000)

    def reload(self, silent=False):
        sel = self.cur_unit()
        pid = self.project["id"]
        self.store.load()
        idx = next((i for i, p in enumerate(self.store.projects) if p["id"] == pid), 0)
        self.cb_proj.blockSignals(True)
        self.cb_proj.clear()
        for p in self.store.projects:
            self.cb_proj.addItem(" ".join(p["name"].split()))
            self.cb_proj.setItemData(self.cb_proj.count() - 1, " ".join(p["name"].split()), Qt.ItemDataRole.ToolTipRole)
        self.cb_proj.setCurrentIndex(idx)
        self.cb_proj.blockSignals(False)
        self._fit_proj_combo()
        self._fill_units(sel)
        self._fill_library()
        self._build_add_menu()
        self.refresh()
        if silent:
            self.statusBar().showMessage(f"Ανανεώθηκε αυτόματα {dt.datetime.now():%H:%M:%S}", 5000)

    # ── ανανέωση
    def refresh(self, select_task=None):
        p = self.project
        if select_task is None and getattr(self, "row_tasks", None) is not None:
            prev = self.selected_task(quiet=True)
            if prev is not None and any(x is prev for x in p["tasks"]):
                select_task = prev
        self.calc = c = Calc(p)
        tasks = self.filtered()
        bits = [x for x in (p.get("location"), p.get("client")) if x]
        si = sched_info(p, c) if p["tasks"] else None
        self.lbl_info.setText(("  ·  ".join(bits) + "  ·  " if bits else "") + DAY_MODES[c.mode] +
                              f"  ·  {hours_text(p)}" +
                              (f"  ·  {len(c.stops)} ημ. διακοπής" if c.stops else "") +
                              (f"  ·  📅 Χρονοδιάγραμμα {si['start']:%d/%m/%Y} – {si['finish']:%d/%m/%Y}" +
                               (f" (εκτίμηση {si['forecast']:%d/%m/%Y})" if si["delay"] else "") if si else ""))
        self.row_tasks = tasks
        fcast = forecast(p)
        multi = len(p["units"]) > 1
        self.table.setColumnHidden(1, True)          # το θεμέλιο φαίνεται ως ομάδα (βελάκι) πάνω από τις εργασίες
        self.table.setUpdatesEnabled(False)
        self.table.blockSignals(True)
        self.table.clear()
        sel_row = None
        self._titems = []
        gnodes, gtasks = {}, {}

        def gparent(t):
            if not multi:
                return self.table
            gp = tuple(" ".join(y.split()) for y in c.unit_of(t).split("›") if y.strip()) or ("—",)
            par = self.table
            for i in range(1, len(gp) + 1):
                k = gp[:i]
                if k not in gnodes:
                    g = SortItem(par)
                    g.setData(0, Qt.ItemDataRole.UserRole, "g:" + "\u241f".join(k))
                    gnodes[k] = g
                gtasks.setdefault(k, []).append(t)
                par = gnodes[k]
            return par
        for r, t in enumerate(tasks):
            row = SortItem(gparent(t))
            self._titems.append(row)
            row.setData(0, Qt.ItemDataRole.UserRole, "t:" + t["id"])
            if select_task is not None and t is select_task:
                sel_row = r
            st = task_status(t)
            q = float(t.get("qty_total") or 0)
            days = c.days(t)
            pdays = c.plan_days(t)
            chk = t.get("checklist", [])
            pdn, pn = parts_counts(t)
            vals = [str(r + 1), c.unit_of(t), ("🧪 " if is_qc(t) else "") + (f"🧩 {pdn}/{pn} · " if pn else "") + t["name"],
                    str(wgt(t)),
                    f"{c.qty_done(t):g} / {q:g} {t.get('uom', '')}" if q else "—",
                    fmt_date(t.get("start")), fmt_date(t.get("end")), str(days) if t.get("start") else "—",
                    str(pdays) if pdays else "—", None, f"{c.contribution(t, tasks):.1f}%", STATUS_LABEL[st],
                    f"{sum(1 for x in chk if x.get('done'))}/{len(chk)}" if chk else "",
                    str(len(t.get("photos", []))) if t.get("photos") else ""]
            pps, ppe = parse_date(t.get("plan_start")), parse_date(t.get("plan_end"))
            vals.append(f"{pps:%d/%m} – {ppe:%d/%m/%y}" if pps and ppe else "—")
            f_ = fcast.get(t["id"])
            late = (count_days(ppe + dt.timedelta(days=1), f_[1], c.mode, c.hol) if f_ and ppe and f_[1] > ppe else 0)
            vals.append((f"{f_[1]:%d/%m/%y}" + (f"  +{late}" if late else "")) if f_ else "—")
            for col, val in enumerate(vals):
                if col == 9:
                    row.setData(9, Qt.ItemDataRole.UserRole + 1, (c.progress(t), STATUS_COLOR[st]))
                    continue
                row.setText(col, val)
                if col not in (1, 2):
                    row.setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
                if col == 11:
                    row.setForeground(col, QBrush(QColor(STATUS_COLOR[st])))
                    fo = row.font(col); fo.setBold(True); row.setFont(col, fo)
                    if is_qc(t):
                        qs = qc_status(t)
                        if qs != "pending" or st != "todo":
                            row.setText(col, QC_LABEL[qs])
                            row.setForeground(col, QBrush(QColor(QC_COLOR[qs])))
                        q_ = t["qc"]
                        row.setToolTip(col, f"🧪 {q_.get('type', '')}\n{QC_LABEL[qs]}" +
                                       (f"\nΜέτρηση: {q_['value']}" if q_.get("value") else "") +
                                       (f"\nΌριο: {q_['limit']}" if q_.get("limit") else "") +
                                       "\n(διπλό κλικ: αποτέλεσμα ελέγχου)")
                if col == 7 and pdays and days > pdays:
                    row.setForeground(col, QBrush(QColor("#e74c3c")))
                    row.setToolTip(col, f"Υπέρβαση κατά {days - pdays} ημέρες")
                if col == 2:
                    fo = row.font(col); fo.setBold(True); row.setFont(col, fo)
                    pend = c.unfinished_deps(t)
                    if pend and st == "todo":
                        row.setToolTip(col, "⏳ Περιμένει: " + ", ".join(x["name"] for x in pend))
                        row.setText(col, "⏳ " + val)
                    elif pend and st != "todo":
                        row.setText(col, "⚠ " + val)
                        row.setToolTip(col, "Ξεκίνησε πριν ολοκληρωθούν: " + ", ".join(x["name"] for x in pend))
                if col == 12 and chk and checklist_open(t):
                    row.setForeground(col, QBrush(QColor("#e67e22")))
                if col == 14:
                    lk = task_links(t)
                    row.setToolTip(col, ("Μετά από:\n" + "\n".join(
                        f"• {c.by_id[i]['name']}  ({LINK_TYPES[ty]}{f', {lag:+d} ημ.' if lag else ''})"
                        for i, ty, lag in lk if i in c.by_id)) if lk else "Χωρίς συνδέσεις")
                    if lk and any(ty != "FS" or lag for _i, ty, lag in lk):
                        row.setText(col, "🔗 " + val)
                if col == 15 and f_:
                    row.setForeground(col, QBrush(QColor("#e74c3c" if late else "#27ae60")))
                    if late:
                        row.setToolTip(col, f"Με βάση την πρόοδο και τις συνδέσεις τελειώνει {late} εργάσιμες αργότερα "
                                            f"από το πρόγραμμα ({ppe:%d/%m/%Y})")
            for k_, v_ in ((0, r), (3, wgt(t)), (4, c.qty_done(t)), (5, t.get("start") or "9"), (6, t.get("end") or "9"),
                           (7, days if t.get("start") else -1), (8, pdays), (9, c.progress(t)),
                           (10, c.contribution(t, tasks)), (11, ["todo", "progress", "done"].index(st)),
                           (14, t.get("plan_start") or "9"), (15, f_[1].isoformat() if f_ else "9")):
                row.setData(k_, SORT_ROLE, v_)
            self._add_part_rows(row, t, c)
        bg = QColor(T["primary"]); bg.setAlpha(38)
        for k, g in gnodes.items():
            ts = gtasks[k]
            kk = c.status_counts(ts)
            ss = [parse_date(x.get("start")) for x in ts if parse_date(x.get("start"))]
            ee = [parse_date(x.get("end")) for x in ts if parse_date(x.get("end"))]
            st = "done" if kk["done"] == len(ts) else ("progress" if ss else "todo")
            g.setText(2, f"{'🧱 ' if len(k) == 1 else ''}{k[-1]}   ({len(ts)} εργασ{'ία' if len(ts) == 1 else 'ίες'})")
            g.setToolTip(2, PATH_SEP.join(k))
            g.setText(3, str(Calc.total_weight(ts)))
            g.setText(5, f"{min(ss):%d/%m/%Y}" if ss else "—")
            g.setText(6, f"{max(ee):%d/%m/%Y}" if ee and kk["done"] == len(ts) else "—")
            g.setText(10, f"{sum(c.contribution(x, tasks) for x in ts):.1f}%")
            g.setText(11, f"✔ {kk['done']}/{len(ts)}")
            gps = [parse_date(x.get("plan_start")) for x in ts if parse_date(x.get("plan_start"))]
            gpe = [parse_date(x.get("plan_end")) for x in ts if parse_date(x.get("plan_end"))]
            if gps and gpe:
                g.setText(14, f"{min(gps):%d/%m} – {max(gpe):%d/%m/%y}")
            gf = [fcast[x["id"]][1] for x in ts if x["id"] in fcast]
            if gf and gpe:
                lt = count_days(max(gpe) + dt.timedelta(days=1), max(gf), c.mode, c.hol) if max(gf) > max(gpe) else 0
                g.setText(15, f"{max(gf):%d/%m/%y}" + (f"  +{lt}" if lt else ""))
                g.setForeground(15, QBrush(QColor("#e74c3c" if lt else "#27ae60")))
            g.setForeground(11, QBrush(QColor(STATUS_COLOR[st])))
            g.setData(9, Qt.ItemDataRole.UserRole + 1, (int(round(c.overall(ts))), STATUS_COLOR[st]))
            g.setData(9, SORT_ROLE, c.overall(ts))
            g.setData(3, SORT_ROLE, Calc.total_weight(ts))
            g.setData(5, SORT_ROLE, min(ss).isoformat() if ss else "9")
            g.setData(14, SORT_ROLE, min(gps).isoformat() if gps else "9")
            for col in range(len(COLS)):
                g.setBackground(col, QBrush(bg))
                fo = g.font(col); fo.setBold(True); g.setFont(col, fo)
                if col not in (1, 2):
                    g.setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
        if multi:                            # ομάδες σε φυσική σειρά: Πύλη Ρ830, Ρ870 · Ζυγός 1, 2, 3 …
            import re as _re

            def nkey(it):
                txt = it.toolTip(2).split(PATH_SEP)[-1]
                return [(0, int(x), "") if x.isdigit() else (1, 0, _noacc(x).lower())
                        for x in _re.split(r"(\d+)", txt) if x]

            def sort_groups(take, add):
                kids = take()
                if kids and all(str(x.data(0, Qt.ItemDataRole.UserRole) or "").startswith("g:") for x in kids):
                    kids.sort(key=nkey)
                add(kids)
                for x in kids:
                    if str(x.data(0, Qt.ItemDataRole.UserRole) or "").startswith("g:"):
                        sort_groups(x.takeChildren, x.addChildren)
            tb_ = self.table
            sort_groups(lambda: [tb_.takeTopLevelItem(0) for _ in range(tb_.topLevelItemCount())],
                        tb_.addTopLevelItems)
        if multi:                            # αρίθμηση με τη σειρά που φαίνονται
            num = 0
            it_ = QTreeWidgetItemIterator(self.table)
            while it_.value():
                x = it_.value()
                if str(x.data(0, Qt.ItemDataRole.UserRole) or "").startswith("t:"):
                    num += 1
                    x.setText(0, str(num))
                it_ += 1
        for r in range(self.table.topLevelItemCount()):
            self._restore_exp(self.table.topLevelItem(r))
        if self.table._sort:
            self.table.sortItems(*self.table._sort)
        self.table.blockSignals(False)
        for r in range(self.table.topLevelItemCount()):
            self._bar(self.table.topLevelItem(r))
        self.table.setUpdatesEnabled(True)
        if sel_row is not None:
            self.table.setCurrentItem(self._titems[sel_row])
        self._fit_task_cols(auto=True)
        self.parts.show_task(self.selected_task(quiet=True))
        self._fcast = fcast
        if self.gantt.isVisible():
            self.gantt.relayout()

        pct = c.overall(tasks)
        self.lbl_pct.setText(f"{pct:.1f}%")
        self.pb_total.setValue(int(round(pct * 10)))
        k = c.status_counts(tasks)
        s, e, span = c.span(tasks)
        per = f"   ·   Περίοδος: {s:%d/%m/%Y} – {e:%d/%m/%Y} ({span} ημ.)" if s else ""
        self.lbl_stats.setText(f"Εργασίες: {len(tasks)}   ·   ✔ {k['done']}   ·   ◐ {k['progress']}   ·   "
                               f"○ {k['todo']}   ·   Σύνολο βαρύτητας: {Calc.total_weight(tasks)}{per}")
        sc = c.schedule(tasks)
        if sc:
            txt = f"Πρόγραμμα σήμερα: {sc['planned']:.1f}%   ·   SPI {sc['spi']:.2f}   ·   " if sc["spi"] else \
                f"Πρόγραμμα σήμερα: {sc['planned']:.1f}%   ·   "
            if sc["delay"]:
                self.lbl_sched.setText(txt + f"⚠ Καθυστέρηση {sc['delay']} ημέρες")
                self.lbl_sched.setStyleSheet("border:none;font-weight:bold;color:#c0392b;")
            else:
                self.lbl_sched.setText(txt + "✔ Εντός / μπροστά από το πρόγραμμα")
                self.lbl_sched.setStyleSheet("border:none;font-weight:bold;color:#27ae60;")
        else:
            self.lbl_sched.setText("Χωρίς πρόγραμμα – ορίστε προγρ. ημερομηνίες για σύγκριση (καμπύλη S)")
            self.lbl_sched.setStyleSheet(f"border:none;color:{T['faint']};")
        self._refresh_tab()

    def _refresh_tab(self):
        if self.calc is None:
            return
        w = self.tabs.currentWidget()
        if w is self.tab_today:
            self.today.refresh()
        elif w is self.tab_units:
            self.refresh_matrix()
        elif w is self.tab_log:
            self.refresh_log()
        elif w is getattr(self, "tab_crew", None):
            self.refresh_crew()
        elif w is self.tab_charts:
            tasks = self.filtered()
            for ch in self.charts.values():
                ch.refresh(self.calc, tasks)
        elif w is self.tab_weather:
            self.refresh_weather()
        elif w is getattr(self, "tab_msp", None):
            self.viewer.auto_load()
        elif w is getattr(self, "tab_bd", None):
            self.bd.refresh()

    # ── πίνακας θεμελίων
    def refresh_matrix(self):
        p, c = self.project, self.calc
        names = c.task_names()
        units = p["units"]
        lookup = {(t.get("unit"), t["name"]): t for t in p["tasks"]}
        self.mtx.clear()
        self.mtx.setRowCount(len(units))
        self.mtx.setColumnCount(len(names) + 3)
        self.mtx.setHorizontalHeaderLabels(["Θεμέλιο / ζώνη", "Σύνολο", "Εργασίες"] + [_short(n, 18) for n in names])
        self.mtx.verticalHeader().setVisible(False)
        for j, n in enumerate(names):
            self.mtx.horizontalHeaderItem(j + 3).setToolTip(n)
        for i, u in enumerate(units):
            ts = [t for t in p["tasks"] if t.get("unit") == u["id"]]
            pct = c.overall(ts)
            it = QTableWidgetItem(u["name"])
            fo = it.font(); fo.setBold(True); it.setFont(fo)
            it.setToolTip(u["name"])
            self.mtx.setItem(i, 0, it)
            it = QTableWidgetItem(f"{pct:.0f}%" if ts else "—")
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it.setData(SORT_ROLE, pct if ts else -1.0)
            fo = it.font(); fo.setBold(True); it.setFont(fo)
            self.mtx.setItem(i, 1, it)
            it = QTableWidgetItem(str(len(ts))); it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.mtx.setItem(i, 2, it)
            for j, n in enumerate(names):
                t = lookup.get((u["id"], n))
                it = QTableWidgetItem("" if not t else f"{c.progress(t)}%")
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if t:
                    st_ = task_status(t)
                    if st_ == "todo":
                        it.setBackground(QBrush(QColor(T["todo_bg"])))
                        it.setForeground(QBrush(QColor(T["muted"])))
                    else:
                        r, g, b = _cell_rgb(t, c)
                        it.setBackground(QBrush(QColor(int(r * 255), int(g * 255), int(b * 255))))
                        it.setForeground(QBrush(QColor("white" if st_ == "done" else "#1b1b1b")))
                    it.setToolTip(f"{u['name']} · {n}\n{STATUS_LABEL[task_status(t)]}\n"
                                  f"{fmt_date(t.get('start'))} – {fmt_date(t.get('end'))}")
                    it.setData(Qt.ItemDataRole.UserRole, t["id"])
                self.mtx.setItem(i, j + 3, it)
        self.mtx.resizeColumnsToContents()
        if self.mtx.columnWidth(0) > 340:
            self.mtx.setColumnWidth(0, 340)
        table_resort(self.mtx)

    def _mtx_dbl(self, r, col):
        it = self.mtx.item(r, col)
        tid = it.data(Qt.ItemDataRole.UserRole) if it else None
        if tid and tid in self.calc.by_id:
            self._edit(self.calc.by_id[tid])

    def _sel_unit(self):
        r = orig_row(self.mtx, self.mtx.currentRow())
        if r < 0 or r >= len(self.project["units"]):
            QMessageBox.information(self, "Θεμέλια", "Επιλέξτε πρώτα ένα θεμέλιο (γραμμή) από τον πίνακα.")
            return None
        return self.project["units"][r]

    def units_add(self):
        if self._ro():
            return
        d = UnitsDialog(self)
        if not d.exec():
            return
        existing = {u["name"] for u in self.project["units"]}
        new = [n for n in d.names() if n not in existing]
        p = self.project
        # αν υπάρχει μόνο το «Γενικά» χωρίς εργασίες, αντικατάστασέ το
        if len(p["units"]) == 1 and p["units"][0]["name"] == "Γενικά" and not p["tasks"]:
            p["units"] = []
        for n in new:
            p["units"].append({"id": new_id(), "name": n})
        self._save()
        self._fill_units(self.cur_unit())
        self.refresh()
        if new and ask(self, "Θεμέλια", f"Δημιουργήθηκαν {len(new)} θεμέλια.\n\nΝα προστεθούν τώρα εργασίες σε αυτά;"):
            self.multi_add(preselect_cat="Θεμελίωση")

    def multi_add(self, preselect_cat=None, unit_id="__cur__"):
        if self._ro():
            return
        uid = self.cur_unit() if unit_id == "__cur__" else unit_id
        d = MultiAddDialog(self, self.store, self.project, preselect_cat, uid)
        if d.exec():
            n = d.apply()
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh()
            self.statusBar().showMessage(f"Προστέθηκαν {n} εργασίες", 6000)

    def unit_rename(self):
        if self._ro():
            return
        u = self._sel_unit()
        if not u:
            return
        n, ok = QInputDialog.getText(self, "Μετονομασία", "Νέο όνομα:", text=u["name"])
        if ok and n.strip():
            u["name"] = n.strip()
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh()

    def unit_clone(self):
        if self._ro():
            return
        u = self._sel_unit()
        if not u:
            return
        n, ok = QInputDialog.getText(self, "Αντιγραφή θεμελίου", "Όνομα νέου θεμελίου:", text=u["name"] + "-α")
        if not ok or not n.strip():
            return
        p = self.project
        nu = {"id": new_id(), "name": n.strip()}
        p["units"].append(nu)
        mapping = {}
        src = [t for t in p["tasks"] if t.get("unit") == u["id"]]
        for t in src:
            mapping[t["id"]] = new_id()
        for t in src:
            x = copy.deepcopy(t)
            x.update(id=mapping[t["id"]], unit=nu["id"], start="", end="", progress=0, photos=[], notes="")
            x["deps"] = [mapping.get(d, d) for d in t.get("deps", []) if d in mapping]
            for ch in x["checklist"]:
                ch["done"] = False
            p["tasks"].append(x)
        self._save()
        self._fill_units(self.cur_unit())
        self.refresh()

    def unit_delete(self):
        if self._ro():
            return
        u = self._sel_unit()
        if not u:
            return
        p = self.project
        if len(p["units"]) <= 1:
            QMessageBox.information(self, "Θεμέλια", "Πρέπει να υπάρχει τουλάχιστον ένα θεμέλιο / ζώνη.")
            return
        ts = [t for t in p["tasks"] if t.get("unit") == u["id"]]
        if not ask(self, "Διαγραφή", f"Διαγραφή του «{u['name']}» και των {len(ts)} εργασιών του;\nΔεν αναιρείται."):
            return
        ids = {t["id"] for t in ts}
        p["tasks"] = [t for t in p["tasks"] if t["id"] not in ids]
        p["log"] = [x for x in p["log"] if x.get("task") not in ids]
        for t in p["tasks"]:
            t["deps"] = [d for d in t.get("deps", []) if d not in ids]
        p["units"].remove(u)
        self._save()
        self._fill_units()
        self.refresh()

    # ── μενού προσθήκης
    def _build_add_menu(self):
        m = QMenu(self)
        cats = {}
        for x in self.store.library:
            cats.setdefault(x.get("category") or "Χωρίς κατηγορία", []).append(x)
        for cat, items in cats.items():
            sm = m.addMenu(f"📂 {tr(cat)}")
            for x in items:
                a = sm.addAction(f"{x['name']}   (βαρ. {x.get('weight', 5)})")
                a.triggered.connect(lambda _=False, x=x: self.add_task(x))
            sm.addSeparator()
            a = sm.addAction(f"➕ Όλες οι εργασίες της κατηγορίας ({len(items)})…")
            a.triggered.connect(lambda _=False, cat=cat: self.multi_add(preselect_cat=cat))
        m.addSeparator()
        m.addAction("📋 Από πρότυπο σειράς (π.χ. θεμέλιο: τοπογράφος → … → σκυροδέτηση)…").triggered.connect(
            lambda: self.template_apply())
        m.addAction("🧱 Μαζική προσθήκη σε θεμέλια…").triggered.connect(lambda: self.multi_add())
        m.addAction("✏️ Νέα εργασία (εκτός λίστας)…").triggered.connect(lambda: self.add_task(None))
        self.btn_add.setMenu(m)

    # ── εργασίες
    def add_task(self, lib_item):
        if self._ro():
            return
        d = TaskDialog(self, self.project, prefill=lib_item, unit_id=self.cur_unit())
        if not lib_item:
            d.cb_name.setCurrentText("")
        if d.exec():
            t = d.result_task()
            self.project["tasks"].append(t)
            self._remember_in_library(t)
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh(t)

    def _remember_in_library(self, t):
        if not any(x["name"] == t["name"] for x in self.store.library):
            if ask(self, "Βιβλιοθήκη", f"Να προστεθεί η «{t['name']}» και στο μενού εργασιών;"):
                self.store.library.append({"name": t["name"], "category": t.get("category", ""), "weight": wgt(t),
                                           "uom": t.get("uom", ""), "qty": t.get("qty_total", 0), "days": 1,
                                           "checklist": [x["text"] for x in t.get("checklist", [])]})
                self._fill_library()
                self._build_add_menu()

    def _edit(self, t):
        d = TaskDialog(self, self.project, task=t, readonly=self.readonly)
        if d.exec() and not self.readonly:
            new = d.result_task()
            if new.get("start") != t.get("start"):      # άλλαξες έναρξη με το χέρι → δεν την «διορθώνει» το ημερολόγιο
                new.pop("_log_start", None)
            if new.get("end") != t.get("end"):
                new.pop("_log_end", None)
            t.clear()
            t.update(new)
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh(t)

    def edit_task(self):
        t = self.selected_task()
        if t:
            self._edit(t)

    def start_today(self):
        if self._ro():
            return
        t = self.selected_task()
        if not t:
            return
        if t.get("start") and not t.get("end"):
            self.statusBar().showMessage("Η εργασία είναι ήδη σε εξέλιξη", 5000)
            return
        if t.get("end") and not ask(self, "Έναρξη", "Η εργασία είχε ολοκληρωθεί. Να ξαναξεκινήσει σήμερα;"):
            return
        self.do_start(t)

    def finish_today(self):
        if self._ro():
            return
        t = self.selected_task()
        if not t:
            return
        self.do_finish(t)

    def reset_task(self):
        if self._ro():
            return
        t = self.selected_task()
        if t and ask(self, "Επαναφορά", "Να σβηστούν έναρξη, λήξη και πρόοδος της εργασίας;\n"
                                        "(Οι εγγραφές ημερολογίου μένουν.)"):
            t["start"] = t["end"] = ""
            t["progress"] = 0
            self._save()
            self.refresh(t)

    def copy_task(self):
        if self._ro():
            return
        t = self.selected_task()
        if not t:
            return
        d = QDialog(self); d.setWindowTitle("📋 Αντιγραφή εργασίας")
        v = QVBoxLayout(d)
        v.addWidget(WrapLabel(f"Αντίγραφο της «{t['name']}» ({self.calc.unit_of(t)}) με όλα τα στοιχεία της: "
                              "ανάλυση, checklist, ποσότητες, βάρος, προγραμματισμό, εξαρτήσεις."))
        f = QFormLayout()
        ed = QLineEdit(t["name"] + " (2)"); ed.selectAll(); ed.setMinimumWidth(320)
        f.addRow("Νέο όνομα:", ed)
        cb_u = QComboBox()
        for u in self.project["units"]:
            cb_u.addItem(u["name"], u["id"])
        cb_u.setCurrentIndex(max(0, cb_u.findData(t.get("unit"))))
        f.addRow("Θεμέλιο / τμήμα:", cb_u)
        v.addLayout(f)
        chk = QCheckBox("Να αντιγραφεί και η πρόοδος (έναρξη, λήξη, %)")
        v.addWidget(chk)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); v.addWidget(bb)
        ed.setFocus()
        if not d.exec():
            return
        name = nice_name(ed.text().strip()) or t["name"]

        def clean(o):
            if isinstance(o, dict):
                o.pop("_u", None)
                for k in list(o):
                    if k.endswith("_u"):
                        o.pop(k, None)
                if "id" in o:
                    o["id"] = new_id()
                for x in o.values():
                    clean(x)
            elif isinstance(o, list):
                for x in o:
                    clean(x)
        n = copy.deepcopy(t)
        clean(n)
        n["id"] = new_id()
        n["name"] = name
        n["unit"] = cb_u.currentData() or t.get("unit")
        n["deps"] = list(t.get("deps", []))
        if not chk.isChecked():
            n["start"] = n["end"] = ""
            n["progress"] = 0
            for x in n.get("parts", []):
                x["start"] = x["end"] = ""
                x["progress"] = 0
            for x in n.get("checklist", []):
                x["done"] = False
        T = self.project["tasks"]
        T.insert(T.index(t) + 1, n)
        self._save()
        self._fill_units(self.cur_unit())
        self.refresh(n)
        self.statusBar().showMessage(f"📋 Δημιουργήθηκε η «{name}»", 6000)

    def order_tasks(self):
        if self._ro():
            return
        t = self.selected_task(quiet=True)
        d = TaskOrderDialog(self, (t or {}).get("unit") or self.cur_unit())
        if d.cb_u.count() == 0:
            return
        if d.exec():
            n = apply_task_order(self.project, d.cb_u.currentData(), d.order(), d.ck_chain.isChecked(),
                                 d.ck_all.isChecked())
            self._save()
            self.refresh(t)
            self.statusBar().showMessage(f"🔢 Νέα σειρά σε {n} θεμέλι{'ο' if n == 1 else 'α'}" +
                                         (" · συνδέθηκαν στη σειρά" if d.ck_chain.isChecked() else ""), 8000)

    def _drop_task(self, tid, tkey, below):
        p = self.project
        t = next((x for x in p["tasks"] if x["id"] == tid), None)
        if t is None:
            return
        if tkey.startswith("t:"):
            x = next((y for y in p["tasks"] if y["id"] == tkey[2:]), None)
            if x is None or x is t:
                return
            unit = x.get("unit")
            p["tasks"].remove(t)
            k = p["tasks"].index(x) + (1 if below else 0)
        elif tkey.startswith("g:"):
            key = tkey[2:].split("\u241f")
            us = [u for u in p["units"]
                  if [" ".join(y.split()) for y in u["name"].split("›") if y.strip()][:len(key)] == key]
            if len(us) != 1:
                self.statusBar().showMessage("Αφήστε την εργασία πάνω σε έναν ζυγό / θεμέλιο ή σε μια εργασία", 6000)
                return
            unit = us[0]["id"]
            p["tasks"].remove(t)
            last = [i for i, y in enumerate(p["tasks"]) if y.get("unit") == unit]
            k = (last[-1] + 1) if last else len(p["tasks"])
        else:
            return
        moved_unit = unit != t.get("unit")
        t["unit"] = unit
        p["tasks"].insert(k, t)
        self._save()
        self._fill_units(self.cur_unit())
        self.refresh(t)
        if moved_unit:
            self.statusBar().showMessage(f"↪ Η «{t['name']}» μεταφέρθηκε στο «{self.calc.unit_of(t)}»", 6000)

    def move_task(self, d):
        if self._ro():
            return
        r = self._task_row()
        if r < 0:
            return
        u = self.row_tasks[r].get("unit")
        j = r + d                            # γειτονική εργασία μέσα στην ίδια ομάδα (θεμέλιο)
        while 0 <= j < len(self.row_tasks) and self.row_tasks[j].get("unit") != u:
            j += d
        if not (0 <= j < len(self.row_tasks)):
            return
        T = self.project["tasks"]
        a, b = T.index(self.row_tasks[r]), T.index(self.row_tasks[j])
        T[a], T[b] = T[b], T[a]
        self._save()
        self.refresh(T[b])

    def delete_task(self):
        if self._ro():
            return
        t = self.selected_task()
        if not t:
            return
        nlog = sum(1 for x in self.project["log"] if x.get("task") == t["id"])
        if ask(self, "Διαγραφή", f"Διαγραφή της εργασίας «{t['name']}» ({self.calc.unit_of(t)});" +
               (f"\nΘα διαγραφούν και {nlog} εγγραφές ημερολογίου." if nlog else "")):
            p = self.project
            p["tasks"].remove(t)
            p["log"] = [x for x in p["log"] if x.get("task") != t["id"]]
            for x in p["tasks"]:
                x["deps"] = [i for i in x.get("deps", []) if i != t["id"]]
            self._save()
            self._fill_units(self.cur_unit())
            self.refresh()

    # ── ημερολόγιο
    def _log_all(self):
        dates = [parse_date(x["date"]) for x in self.project["log"] if parse_date(x.get("date"))]
        if dates:
            self.log_d1.setDate(qdate(min(dates)))
            self.log_d2.setDate(qdate(max(max(dates), dt.date.today())))

    # ── 👷 προσωπικό
    def _crew_all(self):
        ds = [parse_date(x.get("date")) for x in self.project.get("log", []) if parse_date(x.get("date"))]
        if ds:
            self.crew_d1.setDate(qdate(min(ds)))
            self.crew_d2.setDate(qdate(max(max(ds), dt.date.today())))

    def refresh_crew(self):
        p, c = self.project, Calc(self.project)
        d1, d2 = self.crew_d1.date().toPyDate(), self.crew_d2.date().toPyDate()
        u = self.cur_unit()
        es = [x for x in p.get("log", []) if x.get("task") in c.by_id and parse_date(x.get("date"))
              and d1 <= parse_date(x["date"]) <= d2 and (not u or c.by_id[x["task"]].get("unit") == u) and crew_lines(x)]
        tr = self.crew_tree
        tr.clear()
        mode = self.cb_crew_mode.currentIndex()

        def keyf(x, y):
            sub, trade = y.get("sub") or "— χωρίς εργολάβο —", y.get("trade") or "— χωρίς ειδικότητα —"
            if mode == 0:
                return sub, trade
            if mode == 1:
                return trade, sub
            if mode == 2:
                d = parse_date(x["date"])
                return f"{GR_DAYS[d.weekday()]} {d:%d/%m/%Y}", f"{sub} · {trade}"
            t = c.by_id[x["task"]]
            return f"{t['name']} · {c.unit_of(t)}", f"{sub} · {trade}"
        agg = {}
        for x in es:
            d = parse_date(x["date"])
            for y in crew_lines(x):
                a, b = keyf(x, y)
                n = int(y.get("n") or 0)
                mh = n * (float(y.get("hours") or 0) or entry_hours(p, x))
                for k in ((a,), (a, b)):
                    r = agg.setdefault(k, {"days": set(), "n": 0, "mh": 0.0, "first": d, "last": d})
                    r["days"].add(d); r["n"] += n; r["mh"] += mh
                    r["first"] = min(r["first"], d); r["last"] = max(r["last"], d)
        tops = {}
        order = sorted({k[0] for k in agg}, key=lambda s_: (s_.startswith("—"), _nat_key(s_)))
        if mode == 2:
            order = sorted(order, key=lambda s_: s_.split(" ", 1)[-1].split("/")[::-1], reverse=True)

        def fill(it, r, bold=False):
            nd = len(r["days"])
            vals = [str(nd), str(r["n"]), f"{r['mh']:g}", f"{r['n'] / nd:.1f}" if nd else "—",
                    f"{r['first']:%d/%m/%Y}", f"{r['last']:%d/%m/%Y}"]
            for k, v in enumerate(vals, 1):
                it.setText(k, v)
                it.setTextAlignment(k, Qt.AlignmentFlag.AlignCenter)
            for k, v in ((1, nd), (2, r["n"]), (3, r["mh"]), (4, r["n"] / nd if nd else 0),
                         (5, r["first"].isoformat()), (6, r["last"].isoformat())):
                it.setData(k, SORT_ROLE, v)
            if bold:
                for k in range(7):
                    fo = it.font(k); fo.setBold(True); it.setFont(k, fo)
        for a in order:
            top = SortItem(tr)
            top.setText(0, ("👷 " if mode == 0 else "🛠 " if mode == 1 else "📅 " if mode == 2 else "📋 ") + a)
            fill(top, agg[(a,)], True)
            tops[a] = top
        for k, r in sorted(agg.items(), key=lambda kv: _nat_key(kv[0][-1])):
            if len(k) == 2:
                it = SortItem(tops[k[0]])
                it.setText(0, k[1])
                fill(it, r)
        tr.expandAll()
        tree_resort(tr)
        if not getattr(tr, "_sized", False) and tr.topLevelItemCount():
            tr._sized = True
            for k in range(7):
                tr.resizeColumnToContents(k)
            tr.setColumnWidth(0, max(320, tr.columnWidth(0)))
        tot_n = sum(r["n"] for k, r in agg.items() if len(k) == 1)
        tot_mh = sum(r["mh"] for k, r in agg.items() if len(k) == 1)
        days = len({parse_date(x["date"]) for x in es})
        subs = len({y.get("sub") for x in es for y in crew_lines(x) if y.get("sub")})
        self.lbl_crew.setText(f"{days} ημέρες με προσωπικό  ·  {subs} εργολάβοι  ·  {tot_n} ανθρωποημέρες  ·  "
                              f"{tot_mh:g} ανθρωποώρες" + (f"  ·  Μ.Ο. {tot_n / days:.1f} άτομα/ημέρα" if days else "") +
                              f"  ·  {hours_text(p)}")

    def subs_dialog(self):
        if self._ro():
            return
        d = SubsDialog(self, self.project)
        if d.exec():
            self.project["subs"] = d.result()
            self._save()
            self.refresh_crew()

    def refresh_log(self):
        p, c = self.project, self.calc
        d1, d2 = self.log_d1.date().toPyDate(), self.log_d2.date().toPyDate()
        u = self.cur_unit()
        rows = [x for x in p["log"] if x.get("task") in c.by_id and parse_date(x.get("date"))
                and d1 <= parse_date(x["date"]) <= d2 and (not u or c.by_id[x["task"]].get("unit") == u)]
        n_entries = len(rows)
        nwd = nonwork_days(p, d1, d2) if getattr(self, "ck_log_nw", None) is None or self.ck_log_nw.isChecked() else []
        worked = {x["date"] for x in rows}
        for d, kind, why in nwd:
            rows.append({"_nw": kind, "date": d.isoformat(), "reason": why, "worked": d.isoformat() in worked})
        rows.sort(key=lambda x: (x["date"], 1 if x.get("_nw") else 0), reverse=True)
        self.log_rows = rows
        self.log_tbl.blockSignals(True)
        self.log_tbl.setRowCount(len(rows))
        tw, tmh = 0, 0.0
        nw_col = {"stop": "#e74c3c", "hol": "#d35400", "off": T["muted"]}
        for r, x in enumerate(rows):
            if x.get("_nw"):
                kind = x["_nw"]
                dd = parse_date(x["date"])
                label = {"stop": "⛔ ΔΙΑΚΟΠΗ – δεν μετράει", "hol": "🎌 ΑΡΓΙΑ", "off": "😴 Ρεπό"}[kind]
                vals = [f"{GR_DAYS[dd.weekday()]} {fmt_date(x['date'])}", "", f"{label}: {x['reason']}" +
                        ("   (⚠ υπάρχουν εγγραφές εργασίας)" if x["worked"] and kind == "stop" else ""),
                        "", "", "", "", "", "", "", weather_short(p.get("weather", {}).get(x["date"])), ""]
                bgc = QColor(T["stop_bg"]) if kind == "stop" else None
                for col, v in enumerate(vals):
                    it = QTableWidgetItem(v)
                    it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    it.setForeground(QBrush(QColor(nw_col[kind])))
                    if col == 2:
                        fo = it.font(); fo.setBold(kind != "off"); it.setFont(fo)
                        it.setToolTip("Δεξί κλικ: αλλαγή αιτίας / αφαίρεση διακοπής" if kind == "stop" else
                                      "Δεξί κλικ: δήλωση διακοπής ή νέα εγγραφή αυτή την ημέρα")
                    if bgc is not None:
                        it.setBackground(QBrush(bgc))
                    self.log_tbl.setItem(r, col, it)
                continue
            t = c.by_id[x["task"]]
            nw, mh = entry_workers(x), man_hours(p, x)
            tw += nw
            tmh += mh
            pct = x.get("pct")
            prt = next((y for y in parts_of(t) if y["id"] == x.get("part")), None) if x.get("part") else None
            vals = [f"{GR_DAYS[parse_date(x['date']).weekday()]} {fmt_date(x['date'])}", c.unit_of(t),
                    t["name"] + (f"  ›  {path_str(prt)}" if prt else ""),
                    f"{float(x['qty']):g} {t.get('uom', '')}" if x.get("qty") else "—",
                    f"{pct}%" if pct not in (None, "", -1) else "", crew_text(x),
                    str(nw or ""), f"{entry_hours(p, x):g}" if nw else "", f"{mh:g}" if mh else "",
                    x.get("machines", ""),
                    weather_short(p.get("weather", {}).get(x["date"])), x.get("notes", "").replace("\n", " ")]
            for col, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if col in (3, 4, 6, 7, 8):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col in self.LOG_EDIT and not self.readonly and not (col == 3 and not float(t.get("qty_total") or 0)):
                    it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
                    it.setToolTip("✏️ Διπλό κλικ ή απλώς πληκτρολογήστε για αλλαγή")
                else:
                    it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 5 and crew_lines(x):
                    it.setToolTip("\n".join(f"• {y.get('sub') or '—'} · {y.get('trade') or 'άτομα'}: {int(y['n'])} άτ. × "
                                            f"{float(y.get('hours') or 0) or entry_hours(p, x):g} ώρ."
                                            for y in crew_lines(x)))
                self.log_tbl.setItem(r, col, it)
        table_resort(self.log_tbl)
        table_autosize_once(self.log_tbl)
        self.log_tbl.blockSignals(False)
        ns = sum(1 for _d, k, _w in nwd if k == "stop")
        nh = sum(1 for _d, k, _w in nwd if k == "hol")
        self.lbl_log.setText(f"{n_entries} εγγραφές  ·  σύνολο ανθρωποημερών: {tw}  ·  ανθρωποώρες: {tmh:g}  ·  "
                             f"{hours_text(p)}" + (f"  ·  ⛔ {ns} διακοπές" if ns else "") +
                             (f"  ·  🎌 {nh} αργίες" if nh else ""))

    def _apply_log(self, e, done):
        p = self.project
        t = self.calc.by_id[e["task"]]
        d = parse_date(e["date"])
        part = next((x for x in parts_of(t) if x["id"] == e.get("part")), None) if e.get("part") else None
        if part is not None:
            if not part.get("start") or parse_date(part["start"]) > d:
                part["start"] = d.isoformat()
            if e.get("pct", -1) not in (None, -1, ""):
                part["progress"] = int(e["pct"])
            if done:
                part["end"] = d.isoformat()
            sync_parts(t)
            return
        if not t.get("start") or parse_date(t["start"]) > d:
            t["start"] = d.isoformat()
        if e.get("pct", -1) not in (None, -1, ""):
            later = [x for x in p["log"] if x.get("task") == t["id"] and x is not e and x.get("pct", -1) not in (None, -1, "")
                     and x.get("date", "") > e["date"]]
            if not later:
                t["progress"] = int(e["pct"])
        if done:
            t["end"] = d.isoformat()

    def log_add(self, task_id=None, part_id=None):
        if self._ro():
            return
        if not self.project["tasks"]:
            QMessageBox.information(self, "Ημερολόγιο", "Προσθέστε πρώτα εργασίες.")
            return
        tid = task_id if isinstance(task_id, str) else None
        if not tid and self.tabs.currentWidget() is self.tab_tasks:
            t = self.selected_task(quiet=True)
            tid = t["id"] if t else None
        d = LogDialog(self, self.project, task_id=tid, part_id=part_id)
        if d.exec():
            e, done = d.result()
            self.project["log"].append(e)
            self._apply_log(e, done)
            self._stop_conflict(e)
            self._save()
            self.refresh()

    def log_copy(self):
        """📋 Αντίγραφο εγγραφής: ανοίγει γεμάτη (ίδια εργασία, φάση, προσωπικό, μηχανήματα, σημειώσεις) για αλλαγές."""
        if self._ro():
            return
        r = orig_row(self.log_tbl, self.log_tbl.currentRow())
        if not (0 <= r < len(getattr(self, "log_rows", []))):
            QMessageBox.information(self, "Ημερολόγιο", "Διαλέξτε πρώτα μια εγγραφή από τον πίνακα.")
            return
        src = self.log_rows[r]
        if src.get("_nw"):
            self._log_add_on(src["date"])
            return
        c = copy.deepcopy(src)
        c["id"] = new_id()
        for k in ("auto", "by", "_u"):
            c.pop(k, None)
        d = LogDialog(self, self.project, entry=c)
        d.setWindowTitle("📋 Αντίγραφο εγγραφής – αλλάξτε ό,τι θέλετε")
        if d.exec():
            e, done = d.result(c)
            self.project["log"].append(e)
            self._apply_log(e, done)
            self._stop_conflict(e)
            self._save()
            self.refresh()
            self.statusBar().showMessage(f"📋 Νέα εγγραφή από αντίγραφο: {fmt_date(e['date'])}", 6000)

    def _log_menu(self, pos):
        it_ = self.log_tbl.itemAt(pos)
        if it_ is None:
            return
        e = self._log_entry(it_.row())
        gpos = self.log_tbl.viewport().mapToGlobal(pos)
        if e is not None and e.get("_nw"):
            self._nw_menu(e, gpos)
            return
        m = QMenu(self)
        if e is not None and not self.readonly:
            d = e["date"]
            if any(x.get("date") == d for x in self.project.get("stop_days", [])):
                m.addAction("✔ Αφαίρεση διακοπής αυτής της ημέρας", lambda: self._stop_set(d, None))
            else:
                m.addAction(f"⛔ Δήλωση {fmt_date(d)} ως μη εργάσιμης…", lambda: self._stop_reason(d))
            m.addSeparator()
        m.addAction("✏️ Επεξεργασία", self.log_edit)
        m.addAction("📋 Αντιγραφή (Ctrl+D)", self.log_copy)
        m.addSeparator()
        m.addAction("🗑 Διαγραφή", self.log_delete)
        m.exec(gpos)

    def log_add_selected(self):
        t = self.selected_task()
        if t:
            self.log_add(t["id"])

    # ✏️ ημερολόγιο: γράφεις κατευθείαν στον πίνακα (ημερομηνία, ποσότητα, %, ώρες, μηχανήματα, σημειώσεις)
    LOG_EDIT = {0: "date", 3: "qty", 4: "pct", 7: "hours", 9: "machines", 11: "notes"}

    def _log_entry(self, row=None):
        r = orig_row(self.log_tbl, self.log_tbl.currentRow() if row is None else row)
        return self.log_rows[r] if 0 <= r < len(getattr(self, "log_rows", [])) else None

    def _log_nw_toggled(self, on):
        cfg = load_config(); cfg["log_nonwork"] = bool(on); save_config(cfg)
        self.refresh_log()

    def _log_dbl(self, idx):
        e = self._log_entry(idx.row())
        if e is not None and e.get("_nw"):
            self._nw_menu(e, QCursor.pos())
            return
        if idx.column() not in self.LOG_EDIT or self.readonly:
            self.log_edit()

    def _nw_menu(self, e, gpos):
        """Ενέργειες σε μη εργάσιμη ημέρα του ημερολογίου."""
        if self.readonly:
            return
        d = e["date"]
        m = QMenu(self)
        if e["_nw"] == "stop":
            m.addAction("✏️ Αλλαγή αιτίας διακοπής…", lambda: self._stop_reason(d))
            m.addAction("✔ Αφαίρεση διακοπής (η μέρα γίνεται εργάσιμη)", lambda: self._stop_set(d, None))
        else:
            m.addAction("⛔ Δήλωση διακοπής αυτή την ημέρα…", lambda: self._stop_reason(d))
        m.addSeparator()
        m.addAction("📓 Νέα εγγραφή αυτή την ημέρα…", lambda: self._log_add_on(d))
        m.exec(gpos)

    def _stop_set(self, d, reason):
        stops = self.project.setdefault("stop_days", [])
        ex = next((x for x in stops if x.get("date") == d), None)
        if reason is None:
            if ex:
                stops.remove(ex)
        elif ex:
            ex["reason"] = reason
        else:
            stops.append({"date": d, "reason": reason})
        self._after_action(f"⛔ {fmt_date(d)}: {reason} – η ημέρα δεν μετράει" if reason else
                           f"✔ {fmt_date(d)}: η διακοπή αφαιρέθηκε – η ημέρα μετράει κανονικά")

    def _stop_reason(self, d):
        ex = next((x for x in self.project.get("stop_days", []) if x.get("date") == d), None)
        txt, ok = QInputDialog.getText(self, "⛔ Διακοπή", f"Αιτία για {fmt_date(d)}:",
                                       text=(ex or {}).get("reason") or self._auto_reason(d) or "Βροχή")
        if ok and txt.strip():
            self._stop_set(d, " ".join(txt.split()))

    def _log_add_on(self, d):
        d_ = LogDialog(self, self.project)
        d_.de.setDate(qdate(parse_date(d)))
        if d_.exec():
            e, done = d_.result()
            self.project["log"].append(e)
            self._apply_log(e, done)
            self._stop_conflict(e)
            self._save()
            self.refresh()

    def _stop_conflict(self, e):
        """Γράφτηκε εργασία σε μέρα δηλωμένη ως διακοπή → ρωτά αν η διακοπή πρέπει να φύγει (αυτόματος συγχρονισμός)."""
        stops = self.project.get("stop_days", [])
        ex = next((x for x in stops if x.get("date") == e.get("date")), None)
        if ex and not e.get("auto") and ask(self, "⛔ Διακοπή", f"Η {fmt_date(e['date'])} είναι δηλωμένη ως διακοπή "
                                                              f"(«{ex.get('reason', '')}»).\n\nΔουλέψατε τελικά; "
                                                              "Να αφαιρεθεί η διακοπή ώστε η μέρα να μετράει;"):
            stops.remove(ex)

    def _log_cell_edited(self, it):
        col = it.column()
        if col not in self.LOG_EDIT or self.readonly:
            return
        r = orig_row(self.log_tbl, it.row())
        if not (0 <= r < len(getattr(self, "log_rows", []))):
            return
        e = self.log_rows[r]
        if e.get("_nw"):
            return
        txt = it.text().strip()
        field = self.LOG_EDIT[col]
        try:
            if field == "date":
                d = parse_user_date(txt.split(" ", 1)[-1] if txt[:1].isalpha() and " " in txt else txt)
                if d is None:
                    raise ValueError(txt)
                e["date"] = d.isoformat()
            elif field == "qty":
                e["qty"] = max(0.0, float(txt.split()[0].replace(",", "."))) if txt and txt != "—" else 0
            elif field == "pct":
                e["pct"] = max(0, min(100, int(round(float(txt.replace("%", "").replace(",", ".")))))) if txt else -1
            elif field == "hours":
                h = float(txt.replace(",", ".")) if txt else 0
                e["hours"] = h
                for y in e.get("crew_lines") or []:
                    y["hours"] = h
            else:
                e[field] = txt
        except (ValueError, IndexError):
            QMessageBox.information(self, "Ημερολόγιο", f"Δεν κατάλαβα την τιμή «{txt}».")
            QTimer.singleShot(0, self.refresh_log)
            return
        if field in ("date", "qty", "pct"):
            self._apply_log(e, False)
        self._save()
        QTimer.singleShot(0, self.refresh)
        self.statusBar().showMessage("✏️ Το ημερολόγιο ενημερώθηκε", 4000)

    def log_edit(self):
        r = orig_row(self.log_tbl, self.log_tbl.currentRow())
        if r < 0 or r >= len(getattr(self, "log_rows", [])):
            return
        e = self.log_rows[r]
        if e.get("_nw"):
            self._nw_menu(e, QCursor.pos())
            return
        d = LogDialog(self, self.project, entry=e)
        if self.readonly:
            d.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        if d.exec() and not self.readonly:
            new, done = d.result(e)
            e.clear(); e.update(new)
            self._apply_log(e, done)
            self._save()
            self.refresh()

    def log_delete(self):
        if self._ro():
            return
        r = orig_row(self.log_tbl, self.log_tbl.currentRow())
        if r < 0 or r >= len(getattr(self, "log_rows", [])):
            return
        if self.log_rows[r].get("_nw"):
            e = self.log_rows[r]
            if e["_nw"] == "stop" and ask(self, "Διακοπή", f"Αφαίρεση της διακοπής {fmt_date(e['date'])};"):
                self._stop_set(e["date"], None)
            return
        if ask(self, "Διαγραφή", "Διαγραφή της εγγραφής ημερολογίου;"):
            self.project["log"].remove(self.log_rows[r])
            self._save()
            self.refresh()

    # ── καιρός & διακοπές
    def refresh_weather(self):
        p = self.project
        w = p.get("weather", {})
        stops = {s["date"]: s for s in p.get("stop_days", [])}
        dates = sorted(set(w) | set(stops), reverse=True)
        self.w_dates = dates
        self.w_tbl.blockSignals(True)
        self.w_tbl.setRowCount(len(dates))
        rain, frost = float(p.get("rain_mm", 10)), float(p.get("frost_c", -3))
        for r, d in enumerate(dates):
            x = w.get(d, {})
            pd_ = parse_date(d)
            vals = [fmt_date(d), GR_DAYS[pd_.weekday()] if pd_ else "", wmo_text(x.get("code")) if x else "",
                    f"{x['tmax']:.1f}" if x.get("tmax") is not None else "",
                    f"{x['tmin']:.1f}" if x.get("tmin") is not None else "",
                    f"{x.get('precip', 0):.1f}" if x else ""]
            for col, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col in (3, 4, 5):
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 5 and x and x.get("precip", 0) >= rain:
                    it.setForeground(QBrush(QColor("#2e86de"))); fo = it.font(); fo.setBold(True); it.setFont(fo)
                if col == 4 and x and x.get("tmin") is not None and x["tmin"] <= frost:
                    it.setForeground(QBrush(QColor("#8e44ad"))); fo = it.font(); fo.setBold(True); it.setFont(fo)
                self.w_tbl.setItem(r, col, it)
            it = QTableWidgetItem("ΔΙΑΚΟΠΗ" if d in stops else "")
            it.setFlags((it.flags() | Qt.ItemFlag.ItemIsUserCheckable) & ~Qt.ItemFlag.ItemIsEditable)
            if self.readonly:
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if d in stops else Qt.CheckState.Unchecked)
            if d in stops:
                it.setForeground(QBrush(QColor("#c0392b")))
                for col in range(6):
                    self.w_tbl.item(r, col).setBackground(QBrush(QColor(T["stop_bg"])))
            self.w_tbl.setItem(r, 6, it)
            it = QTableWidgetItem(stops[d].get("reason", "") if d in stops else "")
            if d not in stops or self.readonly:
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.w_tbl.setItem(r, 7, it)
        table_resort(self.w_tbl)
        table_autosize_once(self.w_tbl)
        self.w_tbl.blockSignals(False)

    def _w_changed(self, item):
        if self.readonly:
            return
        r, col = orig_row(self.w_tbl, item.row()), item.column()
        if r >= len(self.w_dates):
            return
        d = self.w_dates[r]
        p = self.project
        stops = p.setdefault("stop_days", [])
        if col == 6:
            on = item.checkState() == Qt.CheckState.Checked
            ex = next((s for s in stops if s["date"] == d), None)
            if on and not ex:
                stops.append({"date": d, "reason": self._auto_reason(d) or "Ακατάλληλες συνθήκες"})
            elif not on and ex:
                stops.remove(ex)
            else:
                return
        elif col == 7:
            ex = next((s for s in stops if s["date"] == d), None)
            if ex:
                ex["reason"] = item.text().strip()
            else:
                return
        self._save()
        QTimer.singleShot(0, self.refresh)

    def _auto_reason(self, d):
        p = self.project
        x = p.get("weather", {}).get(d)
        if not x:
            return ""
        bits = []
        if x.get("precip", 0) >= float(p.get("rain_mm", 10)):
            bits.append(f"Βροχή {x['precip']:.1f} mm")
        if x.get("tmin") is not None and x["tmin"] <= float(p.get("frost_c", -3)):
            bits.append(f"Παγετός {x['tmin']:.1f}°C")
        code = x.get("code")
        if not bits and code is not None and int(code) >= 61:
            bits.append(wmo_plain(code))
        return ", ".join(bits)

    def _weather_range(self, p):
        today = dt.date.today()
        ds = [parse_date(t.get("start")) for t in p["tasks"]] + [parse_date(t.get("plan_start")) for t in p["tasks"]] + \
             [parse_date(x.get("date")) for x in p.get("log", [])] + [parse_date(x.get("date")) for x in p.get("stop_days", [])]
        ds = [d for d in ds if d and d <= today]
        s0 = min(ds) if ds else today - dt.timedelta(days=30)
        return max(s0, today - dt.timedelta(days=730)), today

    def weather_fetch(self, auto=False):
        """🌦 Καιρός για ΟΛΗ την περίοδο του έργου (και αναδρομικά). Στο παρασκήνιο, μόνο όσες ημέρες λείπουν."""
        if self.readonly or getattr(self, "_wx_busy", False):
            return
        p = self.project
        if not p.get("lat") or not p.get("lon"):
            if p.get("location"):
                try:
                    r = geocode(p["location"])
                    if r:
                        p["lat"], p["lon"] = f"{r[0]:.4f}", f"{r[1]:.4f}"
                except Exception:
                    pass
            if not p.get("lat"):
                if not auto and ask(self, "Καιρός", "Δεν έχει οριστεί τοποθεσία για το έργο.\nΆνοιγμα «Στοιχεία έργου» τώρα;"):
                    self.edit_project()
                return
        s0, today = self._weather_range(p)
        have = p.get("weather", {})
        recent = today - dt.timedelta(days=7)                # οι τελευταίες μέρες ξαναδιορθώνονται
        need = [s0 + dt.timedelta(days=i) for i in range((today - s0).days + 1)]
        need = [d for d in need if d.isoformat() not in have or d >= recent]
        if not need:
            if not auto:
                self.statusBar().showMessage("🌦 Ο καιρός είναι ήδη ενημερωμένος για όλο το έργο", 6000)
            return
        a, b = min(need), max(need)
        lat, lon, pid = float(p["lat"]), float(p["lon"]), p["id"]
        self._wx_busy = True
        if not auto:
            self.statusBar().showMessage(f"🌦 Λήψη καιρού {a:%d/%m/%Y} – {b:%d/%m/%Y}…")

        def done(w, e):
            self._wx_busy = False
            if e:
                if not auto:
                    QMessageBox.warning(self, "Καιρός", f"Αποτυχία λήψης καιρού (χρειάζεται internet):\n{e}")
                return
            pp = next((x for x in self.store.projects if x["id"] == pid), None)
            if pp is None or not w:
                return
            before = len(pp.get("weather", {}))
            pp.setdefault("weather", {}).update(w)
            self._save()
            self.refresh()
            added = len(pp["weather"]) - before
            self.statusBar().showMessage(f"🌦 Καιρός έργου: {len(pp['weather'])} ημέρες ({a:%d/%m/%Y} – {b:%d/%m/%Y})"
                                         + (f" · +{added} νέες" if added else ""), 8000)
            if not auto and ask(self, "Καιρός", f"Ο καιρός ενημερώθηκε για όλη την περίοδο του έργου.\n\n"
                                                "Να προταθούν ημέρες διακοπής (βροχή / παγετός);"):
                self.stop_suggest()
        self._bg_wx = run_bg(self, lambda: fetch_weather(lat, lon, a, b), done)

    def stop_suggest(self):
        if self._ro():
            return
        p, c = self.project, self.calc
        if not p.get("weather"):
            QMessageBox.information(self, "Πρόταση", "Πατήστε πρώτα «🌦 Λήψη καιρού».")
            return
        have = {s["date"] for s in p.get("stop_days", [])}
        rows = []
        for d in sorted(p["weather"]):
            pd_ = parse_date(d)
            if d in have or not pd_ or not is_work(pd_, c.mode):
                continue
            reason = self._auto_reason(d)
            x = p["weather"][d]
            if x.get("precip", 0) >= float(p.get("rain_mm", 10)) or \
                    (x.get("tmin") is not None and x["tmin"] <= float(p.get("frost_c", -3))):
                rows.append((f"{GR_DAYS[pd_.weekday()]} {fmt_date(d)}  –  {reason}", (d, reason)))
        if not rows:
            QMessageBox.information(self, "Πρόταση", "Δεν βρέθηκαν ημέρες με βροχή/παγετό πάνω από τα όρια του έργου.\n"
                                                    "(Όρια: Στοιχεία έργου → «Πρόταση διακοπής»)")
            return
        d = CheckListDialog(self, "Πρόταση ημερών διακοπής",
                            "Τσεκάρετε όσες ημέρες πράγματι ΔΕΝ δουλέψατε:", rows)
        if d.exec():
            for date_, reason in d.selected():
                p["stop_days"].append({"date": date_, "reason": reason})
            self._save()
            self.refresh()

    def stop_add(self):
        if self._ro():
            return
        dlg = QDialog(self); dlg.setWindowTitle("Ημέρα διακοπής")
        l = QFormLayout(dlg)
        de = make_date_edit(); l.addRow("Ημερομηνία:", de)
        ed = QLineEdit(); ed.setPlaceholderText("π.χ. Βροχή, αργία, απεργία…"); l.addRow("Αιτία:", ed)
        bb = ok_cancel(dlg, "Προσθήκη"); bb.accepted.connect(dlg.accept); l.addRow(bb)
        if dlg.exec():
            d = de.date().toString(Qt.DateFormat.ISODate)
            stops = self.project.setdefault("stop_days", [])
            if not any(s["date"] == d for s in stops):
                stops.append({"date": d, "reason": ed.text().strip() or self._auto_reason(d) or "Διακοπή"})
                self._save()
                self.refresh()

    def stop_remove(self):
        if self._ro():
            return
        r = orig_row(self.w_tbl, self.w_tbl.currentRow())
        if r < 0 or r >= len(self.w_dates):
            return
        d = self.w_dates[r]
        stops = self.project.get("stop_days", [])
        ex = next((s for s in stops if s["date"] == d), None)
        if ex:
            stops.remove(ex)
            self._save()
            self.refresh()

    # ── έργα
    def new_project(self):
        if self._ro():
            return
        cur = self.project
        reuse = cur.get("_placeholder") and not cur["tasks"]
        w = NewProjectWizard(self, cur if reuse else None)
        if not w.exec():
            return
        if w.msp:
            self.import_msp()
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            if reuse:
                w.build(cur)
                p = cur
            else:
                p = new_project()
                p["units"] = []
                w.build(p)
                self.store.projects.append(p)
        finally:
            QApplication.restoreOverrideCursor()
        self._save()
        self._fill_projects(self.store.projects.index(p))
        self.tabs.setCurrentWidget(self.tab_today)
        QTimer.singleShot(500, lambda: self.weather_fetch(True))
        self.statusBar().showMessage(f"✔ Το έργο «{p['name']}» είναι έτοιμο: {len(p['units'])} θεμέλια, "
                                     f"{len(p['tasks'])} εργασίες", 9000)

    def new_project_blank(self):
        if self._ro():
            return
        p = new_project()
        if ProjectDialog(self, p).exec():
            self.store.projects.append(p)
            self._save()
            self._fill_projects(len(self.store.projects) - 1)

    def edit_project(self):
        if self._ro():
            return
        i = self.cb_proj.currentIndex()
        if ProjectDialog(self, self.project).exec():
            self._save()
            self._fill_projects(i)
            QTimer.singleShot(300, lambda: self.weather_fetch(True))

    def duplicate_project(self):
        if self._ro():
            return
        p = copy.deepcopy(self.project)
        p["id"] = new_id()
        p["name"] += " (αντίγραφο)"
        idmap = {t["id"]: new_id() for t in p["tasks"]}
        for t in p["tasks"]:
            t["id"] = idmap[t["id"]]
            t["deps"] = [idmap.get(d, d) for d in t.get("deps", [])]
        for x in p["log"]:
            x["task"] = idmap.get(x.get("task"), x.get("task"))
        if ask(self, "Διπλότυπο", "Να μηδενιστούν πρόοδος, ημερομηνίες, ημερολόγιο και φωτογραφίες στο αντίγραφο;"):
            p["log"] = []
            p["stop_days"] = []
            for t in p["tasks"]:
                t.update(start="", end="", progress=0, photos=[])
                for ch in t["checklist"]:
                    ch["done"] = False
        self.store.projects.append(p)
        self._save()
        self._fill_projects(len(self.store.projects) - 1)

    def delete_project(self):
        if self._ro():
            return
        if len(self.store.projects) <= 1:
            QMessageBox.information(self, "Διαγραφή", "Υπάρχει μόνο ένα έργο – δημιουργήστε άλλο πρώτα.")
            return
        p = self.project
        if ask(self, "Διαγραφή έργου", f"Οριστική διαγραφή του έργου «{p['name']}» με {len(p['tasks'])} εργασίες;\n"
                                       "Δεν αναιρείται."):
            self.store.projects.remove(p)
            self._save()
            self._fill_projects(0)

    # ── εξαγωγές
    @staticmethod
    def _safe(s):
        return "".join(ch if ch.isalnum() or ch in " _-" else "_" for ch in s).strip() or "project"

    def _docs(self, name):
        d = os.path.join(os.path.expanduser("~"), "Documents")
        return os.path.join(d if os.path.isdir(d) else os.path.expanduser("~"), name)

    def _run_pdf(self, path, fn):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            fn()
        except PermissionError:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "PDF", "Το αρχείο είναι ανοιχτό σε άλλο πρόγραμμα. Κλείστε το και ξαναδοκιμάστε.")
            return
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "PDF", f"Σφάλμα δημιουργίας PDF:\n{ex}")
            return
        QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(f"PDF: {path}", 8000)
        self.open_file(path)

    def export_pdf(self):
        p = self.project
        o = PdfOptionsDialog(self, p, self.cur_unit())
        if not o.exec():
            return
        f, _ = QFileDialog.getSaveFileName(self, "Αποθήκευση PDF",
                                           self._docs(f"Report_{self._safe(p['name'])}_{dt.date.today():%Y%m%d}.pdf"),
                                           "PDF (*.pdf)")
        if not f:
            return
        f = f if f.lower().endswith(".pdf") else f + ".pdf"
        opts = {"unit": self.cur_unit() if o.chk_unit.isChecked() else None, "matrix": o.chk_matrix.isChecked(),
                "log": o.chk_log.isChecked(), "photos": o.chk_ph.isChecked()}
        self._run_pdf(f, lambda: build_full_pdf(f, self.store, p, opts))

    def _fit_proj_combo(self):
        """Το κουτί «Έργο» όσο φαρδύ χρειάζεται το όνομα (όχι άδειος χώρος) – ο υπόλοιπος χώρος για τις πληροφορίες."""
        cb = self.cb_proj
        fm = cb.fontMetrics()
        w = fm.horizontalAdvance(cb.currentText() or "Έργο") + 64
        scr = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        w = max(260, min(w, int(scr.width() * 0.42)))
        cb.setMinimumWidth(w)
        cb.setMaximumWidth(w)
        cb.setToolTip(cb.currentText())

    # ── 👁 Προβολή
    def _build_view_menu(self, m):
        cfg = load_config()

        def chk(menu, txt, on, fn, key=None, sc=None):
            a = QAction(txt, self)
            a.setCheckable(True)
            a.setChecked(on)
            if sc:
                a.setShortcut(QKeySequence(sc))
            a.toggled.connect(fn)
            menu.addAction(a)
            return a
        self.tb_main.setVisible(cfg.get("view_toolbar", True))
        self.statusBar().setVisible(cfg.get("view_statusbar", True))
        self.a_v_tb = chk(m, "🧰 Κύρια γραμμή εργαλείων", cfg.get("view_toolbar", True),
                          lambda on: self._view_set("view_toolbar", on, self.tb_main.setVisible))
        self.tb_main.visibilityChanged.connect(lambda v: self.a_v_tb.setChecked(v))
        chk(m, "📊 Γραμμή κατάστασης (κάτω)", cfg.get("view_statusbar", True),
            lambda on: self._view_set("view_statusbar", on, self.statusBar().setVisible))
        self.a_v_hdr = chk(m, "🏗 Γραμμή έργου (έργο / θεμέλιο / πληροφορίες)", cfg.get("view_header", True),
                           lambda on: self._view_set("view_header", on, self._set_header_visible))
        QTimer.singleShot(0, lambda: self._set_header_visible(cfg.get("view_header", True)))
        m.addSeparator()
        mt = m.addMenu("🗂 Καρτέλες")
        names = {"today": "🏠 Σήμερα", "tasks": "📋 Εργασίες", "bd": "🧩 Ανάλυση έργου", "units": "🧱 Θεμέλια",
                 "log": "📓 Ημερολόγιο", "crew": "👷 Προσωπικό", "charts": "📊 Διαγράμματα",
                 "weather": "🌦 Καιρός && Διακοπές", "library": "📚 Βιβλιοθήκη εργασιών", "schedule": "📅 Χρονοδιάγραμμα"}
        for k, w_ in sorted(self._tab_ids.items(), key=lambda kv: self.tabs.indexOf(kv[1])):
            chk(mt, names[k], self.tabs.isTabVisible(self.tabs.indexOf(w_)), lambda on, k=k: self._tab_show(k, on))
        mt.addSeparator()
        mt.addAction("👁 Εμφάνιση όλων", lambda: [self._tab_show(k, True, sync_menu=mt) for k in self._tab_ids])
        m.addSeparator()
        self.a_v_gantt = chk(m, "📊 Gantt στις Εργασίες", self.btn_gantt.isChecked(),
                             lambda on: (self.btn_gantt.setChecked(on), self.toggle_gantt()))
        self.btn_gantt.toggled.connect(lambda on: self.a_v_gantt.setChecked(on))
        chk(m, "🧩 Πάνελ ανάλυσης δεξιά στις Εργασίες", not self.btn_gantt.isChecked(),
            lambda on: self.parts.setVisible(on))
        chk(m, "⛔ Μη εργάσιμες ημέρες στο ημερολόγιο", self.ck_log_nw.isChecked(), self.ck_log_nw.setChecked)
        m.addAction("⊞ Άνοιγμα όλης της ανάλυσης", lambda: self._tasks_expand(True))
        m.addAction("⊟ Κλείσιμο της ανάλυσης", lambda: self._tasks_expand(False))
        m.addSeparator()
        mf = m.addMenu("🔠 Μέγεθος γραμμάτων")
        cur = int(cfg.get("font_pt", 10))
        from PyQt6.QtGui import QActionGroup
        grp = QActionGroup(self)
        for pt, lab in ((9, "Μικρά"), (10, "Κανονικά"), (11, "Μεγάλα"), (12, "Πολύ μεγάλα")):
            a = QAction(f"{tr(lab)} ({pt} pt)", self, checkable=True)
            a.setChecked(pt == cur)
            a.triggered.connect(lambda _=False, pt=pt: self._set_font(pt))
            grp.addAction(a)
            mf.addAction(a)
        mth = m.addMenu("🌓 Θέμα")
        grp2 = QActionGroup(self)
        for k, lab in (("auto", "🌓 Αυτόματο (όπως τα Windows)"), ("dark", "🌙 Σκούρο"), ("light", "☀ Φωτεινό")):
            a = QAction(lab, self, checkable=True)
            a.setChecked(cfg.get("theme", "auto") == k)
            a.triggered.connect(lambda _=False, k=k: self._set_theme(k))
            grp2.addAction(a)
            mth.addAction(a)
        mlg = m.addMenu("🌐 Γλώσσα / Language" if LANG == "el" else "🌐 Language / Γλώσσα")
        grp3 = QActionGroup(self)
        for k, lab in LANGS:
            a = QAction(lab, self, checkable=True)
            a.setChecked(LANG == k)
            a.triggered.connect(lambda _=False, k=k: self._set_lang(k))
            grp3.addAction(a)
            mlg.addAction(a)
        m.addSeparator()
        chk(m, "🖥 Πλήρης οθόνη", self.isFullScreen(), lambda on: self.showFullScreen() if on else self.showMaximized(),
            sc="F11")

    def _view_set(self, key, on, fn):
        fn(on)
        cfg = load_config(); cfg[key] = bool(on); save_config(cfg)

    def _set_header_visible(self, on):
        hp = self.cb_proj.parentWidget().layout().itemAt(0)
        lay = hp.layout() if hp is not None else None
        if lay is not None:
            for i in range(lay.count()):
                wd = lay.itemAt(i).widget()
                if wd is not None:
                    wd.setVisible(on)

    def _tab_show(self, key, on, sync_menu=None):
        w_ = self._tab_ids[key]
        self.tabs.setTabVisible(self.tabs.indexOf(w_), on)
        cfg = load_config()
        hid = set(cfg.get("tabs_hidden", ["bd", "units"]))
        (hid.discard if on else hid.add)(key)
        if not any(self.tabs.isTabVisible(self.tabs.indexOf(x)) for x in self._tab_ids.values()):
            self.tabs.setTabVisible(self.tabs.indexOf(self.tab_tasks), True)
            hid.discard("tasks")
        cfg["tabs_hidden"] = sorted(hid)
        save_config(cfg)
        if sync_menu is not None:
            for a in sync_menu.actions():
                if a.isCheckable():
                    a.blockSignals(True); a.setChecked(True); a.blockSignals(False)

    def _set_font(self, pt):
        cfg = load_config(); cfg["font_pt"] = pt; save_config(cfg)
        QApplication.instance().setFont(QFont("Segoe UI", pt))
        self._cols_fit_key = None
        self.refresh()
        self.statusBar().showMessage(f"🔠 Γράμματα {pt} pt", 4000)

    def _set_lang(self, k):
        if k == LANG and k == self.cfg.get("lang", "el"):
            return
        self.cfg["lang"] = k
        cfg = load_config(); cfg["lang"] = k; save_config(cfg)
        if ask(self, "🌐 Γλώσσα / Language", "Η νέα γλώσσα εφαρμόζεται με επανεκκίνηση.\nΝα γίνει επανεκκίνηση τώρα;"):
            self._restart()

    def _restart(self):
        self._save()
        if not self.readonly:
            remove_lock(self.store.dir, self.me)
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--no-splash"])
        self._closing_restart = True
        QApplication.quit()

    def _set_theme(self, k):
        if k == self.cfg.get("theme", "auto"):
            return
        self.cfg["theme"] = k
        cfg = load_config(); cfg["theme"] = k; save_config(cfg)
        if ask(self, "Θέμα", "Το νέο θέμα εφαρμόζεται πλήρως με επανεκκίνηση.\nΝα γίνει επανεκκίνηση τώρα;"):
            self._save()
            if not self.readonly:
                remove_lock(self.store.dir, self.me)
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "--no-splash"])
            self._closing_restart = True
            QApplication.quit()

    def _menu_export(self, m):
        """📤 Όλες οι εξαγωγές σε ένα μενού (μενού και γραμμή εργαλείων)."""
        mp = m.addMenu("📄 PDF Report")
        self._act(mp, "📄 Πλήρης αναφορά έργου…", self.export_pdf)
        self._act(mp, "📅 Εβδομαδιαία αναφορά…", self.export_weekly)
        self._act(m, "📊 Gantt (PDF)…", self.export_gantt)
        m.addSeparator()
        self._act(m, "📗 Excel…", self.export_excel)
        self._act(m, "📄 CSV…", self.export_csv)
        m.addSeparator()
        self._act(m, "🗄 Βάση έργου (SQLite – πλήρες αντίγραφο)…", self.db_export)
        self._act(m, "🧾 Έργο σε JSON (αντίγραφο / μεταφορά)…", self.export_json)

    def _menu_import(self, m):
        """📥 Όλες οι εισαγωγές σε ένα μενού."""
        self._act(m, "📅 Χρονοδιάγραμμα MS Project / Primavera (.mpp .xml .xer)…", lambda: self.import_msp(), True)
        m.addSeparator()
        self._act(m, "📗 Εργασίες από Excel…", self.import_excel, True)
        self._act(m, "📋 Πρότυπο Excel για εισαγωγή (κενό αρχείο)…", self.excel_template)
        m.addSeparator()
        self._act(m, "🗄 Βάση έργου (SQLite) – άνοιγμα αντιγράφου…", self.db_import, True)
        self._act(m, "🧾 Έργο από JSON…", self.import_json, True)

    def export_gantt(self):
        p = self.project
        f, _ = QFileDialog.getSaveFileName(self, "Εξαγωγή Gantt (PDF)",
                                           self._docs(f"Gantt_{self._safe(p['name'])}_{dt.date.today():%Y%m%d}.pdf"),
                                           "PDF (*.pdf)")
        if not f:
            return
        f = f if f.lower().endswith(".pdf") else f + ".pdf"
        self._run_pdf(f, lambda: build_gantt_pdf(f, p, self.cur_unit()))

    def export_weekly(self):
        p = self.project
        d = WeeklyDialog(self, p)
        if not d.exec():
            return
        d1, d2 = d.d1.date().toPyDate(), d.d2.date().toPyDate()
        f, _ = QFileDialog.getSaveFileName(self, "Εβδομαδιαία αναφορά",
                                           self._docs(f"Weekly_{self._safe(p['name'])}_{d1:%Y%m%d}-{d2:%Y%m%d}.pdf"),
                                           "PDF (*.pdf)")
        if not f:
            return
        f = f if f.lower().endswith(".pdf") else f + ".pdf"
        self._run_pdf(f, lambda: build_weekly_pdf(f, self.store, p, d1, d2, {"photos": d.chk_ph.isChecked()}))

    def export_excel(self):
        p = self.project
        f, _ = QFileDialog.getSaveFileName(self, "Εξαγωγή Excel", self._docs(f"{self._safe(p['name'])}.xlsx"),
                                           "Excel (*.xlsx)")
        if not f:
            return
        f = f if f.lower().endswith(".xlsx") else f + ".xlsx"
        try:
            excel_export(f, p)
        except PermissionError:
            QMessageBox.critical(self, "Excel", "Το αρχείο είναι ανοιχτό στο Excel. Κλείστε το και ξαναδοκιμάστε.")
            return
        self.statusBar().showMessage(f"Excel: {f}", 8000)
        self.open_file(f)

    def excel_template(self):
        f, _ = QFileDialog.getSaveFileName(self, "Πρότυπο Excel", self._docs("SiteLeader_Πρότυπο.xlsx"),
                                           "Excel (*.xlsx)")
        if f:
            f = f if f.lower().endswith(".xlsx") else f + ".xlsx"
            excel_template(f)
            self.open_file(f)

    # ── 📅 χρονοδιάγραμμα MS Project
    def dragEnterEvent(self, e):
        u = [x.toLocalFile() for x in e.mimeData().urls()] if e.mimeData().hasUrls() else []
        if u and os.path.splitext(u[0])[1].lower().lstrip(".") in MSP_EXT:
            e.acceptProposedAction()

    def dropEvent(self, e):
        u = [x.toLocalFile() for x in e.mimeData().urls()]
        if u and self.tabs.currentWidget() is getattr(self, "tab_msp", None):
            self.viewer.user_opened = True
            self.viewer.load(u[0])
        elif u:
            QTimer.singleShot(50, lambda: self.import_msp(u[0]))

    def import_msp(self, path=None, update=False):
        if self._ro():
            return
        if not path:
            last = (self.project.get("schedule") or {}).get("file", "")
            start = os.path.dirname(last) if last and os.path.isdir(os.path.dirname(last)) else self._docs("")
            path, _ = QFileDialog.getOpenFileName(self, "📅 Χρονοδιάγραμμα (MS Project κ.ά.)", start, MSP_FILTER)
            if not path:
                return
        if not os.path.isfile(path):
            QMessageBox.warning(self, "Χρονοδιάγραμμα", f"Δεν βρέθηκε το αρχείο:\n{path}")
            return
        from PyQt6.QtWidgets import QProgressDialog
        pd = QProgressDialog("Άνοιγμα χρονοδιαγράμματος…", "", 0, 0, self)
        pd.setCancelButton(None)
        pd.setWindowTitle("📅 Χρονοδιάγραμμα")
        pd.setWindowModality(Qt.WindowModality.WindowModal)
        pd.setMinimumDuration(0)
        pd.setMinimumWidth(460)
        pd.show()
        sig = self._msp_sig = _ProgSig(self)

        def on_msg(m, pct):
            pd.setLabelText(m)
            if pct is None:
                pd.setRange(0, 0)
            else:
                pd.setRange(0, 100)
                pd.setValue(int(pct))
        sig.msg.connect(on_msg)

        def done(s, ex):
            pd.close()
            if ex:
                QMessageBox.critical(self, "Χρονοδιάγραμμα",
                                     f"Δεν ήταν δυνατή η ανάγνωση του αρχείου:\n\n{ex}\n\n"
                                     "Συμβουλή: στο MS Project «Αρχείο → Αποθήκευση ως → XML» και ξαναδοκιμάστε με το .xml.")
                return
            self._msp_preview(s, path, update)
        self._msp_worker = run_bg(self, lambda: msp_read_cached(path, lambda m, pc=None: sig.msg.emit(m, pc)), done)

    def _msp_preview(self, s, path, update=False):
        cur = self.project
        if not msp_leaves(s):
            QMessageBox.warning(self, "Χρονοδιάγραμμα", "Το αρχείο δεν έχει εργασίες με ημερομηνίες.")
            return
        upd = update or any(t.get("msp_uid") for t in cur["tasks"])
        d = MspImportDialog(self, s, path, upd)
        if not d.exec():
            return
        o = d.opts()
        if o["update"] or (cur.get("_placeholder") and not cur["tasks"]):
            p = cur
        else:
            p = new_project()
        try:
            st = msp_apply(p, s, o, self.store.library)
        except Exception as ex:
            QMessageBox.critical(self, "Χρονοδιάγραμμα", f"Σφάλμα:\n{ex}")
            return
        if p not in self.store.projects:
            self.store.projects.append(p)
        self._save()
        self._fill_projects(self.store.projects.index(p))
        self.tabs.setCurrentWidget(self.tab_today)
        si = sched_info(p)
        msg = [f"✔ {' '.join(p['name'].split())}", "",
               f"📅 Έναρξη {si['start']:%d/%m/%Y}  →  Λήξη {si['finish']:%d/%m/%Y}" if si else "",
               f"🧱 {st['units']} θεμέλια / ζώνες  ·  {DAY_MODES[st['day_mode']]}"]
        if st["added"]:
            msg.append(f"➕ {st['added']} νέες εργασίες")
        if st["updated"]:
            msg.append(f"🔄 {st['updated']} ενημερώθηκαν ({st['moved']} με νέες ημερομηνίες)")
        if st["gone"]:
            msg.append(f"⚠ {st['gone']} εργασίες δεν υπάρχουν πια στο χρονοδιάγραμμα (δεν σβήστηκαν – δείτε τις)")
        msg += ["", "Τώρα πατάτε ▶ / ✔ στα πλακίδια όπως πάντα: η καμπύλη S, η καθυστέρηση και η εκτίμηση λήξης "
                    "βγαίνουν αυτόματα από το χρονοδιάγραμμα."]
        QMessageBox.information(self, "📅 Χρονοδιάγραμμα", "\n".join(x for x in msg if x is not None))
        QTimer.singleShot(400, lambda: self.weather_fetch(True))

    def import_excel(self):
        if self._ro():
            return
        f, _ = QFileDialog.getOpenFileName(self, "Εισαγωγή από Excel", "", "Excel (*.xlsx *.xlsm)")
        if not f:
            return
        chain = ask(self, "Εισαγωγή", "Να μπουν εξαρτήσεις με τη σειρά των γραμμών, ανά θεμέλιο;\n"
                                      "(Κάθε εργασία περιμένει την προηγούμενη του ίδιου θεμελίου)")
        try:
            n = excel_import(f, self.project, chain)
        except Exception as ex:
            QMessageBox.critical(self, "Εισαγωγή", f"Σφάλμα:\n{ex}")
            return
        self._save()
        self._fill_units()
        self.refresh()
        QMessageBox.information(self, "Εισαγωγή", f"Εισήχθησαν {n} εργασίες.")

    def export_csv(self):
        p, c = self.project, self.calc
        f, _ = QFileDialog.getSaveFileName(self, "Εξαγωγή CSV", self._docs(f"{self._safe(p['name'])}.csv"), "CSV (*.csv)")
        if not f:
            return
        with open(f, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["Θεμέλιο", "Εργασία", "Κατηγορία", "Βαρύτητα", "Μονάδα", "Ποσότητα", "Εκτελ.", "Έναρξη", "Λήξη",
                        "Ημέρες", "Προγρ. ημέρες", "Πρόοδος %", "Συμβολή %", "Κατάσταση"])
            for t in p["tasks"]:
                w.writerow([c.unit_of(t), t["name"], t.get("category", ""), wgt(t), t.get("uom", ""),
                            t.get("qty_total") or "", c.qty_done(t) or "", fmt_date(t.get("start")),
                            fmt_date(t.get("end")), c.days(t), c.plan_days(t) or "", c.progress(t),
                            f"{c.contribution(t, p['tasks']):.2f}".replace(".", ","), STATUS_LABEL[task_status(t)]])
        self.open_file(f)

    def export_json(self):
        p = self.project
        f, _ = QFileDialog.getSaveFileName(self, "Εξαγωγή έργου", self._docs(f"{self._safe(p['name'])}.json"), "JSON (*.json)")
        if f:
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"app": APP_NAME, "version": APP_VERSION, "project": p}, fh, ensure_ascii=False, indent=1)
            self.statusBar().showMessage(f"Εξήχθη: {f}", 6000)

    def import_json(self):
        if self._ro():
            return
        f, _ = QFileDialog.getOpenFileName(self, "Εισαγωγή έργου", "", "JSON (*.json)")
        if not f:
            return
        try:
            with open(f, "r", encoding="utf-8") as fh:
                d = json.load(fh)
            p = d.get("project", d)
            if "tasks" not in p or "name" not in p:
                raise ValueError("Δεν είναι αρχείο έργου SiteLeader / SiteProgress")
            p = migrate_project(p)
            p["id"] = new_id()
            self.store.projects.append(p)
            self._save()
            self._fill_projects(len(self.store.projects) - 1)
        except Exception as ex:
            QMessageBox.critical(self, "Εισαγωγή", f"Σφάλμα:\n{ex}")

    # ── ρυθμίσεις
    def settings(self):
        d = SettingsDialog(self, self.cfg)
        if not d.exec():
            return
        new = d.cfg
        old_dir = self.cfg["data_dir"]
        restart = (os.path.normcase(os.path.abspath(new["data_dir"])) != os.path.normcase(os.path.abspath(old_dir))
                   or bool(new.get("readonly")) != bool(self.cfg.get("readonly"))
                   or new.get("theme", "auto") != self.cfg.get("theme", "auto")
                   or new.get("lang", "el") != self.cfg.get("lang", "el"))
        if not restart:
            self._sync_teardown()
            self.cfg = new
            save_config(new)
            self._sync_setup()
            self.refresh()
            if new.get("sync_mode") in ("client", "host") and ask(self, "Κινητά", "Να εμφανιστεί το QR για σύνδεση κινητού;"):
                self.phone_dialog()
            return
        if os.path.normcase(os.path.abspath(new["data_dir"])) != os.path.normcase(os.path.abspath(old_dir)):
            target = os.path.join(new["data_dir"], DATA_NAME)
            if os.path.exists(target) or os.path.exists(os.path.join(new["data_dir"], OLD_DATA_NAME)):
                QMessageBox.information(self, "Φάκελος", "Ο φάκελος έχει ήδη δεδομένα SiteLeader – θα χρησιμοποιηθούν αυτά.")
            elif ask(self, "Φάκελος", "Ο νέος φάκελος είναι κενός.\nΝα αντιγραφούν εκεί τα τρέχοντα δεδομένα και οι φωτογραφίες;"):
                try:
                    self._save()
                    shutil.copy2(self.store.file, target)
                    shutil.copytree(self.store.pdir, os.path.join(new["data_dir"], PROJ_DIR), dirs_exist_ok=True)
                    src_ph = os.path.join(old_dir, "photos")
                    if os.path.isdir(src_ph):
                        shutil.copytree(src_ph, os.path.join(new["data_dir"], "photos"), dirs_exist_ok=True)
                except Exception as ex:
                    QMessageBox.critical(self, "Φάκελος", f"Αποτυχία αντιγραφής:\n{ex}")
                    return
        save_config(new)
        if not self.readonly:
            remove_lock(old_dir, self.me)
        QMessageBox.information(self, "Ρυθμίσεις", "Η εφαρμογή θα επανεκκινήσει για να εφαρμοστούν οι αλλαγές.")
        subprocess.Popen([sys.executable, os.path.abspath(__file__)])
        self._closing_restart = True
        QApplication.quit()

    # ── βιβλιοθήκη
    # ── 📋 πρότυπα σειράς
    def _fill_templates(self, select=None):
        if not hasattr(self, "tpl_list"):
            return
        self.tpl_list.clear()
        for t in store_templates(self.store):
            it = QListWidgetItem(f"📋 {t['name']}   ·   " + " → ".join(
                ("🧪 " if st.get("qc") else "") + st["name"] for st in t.get("steps", [])))
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            self.tpl_list.addItem(it)
            if t["id"] == select:
                self.tpl_list.setCurrentItem(it)

    def _tpl_sel(self):
        it = self.tpl_list.currentItem() if hasattr(self, "tpl_list") else None
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def _tpl_get(self, tid):
        return next((t for t in store_templates(self.store) if t["id"] == tid), None)

    def template_new(self, base=None):
        if self._ro():
            return
        d = TemplateEditDialog(self, base)
        if d.exec():
            t = d.result()
            t["id"] = t.get("id") if base is None and t.get("id") else new_id()
            store_templates(self.store).append(t)
            self._save(); self._fill_templates(t["id"])
            return t

    def template_edit(self):
        t = self._tpl_get(self._tpl_sel())
        if not t:
            return
        d = TemplateEditDialog(self, t)
        if self.readonly:
            d.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        if d.exec() and not self.readonly:
            t.clear(); t.update(d.result())
            self._save(); self._fill_templates(t["id"])

    def template_copy(self):
        t = self._tpl_get(self._tpl_sel())
        if t:
            b = copy.deepcopy(t); b["id"] = new_id(); b["name"] += " (2)"
            self.template_new(b)

    def template_delete(self):
        if self._ro():
            return
        t = self._tpl_get(self._tpl_sel())
        if t and ask(self, "Διαγραφή", f"Διαγραφή του προτύπου «{t['name']}»;\n(Δεν επηρεάζει τα έργα.)"):
            store_templates(self.store).remove(t)
            self._save(); self._fill_templates()

    def template_apply(self, tpl_id=None):
        if self._ro():
            return
        if not store_templates(self.store):
            QMessageBox.information(self, "Πρότυπα", "Δεν υπάρχουν πρότυπα – φτιάξτε ένα από τη «📚 Βιβλιοθήκη εργασιών».")
            return
        t0 = self.selected_task(quiet=True)
        d = TemplateApplyDialog(self, tpl_id, (t0 or {}).get("unit") or self.cur_unit())
        if not d.exec():
            return
        p = self.project
        ids, new = d.units()
        for nm in new:
            u = next((u for u in p["units"] if u["name"] == nm), None)
            if u is None:
                u = {"id": new_id(), "name": nm}
                if p.get("_placeholder") or (len(p["units"]) == 1 and not p["tasks"] and p["units"][0]["name"] == "Γενικά"):
                    p["units"] = []
                    p.pop("_placeholder", None)
                p["units"].append(u)
            ids.append(u["id"])
        made = apply_template(p, d.tpl(), ids, d.de.date().toPyDate(), d.cb_mode.currentIndex() == 1,
                              d.ck_skip.isChecked(), self.store.library)
        self._save()
        self._fill_units(self.cur_unit())
        self.refresh(made[0] if made else None)
        self.tabs.setCurrentWidget(self.tab_tasks)
        self.statusBar().showMessage(f"📋 Δημιουργήθηκαν {len(made)} εργασίες σε {len(ids)} θεμέλι"
                                     f"{'ο' if len(ids) == 1 else 'α'} – συνδεδεμένες στη σειρά, με ημερομηνίες", 9000)

    def _fill_library(self, select=None):
        L = self.store.library
        tb = self.lib_table
        if select is None:
            select = self._lib_row()
            select = None if select < 0 else select
        tb.clear()
        first = not getattr(self, "_lib_sized", False)
        for r, x in enumerate(L):
            row = SortItem(tb)
            row.setData(0, Qt.ItemDataRole.UserRole, r)
            vals = [x["name"], x.get("category", ""), str(x.get("weight", 5)), x.get("uom", ""),
                    f"{float(x.get('qty', 0) or 0):g}" if x.get("qty") else "—", f"{x.get('days', 1)} ημ.",
                    f"{len(x.get('checklist', []))} σημεία" if x.get("checklist") else "—"]
            for col, v in enumerate(vals):
                row.setText(col, v)
                if col >= 2:
                    row.setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
                if col == 6 and x.get("checklist"):
                    row.setToolTip(col, "\n".join("• " + c for c in x["checklist"]))
            row.setData(2, SORT_ROLE, wgt(x))
            row.setData(4, SORT_ROLE, float(x.get("qty", 0) or 0))
            row.setData(5, SORT_ROLE, int(x.get("days", 1) or 1))
            row.setData(6, SORT_ROLE, len(x.get("checklist", [])))
            if select is not None and r == select:
                tb.setCurrentItem(row)
        tree_resort(tb)
        self._fill_templates(self._tpl_sel())
        if first and L:
            self._lib_sized = True
            for k in range(1, 7):
                tb.resizeColumnToContents(k)
            tb.setColumnWidth(0, max(320, tb.sizeHintForColumn(0) + 20))

    def _lib_row(self):
        it = self.lib_table.currentItem() if hasattr(self, "lib_table") else None
        if it is None:
            return -1
        r = it.data(0, Qt.ItemDataRole.UserRole)
        return r if isinstance(r, int) and 0 <= r < len(self.store.library) else -1

    def _cats(self):
        return sorted({x.get("category", "") for x in self.store.library if x.get("category")})

    def lib_add(self):
        if self._ro():
            return
        d = LibraryItemDialog(self, None, self._cats())
        if d.exec():
            x = d.result()
            x["name"] = nice_name(x["name"])
            self.store.library.append(x)
            self._save(); self._fill_library(len(self.store.library) - 1); self._build_add_menu()

    def lib_edit(self):
        r = self._lib_row()
        if r < 0:
            return
        d = LibraryItemDialog(self, self.store.library[r], self._cats())
        if self.readonly:
            d.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        if d.exec() and not self.readonly:
            self.store.library[r] = d.result()
            self._save(); self._fill_library(r); self._build_add_menu()

    def lib_delete(self):
        if self._ro():
            return
        r = self._lib_row()
        if r >= 0 and ask(self, "Διαγραφή", f"Διαγραφή της «{self.store.library[r]['name']}» από το μενού;\n"
                                             "(Δεν επηρεάζει τα έργα.)"):
            del self.store.library[r]
            self._save(); self._fill_library(); self._build_add_menu()

    def lib_move(self, d):
        if self._ro():
            return
        r = self._lib_row()
        L = self.store.library
        if r < 0 or not (0 <= r + d < len(L)):
            return
        L[r], L[r + d] = L[r + d], L[r]
        self._save(); self._fill_library(r + d); self._build_add_menu()

    def lib_reset(self):
        if self._ro():
            return
        if ask(self, "Προεπιλογές", "Επαναφορά του μενού εργασιών στις αρχικές;"):
            self.store.data["library"] = copy.deepcopy(DEFAULT_LIBRARY)
            self._save(); self._fill_library(); self._build_add_menu()

    # ── βοήθεια
    def show_help(self):
        d = QDialog(self); d.setWindowTitle("Οδηγός χρήσης"); d.resize(700, 680)
        l = QVBoxLayout(d)
        tb = QTextBrowser(); tb.setHtml(tr(HELP_HTML) + f"<p><small>Δεδομένα: <code>{self.store.file}</code></small></p>")
        l.addWidget(tb)
        b = QPushButton("Κατάλαβα"); b.clicked.connect(d.accept); l.addWidget(b)
        d.exec()

    def show_about(self):
        QMessageBox.about(self, "Σχετικά", f"<h3>{APP_NAME} v{APP_VERSION}</h3>"
                          "<p>Παρακολούθηση προόδου εργασιών εργοταξίου: θεμέλια, ποσότητες, ημερολόγιο, "
                          "καμπύλη S, καιρός, φωτογραφίες, PDF & Excel.</p>"
                          f"<p>{CREDIT}<br>{TEAM}</p>")

    # ════════════ 1.2.0: ενέργειες με ένα κλικ, αναίρεση, οδηγός, συγχρονισμός, OTA ════════════
    def _after_action(self, msg="", t=None):
        self._save()
        self.refresh(t)
        if msg:
            self.statusBar().showMessage(msg, 7000)

    def do_start(self, t, date=None, commit=True):
        if self._ro():
            return False
        p = self.project
        ok, msg = op_start(p, t, date)
        if not ok and msg.startswith("qc:"):
            if not ask(self, "🧪 Ποιοτικός έλεγχος", "Δεν έχει περάσει ο έλεγχος:\n\n• " + "\n• ".join(msg[3:].split(" | ")) +
                       "\n\nΚανονικά η εργασία ξεκινά μόνο αφού περάσει.\nΝα ξεκινήσει παρ' όλα αυτά;"):
                return False
            ok, msg = op_start(p, t, date, True)
        if not ok and msg.startswith("deps:"):
            if not ask(self, "Εξαρτήσεις", "Πρώτα πρέπει να τελειώσουν:\n\n• " + "\n• ".join(msg[5:].split(" | ")) +
                       "\n\nΝα ξεκινήσει παρ' όλα αυτά;"):
                return False
            ok, msg = op_start(p, t, date, True)
        if ok and commit:
            self._after_action(msg, t)
        return ok

    def do_finish(self, t, date=None, commit=True):
        if self._ro():
            return False
        p = self.project
        op_ = [x for x in parts_of(t) if not x.get("end")]
        if op_ and not ask(self, "Ανάλυση", f"Η «{t['name']}» έχει {len(op_)} ανοιχτές υπο-εργασίες.\n\n"
                                            "Να κλείσουν όλες μαζί με την εργασία;"):
            return False
        if is_qc(t):
            d = QcResultDialog(self, t)
            if date:
                d.de.setDate(qdate(parse_date(date)))
            if not d.exec():
                return False
            st = d.apply()
            if st == "fail":
                auto_log(p, t, t["qc"]["date"], f"❌ Ο έλεγχος απέτυχε: {t['qc']['type']}" +
                         (f" ({t['qc']['value']})" if t["qc"].get("value") else ""))
                if not t.get("start"):
                    t["start"] = t["qc"]["date"]
                if commit:
                    self._after_action(f"❌ Απέτυχε: {t['name']} – οι επόμενες εργασίες περιμένουν νέο έλεγχο", t)
                return False
            date = date or t["qc"]["date"]
        ok, msg = op_finish(p, t, date)
        if not ok and msg.startswith("checklist:"):
            if not ChecklistDialog(self, t, Calc(p).unit_of(t)).exec():
                return False
            ok, msg = op_finish(p, t, date)
        if ok and commit:
            self._after_action(msg, t)
        return ok

    def do_next(self, uid):
        if self._ro():
            return
        p = self.project
        cur = unit_current(p, uid)
        if not cur:
            self.statusBar().showMessage("🎉 Όλες οι εργασίες του θεμελίου έχουν ολοκληρωθεί", 6000)
            return
        if task_status(cur) == "progress":
            if not self.do_finish(cur, commit=False):
                return
            nxt = unit_next_after(p, cur)
            if nxt:
                op_start(p, nxt, None, True)
                self._after_action(f"✔ {cur['name']}  →  ▶ {nxt['name']}", nxt)
            else:
                self._after_action(f"✔ {cur['name']} – το θεμέλιο ολοκληρώθηκε 🎉", cur)
        else:
            self.do_start(cur)

    def pick_tasks(self, mode):
        if self._ro():
            return
        p = self.project
        d = PickTasksDialog(self, p, mode)
        if not d.exec():
            return
        ids = d.selected()
        if not ids:
            return
        c = Calc(p)
        n = 0
        if mode == "start":
            waiting = [c.by_id[i] for i in ids if c.unfinished_deps(c.by_id[i])]
            if waiting and not ask(self, "Εξαρτήσεις", "Κάποιες εργασίες περιμένουν άλλες να τελειώσουν:\n\n• " +
                                   "\n• ".join(f"{c.unit_of(t)} · {t['name']}" for t in waiting) +
                                   "\n\nΝα ξεκινήσουν παρ' όλα αυτά;"):
                ids = [i for i in ids if c.by_id[i] not in waiting]
            for i in ids:
                ok, _m = op_start(p, c.by_id[i], d.date(), True)
                n += ok
            msg = f"▶ Ξεκίνησαν {n} εργασίες"
        else:
            for i in ids:
                n += self.do_finish(c.by_id[i], d.date(), commit=False)
            msg = f"✔ Ολοκληρώθηκαν {n} εργασίες"
        if n:
            self._after_action(msg)

    def quick_stop(self):
        if self._ro():
            return
        d = StopQuickDialog(self)
        if not d.exec():
            return
        date = d.de.date().toString(Qt.DateFormat.ISODate)
        stops = self.project.setdefault("stop_days", [])
        ex = next((s for s in stops if s.get("date") == date), None)
        if ex:
            ex["reason"] = d.reason
        else:
            stops.append({"date": date, "reason": d.reason})
        self._after_action(f"⛔ {fmt_date(date)}: {d.reason} – η ημέρα δεν μετράει")

    # ── ↶ αναίρεση / ↷ επανάληψη για ΟΛΗ την εφαρμογή (εργασίες, ανάλυση, ημερολόγιο, θεμέλια, καιρός,
    #    βιβλιοθήκη, πρότυπα, χρονοδιάγραμμα…): κάθε αποθήκευση είναι ένα βήμα
    def _diff_label(self, a_js, b_js):
        """Σύντομη περιγραφή της διαφοράς δύο καταστάσεων (για το ιστορικό)."""
        try:
            a, b = json.loads(a_js), json.loads(b_js)
        except Exception:
            return "αλλαγή"
        pa = {p["id"]: p for p in a.get("projects", [])}
        pb = {p["id"]: p for p in b.get("projects", [])}
        bits = []
        if set(pa) != set(pb):
            bits.append("έργα")
        for pid in set(pa) & set(pb):
            x, y = pa[pid], pb[pid]
            ta, tb_ = {t["id"]: t for t in x.get("tasks", [])}, {t["id"]: t for t in y.get("tasks", [])}
            add, rem = len(set(tb_) - set(ta)), len(set(ta) - set(tb_))
            if add:
                bits.append(f"+{add} εργασ{'ία' if add == 1 else 'ίες'}")
            if rem:
                bits.append(f"−{rem} εργασ{'ία' if rem == 1 else 'ίες'}")
            ch = [tb_[i]["name"] for i in set(ta) & set(tb_)
                  if {k: v for k, v in ta[i].items() if k != "_u"} != {k: v for k, v in tb_[i].items() if k != "_u"}]
            if ch:
                bits.append(f"«{ch[0][:28]}»" + (f" +{len(ch) - 1}" if len(ch) > 1 else ""))
            if [t["id"] for t in x.get("tasks", [])] != [t["id"] for t in y.get("tasks", [])] and not add and not rem:
                bits.append("σειρά")
            if len(x.get("log", [])) != len(y.get("log", [])):
                bits.append("ημερολόγιο")
            if x.get("units") != y.get("units"):
                bits.append("θεμέλια")
            if x.get("stop_days") != y.get("stop_days"):
                bits.append("διακοπές")
            if {k: v for k, v in x.items() if k not in ("tasks", "log", "units", "stop_days", "weather", "_u", "task_order", "log_order",
                                                                "unit_order", "_deleted")} != \
                    {k: v for k, v in y.items() if k not in ("tasks", "log", "units", "stop_days", "weather", "_u", "task_order", "log_order",
                                                                "unit_order", "_deleted")}:
                bits.append("στοιχεία έργου")
        if a.get("library") != b.get("library"):
            bits.append("βιβλιοθήκη")
        if a.get("templates") != b.get("templates"):
            bits.append("πρότυπα")
        return ", ".join(dict.fromkeys(bits)) or "αλλαγή"

    def _apply_state(self, state):
        pid = self.cur_pid
        self.store.data = json.loads(state)
        try:
            self.store.save()
        except Exception as ex:
            QMessageBox.critical(self, "Αναίρεση", f"Σφάλμα:\n{ex}")
            return False
        self._last_state = json.dumps(self.store.data, sort_keys=True, default=str)
        self._rebind(pid if any(p["id"] == pid for p in self.store.projects) else None)
        self.sync_soon()
        return True

    def undo(self, steps=1):
        if self._ro():
            return
        if not self.undo_stack:
            self.statusBar().showMessage("Δεν υπάρχει κάτι για αναίρεση", 4000)
            return
        steps = max(1, min(int(steps or 1), len(self.undo_stack)))
        cur = self._last_state
        label = ""
        for _ in range(steps):
            state, when = self.undo_stack.pop()
            label = self._diff_label(state, cur) if steps == 1 else label
            self.redo_stack.append((cur, dt.datetime.now()))
            cur = state
        if self._apply_state(cur):
            self.statusBar().showMessage(f"↶ Αναίρεση{f' {steps} βημάτων' if steps > 1 else ''}"
                                         f"{(': ' + label) if label else ''}   ·   ↷ Επανάληψη: Ctrl+Y", 6000)
        self._undo_ui()

    def redo(self):
        if self._ro():
            return
        if not self.redo_stack:
            self.statusBar().showMessage("Δεν υπάρχει κάτι για επανάληψη", 4000)
            return
        state, _w = self.redo_stack.pop()
        label = self._diff_label(self._last_state, state)
        self.undo_stack.append((self._last_state, dt.datetime.now()))
        if self._apply_state(state):
            self.statusBar().showMessage(f"↷ Επανάληψη: {label}", 6000)
        self._undo_ui()

    def _undo_ui(self):
        """Κατάσταση κουμπιών/μενού αναίρεσης-επανάληψης."""
        nu, nr = len(self.undo_stack), len(self.redo_stack)
        for a, n, base, key in ((getattr(self, "a_undo", None), nu, "↶ Αναίρεση", "Ctrl+Z"),
                                (getattr(self, "a_redo", None), nr, "↷ Επανάληψη", "Ctrl+Y")):
            if a is None:
                continue
            a.setEnabled(bool(n) and not self.readonly)
            a.setToolTip(f"{base} ({key}) · διαθέσιμα βήματα: {n}")
        for a, n in ((getattr(self, "m_undo", None), nu), (getattr(self, "m_redo", None), nr)):
            if a is not None:
                a.setEnabled(bool(n) and not self.readonly)

    def _fill_history(self):
        m = self.m_hist
        m.clear()
        if not self.undo_stack:
            a = m.addAction("(καμία αλλαγή ακόμα)")
            a.setEnabled(False)
            return
        cur = self._last_state
        items = []
        for k in range(len(self.undo_stack) - 1, max(-1, len(self.undo_stack) - 21), -1):
            st, when = self.undo_stack[k]
            items.append((len(self.undo_stack) - k, when, self._diff_label(st, cur)))
            cur = st
        for n, when, lab in items:
            a = m.addAction(f"↶ {when:%H:%M:%S}   {lab}" + (f"   ({n} βήματα πίσω)" if n > 1 else ""))
            a.triggered.connect(lambda _=False, n=n: self.undo(n))

    def _rebind(self, pid=None):
        pid = pid or self.cur_pid
        idx = next((i for i, p in enumerate(self.store.projects) if p["id"] == pid), 0)
        keep = self.cur_unit()
        self.cb_proj.blockSignals(True)
        self.cb_proj.clear()
        for p in self.store.projects:
            self.cb_proj.addItem(" ".join(p["name"].split()))
            self.cb_proj.setItemData(self.cb_proj.count() - 1, " ".join(p["name"].split()), Qt.ItemDataRole.ToolTipRole)
        self.cb_proj.setCurrentIndex(idx)
        self.cb_proj.blockSignals(False)
        self._fit_proj_combo()
        self.cur_pid = self.project["id"]
        self._fill_units(keep)
        self._fill_library()
        self._build_add_menu()
        self.refresh()

    # ── OTA ──
    def check_updates(self, manual=False):
        def done(r, e):
            self.cfg["last_update_check"] = time.time()
            try:
                save_config(self.cfg)
            except Exception:
                pass
            if e:
                if manual:
                    QMessageBox.warning(self, "Ενημερώσεις", f"Το GitHub δεν απαντά (internet;)\n{e}")
                return
            if r.get("url") and ver_key(r["version"]) > ver_key(APP_VERSION):
                self.update_info = r
                self.act_update.setText(f"🆕 Ενημέρωση v{r['version']}")
                self.act_update.setVisible(True)
                self.refresh()
                if manual:
                    self.do_update()
            elif manual:
                QMessageBox.information(self, "Ενημερώσεις", f"✔ Έχετε την τελευταία έκδοση (v{APP_VERSION}).")
        self._bg_upd = run_bg(self, check_latest_release, done)

    def do_update(self):
        u = getattr(self, "update_info", None)
        if not u:
            self.check_updates(True)
            return
        if not ask(self, "Νέα έκδοση", f"Νέα έκδοση {APP_NAME} v{u['version']} (τώρα v{APP_VERSION}).\n\n"
                   f"{u.get('notes', '')[:700]}\n\nΕνημέρωση τώρα; Η εφαρμογή θα ξανανοίξει μόνη της – "
                   "τα δεδομένα σας μένουν ως έχουν."):
            return
        here = os.path.dirname(os.path.abspath(__file__))
        dst = os.path.join(here, u["name"])

        def work():
            raw = http_call(u["url"], timeout=180)
            tmp = dst + ".part"
            with open(tmp, "wb") as f:
                f.write(raw)
            import py_compile
            py_compile.compile(tmp, doraise=True)
            os.replace(tmp, dst)
            return dst

        def done(r, e):
            QApplication.restoreOverrideCursor()
            if e:
                QMessageBox.critical(self, "Ενημέρωση", f"Η λήψη απέτυχε – τίποτα δεν άλλαξε.\n{e}")
                return
            if not self.readonly:
                remove_lock(self.store.dir, self.me)
            subprocess.Popen([sys.executable, r])
            self._closing_restart = True
            QApplication.quit()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        self.statusBar().showMessage(f"⬇ Λήψη v{u['version']}…")
        self._bg_dl = run_bg(self, work, done)

    # ── Συγχρονισμός / server ──
    def _sync_setup(self):
        self.sync_busy = False
        self.host = None
        mode = self.cfg.get("sync_mode", "off")
        if not hasattr(self, "sync_timer"):
            self.sync_timer = QTimer(self)
            self.sync_timer.timeout.connect(self.sync_now)
            self.sync_debounce = QTimer(self)
            self.sync_debounce.setSingleShot(True)
            self.sync_debounce.timeout.connect(self.sync_now)
        self.sync_timer.stop()
        if mode == "client" and self.cfg.get("server_url"):
            self.sync_timer.start(15000)
            self._sync_label("🔄 Σύνδεση…", "#2e86de")
            QTimer.singleShot(800, self.sync_now)
        elif mode == "host" and not self.readonly:
            self.bridge = GuiBridge()
            port = int(self.cfg.get("host_port") or SERVER_PORT)
            self.host = SiteServer(self.store, port, self.cfg.get("host_pin", ""), run=self.bridge.run,
                                   on_change=self._host_changed)
            try:
                self.host.serve(background=True)
                self._sync_label(f"📡 Server: {', '.join(local_ips()[:1]) or 'localhost'}:{port}", "#27ae60")
            except OSError as ex:
                self.host = None
                self._sync_label("🔴 Server: η θύρα είναι πιασμένη", "#c0392b")
                QMessageBox.warning(self, "Server", f"Δεν ξεκίνησε ο server στη θύρα {port}:\n{ex}")
        else:
            self._sync_label("📴 Χωρίς server", T["faint"])

    def _sync_teardown(self):
        if getattr(self, "sync_timer", None):
            self.sync_timer.stop()
        if self.host:
            self.host.stop()
            self.host = None

    def _sync_label(self, txt, color):
        self.btn_sync.setText(txt)
        self.btn_sync.setStyleSheet(f"QPushButton{{border:none;color:{color};font-weight:bold;padding:0 8px;}}")

    def sync_soon(self):
        if self.cfg.get("sync_mode") == "client" and self.cfg.get("server_url"):
            self.sync_debounce.start(1500)

    def _payload(self):
        d = dict(self.store.data)
        d["projects"] = [p for p in d.get("projects", []) if not (p.get("_placeholder") and not p.get("tasks"))]
        return json.dumps({"data": d}, ensure_ascii=False, default=str).encode("utf-8")

    def sync_now(self):
        if self.cfg.get("sync_mode") != "client" or self.sync_busy or not self.cfg.get("server_url"):
            return
        url = norm_url(self.cfg["server_url"])
        pin = self.cfg.get("server_pin", "")
        body = self._payload()
        pdir = os.path.join(self.store.dir, "photos")
        self.sync_busy = True

        def work():
            j = json.loads(http_call(url + "/api/sync", "POST", body, pin, self.me, timeout=40).decode("utf-8"))
            try:      # φωτογραφίες: ό,τι λείπει από τη μία πλευρά πάει στην άλλη
                remote = set(json.loads(http_call(url + "/api/photos", pin=pin).decode("utf-8")).get("files", []))
                local = set()
                for root, _d, fs in os.walk(pdir):
                    for f in fs:
                        local.add(os.path.relpath(os.path.join(root, f), self.store.dir).replace("\\", "/"))
                for rel in sorted(local - remote)[:50]:
                    with open(os.path.join(self.store.dir, rel), "rb") as f:
                        http_call(url + "/api/file?path=" + urllib.parse.quote(rel), "POST", f.read(), pin,
                                  ctype="application/octet-stream", timeout=60)
                for rel in sorted(remote - local)[:50]:
                    raw = http_call(url + "/files/" + urllib.parse.quote(rel), pin=pin, timeout=60)
                    full = os.path.join(self.store.dir, rel)
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                    with open(full, "wb") as f:
                        f.write(raw)
            except Exception:
                pass
            return j

        self._bg_sync = run_bg(self, work, self._sync_done)

    def _sync_done(self, j, err):
        self.sync_busy = False
        if err:
            code = getattr(err, "code", 0)
            if code == 401:
                self._sync_label("🔴 Λάθος PIN server", "#c0392b")
            else:
                self._sync_label("🟠 Εκτός σύνδεσης – θα ξαναδοκιμάσει", "#d68910")
            return
        if QApplication.activeModalWidget() is not None:
            QTimer.singleShot(3000, lambda: self._sync_done(j, None))
            return
        self._sync_apply(j.get("data") or {})
        self._sync_label(f"🟢 Συγχρονισμένο {dt.datetime.now():%H:%M}", "#27ae60")

    def _sync_apply(self, remote):
        local = self.store.data
        merged = merge(local, remote)
        real = [p for p in merged["projects"] if not (p.get("_placeholder") and not p["tasks"])]
        if real and len(real) < len(merged["projects"]):
            merged["projects"] = real
        if not merged["projects"]:
            merged["projects"] = local.get("projects", [])[:1]
        for p in merged["projects"]:
            migrate_project(p)
        migrate_library(merged.get("library", []))
        if json.dumps(local, sort_keys=True, default=str) == json.dumps(merged, sort_keys=True, default=str):
            return
        pid = self.cur_pid
        self.store.data = merged
        self.store.snapshot = copy.deepcopy(merged)
        if not self.readonly:
            self.store.save(stamp_changes=False)
        self._last_state = json.dumps(merged, sort_keys=True, default=str)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._undo_ui()
        self._rebind(pid)

    def _host_changed(self):
        self._last_state = json.dumps(self.store.data, sort_keys=True, default=str)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._undo_ui()
        QTimer.singleShot(0, lambda: self._rebind(self.cur_pid))

    def phone_dialog(self):
        mode = self.cfg.get("sync_mode", "off")
        if mode == "client" and self.cfg.get("server_url"):
            urls, pin = [norm_url(self.cfg["server_url"])], self.cfg.get("server_pin", "")
        elif mode == "host" and self.host:
            urls = [f"http://{ip}:{self.host.port}" for ip in local_ips()]
            pin = self.cfg.get("host_pin", "")
        else:
            if ask(self, "Κινητά", "Για να συνδεθούν κινητά χρειάζεται server:\n\n"
                                   "• μια πλακέτα Raspberry Pi / Luckfox (ανοιχτή 24/7), ή\n"
                                   "• αυτός ο υπολογιστής (όσο είναι ανοιχτός).\n\nΆνοιγμα ρυθμίσεων τώρα;"):
                self.settings()
            return
        PhoneDialog(self, urls, pin).exec()

    def closeEvent(self, ev):
        try:
            if not self.readonly:
                self._autosave_tick()
        except Exception:
            pass
        self._sync_teardown()
        if not self.readonly:
            remove_lock(self.store.dir, self.me)
        super().closeEvent(ev)


# ════════════════════════════════════════════════════════════════════
def logo_pixmap(size=128):
    """🎨 Λογότυπο SiteLeader: γερανός + «κτίριο» από μπάρες προόδου σε διαβάθμιση μπλε → πράσινο."""
    from PyQt6.QtGui import QPainter, QPen, QLinearGradient, QPainterPath
    from PyQt6.QtCore import QRectF, QPointF
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    pn = QPainter(pm)
    pn.setRenderHint(QPainter.RenderHint.Antialiasing)
    k = size / 132.0
    gr = QLinearGradient(0, 0, size * 0.4, size)
    gr.setColorAt(0, QColor("#2e86de")); gr.setColorAt(1, QColor("#10ac84"))
    path = QPainterPath(); path.addRoundedRect(QRectF(0, 0, size, size), 22 * k, 22 * k)
    pn.fillPath(path, gr)
    pen = QPen(QColor("white"), 4 * k); pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pn.setPen(pen)
    m = 34 * k
    pn.drawLine(QPointF(m, 112 * k), QPointF(m, 26 * k))
    pn.drawLine(QPointF(m + 10 * k, 112 * k), QPointF(m + 10 * k, 26 * k))
    pn.drawLine(QPointF(m - 14 * k, 26 * k), QPointF(116 * k, 26 * k))
    pn.setPen(QPen(QColor("white"), 2 * k))
    for i in range(4):
        yy = (106 - i * 20) * k
        pn.drawLine(QPointF(m, yy), QPointF(m + 10 * k, yy - 20 * k))
    pn.drawLine(QPointF(m + 5 * k, 14 * k), QPointF(116 * k, 26 * k))
    pn.drawLine(QPointF(m + 5 * k, 14 * k), QPointF(m - 14 * k, 26 * k))
    pn.drawLine(QPointF(98 * k, 26 * k), QPointF(98 * k, 52 * k))
    pn.setPen(Qt.PenStyle.NoPen); pn.setBrush(QColor("white"))
    pn.drawRect(QRectF(92 * k, 52 * k, 12 * k, 8 * k))
    for i, hh in enumerate((18, 30, 44)):
        pn.drawRoundedRect(QRectF((66 + i * 18) * k, (112 - hh) * k, 13 * k, hh * k), 1.5 * k, 1.5 * k)
    pn.setPen(QPen(QColor("white"), 3 * k))
    pn.drawLine(QPointF(14 * k, 116 * k), QPointF(118 * k, 116 * k))
    pn.end()
    return pm


class Splash(QWidget):
    """🎨 Οθόνη εκκίνησης με λογότυπο και μπάρα προόδου (κάθε άνοιγμα, μέχρι να ετοιμαστεί το παράθυρο)."""

    def __init__(self, note=""):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.SplashScreen |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(620, 380)
        self.v, self.target, self.text, self.note = 0.0, 0.0, tr("Εκκίνηση…"), tr(note)
        self.logo = logo_pixmap(132)
        scr = QApplication.primaryScreen().availableGeometry()
        self.move(scr.center().x() - 310, scr.center().y() - 190)
        self._t = QTimer(self)
        self._t.timeout.connect(self._tick)
        self._t.start(16)
        self._shine = 0
        self._t0 = time.time()

    def step(self, v, text):
        self.target, self.text = v, tr(text)
        for _ in range(6):
            self._tick()
            QApplication.processEvents()

    def _tick(self):
        self.v += (self.target - self.v) * 0.18 + 0.001
        self.v = min(self.v, self.target if self.target >= 1 else min(self.target, 0.995))
        self._shine = (self._shine + 8) % 700
        self.update()

    MIN_SECONDS = 3.5                   # η οθόνη εκκίνησης φαίνεται τουλάχιστον τόσο

    def finish(self, w, ms=600):
        """Γεμίζει ομαλά ως το 100% (τουλάχιστον MIN_SECONDS συνολικά) και ανοίγει το κεντρικό παράθυρο."""
        msgs = [(0.86, "Φόρτωση Gantt και αναφορών…"), (0.93, "Έλεγχος συγχρονισμού…"), (0.98, "Σχεδόν έτοιμο…"),
                (1.0, "✔ Έτοιμο – καλή δουλειά!")]
        left = max(1.0, self.MIN_SECONDS - (time.time() - self._t0))
        start_v, t0 = self.v, time.time()
        while True:
            f = min(1.0, (time.time() - t0) / left)
            ease = 1 - (1 - f) ** 2
            self.target = start_v + (1.0 - start_v) * ease
            self.text = next((m for lim, m in msgs if self.target <= lim + 1e-9), msgs[-1][1])
            self.v = max(self.v, self.target - 0.01)
            self._tick()
            QApplication.processEvents()
            if f >= 1.0:
                break
            time.sleep(0.016)
        self.v = self.target = 1.0
        self.text = msgs[-1][1]
        self.update()
        QTimer.singleShot(ms, lambda: (w.show(), w.raise_(), w.activateWindow(), self.close()))

    def paintEvent(self, e):
        from PyQt6.QtGui import QPainter, QLinearGradient, QPainterPath, QPen
        from PyQt6.QtCore import QRectF
        pn = QPainter(self)
        pn.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        path = QPainterPath(); path.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 16, 16)
        bg = QLinearGradient(0, 0, 0, H)
        bg.setColorAt(0, QColor("#0f1b2d")); bg.setColorAt(1, QColor("#13324f"))
        pn.fillPath(path, bg)
        pn.setPen(QPen(QColor("#2e86de"), 1)); pn.drawPath(path)
        pn.drawPixmap(44, 58, self.logo)

        def txt(x, y, s_, size, color, bold=False, align=Qt.AlignmentFlag.AlignLeft):
            f = QFont("Segoe UI", size); f.setBold(bold)
            pn.setFont(f); pn.setPen(QColor(color))
            pn.drawText(QRectF(x, y, W - x - 44 if align != Qt.AlignmentFlag.AlignHCenter else W, 40),
                        align | Qt.AlignmentFlag.AlignVCenter, s_)
        txt(206, 70, APP_NAME, 30, "#ffffff", True)
        txt(208, 114, "Πρόοδος εργασιών εργοταξίου", 13, "#9fc5e8")
        txt(208, 142, f"έκδοση {APP_VERSION}", 10, "#6c8db0")
        txt(44, 216, self.text, 11, "#e8f1fb", True)
        if self.note:
            txt(44, 238, self.note, 9, "#8fa9c4")
        bx, by, bw, bh = 44, 278, W - 88, 18
        trk = QPainterPath(); trk.addRoundedRect(QRectF(bx, by, bw, bh), 9, 9)
        pn.fillPath(trk, QColor("#1d2f45"))
        v = max(0.0, min(1.0, self.v))
        if v > 0:
            gr = QLinearGradient(bx, 0, bx + bw, 0)
            gr.setColorAt(0, QColor("#2e86de")); gr.setColorAt(1, QColor("#10ac84"))
            fill = QPainterPath(); fill.addRoundedRect(QRectF(bx, by, max(bh, bw * v), bh), 9, 9)
            pn.fillPath(fill, gr)
            sx = bx + (self._shine / 700.0) * bw * v
            sh = QLinearGradient(sx - 40, 0, sx + 40, 0)
            c0 = QColor(255, 255, 255, 0); c1 = QColor(255, 255, 255, 90)
            sh.setColorAt(0, c0); sh.setColorAt(0.5, c1); sh.setColorAt(1, c0)
            pn.save(); pn.setClipPath(fill); pn.fillRect(QRectF(sx - 40, by, 80, bh), sh); pn.restore()
        txt(44, 300, "Nikolaos K. Paridis (aka nikkpap)  ·  ALU DEV TEAM", 9, "#6c8db0")
        txt(44, 300, f"{int(v * 100)}%", 10, "#e8f1fb", True, Qt.AlignmentFlag.AlignRight)
        pn.end()


# ── μεταφράσεις: (ελληνικά, είδος, en, ro, de, fr, es, it) – τα μεγάλα κείμενα μόνο en (οι άλλες γλώσσες παίρνουν τα en)
_I18N_ROWS = [
    ('📅 Χρονοδιάγραμμα {0} – {1} (εκτίμηση {2})', '', '📅 Schedule {0} – {1} (estimate {2})', '📅 Grafic {0} – {1} (estimare {2})', '📅 Zeitplan {0} – {1} (Prognose {2})', '📅 Planning {0} – {1} (estimation {2})', '📅 Cronograma {0} – {1} (estimación {2})', '📅 Cronoprogramma {0} – {1} (stima {2})'),
    ('Η νέα γλώσσα εφαρμόζεται με επανεκκίνηση.\nΝα γίνει επανεκκίνηση τώρα;', '', 'The new language is applied after a restart.\nRestart now?', 'Noua limbă se aplică după repornire.\nRepornire acum?', 'Die neue Sprache wird nach einem Neustart übernommen.\nJetzt neu starten?', "La nouvelle langue s'applique après un redémarrage.\nRedémarrer maintenant ?", 'El nuevo idioma se aplica tras reiniciar.\n¿Reiniciar ahora?', 'La nuova lingua si applica dopo il riavvio.\nRiavviare ora?'),
    ('Θεμελίωση', '', 'Foundations', 'Fundații', 'Gründung', 'Fondations', 'Cimentación', 'Fondazioni'),
    ('Προετοιμασία', '', 'Preparation', 'Pregătire', 'Vorbereitung', 'Préparation', 'Preparación', 'Preparazione'),
    ('Χωματουργικά', '', 'Earthworks', 'Terasamente', 'Erdarbeiten', 'Terrassements', 'Movimiento de tierras', 'Movimenti terra'),
    ('Η/Μ', '', 'E/M', 'E/M', 'E/M', 'E/M', 'E/M', 'E/M'),
    ('Εξυγίανση αδρανή', '', 'Soil improvement with aggregates', 'Îmbunătățire teren cu agregate', 'Bodenaustausch mit Schotter', 'Substitution de sol en granulats', 'Mejora del terreno con áridos', 'Bonifica con inerti'),
    ('Τοποθέτηση ξυλοτύπου', '', 'Formwork installation', 'Montare cofraj', 'Schalung stellen', 'Pose du coffrage', 'Colocación de encofrado', 'Posa casseri'),
    ('Τοποθέτηση οπλισμού', '', 'Reinforcement installation', 'Montare armătură', 'Bewehrung verlegen', 'Pose des armatures', 'Colocación de armadura', 'Posa armature'),
    ('Τοποθέτηση αγκυρίων & γειώσεων', '', 'Anchor bolts & earthing installation', 'Montare buloane de ancorare & împământare', 'Ankerbolzen & Erdung setzen', "Pose des tiges d'ancrage & mise à la terre", 'Colocación de pernos de anclaje y puesta a tierra', 'Posa tirafondi e messa a terra'),
    ('Σκυροδέτηση', '', 'Concreting', 'Betonare', 'Betonieren', 'Bétonnage', 'Hormigonado', 'Getto del calcestruzzo'),
    ('Τοπογραφική χάραξη', '', 'Survey setting-out', 'Trasare topografică', 'Vermessung / Absteckung', 'Implantation topographique', 'Replanteo topográfico', 'Tracciamento topografico'),
    ('Εκσκαφή', '', 'Excavation', 'Săpătură', 'Aushub', 'Terrassement', 'Excavación', 'Scavo'),
    ('Επίχωση & συμπύκνωση', '', 'Backfilling & compaction', 'Umplutură & compactare', 'Verfüllung & Verdichtung', 'Remblai & compactage', 'Relleno y compactación', 'Rinterro e compattazione'),
    ('Σκυροδέτηση καθαριότητας', '', 'Blinding concrete', 'Beton de egalizare', 'Sauberkeitsschicht', 'Béton de propreté', 'Hormigón de limpieza', 'Magrone'),
    ('Αφαίρεση ξυλοτύπου', '', 'Formwork removal', 'Decofrare', 'Ausschalen', 'Décoffrage', 'Desencofrado', 'Disarmo casseri'),
    ('Συντήρηση σκυροδέματος', '', 'Concrete curing', 'Tratarea betonului', 'Nachbehandlung des Betons', 'Cure du béton', 'Curado del hormigón', 'Maturazione del calcestruzzo'),
    ('Κανάλια καλωδίων / σωληνώσεις', '', 'Cable trenches / ducts', 'Canale de cabluri / tubulaturi', 'Kabelkanäle / Leerrohre', 'Caniveaux de câbles / fourreaux', 'Canalizaciones de cables / tubos', 'Canali cavi / tubazioni'),
    ('Εκσκαφή στο σωστό βάθος', '', 'Excavation to the correct depth', 'Săpătură la adâncimea corectă', 'Aushub auf richtige Tiefe', 'Fouille à la bonne profondeur', 'Excavación a la profundidad correcta', 'Scavo alla quota corretta'),
    ('Διάστρωση σε στρώσεις ≤30 cm', '', 'Spreading in layers ≤30 cm', 'Așternere în straturi ≤30 cm', 'Einbau in Lagen ≤30 cm', 'Mise en œuvre en couches ≤30 cm', 'Extendido en capas ≤30 cm', 'Stesa in strati ≤30 cm'),
    ('Συμπύκνωση – δοκιμή πλάκας / Proctor OK', '', 'Compaction – plate load test / Proctor OK', 'Compactare – încercare cu placa / Proctor OK', 'Verdichtung – Plattendruckversuch / Proctor OK', 'Compactage – essai de plaque / Proctor OK', 'Compactación – ensayo de placa / Proctor OK', 'Compattazione – prova su piastra / Proctor OK'),
    ('Τοπογραφικός έλεγχος στάθμης', '', 'Survey level check', 'Verificare topografică a cotei', 'Höhenkontrolle (Vermessung)', 'Contrôle topographique du niveau', 'Control topográfico de cota', 'Controllo topografico della quota'),
    ('Διαστάσεις σύμφωνα με τα σχέδια', '', 'Dimensions according to the drawings', 'Dimensiuni conform planșelor', 'Maße gemäß Plänen', 'Dimensions conformes aux plans', 'Dimensiones según planos', 'Dimensioni secondo i disegni'),
    ('Κατακορυφότητα / ευστάθεια', '', 'Plumbness / stability', 'Verticalitate / stabilitate', 'Lotrechtheit / Standsicherheit', 'Aplomb / stabilité', 'Verticalidad / estabilidad', 'Verticalità / stabilità'),
    ('Καθαρισμός & λάδωμα', '', 'Cleaning & oiling', 'Curățare & ungere', 'Reinigen & Schalöl', 'Nettoyage & huilage', 'Limpieza y desencofrante', 'Pulizia e disarmante'),
    ('Διάμετροι & αποστάσεις σύμφωνα με τα σχέδια', '', 'Diameters & spacing according to the drawings', 'Diametre & distanțe conform planșelor', 'Durchmesser & Abstände gemäß Plänen', 'Diamètres & espacements conformes aux plans', 'Diámetros y separaciones según planos', 'Diametri e interassi secondo i disegni'),
    ('Επικαλύψεις – αποστατήρες', '', 'Concrete cover – spacers', 'Acoperiri – distanțieri', 'Betondeckung – Abstandhalter', 'Enrobage – cales', 'Recubrimientos – separadores', 'Copriferro – distanziatori'),
    ('Μήκη υπερκάλυψης', '', 'Lap lengths', 'Lungimi de suprapunere', 'Übergreifungslängen', 'Longueurs de recouvrement', 'Longitudes de solape', 'Lunghezze di sovrapposizione'),
    ('Παραλαβή από επίβλεψη', '', 'Acceptance by supervision', 'Recepție de către dirigenție', 'Abnahme durch die Bauleitung', "Réception par la maîtrise d'œuvre", 'Recepción por la supervisión', 'Accettazione da parte della DL'),
    ('Θέσεις αγκυρίων – τοπογραφικός έλεγχος', '', 'Anchor positions – survey check', 'Poziții buloane – verificare topografică', 'Ankerpositionen – Vermessungskontrolle', 'Positions des ancrages – contrôle topographique', 'Posiciones de anclajes – control topográfico', 'Posizioni tirafondi – controllo topografico'),
    ('Υψόμετρα αγκυρίων', '', 'Anchor levels', 'Cote buloane', 'Ankerhöhen', 'Niveaux des ancrages', 'Cotas de anclajes', 'Quote tirafondi'),
    ('Template / οδηγός στερεωμένος', '', 'Template / guide fixed', 'Șablon / ghidaj fixat', 'Schablone / Führung fixiert', 'Gabarit / guide fixé', 'Plantilla / guía fijada', 'Dima / guida fissata'),
    ('Συνέχεια γείωσης & αναμονές', '', 'Earthing continuity & starter bars', 'Continuitate împământare & mustăți', 'Durchgängigkeit der Erdung & Anschlüsse', 'Continuité de terre & attentes', 'Continuidad de tierra y esperas', 'Continuità di terra e riprese'),
    ('Δελτία αποστολής – κατηγορία σκυροδέματος', '', 'Delivery notes – concrete class', 'Avize de livrare – clasa betonului', 'Lieferscheine – Betonklasse', 'Bons de livraison – classe de béton', 'Albaranes – clase de hormigón', 'Bolle di consegna – classe del calcestruzzo'),
    ('Δόνηση', '', 'Vibration', 'Vibrare', 'Verdichten (Rütteln)', 'Vibration', 'Vibrado', 'Vibrazione'),
    ('Λήψη δοκιμίων', '', 'Taking test specimens', 'Prelevare probe', 'Probekörper entnehmen', "Prélèvement d'éprouvettes", 'Toma de probetas', 'Prelievo provini'),
    ('Τελείωμα επιφάνειας', '', 'Surface finishing', 'Finisarea suprafeței', 'Oberflächenbearbeitung', 'Finition de surface', 'Acabado de superficie', 'Finitura superficiale'),
    ('Έναρξη συντήρησης (curing)', '', 'Start of curing', 'Începerea tratării (curing)', 'Beginn der Nachbehandlung', 'Début de la cure', 'Inicio del curado', 'Inizio maturazione (curing)'),
    ('Εξυγίανση θεμελίων', '', 'Foundation soil improvement', 'Îmbunătățirea terenului de fundare', 'Bodenaustausch unter Fundamenten', 'Substitution du sol de fondation', 'Mejora del terreno de cimentación', 'Bonifica del piano di posa'),
    ('Έλεγχος φόρτισης πλάκας', '', 'Plate load test', 'Încercare cu placa', 'Plattendruckversuch', 'Essai de plaque', 'Ensayo de carga con placa', 'Prova di carico su piastra'),
    ('Έλεγχος συμπύκνωσης (κώνος άμμου)', '', 'Compaction test (sand cone)', 'Verificare compactare (con de nisip)', 'Verdichtungsprüfung (Sandersatz)', 'Contrôle de compactage (cône à sable)', 'Control de compactación (cono de arena)', 'Prova di compattazione (cono di sabbia)'),
    ('Έλεγχος οπλισμού', '', 'Reinforcement inspection', 'Verificare armătură', 'Bewehrungsabnahme', 'Contrôle des armatures', 'Inspección de armaduras', 'Controllo armature'),
    ('Λήψη δοκιμίων σκυροδέματος', '', 'Concrete test specimens', 'Probe de beton', 'Betonprobekörper', 'Éprouvettes de béton', 'Probetas de hormigón', 'Provini di calcestruzzo'),
    ('Φόρτιση πλάκας (Ev2)', '', 'Plate load (Ev2)', 'Încercare cu placa (Ev2)', 'Plattendruck (Ev2)', 'Essai de plaque (Ev2)', 'Carga con placa (Ev2)', 'Carico su piastra (Ev2)'),
    ('Κώνος άμμου (συμπύκνωση)', '', 'Sand cone (compaction)', 'Con de nisip (compactare)', 'Sandersatz (Verdichtung)', 'Cône à sable (compactage)', 'Cono de arena (compactación)', 'Cono di sabbia (compattazione)'),
    ('Έλεγχος οπλισμού (επίβλεψη)', '', 'Reinforcement inspection (supervision)', 'Verificare armătură (dirigenție)', 'Bewehrungsabnahme (Bauleitung)', "Contrôle des armatures (maîtrise d'œuvre)", 'Inspección de armaduras (supervisión)', 'Controllo armature (DL)'),
    ('Δοκίμια σκυροδέματος', '', 'Concrete specimens', 'Probe de beton', 'Betonprobekörper', 'Éprouvettes de béton', 'Probetas de hormigón', 'Provini di calcestruzzo'),
    ('Θέμελιο αποζεύκτη / εξοπλισμού', '', 'Disconnector / equipment foundation', 'Fundație separator / echipament', 'Fundament Trenner / Ausrüstung', 'Fondation sectionneur / équipement', 'Cimiento de seccionador / equipo', 'Fondazione sezionatore / apparecchiatura'),
    ('Θεμέλιο αποζεύκτη / εξοπλισμού', '', 'Disconnector / equipment foundation', 'Fundație separator / echipament', 'Fundament Trenner / Ausrüstung', 'Fondation sectionneur / équipement', 'Cimiento de seccionador / equipo', 'Fondazione sezionatore / apparecchiatura'),
    ('Ημερολογιακές ημέρες', '', 'Calendar days', 'Zile calendaristice', 'Kalendertage', 'Jours calendaires', 'Días naturales', 'Giorni di calendario'),
    ('Χωρίς Κυριακές (Δευ–Σαβ)', '', 'Without Sundays (Mon–Sat)', 'Fără duminici (Lun–Sâm)', 'Ohne Sonntage (Mo–Sa)', 'Sans dimanches (lun–sam)', 'Sin domingos (lun–sáb)', 'Senza domeniche (lun–sab)'),
    ('Μόνο εργάσιμες (Δευ–Παρ)', '', 'Working days only (Mon–Fri)', 'Doar zile lucrătoare (Lun–Vin)', 'Nur Werktage (Mo–Fr)', 'Jours ouvrés seulement (lun–ven)', 'Solo laborables (lun–vie)', 'Solo feriali (lun–ven)'),
    ('Δεν ξεκίνησε', '', 'Not started', 'Neînceput', 'Nicht begonnen', 'Non commencé', 'Sin iniciar', 'Non iniziato'),
    ('Σε εξέλιξη', '', 'In progress', 'În curs', 'In Arbeit', 'En cours', 'En curso', 'In corso'),
    ('Ολοκληρώθηκε', '', 'Completed', 'Finalizat', 'Abgeschlossen', 'Terminé', 'Terminado', 'Completato'),
    ('Δευ', '', 'Mon', 'Lun', 'Mo', 'lun', 'lun', 'lun'),
    ('Τρι', '', 'Tue', 'Mar', 'Di', 'mar', 'mar', 'mar'),
    ('Τετ', '', 'Wed', 'Mie', 'Mi', 'mer', 'mié', 'mer'),
    ('Πεμ', '', 'Thu', 'Joi', 'Do', 'jeu', 'jue', 'gio'),
    ('Παρ', '', 'Fri', 'Vin', 'Fr', 'ven', 'vie', 'ven'),
    ('Σαβ', '', 'Sat', 'Sâm', 'Sa', 'sam', 'sáb', 'sab'),
    ('Κυρ', '', 'Sun', 'Dum', 'So', 'dim', 'dom', 'dom'),
    ('Δευ {0}', '', 'Mon {0}', 'Lun {0}', 'Mo {0}', 'lun {0}', 'lun {0}', 'lun {0}'),
    ('Τρι {0}', '', 'Tue {0}', 'Mar {0}', 'Di {0}', 'mar {0}', 'mar {0}', 'mar {0}'),
    ('Τετ {0}', '', 'Wed {0}', 'Mie {0}', 'Mi {0}', 'mer {0}', 'mié {0}', 'mer {0}'),
    ('Πεμ {0}', '', 'Thu {0}', 'Joi {0}', 'Do {0}', 'jeu {0}', 'jue {0}', 'gio {0}'),
    ('Παρ {0}', '', 'Fri {0}', 'Vin {0}', 'Fr {0}', 'ven {0}', 'vie {0}', 'ven {0}'),
    ('Σαβ {0}', '', 'Sat {0}', 'Sâm {0}', 'Sa {0}', 'sam {0}', 'sáb {0}', 'sab {0}'),
    ('Κυρ {0}', '', 'Sun {0}', 'Dum {0}', 'So {0}', 'dim {0}', 'dom {0}', 'dom {0}'),
    ('{0} ημέρες με προσωπικό', '', '{0} days with personnel', '{0} zile cu personal', '{0} Tage mit Personal', '{0} jours avec personnel', '{0} días con personal', '{0} giorni con personale'),
    ('{0} εργολάβοι', '', '{0} subcontractors', '{0} subcontractanți', '{0} Subunternehmer', '{0} sous-traitants', '{0} subcontratistas', '{0} subappaltatori'),
    ('{0} ανθρωποημέρες', '', '{0} man-days', '{0} zile-om', '{0} Manntage', '{0} jours-homme', '{0} jornadas', '{0} giorni-uomo'),
    ('{0} ανθρωποώρες', '', '{0} man-hours', '{0} ore-om', '{0} Mannstunden', '{0} heures-homme', '{0} horas-hombre', '{0} ore-uomo'),
    ('Μ.Ο. {0} άτομα/ημέρα', '', 'Avg. {0} workers/day', 'Medie {0} persoane/zi', 'Ø {0} Personen/Tag', 'Moy. {0} personnes/jour', 'Media {0} personas/día', 'Media {0} persone/giorno'),
    ('{0} εγγραφές', '', '{0} entries', '{0} înregistrări', '{0} Einträge', '{0} saisies', '{0} entradas', '{0} voci'),
    ('σύνολο ανθρωποημερών: {0}', '', 'total man-days: {0}', 'total zile-om: {0}', 'Manntage gesamt: {0}', 'total jours-homme : {0}', 'total jornadas: {0}', 'totale giorni-uomo: {0}'),
    ('ανθρωποώρες: {0}', '', 'man-hours: {0}', 'ore-om: {0}', 'Mannstunden: {0}', 'heures-homme : {0}', 'horas-hombre: {0}', 'ore-uomo: {0}'),
    ('⛔ {0} διακοπές', '', '⛔ {0} stoppages', '⛔ {0} opriri', '⛔ {0} Stillstände', '⛔ {0} arrêts', '⛔ {0} paradas', '⛔ {0} fermi'),
    ('🎌 {0} αργίες', '', '🎌 {0} holidays', '🎌 {0} sărbători', '🎌 {0} Feiertage', '🎌 {0} jours fériés', '🎌 {0} festivos', '🎌 {0} festività'),
    ('📅 Λήξη {0} (σε {1} ημ.)', '', '📅 End {0} (in {1} d)', '📅 Sfârșit {0} (în {1} z)', '📅 Ende {0} (in {1} T)', '📅 Fin {0} (dans {1} j)', '📅 Fin {0} (en {1} d)', '📅 Fine {0} (tra {1} gg)'),
    ('📅 Λήξη {0} (πέρασε {1} ημ.)', '', '📅 End {0} ({1} d overdue)', '📅 Sfârșit {0} (depășit cu {1} z)', '📅 Ende {0} ({1} T überschritten)', '📅 Fin {0} (dépassée de {1} j)', '📅 Fin {0} (superado en {1} d)', '📅 Fine {0} (superata di {1} gg)'),
    ('📅 Λήξη {0} (σε {1} ημ.) → εκτίμηση {2}', '', '📅 End {0} (in {1} d) → estimate {2}', '📅 Sfârșit {0} (în {1} z) → estimare {2}', '📅 Ende {0} (in {1} T) → Prognose {2}', '📅 Fin {0} (dans {1} j) → estimation {2}', '📅 Fin {0} (en {1} d) → estimación {2}', '📅 Fine {0} (tra {1} gg) → stima {2}'),
    ('📅 Λήξη {0} (πέρασε {1} ημ.) → εκτίμηση {2}', '', '📅 End {0} ({1} d overdue) → estimate {2}', '📅 Sfârșit {0} (depășit cu {1} z) → estimare {2}', '📅 Ende {0} ({1} T überschritten) → Prognose {2}', '📅 Fin {0} (dépassée de {1} j) → estimation {2}', '📅 Fin {0} (superado en {1} d) → estimación {2}', '📅 Fine {0} (superata di {1} gg) → stima {2}'),
    ('🏁 Τέλος {0}', '', '🏁 Finished {0}', '🏁 Terminat {0}', '🏁 Fertig {0}', '🏁 Terminé {0}', '🏁 Terminado {0}', '🏁 Finito {0}'),
    ('Πρόγραμμα σήμερα: {0}%', '', 'Planned today: {0}%', 'Planificat azi: {0}%', 'Soll heute: {0}%', "Prévu aujourd'hui : {0}%", 'Previsto hoy: {0}%', 'Previsto oggi: {0}%'),
    ('⏳ Περιμένει: {0}', '', '⏳ Waiting for: {0}', '⏳ Așteaptă: {0}', '⏳ Wartet auf: {0}', '⏳ Attend : {0}', '⏳ Espera: {0}', '⏳ Attende: {0}'),
    ('Ξεκίνησε πριν ολοκληρωθούν: {0}', '', 'Started before these finished: {0}', 'A început înainte de finalizarea: {0}', 'Begonnen, bevor fertig waren: {0}', 'Commencée avant la fin de : {0}', 'Empezó antes de terminar: {0}', 'Iniziata prima del completamento di: {0}'),
    ('Μετά από:', '', 'After:', 'După:', 'Nach:', 'Après :', 'Después de:', 'Dopo:'),
    ('Τέλος → Έναρξη', '', 'Finish → Start', 'Sfârșit → Început', 'Ende → Anfang', 'Fin → Début', 'Fin → Inicio', 'Fine → Inizio'),
    ('Έναρξη → Έναρξη', '', 'Start → Start', 'Început → Început', 'Anfang → Anfang', 'Début → Début', 'Inicio → Inicio', 'Inizio → Inizio'),
    ('Τέλος → Τέλος', '', 'Finish → Finish', 'Sfârșit → Sfârșit', 'Ende → Ende', 'Fin → Fin', 'Fin → Fin', 'Fine → Fine'),
    ('Έναρξη → Τέλος', '', 'Start → Finish', 'Început → Sfârșit', 'Anfang → Ende', 'Début → Fin', 'Inicio → Fin', 'Inizio → Fine'),
    ('• {0}  (Τέλος → Έναρξη)', '', '• {0}  (Finish → Start)', '• {0}  (Sfârșit → Început)', '• {0}  (Ende → Anfang)', '• {0}  (Fin → Début)', '• {0}  (Fin → Inicio)', '• {0}  (Fine → Inizio)'),
    ('• {0}  (Έναρξη → Έναρξη)', '', '• {0}  (Start → Start)', '• {0}  (Început → Început)', '• {0}  (Anfang → Anfang)', '• {0}  (Début → Début)', '• {0}  (Inicio → Inicio)', '• {0}  (Inizio → Inizio)'),
    ('• {0}  (Τέλος → Τέλος)', '', '• {0}  (Finish → Finish)', '• {0}  (Sfârșit → Sfârșit)', '• {0}  (Ende → Ende)', '• {0}  (Fin → Fin)', '• {0}  (Fin → Fin)', '• {0}  (Fine → Fine)'),
    ('• {0}  (Έναρξη → Τέλος)', '', '• {0}  (Start → Finish)', '• {0}  (Început → Sfârșit)', '• {0}  (Anfang → Ende)', '• {0}  (Début → Fin)', '• {0}  (Inicio → Fin)', '• {0}  (Inizio → Fine)'),
    ('• {0}  (Τέλος → Έναρξη, {1} ημ.)', '', '• {0}  (Finish → Start, {1} d)', '• {0}  (Sfârșit → Început, {1} z)', '• {0}  (Ende → Anfang, {1} T)', '• {0}  (Fin → Début, {1} j)', '• {0}  (Fin → Inicio, {1} d)', '• {0}  (Fine → Inizio, {1} gg)'),
    ('• {0}  (Έναρξη → Έναρξη, {1} ημ.)', '', '• {0}  (Start → Start, {1} d)', '• {0}  (Început → Început, {1} z)', '• {0}  (Anfang → Anfang, {1} T)', '• {0}  (Début → Début, {1} j)', '• {0}  (Inicio → Inicio, {1} d)', '• {0}  (Inizio → Inizio, {1} gg)'),
    ('• {0}  (Τέλος → Τέλος, {1} ημ.)', '', '• {0}  (Finish → Finish, {1} d)', '• {0}  (Sfârșit → Sfârșit, {1} z)', '• {0}  (Ende → Ende, {1} T)', '• {0}  (Fin → Fin, {1} j)', '• {0}  (Fin → Fin, {1} d)', '• {0}  (Fine → Fine, {1} gg)'),
    ('• {0}  (Έναρξη → Τέλος, {1} ημ.)', '', '• {0}  (Start → Finish, {1} d)', '• {0}  (Început → Sfârșit, {1} z)', '• {0}  (Anfang → Ende, {1} T)', '• {0}  (Début → Fin, {1} j)', '• {0}  (Inicio → Fin, {1} d)', '• {0}  (Inizio → Fine, {1} gg)'),
    ('🎌 ΑΡΓΙΑ: {0}', '', '🎌 HOLIDAY: {0}', '🎌 SĂRBĂTOARE: {0}', '🎌 FEIERTAG: {0}', '🎌 JOUR FÉRIÉ : {0}', '🎌 FESTIVO: {0}', '🎌 FESTIVO: {0}'),
    ('😴 Ρεπό: {0}', '', '😴 Day off: {0}', '😴 Zi liberă: {0}', '😴 Ruhetag: {0}', '😴 Repos : {0}', '😴 Descanso: {0}', '😴 Riposo: {0}'),
    ('⛔ ΔΙΑΚΟΠΗ – δεν μετράει: {0}', '', '⛔ STOPPAGE – does not count: {0}', '⛔ OPRIRE – nu se socotește: {0}', '⛔ STILLSTAND – zählt nicht: {0}', '⛔ ARRÊT – ne compte pas : {0}', '⛔ PARADA – no cuenta: {0}', '⛔ FERMO – non conta: {0}'),
    ('Αργία (χρονοδιάγραμμα)', '', 'Holiday (schedule)', 'Sărbătoare (grafic)', 'Feiertag (Zeitplan)', 'Jour férié (planning)', 'Festivo (cronograma)', 'Festività (cronoprogramma)'),
    ('Βροχή', '', 'Rain', 'Ploaie', 'Regen', 'Pluie', 'Lluvia', 'Pioggia'),
    ('Παγετός', '', 'Frost', 'Îngheț', 'Frost', 'Gel', 'Helada', 'Gelo'),
    ("<b>📋 Σήμερα:</b> <span style='color:{0}'>τίποτα ακόμα</span>", '', "<b>📋 Today:</b> <span style='color:{0}'>nothing yet</span>", "<b>📋 Azi:</b> <span style='color:{0}'>nimic încă</span>", "<b>📋 Heute:</b> <span style='color:{0}'>noch nichts</span>", "<b>📋 Aujourd'hui :</b> <span style='color:{0}'>rien pour l'instant</span>", "<b>📋 Hoy:</b> <span style='color:{0}'>nada aún</span>", "<b>📋 Oggi:</b> <span style='color:{0}'>ancora niente</span>"),
    ('<b>📋 Σήμερα:</b> {0}', '', '<b>📋 Today:</b> {0}', '<b>📋 Azi:</b> {0}', '<b>📋 Heute:</b> {0}', "<b>📋 Aujourd'hui :</b> {0}", '<b>📋 Hoy:</b> {0}', '<b>📋 Oggi:</b> {0}'),
    ('Σβήνει έναρξη / τέλος / πρόοδο', '', 'Clears start / finish / progress', 'Șterge început / sfârșit / progres', 'Löscht Start / Ende / Fortschritt', 'Efface début / fin / avancement', 'Borra inicio / fin / avance', 'Cancella inizio / fine / avanzamento'),
    ('Ξεκινά σήμερα (σε ομάδα: όλες από κάτω)', '', 'Starts today (on a group: all below)', 'Începe azi (la grup: toate dedesubt)', 'Beginnt heute (bei Gruppe: alle darunter)', "Commence aujourd'hui (groupe : toutes dessous)", 'Empieza hoy (en grupo: todas debajo)', 'Inizia oggi (su gruppo: tutte sotto)'),
    ('Τελείωσε σήμερα (σε ομάδα: όλες από κάτω)', '', 'Finished today (on a group: all below)', 'S-a terminat azi (la grup: toate dedesubt)', 'Heute fertig (bei Gruppe: alle darunter)', "Terminé aujourd'hui (groupe : toutes dessous)", 'Terminó hoy (en grupo: todas debajo)', 'Finito oggi (su gruppo: tutte sotto)'),
    ('Ποσοστό προόδου', '', 'Progress percentage', 'Procent progres', 'Fortschritt in Prozent', "Pourcentage d'avancement", 'Porcentaje de avance', 'Percentuale di avanzamento'),
    ('Εγγραφή ημερολογίου', '', 'Diary entry', 'Înregistrare în jurnal', 'Tagebucheintrag', 'Saisie au journal', 'Entrada de diario', 'Voce di giornale'),
    ('✏ Διόρθωση', '', '✏ Edit', '✏ Editare', '✏ Bearbeiten', '✏ Modifier', '✏ Editar', '✏ Modifica'),
    ('Μετονομασία / βάρος (ή διπλό κλικ)', '', 'Rename / weight (or double-click)', 'Redenumire / pondere (sau dublu-clic)', 'Umbenennen / Gewicht (oder Doppelklick)', 'Renommer / poids (ou double-clic)', 'Renombrar / peso (o doble clic)', 'Rinomina / peso (o doppio clic)'),
    ('⬆ Ένα επίπεδο πάνω', '', '⬆ One level up', '⬆ Un nivel mai sus', '⬆ Eine Ebene höher', '⬆ Un niveau plus haut', '⬆ Un nivel arriba', '⬆ Un livello su'),
    ('Ανεβαίνει ένα επίπεδο (π.χ. η ΦΑΣΗ Γ από μέσα στη ΦΑΣΗ Β πάει δίπλα της) – ή σύρετε με το ποντίκι', '', 'Moves up one level (e.g. PHASE C from inside PHASE B goes next to it) – or drag with the mouse', 'Urcă un nivel (ex. FAZA C din FAZA B ajunge lângă ea) – sau trageți cu mouse-ul', 'Eine Ebene höher (z. B. PHASE C aus PHASE B kommt daneben) – oder mit der Maus ziehen', "Remonte d'un niveau (p. ex. PHASE C sortie de PHASE B se place à côté) – ou glissez à la souris", 'Sube un nivel (p. ej. FASE C dentro de FASE B pasa a su lado) – o arrastre con el ratón', 'Sale di un livello (es. FASE C da dentro FASE B va accanto) – o trascina con il mouse'),
    ('Διαγραφή υπο-εργασιών (οι εργασίες μένουν)', '', 'Delete sub-tasks (tasks remain)', 'Șterge sub-lucrările (lucrările rămân)', 'Teilarbeiten löschen (Arbeiten bleiben)', 'Supprimer les sous-tâches (les tâches restent)', 'Eliminar subtareas (las tareas quedan)', 'Elimina sotto-attività (le attività restano)'),
    ('Η ίδια ανάλυση και σε άλλες εργασίες', '', 'The same breakdown in other tasks too', 'Aceeași defalcare și în alte lucrări', 'Dieselbe Aufgliederung auch in anderen Arbeiten', "La même décomposition dans d'autres tâches", 'El mismo desglose en otras tareas', 'La stessa suddivisione anche in altre attività'),
    ('Πρόοδος εργασιών εργοταξίου', '', 'Site task progress', 'Progresul lucrărilor de șantier', 'Baustellen-Fortschritt', 'Avancement des travaux du chantier', 'Avance de obras', 'Avanzamento lavori di cantiere'),
    ('έκδοση {0}', '', 'version {0}', 'versiunea {0}', 'Version {0}', 'version {0}', 'versión {0}', 'versione {0}'),
    ('Προετοιμασία…', '', 'Preparing…', 'Pregătire…', 'Vorbereitung…', 'Préparation…', 'Preparando…', 'Preparazione…'),
    ('Χρειάζεται σύνδεση στο internet · 1–3 λεπτά', '', 'Internet connection required · 1–3 minutes', 'Necesită conexiune la internet · 1–3 minute', 'Internetverbindung nötig · 1–3 Minuten', 'Connexion internet requise · 1–3 minutes', 'Se necesita internet · 1–3 minutos', 'Serve la connessione internet · 1–3 minuti'),
    ('Έλεγχος εργαλείου εγκατάστασης (pip)…', '', 'Checking installer (pip)…', 'Verificare instalator (pip)…', 'Installer wird geprüft (pip)…', "Vérification de l'installateur (pip)…", 'Comprobando instalador (pip)…', 'Verifica installatore (pip)…'),
    ('Εγκατάσταση {0}/{1}:  {2}…', '', 'Installing {0}/{1}:  {2}…', 'Instalare {0}/{1}:  {2}…', 'Installation {0}/{1}:  {2}…', 'Installation {0}/{1} :  {2}…', 'Instalando {0}/{1}:  {2}…', 'Installazione {0}/{1}:  {2}…'),
    ('✔ Όλα έτοιμα – ξεκινάμε!', '', "✔ All set – let's go!", '✔ Totul e gata – pornim!', "✔ Alles bereit – los geht's!", "✔ Tout est prêt – c'est parti !", '✔ Todo listo – ¡vamos!', '✔ Tutto pronto – si parte!'),
    ('Κάποια πακέτα δεν εγκαταστάθηκαν…', '', 'Some packages were not installed…', 'Unele pachete nu s-au instalat…', 'Einige Pakete wurden nicht installiert…', "Certains paquets n'ont pas été installés…", 'Algunos paquetes no se instalaron…', 'Alcuni pacchetti non sono stati installati…'),
    ('☀ Αίθριος', '', '☀ Clear', '☀ Senin', '☀ Klar', '☀ Dégagé', '☀ Despejado', '☀ Sereno'),
    ('🌤 Λίγα σύννεφα', '', '🌤 Few clouds', '🌤 Puțini nori', '🌤 Leicht bewölkt', '🌤 Peu nuageux', '🌤 Pocas nubes', '🌤 Poco nuvoloso'),
    ('☁ Συννεφιά', '', '☁ Overcast', '☁ Înnorat', '☁ Bedeckt', '☁ Couvert', '☁ Nublado', '☁ Coperto'),
    ('🌫 Ομίχλη', '', '🌫 Fog', '🌫 Ceață', '🌫 Nebel', '🌫 Brouillard', '🌫 Niebla', '🌫 Nebbia'),
    ('🌦 Ψιχάλα', '', '🌦 Drizzle', '🌦 Burniță', '🌦 Nieselregen', '🌦 Bruine', '🌦 Llovizna', '🌦 Pioggerella'),
    ('🌧 Βροχή', '', '🌧 Rain', '🌧 Ploaie', '🌧 Regen', '🌧 Pluie', '🌧 Lluvia', '🌧 Pioggia'),
    ('❄ Χιόνι', '', '❄ Snow', '❄ Zăpadă', '❄ Schnee', '❄ Neige', '❄ Nieve', '❄ Neve'),
    ('🌧 Μπόρες', '', '🌧 Showers', '🌧 Averse', '🌧 Schauer', '🌧 Averses', '🌧 Chubascos', '🌧 Rovesci'),
    ('❄ Χιονόπτωση', '', '❄ Snowfall', '❄ Ninsoare', '❄ Schneefall', '❄ Chute de neige', '❄ Nevada', '❄ Nevicata'),
    ('⛈ Καταιγίδα', '', '⛈ Thunderstorm', '⛈ Furtună', '⛈ Gewitter', '⛈ Orage', '⛈ Tormenta', '⛈ Temporale'),
    ('κωδ. {0}', '', 'code {0}', 'cod {0}', 'Code {0}', 'code {0}', 'código {0}', 'codice {0}'),
    ('Νέο έργο', '', 'New project', 'Proiect nou', 'Neues Projekt', 'Nouveau projet', 'Nuevo proyecto', 'Nuovo progetto'),
    ('Το έργο μου', '', 'My project', 'Proiectul meu', 'Mein Projekt', 'Mon projet', 'Mi proyecto', 'Il mio progetto'),
    ('Το αρχείο δεν είναι βάση έργου SiteLeader', '', 'The file is not a SiteLeader project database', 'Fișierul nu este o bază de date SiteLeader', 'Die Datei ist keine SiteLeader-Projektdatenbank', "Le fichier n'est pas une base de projet SiteLeader", 'El archivo no es una base de proyecto SiteLeader', 'Il file non è un database di progetto SiteLeader'),
    ('⏰ {0}–{1} ({2} ώρ.)', '', '⏰ {0}–{1} ({2} h)', '⏰ {0}–{1} ({2} h)', '⏰ {0}–{1} ({2} Std.)', '⏰ {0}–{1} ({2} h)', '⏰ {0}–{1} ({2} h)', '⏰ {0}–{1} ({2} h)'),
    (' · Σάβ {0}–{1}', '', ' · Sat {0}–{1}', ' · Sâm {0}–{1}', ' · Sa {0}–{1}', ' · Sam {0}–{1}', ' · Sáb {0}–{1}', ' · Sab {0}–{1}'),
    ('άτομα', '', 'persons', 'persoane', 'Personen', 'personnes', 'personas', 'persone'),
    ('Διακοπή', '', 'Stoppage', 'Oprire', 'Stillstand', 'Arrêt', 'Parada', 'Fermo'),
    ('Κυριακή', '', 'Sunday', 'Duminică', 'Sonntag', 'Dimanche', 'Domingo', 'Domenica'),
    ('Σαββατοκύριακο', '', 'Weekend', 'Weekend', 'Wochenende', 'Week-end', 'Fin de semana', 'Fine settimana'),
    ('Η «{0}» είναι ήδη σε εξέλιξη', '', '"{0}" is already in progress', '„{0}” este deja în curs', '„{0}“ läuft bereits', '« {0} » est déjà en cours', '«{0}» ya está en curso', '«{0}» è già in corso'),
    ('▶ Έναρξη', '', '▶ Start', '▶ Început', '▶ Start', '▶ Début', '▶ Inicio', '▶ Inizio'),
    ('▶ Ξεκίνησε: {0}', '', '▶ Started: {0}', '▶ Început: {0}', '▶ Begonnen: {0}', '▶ Commencé : {0}', '▶ Iniciado: {0}', '▶ Iniziato: {0}'),
    ('Η «{0}» έχει ήδη ολοκληρωθεί', '', '"{0}" is already completed', '„{0}” este deja finalizată', '„{0}“ ist bereits abgeschlossen', '« {0} » est déjà terminée', '«{0}» ya está terminada', '«{0}» è già completata'),
    ('Ολοκλήρωση', '', 'Completion', 'Finalizare', 'Abschluss', 'Achèvement', 'Finalización', 'Completamento'),
    ('✔ Ολοκλήρωση', '', '✔ Completion', '✔ Finalizare', '✔ Abschluss', '✔ Achèvement', '✔ Finalización', '✔ Completamento'),
    ('✔ Ολοκληρώθηκε: {0}', '', '✔ Completed: {0}', '✔ Finalizat: {0}', '✔ Abgeschlossen: {0}', '✔ Terminé : {0}', '✔ Terminado: {0}', '✔ Completato: {0}'),
    ('Όλες οι εργασίες του θεμελίου έχουν ολοκληρωθεί 🎉', '', 'All tasks of the foundation are completed 🎉', 'Toate lucrările fundației sunt finalizate 🎉', 'Alle Arbeiten des Fundaments sind abgeschlossen 🎉', 'Toutes les tâches de la fondation sont terminées 🎉', 'Todas las tareas del cimiento están terminadas 🎉', 'Tutte le attività della fondazione sono completate 🎉'),
    ('✔ {0} – το θεμέλιο ολοκληρώθηκε 🎉', '', '✔ {0} – foundation completed 🎉', '✔ {0} – fundație finalizată 🎉', '✔ {0} – Fundament abgeschlossen 🎉', '✔ {0} – fondation terminée 🎉', '✔ {0} – cimiento terminado 🎉', '✔ {0} – fondazione completata 🎉'),
    ('Η εργασία δεν βρέθηκε (ίσως διαγράφηκε)', '', 'Task not found (maybe deleted)', 'Lucrarea nu a fost găsită (poate ștearsă)', 'Arbeit nicht gefunden (evtl. gelöscht)', 'Tâche introuvable (peut-être supprimée)', 'Tarea no encontrada (quizás eliminada)', 'Attività non trovata (forse eliminata)'),
    ('↶ Αναίρεση: {0}', '', '↶ Undo: {0}', '↶ Anulare: {0}', '↶ Rückgängig: {0}', '↶ Annuler : {0}', '↶ Deshacer: {0}', '↶ Annulla: {0}'),
    ('↶ Ξανά σε εξέλιξη: {0}', '', '↶ In progress again: {0}', '↶ Din nou în curs: {0}', '↶ Wieder in Arbeit: {0}', '↶ De nouveau en cours : {0}', '↶ De nuevo en curso: {0}', '↶ Di nuovo in corso: {0}'),
    ('↶ Αναίρεση έναρξης: {0}', '', '↶ Start undone: {0}', '↶ Început anulat: {0}', '↶ Start rückgängig: {0}', '↶ Début annulé : {0}', '↶ Inicio deshecho: {0}', '↶ Inizio annullato: {0}'),
    ('Λάθος σημείο ελέγχου', '', 'Wrong checkpoint', 'Punct de control greșit', 'Falscher Prüfpunkt', 'Point de contrôle erroné', 'Punto de control erróneo', 'Punto di controllo errato'),
    ('υπάρχει ήδη', '', 'already exists', 'există deja', 'existiert bereits', 'existe déjà', 'ya existe', 'esiste già'),
    ('Γράφτηκε – αλλά δεν κλείνει: ', '', 'Logged – but cannot close: ', 'Înregistrat – dar nu se poate închide: ', 'Eingetragen – kann aber nicht schließen: ', 'Enregistré – mais ne peut pas se clôturer : ', 'Registrado – pero no se puede cerrar: ', 'Registrato – ma non si può chiudere:'),
    ('📓 Γράφτηκε στο ημερολόγιο', '', '📓 Written to the diary', '📓 Scris în jurnal', '📓 Ins Tagebuch eingetragen', '📓 Inscrit au journal', '📓 Anotado en el diario', '📓 Scritto nel giornale'),
    ('Το έργο δεν βρέθηκε', '', 'Project not found', 'Proiectul nu a fost găsit', 'Projekt nicht gefunden', 'Projet introuvable', 'Proyecto no encontrado', 'Progetto non trovato'),
    ('Διαγράφηκε', '', 'Deleted', 'Șters', 'Gelöscht', 'Supprimé', 'Eliminado', 'Eliminato'),
    ('δεν υπήρχε', '', 'did not exist', 'nu exista', 'existierte nicht', "n'existait pas", 'no existía', 'non esisteva'),
    ('⛔ Ημέρα διακοπής {0}', '', '⛔ Stoppage day {0}', '⛔ Zi de oprire {0}', '⛔ Stillstandstag {0}', "⛔ Jour d'arrêt {0}", '⛔ Día de parada {0}', '⛔ Giorno di fermo {0}'),
    ('Αφαιρέθηκε', '', 'Removed', 'Eliminat', 'Entfernt', 'Retiré', 'Quitado', 'Rimosso'),
    ('Άγνωστη ενέργεια: {0}', '', 'Unknown action: {0}', 'Acțiune necunoscută: {0}', 'Unbekannte Aktion: {0}', 'Action inconnue : {0}', 'Acción desconocida: {0}', 'Azione sconosciuta: {0}'),
    ('ήδη εφαρμόστηκε', '', 'already applied', 'deja aplicat', 'bereits angewendet', 'déjà appliqué', 'ya aplicado', 'già applicato'),
    ('σφάλμα: {0}', '', 'error: {0}', 'eroare: {0}', 'Fehler: {0}', 'erreur : {0}', 'error: {0}', 'errore: {0}'),
    ('Η εργασία δεν βρέθηκε', '', 'Task not found', 'Lucrarea nu a fost găsită', 'Arbeit nicht gefunden', 'Tâche introuvable', 'Tarea no encontrada', 'Attività non trovata'),
    ('Λάθος PIN', '', 'Wrong PIN', 'PIN greșit', 'Falsche PIN', 'PIN erroné', 'PIN incorrecto', 'PIN errato'),
    ('χωρίς δεδομένα', '', 'no data', 'fără date', 'keine Daten', 'aucune donnée', 'sin datos', 'nessun dato'),
    ('κενή φωτογραφία', '', 'empty photo', 'fotografie goală', 'leeres Foto', 'photo vide', 'foto vacía', 'foto vuota'),
    ('🔴 Καθυστέρηση {0} ημ.', '', '🔴 Delay {0} d', '🔴 Întârziere {0} z', '🔴 Verzug {0} T', '🔴 Retard {0} j', '🔴 Retraso {0} d', '🔴 Ritardo {0} gg'),
    ('🟢 Εντός προγράμματος', '', '🟢 On schedule', '🟢 În grafic', '🟢 Im Zeitplan', '🟢 Dans les délais', '🟢 En plazo', '🟢 In linea con il programma'),
    ('✔ Ολοκληρώθηκε', '', '✔ Completed', '✔ Finalizat', '✔ Abgeschlossen', '✔ Terminé', '✔ Terminado', '✔ Completato'),
    ('ορίστηκε', '', 'set', 'setat', 'festgelegt', 'défini', 'definido', 'impostato'),
    ('χωρίς PIN', '', 'no PIN', 'fără PIN', 'ohne PIN', 'sans PIN', 'sin PIN', 'senza PIN'),
    ('{0} v{1} · δεδομένα: {2} · βάσεις έργων: {3}', '', '{0} v{1} · data: {2} · project databases: {3}', '{0} v{1} · date: {2} · baze proiecte: {3}', '{0} v{1} · Daten: {2} · Projektdatenbanken: {3}', '{0} v{1} · données : {2} · bases de projets : {3}', '{0} v{1} · datos: {2} · bases de proyectos: {3}', '{0} v{1} · dati: {2} · database progetti: {3}'),
    ('  ✔ {0}: {1}% · {2} εργασίες · {3} θεμέλια · {4} εγγραφές', '', '  ✔ {0}: {1}% · {2} tasks · {3} foundations · {4} entries', '  ✔ {0}: {1}% · {2} lucrări · {3} fundații · {4} înregistrări', '  ✔ {0}: {1}% · {2} Arbeiten · {3} Fundamente · {4} Einträge', '  ✔ {0} : {1}% · {2} tâches · {3} fondations · {4} saisies', '  ✔ {0}: {1}% · {2} tareas · {3} cimientos · {4} entradas', '  ✔ {0}: {1}% · {2} attività · {3} fondazioni · {4} voci'),
    ('ναι', '', 'yes', 'da', 'ja', 'oui', 'sí', 'sì'),
    ('όχι', '', 'no', 'nu', 'nein', 'non', 'no', 'no'),
    ('Δεν υπάρχουν δεδομένα ακόμα', '', 'No data yet', 'Încă nu există date', 'Noch keine Daten', 'Pas encore de données', 'Aún no hay datos', 'Ancora nessun dato'),
    ('Σελίδα {0}', '', 'Page {0}', 'Pagina {0}', 'Seite {0}', 'Page {0}', 'Página {0}', 'Pagina {0}'),
    ('  ·  ολοκληρώθηκε {0}', '', '  ·  completed {0}', '  ·  finalizat {0}', '  ·  abgeschlossen {0}', '  ·  terminé {0}', '  ·  terminado {0}', '  ·  completato {0}'),
    ('  ·  εκτίμηση λήξης {0} (+{1} ημ.)', '', '  ·  estimated finish {0} (+{1} d)', '  ·  finalizare estimată {0} (+{1} z)', '  ·  voraussichtliches Ende {0} (+{1} T)', '  ·  fin estimée {0} (+{1} j)', '  ·  fin estimado {0} (+{1} d)', '  ·  fine stimata {0} (+{1} gg)'),
    ('Χρονοδιάγραμμα', '', 'Schedule', 'Grafic', 'Zeitplan', 'Planning', 'Cronograma', 'Cronoprogramma'),
    ('Πηγή χρονοδιαγράμματος', '', 'Schedule source', 'Sursa graficului', 'Quelle des Zeitplans', 'Source du planning', 'Origen del cronograma', 'Origine del cronoprogramma'),
    ('Θεμέλιο', '', 'Foundation', 'Fundație', 'Fundament', 'Fondation', 'Cimiento', 'Fondazione'),
    ('Εργασία', '', 'Task', 'Lucrare', 'Arbeit', 'Tâche', 'Tarea', 'Attività'),
    ('Κατηγορία', '', 'Category', 'Categorie', 'Kategorie', 'Catégorie', 'Categoría', 'Categoria'),
    ('Βαρύτητα', '', 'Weight', 'Pondere', 'Gewichtung', 'Poids', 'Peso', 'Peso'),
    ('Μονάδα', '', 'Unit', 'Unitate', 'Einheit', 'Unité', 'Unidad', 'Unità'),
    ('Ποσότητα', '', 'Quantity', 'Cantitate', 'Menge', 'Quantité', 'Cantidad', 'Quantità'),
    ('Προγρ. Έναρξη', '', 'Plan start', 'Început planificat', 'Plan-Start', 'Début prévu', 'Inicio previsto', 'Inizio previsto'),
    ('Προγρ. Λήξη', '', 'Plan finish', 'Sfârșit planificat', 'Plan-Ende', 'Fin prévue', 'Fin prevista', 'Fine prevista'),
    ('Έναρξη', '', 'Start', 'Început', 'Start', 'Début', 'Inicio', 'Inizio'),
    ('Λήξη', '', 'Finish', 'Sfârșit', 'Ende', 'Fin', 'Fin', 'Fine'),
    ('Πρόοδος %', '', 'Progress %', 'Progres %', 'Fortschritt %', 'Avancement %', 'Avance %', 'Avanzamento %'),
    ('Χρονοδιάγραμμα (', 'f', 'Schedule (', 'Grafic (', 'Zeitplan (', 'Planning (', 'Cronograma (', 'Cronoprogramma ('),
    (');;MS Project (*.mpp *.xml *.mpx);;Όλα τα αρχεία (*.*)', 'f', ');;MS Project (*.mpp *.xml *.mpx);;All files (*.*)', ');;MS Project (*.mpp *.xml *.mpx);;Toate fișierele (*.*)', ');;MS Project (*.mpp *.xml *.mpx);;Alle Dateien (*.*)', ');;MS Project (*.mpp *.xml *.mpx);;Tous les fichiers (*.*)', ');;MS Project (*.mpp *.xml *.mpx);;Todos los archivos (*.*)', ');;MS Project (*.mpp *.xml *.mpx);;Tutti i file (*.*)'),
    ('Κατέβασμα Java… {0}', '', 'Downloading Java… {0}', 'Descărcare Java… {0}', 'Java wird heruntergeladen… {0}', 'Téléchargement de Java… {0}', 'Descargando Java… {0}', 'Download di Java… {0}'),
    ('Αποσυμπίεση Java…', '', 'Unpacking Java…', 'Dezarhivare Java…', 'Java wird entpackt…', 'Décompression de Java…', 'Descomprimiendo Java…', 'Decompressione di Java…'),
    ('Δεν κατέβηκε το Java ({0}). Ελέγξτε τη σύνδεση internet.', '', 'Java was not downloaded ({0}). Check your internet connection.', 'Java nu s-a descărcat ({0}). Verificați internetul.', 'Java wurde nicht geladen ({0}). Internetverbindung prüfen.', "Java n'a pas été téléchargé ({0}). Vérifiez la connexion internet.", 'Java no se descargó ({0}). Compruebe internet.', 'Java non è stato scaricato ({0}). Controlla la connessione.'),
    ('Εγκατάσταση αναγνώστη MS Project (μία φορά, 1–2 λεπτά)…', '', 'Installing MS Project reader (once, 1–2 minutes)…', 'Instalare cititor MS Project (o dată, 1–2 minute)…', 'MS-Project-Leser wird installiert (einmalig, 1–2 Min.)…', 'Installation du lecteur MS Project (une fois, 1–2 min)…', 'Instalando lector de MS Project (una vez, 1–2 min)…', 'Installazione lettore MS Project (una volta, 1–2 min)…'),
    ('Δεν εγκαταστάθηκε το πακέτο «mpxj». Χρειάζεται internet.', '', 'The "mpxj" package was not installed. Internet is required.', 'Pachetul „mpxj” nu s-a instalat. Necesită internet.', 'Paket „mpxj“ nicht installiert. Internet nötig.', "Le paquet « mpxj » n'a pas été installé. Internet requis.", 'El paquete «mpxj» no se instaló. Se necesita internet.', 'Il pacchetto «mpxj» non è stato installato. Serve internet.'),
    ('Κατέβασμα Java (μία φορά, ~45 MB)…', '', 'Downloading Java (once, ~45 MB)…', 'Descărcare Java (o dată, ~45 MB)…', 'Java wird geladen (einmalig, ~45 MB)…', 'Téléchargement de Java (une fois, ~45 Mo)…', 'Descargando Java (una vez, ~45 MB)…', 'Download di Java (una volta, ~45 MB)…'),
    ('Ανάγνωση χρονοδιαγράμματος…', '', 'Reading schedule…', 'Citire grafic…', 'Zeitplan wird gelesen…', 'Lecture du planning…', 'Leyendo cronograma…', 'Lettura del cronoprogramma…'),
    ('Η μορφή του αρχείου δεν αναγνωρίστηκε.', '', 'File format not recognised.', 'Formatul fișierului nu a fost recunoscut.', 'Dateiformat nicht erkannt.', 'Format de fichier non reconnu.', 'Formato de archivo no reconocido.', 'Formato del file non riconosciuto.'),
    ('Δεν υπάρχουν εργασίες για εκτύπωση', '', 'No tasks to print', 'Nicio lucrare de tipărit', 'Keine Arbeiten zum Drucken', 'Aucune tâche à imprimer', 'No hay tareas para imprimir', 'Nessuna attività da stampare'),
    ('Έναρξη – Λήξη', '', 'Start – Finish', 'Început – Sfârșit', 'Start – Ende', 'Début – Fin', 'Inicio – Fin', 'Inizio – Fine'),
    ('Διάρκ.', '', 'Dur.', 'Durată', 'Dauer', 'Durée', 'Dur.', 'Durata'),
    ('Γενικά', '', 'General', 'General', 'Allgemein', 'Général', 'General', 'Generale'),
    ('Δεν βρέθηκαν εργασίες με ημερομηνίες στο χρονοδιάγραμμα.', '', 'No dated tasks were found in the schedule.', 'Nu s-au găsit lucrări cu date în grafic.', 'Keine Arbeiten mit Datum im Zeitplan gefunden.', 'Aucune tâche datée trouvée dans le planning.', 'No se encontraron tareas con fechas en el cronograma.', 'Nessuna attività con date nel cronoprogramma.'),
    (');;Όλα τα αρχεία (*.*)', '', ');;All files (*.*)', ');;Toate fișierele (*.*)', ');;Alle Dateien (*.*)', ');;Tous les fichiers (*.*)', ');;Todos los archivos (*.*)', ');;Tutti i file (*.*)'),
    ('Όλες οι εικόνες (', '', 'All images (', 'Toate imaginile (', 'Alle Bilder (', 'Toutes les images (', 'Todas las imágenes (', 'Tutte le immagini ('),
    ('Μη έγκυρο SVG', '', 'Invalid SVG', 'SVG invalid', 'Ungültiges SVG', 'SVG invalide', 'SVG no válido', 'SVG non valido'),
    ('Η εικόνα δεν αναγνωρίζεται', '', 'Image not recognised', 'Imagine nerecunoscută', 'Bild nicht erkannt', 'Image non reconnue', 'Imagen no reconocida', 'Immagine non riconosciuta'),
    ('γράψτε π.χ. «Πτολ» και διαλέξτε από τη λίστα', '', 'type e.g. "Lond" and pick from the list', 'scrieți de ex. „Buc” și alegeți din listă', 'z. B. „Berl“ tippen und aus der Liste wählen', 'tapez p. ex. « Lyo » et choisissez dans la liste', 'escriba p. ej. «Mad» y elija de la lista', "scrivi ad es. «Mil» e scegli dall'elenco"),
    ('Αποθήκευση', '', 'Save', 'Salvare', 'Speichern', 'Enregistrer', 'Guardar', 'Salva'),
    ('Άκυρο', '', 'Cancel', 'Anulare', 'Abbrechen', 'Annuler', 'Cancelar', 'Annulla'),
    (' (μόνο ανάγνωση)', '', ' (read only)', ' (doar citire)', ' (nur lesen)', ' (lecture seule)', ' (solo lectura)', ' (sola lettura)'),
    ('Θεμέλιο / ζώνη:', '', 'Foundation / zone:', 'Fundație / zonă:', 'Fundament / Zone:', 'Fondation / zone :', 'Cimiento / zona:', 'Fondazione / zona:'),
    ('Εργασία:', '', 'Task:', 'Lucrare:', 'Arbeit:', 'Tâche :', 'Tarea:', 'Attività:'),
    ('Κατηγορία:', '', 'Category:', 'Categorie:', 'Kategorie:', 'Catégorie :', 'Categoría:', 'Categoria:'),
    ('1 = μικρή σημασία … 10 = πολύ μεγάλη σημασία στο σύνολο', '', '1 = low importance … 10 = very high importance overall', '1 = importanță mică … 10 = foarte mare în total', '1 = geringe … 10 = sehr hohe Bedeutung insgesamt', '1 = faible importance … 10 = très grande importance', '1 = poca importancia … 10 = muy grande en el total', '1 = poca importanza … 10 = molto grande sul totale'),
    ('Βαρύτητα (1–10):', '', 'Weight (1–10):', 'Pondere (1–10):', 'Gewichtung (1–10):', 'Poids (1–10) :', 'Peso (1–10):', 'Peso (1–10):'),
    ('— Όχι —', '', '— No —', '— Nu —', '— Nein —', '— Non —', '— No —', '— No —'),
    ('Ποιοτικός έλεγχος:', '', 'Quality check:', 'Control de calitate:', 'Qualitätsprüfung:', 'Contrôle qualité :', 'Control de calidad:', 'Controllo qualità:'),
    ('Ξεκίνησε στις:', '', 'Started on:', 'Început la:', 'Begonnen am:', 'Commencé le :', 'Iniciado el:', 'Iniziato il:'),
    ('Έναρξη:', '', 'Start:', 'Început:', 'Start:', 'Début :', 'Inicio:', 'Inizio:'),
    ('Ολοκληρώθηκε στις:', '', 'Completed on:', 'Finalizat la:', 'Abgeschlossen am:', 'Terminé le :', 'Terminado el:', 'Completato il:'),
    ('Λήξη:', '', 'Finish:', 'Sfârșit:', 'Ende:', 'Fin :', 'Fin:', 'Fine:'),
    ('Πρόοδος:', '', 'Progress:', 'Progres:', 'Fortschritt:', 'Avancement :', 'Avance:', 'Avanzamento:'),
    ('Διάρκεια:', '', 'Duration:', 'Durată:', 'Dauer:', 'Durée :', 'Duración:', 'Durata:'),
    ('Σημειώσεις:', '', 'Notes:', 'Note:', 'Notizen:', 'Notes :', 'Notas:', 'Note:'),
    ('τεμ.', '', 'pcs', 'buc.', 'Stk.', 'pcs', 'uds.', 'pz.'),
    ('Μονάδα μέτρησης:', '', 'Unit of measure:', 'Unitate de măsură:', 'Maßeinheit:', 'Unité de mesure :', 'Unidad de medida:', 'Unità di misura:'),
    ('— (χωρίς ποσότητα)', '', '— (no quantity)', '— (fără cantitate)', '— (ohne Menge)', '— (sans quantité)', '— (sin cantidad)', '— (senza quantità)'),
    ('Συνολική ποσότητα:', '', 'Total quantity:', 'Cantitate totală:', 'Gesamtmenge:', 'Quantité totale :', 'Cantidad total:', 'Quantità totale:'),
    ('Εκτελεσμένη (από ημερολόγιο): {0}', '', 'Executed (from diary): {0}', 'Executat (din jurnal): {0}', 'Ausgeführt (aus Tagebuch): {0}', 'Exécuté (journal) : {0}', 'Ejecutado (del diario): {0}', 'Eseguito (dal giornale): {0}'),
    ('Έχει πρόγραμμα', '', 'Has a schedule', 'Are grafic', 'Hat Zeitplan', 'A un planning', 'Tiene cronograma', 'Ha un programma'),
    ('Προγρ. έναρξη:', '', 'Plan start:', 'Început planificat:', 'Plan-Start:', 'Début prévu :', 'Inicio previsto:', 'Inizio previsto:'),
    (' ημέρες', '', ' days', ' zile', ' Tage', ' jours', ' días', ' giorni'),
    ('Προγρ. διάρκεια:', '', 'Plan duration:', 'Durată planificată:', 'Plan-Dauer:', 'Durée prévue :', 'Duración prevista:', 'Durata prevista:'),
    ('Προγρ. λήξη:', '', 'Plan finish:', 'Sfârșit planificat:', 'Plan-Ende:', 'Fin prévue :', 'Fin prevista:', 'Fine prevista:'),
    ('Ποσότητα && Πρόγραμμα', '', 'Quantity && schedule', 'Cantitate && grafic', 'Menge && Zeitplan', 'Quantité && planning', 'Cantidad && cronograma', 'Quantità && programma'),
    ('Εμφάνιση εργασιών από όλα τα θεμέλια', '', 'Show tasks of all foundations', 'Arată lucrările tuturor fundațiilor', 'Arbeiten aller Fundamente zeigen', 'Afficher les tâches de toutes les fondations', 'Mostrar tareas de todos los cimientos', 'Mostra le attività di tutte le fondazioni'),
    ('🔗 Σύνδεση με την επιλεγμένη:', '', '🔗 Link with the selected one:', '🔗 Legătură cu cea selectată:', '🔗 Verknüpfung mit der gewählten:', '🔗 Lien avec la tâche choisie :', '🔗 Vínculo con la seleccionada:', '🔗 Collegamento con quella scelta:'),
    (' εργάσιμες', '', ' working days', ' zile lucrătoare', ' Arbeitstage', ' jours ouvrés', ' días laborables', ' giorni lavorativi'),
    ('Καθυστέρηση (ή επικάλυψη με αρνητικό) σε εργάσιμες ημέρες', '', 'Lag (or overlap if negative) in working days', 'Decalaj (sau suprapunere dacă e negativ) în zile lucrătoare', 'Verzögerung (negativ = Überlappung) in Arbeitstagen', 'Décalage (négatif = chevauchement) en jours ouvrés', 'Desfase (negativo = solape) en días laborables', 'Ritardo (negativo = sovrapposizione) in giorni lavorativi'),
    ('Εξαρτήσεις', '', 'Dependencies', 'Dependențe', 'Abhängigkeiten', 'Dépendances', 'Dependencias', 'Dipendenze'),
    ('Νέο σημείο ελέγχου…', '', 'New checkpoint…', 'Punct de control nou…', 'Neuer Prüfpunkt…', 'Nouveau point de contrôle…', 'Nuevo punto de control…', 'Nuovo punto di controllo…'),
    ('✔ Όλα', '', '✔ All', '✔ Toate', '✔ Alle', '✔ Tous', '✔ Todos', '✔ Tutti'),
    ('Λίστα ελέγχου', '', 'Checklist', 'Listă de verificare', 'Checkliste', 'Liste de contrôle', 'Lista de control', 'Lista di controllo'),
    ('📷 Προσθήκη φωτογραφιών', '', '📷 Add photos', '📷 Adaugă fotografii', '📷 Fotos hinzufügen', '📷 Ajouter des photos', '📷 Añadir fotos', '📷 Aggiungi foto'),
    ('✏️ Λεζάντα', '', '✏️ Caption', '✏️ Legendă', '✏️ Bildtext', '✏️ Légende', '✏️ Pie de foto', '✏️ Didascalia'),
    ('🔍 Άνοιγμα', '', '🔍 Open', '🔍 Deschide', '🔍 Öffnen', '🔍 Ouvrir', '🔍 Abrir', '🔍 Apri'),
    ('Φωτογραφίες', '', 'Photos', 'Fotografii', 'Fotos', 'Photos', 'Fotos', 'Foto'),
    (' {0} ημ.', '', ' {0} d', ' {0} z', ' {0} T', ' {0} j', ' {0} d', ' {0} gg'),
    ('Λεζάντα', '', 'Caption', 'Legendă', 'Bildtext', 'Légende', 'Pie de foto', 'Didascalia'),
    ('Λεζάντα φωτογραφίας:', '', 'Photo caption:', 'Legenda fotografiei:', 'Bildtext:', 'Légende de la photo :', 'Pie de foto:', 'Didascalia della foto:'),
    ('Φωτογραφία', '', 'Photo', 'Fotografie', 'Foto', 'Photo', 'Foto', 'Foto'),
    ('Αφαίρεση της φωτογραφίας από την εργασία;', '', 'Remove the photo from the task?', 'Eliminați fotografia din lucrare?', 'Foto aus der Arbeit entfernen?', 'Retirer la photo de la tâche ?', '¿Quitar la foto de la tarea?', "Rimuovere la foto dall'attività?"),
    ('Η πρόοδος βγαίνει αυτόματα από την 🧩 ανάλυση της εργασίας', '', "Progress comes automatically from the task's 🧩 breakdown", 'Progresul vine automat din 🧩 defalcarea lucrării', 'Fortschritt kommt automatisch aus der 🧩 Aufgliederung', "L'avancement vient automatiquement de la 🧩 décomposition", 'El avance sale automáticamente del 🧩 desglose', "L'avanzamento deriva automaticamente dalla 🧩 suddivisione"),
    ('100% (ολοκληρώθηκε)', '', '100% (completed)', '100% (finalizat)', '100% (abgeschlossen)', '100% (terminé)', '100% (terminado)', '100% (completato)'),
    ('0% (δεν ξεκίνησε)', '', '0% (not started)', '0% (neînceput)', '0% (nicht begonnen)', '0% (pas commencé)', '0% (sin empezar)', '0% (non iniziato)'),
    ('{0}% (από ποσότητες)', '', '{0}% (from quantities)', '{0}% (din cantități)', '{0}% (aus Mengen)', '{0}% (selon quantités)', '{0}% (por cantidades)', '{0}% (dalle quantità)'),
    ('{0} ημέρες', '', '{0} days', '{0} zile', '{0} Tage', '{0} jours', '{0} días', '{0} giorni'),
    (' (μέχρι σήμερα)', '', ' (until today)', ' (până azi)', ' (bis heute)', " (jusqu'à aujourd'hui)", ' (hasta hoy)', ' (fino a oggi)'),
    ('Γράψτε ή διαλέξτε όνομα εργασίας.', '', 'Type or pick a task name.', 'Scrieți sau alegeți numele lucrării.', 'Arbeitsnamen eingeben oder wählen.', 'Saisissez ou choisissez un nom de tâche.', 'Escriba o elija el nombre de la tarea.', "Scrivi o scegli il nome dell'attività."),
    ('Ημερομηνίες', '', 'Dates', 'Date', 'Daten', 'Dates', 'Fechas', 'Date'),
    ('Η λήξη δεν μπορεί να είναι πριν την έναρξη.', '', 'Finish cannot be before start.', 'Sfârșitul nu poate fi înainte de început.', 'Ende darf nicht vor dem Start liegen.', 'La fin ne peut pas précéder le début.', 'El fin no puede ser anterior al inicio.', "La fine non può precedere l'inizio."),
    ('⚙ Στοιχεία έργου', '', '⚙ Project details', '⚙ Detalii proiect', '⚙ Projektdaten', '⚙ Détails du projet', '⚙ Datos del proyecto', '⚙ Dati del progetto'),
    ('<h2>⚙ Στοιχεία έργου</h2>', '', '<h2>⚙ Project details</h2>', '<h2>⚙ Detalii proiect</h2>', '<h2>⚙ Projektdaten</h2>', '<h2>⚙ Détails du projet</h2>', '<h2>⚙ Datos del proyecto</h2>', '<h2>⚙ Dati del progetto</h2>'),
    ('π.χ. ΚΑΤΑΣΚΕΥΗ ΥΠΟΓΕΙΩΝ ΒΑΣΕΩΝ ΑΠΟ ΟΠΛΙΣΜΕΝΟ ΣΚΥΡΟΔΕΜΑ …', '', 'e.g. CONSTRUCTION OF REINFORCED CONCRETE FOUNDATIONS …', 'ex. EXECUȚIE FUNDAȚII DIN BETON ARMAT …', 'z. B. BAU VON STAHLBETONFUNDAMENTEN …', 'p. ex. RÉALISATION DE FONDATIONS EN BÉTON ARMÉ …', 'p. ej. CONSTRUCCIÓN DE CIMIENTOS DE HORMIGÓN ARMADO …', 'es. COSTRUZIONE DI FONDAZIONI IN CEMENTO ARMATO …'),
    ('Όνομα έργου *:', '', 'Project name *:', 'Nume proiect *:', 'Projektname *:', 'Nom du projet * :', 'Nombre del proyecto *:', 'Nome progetto *:'),
    ('📍 Τοποθεσία:', '', '📍 Location:', '📍 Locație:', '📍 Ort:', '📍 Lieu :', '📍 Ubicación:', '📍 Località:'),
    ('αυτόματα', '', 'automatic', 'automat', 'automatisch', 'automatique', 'automático', 'automatico'),
    ('Πλ.', '', 'Lat.', 'Lat.', 'Br.', 'Lat.', 'Lat.', 'Lat.'),
    ('Μήκ.', '', 'Lon.', 'Long.', 'L.', 'Long.', 'Long.', 'Long.'),
    ('Συντεταγμένες:', '', 'Coordinates:', 'Coordonate:', 'Koordinaten:', 'Coordonnées :', 'Coordenadas:', 'Coordinate:'),
    ('Υπεύθυνος:', '', 'Responsible:', 'Responsabil:', 'Verantwortlich:', 'Responsable :', 'Responsable:', 'Responsabile:'),
    ('Μέτρηση ημερών:', '', 'Day counting:', 'Numărare zile:', 'Tageszählung:', 'Décompte des jours :', 'Cómputo de días:', 'Conteggio giorni:'),
    (' λεπτά διάλειμμα', '', ' min break', ' min pauză', ' Min. Pause', ' min de pause', ' min de pausa', ' min di pausa'),
    ('έως', '', 'to', 'până la', 'bis', 'à', 'a', 'a'),
    ('⏰ Ωράριο εργασίας:', '', '⏰ Working hours:', '⏰ Program de lucru:', '⏰ Arbeitszeit:', '⏰ Horaires de travail :', '⏰ Horario de trabajo:', '⏰ Orario di lavoro:'),
    ('Διαφορετικό ωράριο το Σάββατο:', '', 'Different hours on Saturday:', 'Alt program sâmbăta:', 'Andere Zeiten am Samstag:', 'Horaires différents le samedi :', 'Horario distinto el sábado:', 'Orario diverso il sabato:'),
    ('⚖ Αυτόματη βαρύτητα από τη διάρκεια', '', '⚖ Automatic weight from duration', '⚖ Pondere automată din durată', '⚖ Automatische Gewichtung nach Dauer', '⚖ Poids automatique selon la durée', '⚖ Peso automático según duración', '⚖ Peso automatico dalla durata'),
    ('Χρονοδιάγραμμα:', '', 'Schedule:', 'Grafic:', 'Zeitplan:', 'Planning :', 'Cronograma:', 'Cronoprogramma:'),
    ('Βροχή ≥', '', 'Rain ≥', 'Ploaie ≥', 'Regen ≥', 'Pluie ≥', 'Lluvia ≥', 'Pioggia ≥'),
    ('  ή ελάχιστη ≤', '', '  or minimum ≤', '  sau minimă ≤', '  oder Minimum ≤', '  ou minimum ≤', '  o mínima ≤', '  o minima ≤'),
    ('Πρόταση διακοπής:', '', 'Stoppage suggestion:', 'Sugestie oprire:', 'Stillstand-Vorschlag:', "Suggestion d'arrêt :", 'Sugerencia de parada:', 'Suggerimento fermo:'),
    ('🖼 Επιλογή λογοτύπου…', '', '🖼 Choose logo…', '🖼 Alegeți sigla…', '🖼 Logo wählen…', '🖼 Choisir un logo…', '🖼 Elegir logotipo…', '🖼 Scegli logo…'),
    ('✕ Αφαίρεση', '', '✕ Remove', '✕ Elimină', '✕ Entfernen', '✕ Retirer', '✕ Quitar', '✕ Rimuovi'),
    ('Λογότυπο (PDF):', '', 'Logo (PDF):', 'Siglă (PDF):', 'Logo (PDF):', 'Logo (PDF) :', 'Logotipo (PDF):', 'Logo (PDF):'),
    ('Σημειώσεις έργου:', '', 'Project notes:', 'Note proiect:', 'Projektnotizen:', 'Notes du projet :', 'Notas del proyecto:', 'Note del progetto:'),
    ('= {0} ώρες/ημέρα', '', '= {0} hours/day', '= {0} ore/zi', '= {0} Std./Tag', '= {0} heures/jour', '= {0} horas/día', '= {0} ore/giorno'),
    (' · Σάββατο {0}', '', ' · Saturday {0}', ' · Sâmbătă {0}', ' · Samstag {0}', ' · Samedi {0}', ' · Sábado {0}', ' · Sabato {0}'),
    ('✔ ο καιρός θα κατεβαίνει αυτόματα', '', '✔ weather will download automatically', '✔ vremea se va descărca automat', '✔ Wetter wird automatisch geladen', '✔ la météo se téléchargera automatiquement', '✔ el tiempo se descargará automáticamente', '✔ il meteo verrà scaricato automaticamente'),
    ('γράψτε τοποθεσία και διαλέξτε από τη λίστα', '', 'type a location and pick from the list', 'scrieți locația și alegeți din listă', 'Ort eingeben und aus der Liste wählen', 'tapez un lieu et choisissez dans la liste', 'escriba la ubicación y elija de la lista', "scrivi la località e scegli dall'elenco"),
    ('Λογότυπο', '', 'Logo', 'Siglă', 'Logo', 'Logo', 'Logotipo', 'Logo'),
    ('Δώστε όνομα έργου.', '', 'Enter a project name.', 'Introduceți numele proiectului.', 'Projektnamen eingeben.', 'Saisissez le nom du projet.', 'Introduzca el nombre del proyecto.', 'Inserisci il nome del progetto.'),
    ('Νέα θεμέλια / ζώνες', '', 'New foundations / zones', 'Fundații / zone noi', 'Neue Fundamente / Zonen', 'Nouvelles fondations / zones', 'Nuevos cimientos / zonas', 'Nuove fondazioni / zone'),
    ('Πρόθεμα:', '', 'Prefix:', 'Prefix:', 'Präfix:', 'Préfixe :', 'Prefijo:', 'Prefisso:'),
    ('Από:', '', 'From:', 'De la:', 'Von:', 'Du :', 'Desde:', 'Da:'),
    ('Έως:', '', 'To:', 'Până la:', 'Bis:', 'Au :', 'Hasta:', 'A:'),
    ('Κατάληξη (προαιρ.):', '', 'Suffix (optional):', 'Sufix (opțional):', 'Suffix (optional):', 'Suffixe (facultatif) :', 'Sufijo (opcional):', 'Suffisso (facoltativo):'),
    ('Παράδειγμα:', '', 'Example:', 'Exemplu:', 'Beispiel:', 'Exemple :', 'Ejemplo:', 'Esempio:'),
    ('<i>π.χ. «Θ» 1–24 → Θ1 … Θ24, ή «Container » 1–20</i>', '', '<i>e.g. "F" 1–24 → F1 … F24, or "Container " 1–20</i>', '<i>ex. „F” 1–24 → F1 … F24, sau „Container ” 1–20</i>', '<i>z. B. „F“ 1–24 → F1 … F24 oder „Container “ 1–20</i>', '<i>p. ex. « F » 1–24 → F1 … F24, ou « Container » 1–20</i>', '<i>p. ej. «F» 1–24 → F1 … F24, o «Container » 1–20</i>', '<i>es. «F» 1–24 → F1 … F24, oppure «Container » 1–20</i>'),
    ('Δημιουργία', '', 'Create', 'Creare', 'Erstellen', 'Créer', 'Crear', 'Crea'),
    ('{0} … {1}  ({2} τεμ.)', '', '{0} … {1}  ({2} pcs)', '{0} … {1}  ({2} buc.)', '{0} … {1}  ({2} Stk.)', '{0} … {1}  ({2} pcs)', '{0} … {1}  ({2} uds.)', '{0} … {1}  ({2} pz.)'),
    ('Προσθήκη εργασιών σε θεμέλια', '', 'Add tasks to foundations', 'Adaugă lucrări la fundații', 'Arbeiten zu Fundamenten hinzufügen', 'Ajouter des tâches aux fondations', 'Añadir tareas a cimientos', 'Aggiungi attività alle fondazioni'),
    ('1. Εργασίες (με τη σειρά εκτέλεσης)', '', '1. Tasks (in execution order)', '1. Lucrări (în ordinea execuției)', '1. Arbeiten (in Ausführungsreihenfolge)', "1. Tâches (dans l'ordre d'exécution)", '1. Tareas (en orden de ejecución)', '1. Attività (in ordine di esecuzione)'),
    ('{0}   [{1}, βαρ. {2}, {3} ημ.]', '', '{0}   [{1}, wt. {2}, {3} d]', '{0}   [{1}, pond. {2}, {3} z]', '{0}   [{1}, Gew. {2}, {3} T]', '{0}   [{1}, poids {2}, {3} j]', '{0}   [{1}, peso {2}, {3} d]', '{0}   [{1}, peso {2}, {3} gg]'),
    ('<i>Σύρετε για να αλλάξετε τη σειρά.</i>', '', '<i>Drag to change the order.</i>', '<i>Trageți pentru a schimba ordinea.</i>', '<i>Ziehen, um die Reihenfolge zu ändern.</i>', "<i>Faites glisser pour changer l'ordre.</i>", '<i>Arrastre para cambiar el orden.</i>', "<i>Trascina per cambiare l'ordine.</i>"),
    ('2. Θεμέλια / ζώνες', '', '2. Foundations / zones', '2. Fundații / zone', '2. Fundamente / Zonen', '2. Fondations / zones', '2. Cimientos / zonas', '2. Fondazioni / zone'),
    ('Όλα', '', 'All', 'Toate', 'Alle', 'Toutes', 'Todos', 'Tutte'),
    ('Κανένα', '', 'None', 'Niciuna', 'Keine', 'Aucune', 'Ninguno', 'Nessuna'),
    ('3. Επιλογές', '', '3. Options', '3. Opțiuni', '3. Optionen', '3. Options', '3. Opciones', '3. Opzioni'),
    ('Παράλειψη αν υπάρχει ήδη στο θεμέλιο', '', 'Skip if it already exists in the foundation', 'Omite dacă există deja în fundație', 'Überspringen, wenn bereits im Fundament', 'Ignorer si elle existe déjà dans la fondation', 'Omitir si ya existe en el cimiento', 'Salta se esiste già nella fondazione'),
    ('Αυτόματο πρόγραμμα (ημέρες από τη βιβλιοθήκη)', '', 'Automatic schedule (days from the library)', 'Grafic automat (zile din bibliotecă)', 'Automatischer Zeitplan (Tage aus Bibliothek)', 'Planning automatique (jours de la bibliothèque)', 'Cronograma automático (días de la biblioteca)', 'Programma automatico (giorni dalla libreria)'),
    ('Έναρξη 1ου θεμελίου:', '', 'Start of 1st foundation:', 'Începutul primei fundații:', 'Start des 1. Fundaments:', 'Début de la 1re fondation :', 'Inicio del 1.er cimiento:', 'Inizio della 1ª fondazione:'),
    (' εργάσιμες ημ.', '', ' working days', ' zile lucrătoare', ' Arbeitstage', ' jours ouvrés', ' días laborables', ' giorni lavorativi'),
    ('Κάθε επόμενο θεμέλιο ξεκινά μετά από:', '', 'Each next foundation starts after:', 'Fiecare fundație următoare începe după:', 'Jedes nächste Fundament beginnt nach:', 'Chaque fondation suivante commence après :', 'Cada cimiento siguiente empieza tras:', 'Ogni fondazione successiva inizia dopo:'),
    ('Προσθήκη', '', 'Add', 'Adaugă', 'Hinzufügen', 'Ajouter', 'Añadir', 'Aggiungi'),
    ('Επιλέξτε τουλάχιστον μία εργασία και ένα θεμέλιο.', '', 'Select at least one task and one foundation.', 'Selectați cel puțin o lucrare și o fundație.', 'Mindestens eine Arbeit und ein Fundament wählen.', 'Choisissez au moins une tâche et une fondation.', 'Seleccione al menos una tarea y un cimiento.', "Seleziona almeno un'attività e una fondazione."),
    ('Ημερομηνία:', '', 'Date:', 'Data:', 'Datum:', 'Date :', 'Fecha:', 'Data:'),
    ('🧩 Ανάλυση:', '', '🧩 Breakdown:', '🧩 Defalcare:', '🧩 Aufgliederung:', '🧩 Décomposition :', '🧩 Desglose:', '🧩 Suddivisione:'),
    ('Ποσότητα ημέρας:', '', 'Day quantity:', 'Cantitate zi:', 'Tagesmenge:', 'Quantité du jour :', 'Cantidad del día:', 'Quantità del giorno:'),
    ('Ενημέρωση % προόδου:', '', 'Update progress %:', 'Actualizare progres %:', 'Fortschritt % aktualisieren:', "Mettre à jour l'avancement % :", 'Actualizar avance %:', 'Aggiorna avanzamento %:'),
    (' ώρες', '', ' hours', ' ore', ' Std.', ' heures', ' horas', ' ore'),
    ('⏰ Ώρες ημέρας:', '', '⏰ Day hours:', '⏰ Ore pe zi:', '⏰ Tagesstunden:', '⏰ Heures du jour :', '⏰ Horas del día:', '⏰ Ore del giorno:'),
    ('Εργολάβος / συνεργείο', '', 'Subcontractor / crew', 'Subcontractant / echipă', 'Subunternehmer / Trupp', 'Sous-traitant / équipe', 'Subcontratista / cuadrilla', 'Subappaltatore / squadra'),
    ('Ειδικότητα', '', 'Trade', 'Specialitate', 'Gewerk', 'Corps de métier', 'Oficio', 'Mestiere'),
    ('Άτομα', '', 'Workers', 'Muncitori', 'Personen', 'Personnes', 'Personas', 'Persone'),
    ('Ώρες', '', 'Hours', 'Ore', 'Stunden', 'Heures', 'Horas', 'Ore'),
    ('➕ Γραμμή', '', '➕ Row', '➕ Rând', '➕ Zeile', '➕ Ligne', '➕ Fila', '➕ Riga'),
    ('↺ Όπως την τελευταία φορά', '', '↺ Same as last time', '↺ Ca data trecută', '↺ Wie beim letzten Mal', '↺ Comme la dernière fois', '↺ Como la última vez', "↺ Come l'ultima volta"),
    ('👷 Προσωπικό:', '', '👷 Personnel:', '👷 Personal:', '👷 Personal:', '👷 Personnel :', '👷 Personal:', '👷 Personale:'),
    ('π.χ. JCB, αντλία σκυροδέματος', '', 'e.g. JCB, concrete pump', 'ex. JCB, pompă de beton', 'z. B. JCB, Betonpumpe', 'p. ex. JCB, pompe à béton', 'p. ej. JCB, bomba de hormigón', 'es. JCB, pompa calcestruzzo'),
    ('Μηχανήματα:', '', 'Machinery:', 'Utilaje:', 'Maschinen:', 'Engins :', 'Maquinaria:', 'Macchinari:'),
    ('Η εργασία ολοκληρώθηκε αυτή την ημέρα', '', 'The task was completed on this day', 'Lucrarea s-a finalizat în această zi', 'Die Arbeit wurde an diesem Tag abgeschlossen', 'La tâche a été terminée ce jour', 'La tarea se terminó este día', "L'attività è stata completata in questo giorno"),
    ('Καιρός:', '', 'Weather:', 'Vreme:', 'Wetter:', 'Météo :', 'Tiempo:', 'Meteo:'),
    ('π.χ. Ζάχος ΑΤΕ', '', 'e.g. Smith Construction Ltd', 'ex. Construct SRL', 'z. B. Bau GmbH', 'p. ex. BTP SARL', 'p. ej. Construcciones SL', 'es. Costruzioni SRL'),
    ('π.χ. Σιδεράδες', '', 'e.g. Steel fixers', 'ex. Fierari betoniști', 'z. B. Eisenflechter', 'p. ex. Ferrailleurs', 'p. ej. Ferrallistas', 'es. Ferraioli'),
    (' άτ.', '', ' p.', ' pers.', ' Pers.', ' pers.', ' pers.', ' pers.'),
    (' ώρ.', '', ' h', ' h', ' Std.', ' h', ' h', ' h'),
    ('Σύνολο: {0} άτομα · {1} ανθρωποώρες', '', 'Total: {0} workers · {1} man-hours', 'Total: {0} persoane · {1} ore-om', 'Summe: {0} Personen · {1} Mannstunden', 'Total : {0} personnes · {1} heures-homme', 'Total: {0} personas · {1} horas-hombre', 'Totale: {0} persone · {1} ore-uomo'),
    ('— όλη η εργασία —', '', '— whole task —', '— toată lucrarea —', '— ganze Arbeit —', '— toute la tâche —', '— toda la tarea —', "— tutta l'attività —"),
    ('Η υπο-εργασία ολοκληρώθηκε αυτή την ημέρα', '', 'The sub-task was completed on this day', 'Sub-lucrarea s-a finalizat în această zi', 'Die Teilarbeit wurde an diesem Tag abgeschlossen', 'La sous-tâche a été terminée ce jour', 'La subtarea se terminó este día', 'La sotto-attività è stata completata in questo giorno'),
    ('εκτελεσμένη {0} από {1} {2}', '', 'executed {0} of {1} {2}', 'executat {0} din {1} {2}', 'ausgeführt {0} von {1} {2}', 'exécuté {0} sur {1} {2}', 'ejecutado {0} de {1} {2}', 'eseguito {0} di {1} {2}'),
    ('(η εργασία δεν έχει ποσότητα)', '', '(the task has no quantity)', '(lucrarea nu are cantitate)', '(die Arbeit hat keine Menge)', "(la tâche n'a pas de quantité)", '(la tarea no tiene cantidad)', "(l'attività non ha quantità)"),
    ('— (λήψη από την καρτέλα «Καιρός & Διακοπές»)', '', '— (download from the "Weather & stoppages" tab)', '— (descărcare din fila „Vreme și opriri”)', '— (Abruf im Tab „Wetter & Stillstände“)', "— (à récupérer dans l'onglet « Météo & arrêts »)", '— (descargar en la pestaña «Tiempo y paradas»)', '— (scarica dalla scheda «Meteo e fermi»)'),
    ('Ημερολόγιο', '', 'Diary', 'Jurnal', 'Bautagebuch', 'Journal', 'Diario', 'Giornale'),
    ('Δεν υπάρχουν εργασίες – προσθέστε πρώτα εργασίες.', '', 'No tasks – add tasks first.', 'Nu există lucrări – adăugați întâi lucrări.', 'Keine Arbeiten – zuerst Arbeiten hinzufügen.', "Aucune tâche – ajoutez d'abord des tâches.", 'No hay tareas – añada tareas primero.', 'Nessuna attività – aggiungi prima le attività.'),
    ('Εργασία μενού', '', 'Menu task', 'Lucrare din meniu', 'Menü-Arbeit', 'Tâche du menu', 'Tarea del menú', 'Attività del menu'),
    ('Όνομα:', '', 'Name:', 'Nume:', 'Name:', 'Nom :', 'Nombre:', 'Nome:'),
    ('Μονάδα:', '', 'Unit:', 'Unitate:', 'Einheit:', 'Unité :', 'Unidad:', 'Unità:'),
    ('Ποσότητα ανά θεμέλιο:', '', 'Quantity per foundation:', 'Cantitate pe fundație:', 'Menge pro Fundament:', 'Quantité par fondation :', 'Cantidad por cimiento:', 'Quantità per fondazione:'),
    ('Τυπική διάρκεια:', '', 'Typical duration:', 'Durată tipică:', 'Typische Dauer:', 'Durée type :', 'Duración típica:', 'Durata tipica:'),
    ('Ένα σημείο ελέγχου ανά γραμμή', '', 'One checkpoint per line', 'Un punct de control pe rând', 'Ein Prüfpunkt pro Zeile', 'Un point de contrôle par ligne', 'Un punto de control por línea', 'Un punto di controllo per riga'),
    ('Λίστα ελέγχου:', '', 'Checklist:', 'Listă de verificare:', 'Checkliste:', 'Liste de contrôle :', 'Lista de control:', 'Lista di controllo:'),
    ('Δώστε όνομα.', '', 'Enter a name.', 'Introduceți un nume.', 'Namen eingeben.', 'Saisissez un nom.', 'Introduzca un nombre.', 'Inserisci un nome.'),
    ('Ρυθμίσεις', '', 'Settings', 'Setări', 'Einstellungen', 'Paramètres', 'Ajustes', 'Impostazioni'),
    ('📡 Server && κινητά (συγχρονισμός)', '', '📡 Server && phones (sync)', '📡 Server && telefoane (sincronizare)', '📡 Server && Handys (Sync)', '📡 Serveur && téléphones (synchro)', '📡 Servidor && móviles (sincronización)', '📡 Server && telefoni (sincronizzazione)'),
    ('📴 Χωρίς server – μόνο αυτός ο υπολογιστής', '', '📴 No server – this computer only', '📴 Fără server – doar acest calculator', '📴 Ohne Server – nur dieser Computer', '📴 Sans serveur – cet ordinateur seulement', '📴 Sin servidor – solo este equipo', '📴 Senza server – solo questo computer'),
    ('π.χ. siteleader.local  ή  192.168.1.50  (θύρα 8766)', '', 'e.g. siteleader.local  or  192.168.1.50  (port 8766)', 'ex. siteleader.local  sau  192.168.1.50  (port 8766)', 'z. B. siteleader.local  oder  192.168.1.50  (Port 8766)', 'p. ex. siteleader.local  ou  192.168.1.50  (port 8766)', 'p. ej. siteleader.local  o  192.168.1.50  (puerto 8766)', 'es. siteleader.local  o  192.168.1.50  (porta 8766)'),
    ('🔍 Εύρεση αυτόματα', '', '🔍 Find automatically', '🔍 Căutare automată', '🔍 Automatisch suchen', '🔍 Rechercher automatiquement', '🔍 Buscar automáticamente', '🔍 Trova automaticamente'),
    ('✔ Δοκιμή', '', '✔ Test', '✔ Test', '✔ Testen', '✔ Tester', '✔ Probar', '✔ Prova'),
    ('Διεύθυνση server:', '', 'Server address:', 'Adresă server:', 'Serveradresse:', 'Adresse du serveur :', 'Dirección del servidor:', 'Indirizzo server:'),
    ('αν ο server έχει PIN', '', 'if the server has a PIN', 'dacă serverul are PIN', 'falls der Server eine PIN hat', 'si le serveur a un PIN', 'si el servidor tiene PIN', 'se il server ha un PIN'),
    ('Θύρα:', '', 'Port:', 'Port:', 'Port:', 'Port :', 'Puerto:', 'Porta:'),
    ('προαιρετικό PIN για τα κινητά (π.χ. 1234)', '', 'optional PIN for phones (e.g. 1234)', 'PIN opțional pentru telefoane (ex. 1234)', 'optionale PIN für Handys (z. B. 1234)', 'PIN facultatif pour les téléphones (p. ex. 1234)', 'PIN opcional para móviles (p. ej. 1234)', 'PIN facoltativo per i telefoni (es. 1234)'),
    ('PIN κινητών:', '', 'Phones PIN:', 'PIN telefoane:', 'Handy-PIN:', 'PIN téléphones :', 'PIN móviles:', 'PIN telefoni:'),
    ('📁 Φάκελος δεδομένων (και κοινόχρηστος: OneDrive / δίκτυο)', '', '📁 Data folder (also shared: OneDrive / network)', '📁 Dosar date (și partajat: OneDrive / rețea)', '📁 Datenordner (auch geteilt: OneDrive / Netzwerk)', '📁 Dossier de données (aussi partagé : OneDrive / réseau)', '📁 Carpeta de datos (también compartida: OneDrive / red)', '📁 Cartella dati (anche condivisa: OneDrive / rete)'),
    ('Τοπικός', '', 'Local', 'Local', 'Lokal', 'Local', 'Local', 'Locale'),
    ('Φάκελος:', '', 'Folder:', 'Dosar:', 'Ordner:', 'Dossier :', 'Carpeta:', 'Cartella:'),
    ('👤 Χρήστης, πρόσβαση && ενημερώσεις', '', '👤 User, access && updates', '👤 Utilizator, acces && actualizări', '👤 Benutzer, Zugriff && Updates', '👤 Utilisateur, accès && mises à jour', '👤 Usuario, acceso && actualizaciones', '👤 Utente, accesso && aggiornamenti'),
    ('Όνομα χρήστη:', '', 'User name:', 'Nume utilizator:', 'Benutzername:', "Nom d'utilisateur :", 'Nombre de usuario:', 'Nome utente:'),
    ('🌓 Αυτόματο (όπως τα Windows)', '', '🌓 Automatic (like Windows)', '🌓 Automat (ca Windows)', '🌓 Automatisch (wie Windows)', '🌓 Automatique (comme Windows)', '🌓 Automático (como Windows)', '🌓 Automatico (come Windows)'),
    ('🌙 Σκούρο', '', '🌙 Dark', '🌙 Întunecat', '🌙 Dunkel', '🌙 Sombre', '🌙 Oscuro', '🌙 Scuro'),
    ('☀ Φωτεινό', '', '☀ Light', '☀ Luminos', '☀ Hell', '☀ Clair', '☀ Claro', '☀ Chiaro'),
    ('Εμφάνιση:', '', 'Appearance:', 'Aspect:', 'Darstellung:', 'Apparence :', 'Apariencia:', 'Aspetto:'),
    ('🔄 Αυτόματος έλεγχος για νέα έκδοση (GitHub)', '', '🔄 Check automatically for a new version (GitHub)', '🔄 Verificare automată versiune nouă (GitHub)', '🔄 Automatisch nach neuer Version suchen (GitHub)', '🔄 Vérifier automatiquement les nouvelles versions (GitHub)', '🔄 Buscar automáticamente nueva versión (GitHub)', '🔄 Controlla automaticamente nuove versioni (GitHub)'),
    ('🔍 Ψάχνω στο δίκτυο… (έως 20 δευτερόλεπτα)', '', '🔍 Searching the network… (up to 20 seconds)', '🔍 Caut în rețea… (până la 20 secunde)', '🔍 Suche im Netzwerk… (bis zu 20 Sekunden)', "🔍 Recherche sur le réseau… (jusqu'à 20 secondes)", '🔍 Buscando en la red… (hasta 20 segundos)', '🔍 Ricerca in rete… (fino a 20 secondi)'),
    ('✔ Βρέθηκε: {0} (v{1})', '', '✔ Found: {0} (v{1})', '✔ Găsit: {0} (v{1})', '✔ Gefunden: {0} (v{1})', '✔ Trouvé : {0} (v{1})', '✔ Encontrado: {0} (v{1})', '✔ Trovato: {0} (v{1})'),
    ('  ·  🔒 θέλει PIN', '', '  ·  🔒 needs PIN', '  ·  🔒 necesită PIN', '  ·  🔒 PIN nötig', '  ·  🔒 PIN requis', '  ·  🔒 requiere PIN', '  ·  🔒 serve il PIN'),
    ('  ·  και άλλοι {0}', '', '  ·  and {0} more', '  ·  și încă {0}', '  ·  und {0} weitere', '  ·  et {0} autres', '  ·  y {0} más', '  ·  e altri {0}'),
    ('… δοκιμή', '', '… testing', '… test', '… Test', '… test', '… prueba', '… prova'),
    ('✖ Δεν απαντά: {0}', '', '✖ No answer: {0}', '✖ Nu răspunde: {0}', '✖ Keine Antwort: {0}', '✖ Pas de réponse : {0}', '✖ No responde: {0}', '✖ Nessuna risposta: {0}'),
    ('✖ Λάθος PIN', '', '✖ Wrong PIN', '✖ PIN greșit', '✖ Falsche PIN', '✖ PIN erroné', '✖ PIN incorrecto', '✖ PIN errato'),
    ('✔ OK: {0} · v{1} · {2} έργα', '', '✔ OK: {0} · v{1} · {2} projects', '✔ OK: {0} · v{1} · {2} proiecte', '✔ OK: {0} · v{1} · {2} Projekte', '✔ OK : {0} · v{1} · {2} projets', '✔ OK: {0} · v{1} · {2} proyectos', '✔ OK: {0} · v{1} · {2} progetti'),
    ('Φάκελος δεδομένων', '', 'Data folder', 'Dosar date', 'Datenordner', 'Dossier de données', 'Carpeta de datos', 'Cartella dati'),
    ('Φάκελος', '', 'Folder', 'Dosar', 'Ordner', 'Dossier', 'Carpeta', 'Cartella'),
    ('Ο φάκελος δεν υπάρχει.', '', 'The folder does not exist.', 'Dosarul nu există.', 'Der Ordner existiert nicht.', "Le dossier n'existe pas.", 'La carpeta no existe.', 'La cartella non esiste.'),
    ('PDF Report – επιλογές', '', 'PDF Report – options', 'Raport PDF – opțiuni', 'PDF-Bericht – Optionen', 'Rapport PDF – options', 'Informe PDF – opciones', 'Report PDF – opzioni'),
    ('Μόνο το επιλεγμένο θεμέλιο / ζώνη', '', 'Only the selected foundation / zone', 'Doar fundația / zona selectată', 'Nur das gewählte Fundament / Zone', 'Seulement la fondation / zone choisie', 'Solo el cimiento / zona seleccionado', 'Solo la fondazione / zona selezionata'),
    ('Πίνακας θεμέλια × εργασίες', '', 'Foundations × tasks table', 'Tabel fundații × lucrări', 'Tabelle Fundamente × Arbeiten', 'Tableau fondations × tâches', 'Tabla cimientos × tareas', 'Tabella fondazioni × attività'),
    ('Ημερήσιο ημερολόγιο', '', 'Daily diary', 'Jurnal zilnic', 'Tägliches Bautagebuch', 'Journal quotidien', 'Diario diario', 'Giornale giornaliero'),
    ('Δημιουργία PDF', '', 'Create PDF', 'Creare PDF', 'PDF erstellen', 'Créer le PDF', 'Crear PDF', 'Crea PDF'),
    ('Εβδομαδιαία αναφορά', '', 'Weekly report', 'Raport săptămânal', 'Wochenbericht', 'Rapport hebdomadaire', 'Informe semanal', 'Report settimanale'),
    ('Τελευταίες 7 ημέρες', '', 'Last 7 days', 'Ultimele 7 zile', 'Letzte 7 Tage', '7 derniers jours', 'Últimos 7 días', 'Ultimi 7 giorni'),
    ('Τρέχουσα εβδομάδα', '', 'This week', 'Săptămâna curentă', 'Diese Woche', 'Semaine en cours', 'Esta semana', 'Settimana corrente'),
    ('Προηγούμενη εβδομάδα', '', 'Previous week', 'Săptămâna trecută', 'Vorige Woche', 'Semaine précédente', 'Semana anterior', 'Settimana precedente'),
    ('Φωτογραφίες της περιόδου', '', 'Photos of the period', 'Fotografiile perioadei', 'Fotos des Zeitraums', 'Photos de la période', 'Fotos del periodo', 'Foto del periodo'),
    ('Το «Έως» είναι πριν το «Από».', '', '"To" is before "From".', '„Până la” este înainte de „De la”.', '„Bis“ liegt vor „Von“.', '« Au » est avant « Du ».', '«Hasta» es anterior a «Desde».', '«A» è prima di «Da».'),
    ('Λίστα ελέγχου πριν το κλείσιμο', '', 'Checklist before closing', 'Listă de verificare înainte de închidere', 'Checkliste vor dem Abschluss', 'Liste de contrôle avant clôture', 'Lista de control antes del cierre', 'Lista di controllo prima della chiusura'),
    ('✔ Όλα ελέγχθηκαν', '', '✔ All checked', '✔ Totul verificat', '✔ Alles geprüft', '✔ Tout vérifié', '✔ Todo comprobado', '✔ Tutto verificato'),
    ('✔ Κλείσιμο εργασίας', '', '✔ Close task', '✔ Închide lucrarea', '✔ Arbeit abschließen', '✔ Clôturer la tâche', '✔ Cerrar tarea', '✔ Chiudi attività'),
    ('▶ Τι ξεκινάει;', '', '▶ What starts?', '▶ Ce începe?', '▶ Was beginnt?', "▶ Qu'est-ce qui commence ?", '▶ ¿Qué empieza?', '▶ Cosa inizia?'),
    ('✔ Τι τελείωσε;', '', '✔ What finished?', '✔ Ce s-a terminat?', '✔ Was ist fertig?', "✔ Qu'est-ce qui est fini ?", '✔ ¿Qué terminó?', '✔ Cosa è finito?'),
    ('Σήμερα', '', 'Today', 'Azi', 'Heute', "Aujourd'hui", 'Hoy', 'Oggi'),
    ('Χθες', '', 'Yesterday', 'Ieri', 'Gestern', 'Hier', 'Ayer', 'Ieri'),
    ('⏳  {0} · {1}   (περιμένει: {2})', '', '⏳  {0} · {1}   (waiting for: {2})', '⏳  {0} · {1}   (așteaptă: {2})', '⏳  {0} · {1}   (wartet auf: {2})', '⏳  {0} · {1}   (attend : {2})', '⏳  {0} · {1}   (espera: {2})', '⏳  {0} · {1}   (attende: {2})'),
    ('◐  {0} · {1}   ({2}%, από {3})', '', '◐  {0} · {1}   ({2}%, since {3})', '◐  {0} · {1}   ({2}%, din {3})', '◐  {0} · {1}   ({2}%, seit {3})', '◐  {0} · {1}   ({2}%, depuis {3})', '◐  {0} · {1}   ({2}%, desde {3})', '◐  {0} · {1}   ({2}%, da {3})'),
    ('— Δεν υπάρχει εργασία ', '', '— There is no task ', '— Nu există nicio lucrare ', '— Es gibt keine Arbeit, ', '— Aucune tâche ', '— No hay ninguna tarea ', '— Nessuna attività'),
    ('που να μπορεί να ξεκινήσει', '', 'that can start', 'care poate începe', 'die beginnen kann', 'ne peut commencer', 'que pueda empezar', 'può iniziare'),
    ('σε εξέλιξη', '', 'in progress', 'în curs', 'in Arbeit', 'en cours', 'en curso', 'in corso'),
    ('⛔ Δεν δουλέψαμε', '', '⛔ We did not work', '⛔ Nu am lucrat', '⛔ Nicht gearbeitet', '⛔ Pas travaillé', '⛔ No trabajamos', '⛔ Non abbiamo lavorato'),
    ('❄ Παγετός / χιόνι', '', '❄ Frost / snow', '❄ Îngheț / zăpadă', '❄ Frost / Schnee', '❄ Gel / neige', '❄ Helada / nieve', '❄ Gelo / neve'),
    ('🎉 Αργία', '', '🎉 Holiday', '🎉 Sărbătoare', '🎉 Feiertag', '🎉 Jour férié', '🎉 Festivo', '🎉 Festività'),
    ('🚚 Δεν ήρθαν υλικά', '', '🚚 Materials did not arrive', '🚚 Nu au sosit materialele', '🚚 Material nicht geliefert', '🚚 Matériaux non livrés', '🚚 No llegaron materiales', '🚚 Materiali non arrivati'),
    ('👷 Χωρίς συνεργείο', '', '👷 No crew', '👷 Fără echipă', '👷 Kein Trupp', "👷 Pas d'équipe", '👷 Sin cuadrilla', '👷 Nessuna squadra'),
    ('✏️ Άλλο…', '', '✏️ Other…', '✏️ Altceva…', '✏️ Anderes…', '✏️ Autre…', '✏️ Otro…', '✏️ Altro…'),
    ('Αιτία', '', 'Reason', 'Motiv', 'Grund', 'Motif', 'Motivo', 'Motivo'),
    ('Γιατί δεν δουλέψατε;', '', "Why didn't you work?", 'De ce nu ați lucrat?', 'Warum wurde nicht gearbeitet?', "Pourquoi n'avez-vous pas travaillé ?", '¿Por qué no trabajaron?', 'Perché non avete lavorato?'),
    ('➡ Επόμενο', '', '➡ Next', '➡ Următor', '➡ Weiter', '➡ Suivant', '➡ Siguiente', '➡ Avanti'),
    ('Κλείσιμο', '', 'Close', 'Închide', 'Schließen', 'Fermer', 'Cerrar', 'Chiudi'),
    (' · {0} ημ.', '', ' · {0} d', ' · {0} z', ' · {0} T', ' · {0} j', ' · {0} d', ' · {0} gg'),
    (' · ⏳ περιμένει ', '', ' · ⏳ waiting ', ' · ⏳ așteaptă ', ' · ⏳ wartet ', ' · ⏳ attend ', ' · ⏳ espera ', ' · ⏳ attende'),
    ('Λεπτομέρειες / φωτογραφίες / λίστα ελέγχου', '', 'Details / photos / checklist', 'Detalii / fotografii / listă de verificare', 'Details / Fotos / Checkliste', 'Détails / photos / liste de contrôle', 'Detalles / fotos / lista de control', 'Dettagli / foto / lista di controllo'),
    ('✔ Τέλος «%s» → επόμενο', '', '✔ Finish "%s" → next', '✔ Termină „%s” → următoarea', '✔ „%s“ fertig → nächste', '✔ Fin « %s » → suivante', '✔ Fin «%s» → siguiente', '✔ Fine «%s» → successiva'),
    ('▶ Έναρξη «%s»', '', '▶ Start "%s"', '▶ Începe „%s”', '▶ „%s“ starten', '▶ Commencer « %s »', '▶ Iniciar «%s»', '▶ Inizia «%s»'),
    ('🎉 Ολοκληρώθηκε', '', '🎉 Completed', '🎉 Finalizat', '🎉 Abgeschlossen', '🎉 Terminé', '🎉 Terminado', '🎉 Completato'),
    ('Κάποια εργασία ξεπέρασε τις προγραμματισμένες ημέρες', '', 'Some task exceeded its scheduled days', 'O lucrare a depășit zilele planificate', 'Eine Arbeit hat die geplanten Tage überschritten', 'Une tâche a dépassé les jours prévus', 'Alguna tarea superó los días previstos', "Un'attività ha superato i giorni previsti"),
    ('🎉 Όλα ολοκληρώθηκαν', '', '🎉 All completed', '🎉 Totul finalizat', '🎉 Alles abgeschlossen', '🎉 Tout est terminé', '🎉 Todo terminado', '🎉 Tutto completato'),
    ('○ Επόμενο: <b>{0}</b>', '', '○ Next: <b>{0}</b>', '○ Următoarea: <b>{0}</b>', '○ Nächste: <b>{0}</b>', '○ Suivante : <b>{0}</b>', '○ Siguiente: <b>{0}</b>', '○ Successiva: <b>{0}</b>'),
    ('🎉 Έτοιμο', '', '🎉 Done', '🎉 Gata', '🎉 Fertig', '🎉 Fini', '🎉 Listo', '🎉 Fatto'),
    ('✔ Τέλος → επόμενο', '', '✔ Finish → next', '✔ Termină → următoarea', '✔ Fertig → nächste', '✔ Fin → suivante', '✔ Fin → siguiente', '✔ Fine → successiva'),
    ('Απόκρυψη', '', 'Hide', 'Ascunde', 'Ausblenden', 'Masquer', 'Ocultar', 'Nascondi'),
    ('▶ Ξεκινάει κάτι', '', '▶ Something starts', '▶ Începe ceva', '▶ Etwas beginnt', '▶ Quelque chose commence', '▶ Empieza algo', '▶ Inizia qualcosa'),
    ('Διάλεξε τις εργασίες που ξεκινούν σήμερα', '', 'Choose the tasks starting today', 'Alegeți lucrările care încep azi', 'Arbeiten wählen, die heute beginnen', "Choisissez les tâches qui commencent aujourd'hui", 'Elija las tareas que empiezan hoy', 'Scegli le attività che iniziano oggi'),
    ('✔ Τελείωσε κάτι', '', '✔ Something finished', '✔ S-a terminat ceva', '✔ Etwas ist fertig', '✔ Quelque chose est fini', '✔ Terminó algo', '✔ Qualcosa è finito'),
    ('Διάλεξε τις εργασίες που τελείωσαν', '', 'Choose the tasks that finished', 'Alegeți lucrările terminate', 'Fertige Arbeiten wählen', 'Choisissez les tâches terminées', 'Elija las tareas terminadas', 'Scegli le attività finite'),
    ('Ποσότητα, συνεργείο, άτομα, μηχανήματα', '', 'Quantity, crew, workers, machinery', 'Cantitate, echipă, persoane, utilaje', 'Menge, Trupp, Personen, Maschinen', 'Quantité, équipe, personnes, engins', 'Cantidad, cuadrilla, personas, maquinaria', 'Quantità, squadra, persone, macchinari'),
    ('Βροχή, παγετός, αργία… – η μέρα δεν μετράει', '', 'Rain, frost, holiday… – the day does not count', 'Ploaie, îngheț, sărbătoare… – ziua nu contează', 'Regen, Frost, Feiertag… – der Tag zählt nicht', 'Pluie, gel, jour férié… – le jour ne compte pas', 'Lluvia, helada, festivo… – el día no cuenta', 'Pioggia, gelo, festività… – il giorno non conta'),
    ('↶ Αναίρεση', '', '↶ Undo', '↶ Anulare', '↶ Rückgängig', '↶ Annuler', '↶ Deshacer', '↶ Annulla'),
    ('Ακύρωση της τελευταίας ενέργειας (Ctrl+Z)', '', 'Undo the last action (Ctrl+Z)', 'Anulează ultima acțiune (Ctrl+Z)', 'Letzte Aktion rückgängig (Strg+Z)', 'Annuler la dernière action (Ctrl+Z)', 'Deshacer la última acción (Ctrl+Z)', "Annulla l'ultima azione (Ctrl+Z)"),
    ('⬇ Ενημέρωση τώρα', '', '⬇ Update now', '⬇ Actualizează acum', '⬇ Jetzt aktualisieren', '⬇ Mettre à jour', '⬇ Actualizar ahora', '⬇ Aggiorna ora'),
    ('🔄 Ενημέρωση χρονοδιαγράμματος', '', '🔄 Update schedule', '🔄 Actualizare grafic', '🔄 Zeitplan aktualisieren', '🔄 Mettre à jour le planning', '🔄 Actualizar cronograma', '🔄 Aggiorna cronoprogramma'),
    ('🧙 Ξεκίνα τον οδηγό', '', '🧙 Start the wizard', '🧙 Pornește asistentul', '🧙 Assistenten starten', "🧙 Lancer l'assistant", '🧙 Iniciar asistente', '🧙 Avvia la procedura guidata'),
    ('📅 Εβδομαδιαία αναφορά', '', '📅 Weekly report', '📅 Raport săptămânal', '📅 Wochenbericht', '📅 Rapport hebdomadaire', '📅 Informe semanal', '📅 Report settimanale'),
    ('📡 Σύνδεση κινητών', '', '📡 Connect phones', '📡 Conectare telefoane', '📡 Handys verbinden', '📡 Connecter les téléphones', '📡 Conectar móviles', '📡 Collega telefoni'),
    ('✅ <b>Όλα ενημερωμένα.</b> Καλή δουλειά!', '', '✅ <b>All up to date.</b> Good work!', '✅ <b>Totul la zi.</b> Spor la treabă!', '✅ <b>Alles aktuell.</b> Gute Arbeit!', '✅ <b>Tout est à jour.</b> Bon travail !', '✅ <b>Todo al día.</b> ¡Buen trabajo!', '✅ <b>Tutto aggiornato.</b> Buon lavoro!'),
    ('  ·  🏁 Τέλος {0}', '', '  ·  🏁 End {0}', '  ·  🏁 Sfârșit {0}', '  ·  🏁 Ende {0}', '  ·  🏁 Fin {0}', '  ·  🏁 Fin {0}', '  ·  🏁 Fine {0}'),
    ('  ·  📅 Λήξη {0}', '', '  ·  📅 Finish {0}', '  ·  📅 Termen {0}', '  ·  📅 Ende {0}', '  ·  📅 Échéance {0}', '  ·  📅 Fin {0}', '  ·  📅 Scadenza {0}'),
    (' (σε {0} ημ.)', '', ' (in {0} d)', ' (în {0} z)', ' (in {0} T)', ' (dans {0} j)', ' (en {0} d)', ' (tra {0} gg)'),
    (' (πέρασε {0} ημ.)', '', ' ({0} d ago)', ' (acum {0} z)', ' (vor {0} T)', ' (il y a {0} j)', ' (hace {0} d)', ' ({0} gg fa)'),
    (' → εκτίμηση {0}', '', ' → estimate {0}', ' → estimare {0}', ' → Prognose {0}', ' → estimation {0}', ' → estimación {0}', ' → stima {0}'),
    ('  ·  ✔ {0}  ◐ {1}  ○ {2} εργασίες', '', '  ·  ✔ {0}  ◐ {1}  ○ {2} tasks', '  ·  ✔ {0}  ◐ {1}  ○ {2} lucrări', '  ·  ✔ {0}  ◐ {1}  ○ {2} Arbeiten', '  ·  ✔ {0}  ◐ {1}  ○ {2} tâches', '  ·  ✔ {0}  ◐ {1}  ○ {2} tareas', '  ·  ✔ {0}  ◐ {1}  ○ {2} attività'),
    ('⚪ Χωρίς εργασίες', '', '⚪ No tasks', '⚪ Fără lucrări', '⚪ Keine Arbeiten', '⚪ Aucune tâche', '⚪ Sin tareas', '⚪ Nessuna attività'),
    ('🟡 Χωρίς πρόγραμμα', '', '🟡 No schedule', '🟡 Fără grafic', '🟡 Kein Zeitplan', '🟡 Pas de planning', '🟡 Sin cronograma', '🟡 Nessun programma'),
    ('⛔ Σήμερα: ημέρα διακοπής', '', '⛔ Today: stoppage day', '⛔ Azi: zi de oprire', '⛔ Heute: Stillstandstag', "⛔ Aujourd'hui : jour d'arrêt", '⛔ Hoy: día de parada', '⛔ Oggi: giorno di fermo'),
    ('<b>📋 Σήμερα:</b> ', '', '<b>📋 Today:</b> ', '<b>📋 Azi:</b> ', '<b>📋 Heute:</b> ', "<b>📋 Aujourd'hui :</b> ", '<b>📋 Hoy:</b> ', '<b>📋 Oggi:</b>'),
    ("<span style='color:{0}'>τίποτα ακόμα</span>", '', "<span style='color:{0}'>nothing yet</span>", "<span style='color:{0}'>nimic încă</span>", "<span style='color:{0}'>noch nichts</span>", "<span style='color:{0}'>rien pour l'instant</span>", "<span style='color:{0}'>nada aún</span>", "<span style='color:{0}'>ancora niente</span>"),
    ('π.χ. ΕΚΣΚΑΦΗ', '', 'e.g. EXCAVATION', 'ex. SĂPĂTURĂ', 'z. B. AUSHUB', 'p. ex. TERRASSEMENT', 'p. ej. EXCAVACIÓN', 'es. SCAVO'),
    ('επίπεδο %d…', '', 'level %d…', 'nivelul %d…', 'Ebene %d…', 'niveau %d…', 'nivel %d…', 'livello %d…'),
    ('Διόρθωση υπο-εργασίας', '', 'Edit sub-task', 'Editare sub-lucrare', 'Teilarbeit bearbeiten', 'Modifier la sous-tâche', 'Editar subtarea', 'Modifica sotto-attività'),
    ('Ανάλυση εργασίας', '', 'Task breakdown', 'Defalcarea lucrării', 'Aufgliederung der Arbeit', 'Décomposition de la tâche', 'Desglose de la tarea', "Suddivisione dell'attività"),
    ('Πόσο «μετράει» στην πρόοδο της εργασίας (1 = όλες ίσες)', '', 'How much it "counts" in the task progress (1 = all equal)', 'Cât „contează” în progresul lucrării (1 = toate egale)', 'Wie stark es im Fortschritt „zählt“ (1 = alle gleich)', "Combien elle « compte » dans l'avancement (1 = toutes égales)", 'Cuánto «cuenta» en el avance (1 = todas iguales)', "Quanto «conta» nell'avanzamento (1 = tutte uguali)"),
    ('Βάρος:', '', 'Weight:', 'Pondere:', 'Gewicht:', 'Poids :', 'Peso:', 'Peso:'),
    ('➕ Θα δημιουργηθ{0} {1} υπο-εργασί{2}', '', '➕ {1} sub-task(s) will be created', '➕ Se vor crea {1} sub-lucrări', '➕ {1} Teilarbeit(en) werden angelegt', '➕ {1} sous-tâche(s) seront créées', '➕ Se crearán {1} subtarea(s)', '➕ Verranno create {1} sotto-attività'),
    ('  (οι {0} υπάρχουν ήδη)', '', '  ({0} already exist)', '  ({0} există deja)', '  ({0} existieren bereits)', '  ({0} existent déjà)', '  ({0} ya existen)', '  ({0} esistono già)'),
    ('<b>Προεπισκόπηση:</b><br>', '', '<b>Preview:</b><br>', '<b>Previzualizare:</b><br>', '<b>Vorschau:</b><br>', '<b>Aperçu :</b><br>', '<b>Vista previa:</b><br>', '<b>Anteprima:</b><br>'),
    ('Ανάλυση', '', 'Breakdown', 'Defalcare', 'Aufgliederung', 'Décomposition', 'Desglose', 'Suddivisione'),
    ('Γράψτε τουλάχιστον το πρώτο επίπεδο.', '', 'Write at least the first level.', 'Scrieți cel puțin primul nivel.', 'Mindestens die erste Ebene eingeben.', 'Saisissez au moins le premier niveau.', 'Escriba al menos el primer nivel.', 'Scrivi almeno il primo livello.'),
    ('Πάρα πολλοί συνδυασμοί (>300). Χωρίστε τους σε λιγότερους.', '', 'Too many combinations (>300). Split them into fewer.', 'Prea multe combinații (>300). Împărțiți-le.', 'Zu viele Kombinationen (>300). Bitte aufteilen.', 'Trop de combinaisons (>300). Réduisez-les.', 'Demasiadas combinaciones (>300). Divídalas.', 'Troppe combinazioni (>300). Dividile.'),
    ('📋 Αντιγραφή ανάλυσης', '', '📋 Copy breakdown', '📋 Copiere defalcare', '📋 Aufgliederung kopieren', '📋 Copier la décomposition', '📋 Copiar desglose', '📋 Copia suddivisione'),
    ('Καμία', '', 'None', 'Niciuna', 'Keine', 'Aucune', 'Ninguna', 'Nessuna'),
    ('🔼 Α → Ω  ({0})', '', '🔼 A → Z  ({0})', '🔼 A → Z  ({0})', '🔼 A → Z  ({0})', '🔼 A → Z  ({0})', '🔼 A → Z  ({0})', '🔼 A → Z  ({0})'),
    ('🔽 Ω → Α  ({0})', '', '🔽 Z → A  ({0})', '🔽 Z → A  ({0})', '🔽 Z → A  ({0})', '🔽 Z → A  ({0})', '🔽 Z → A  ({0})', '🔽 Z → A  ({0})'),
    ('↩ Αρχική σειρά', '', '↩ Original order', '↩ Ordinea inițială', '↩ Ursprüngliche Reihenfolge', "↩ Ordre d'origine", '↩ Orden original', '↩ Ordine originale'),
    ('↔ Αυτόματο πλάτος στήλης', '', '↔ Auto-fit column', '↔ Lățime automată coloană', '↔ Spaltenbreite anpassen', '↔ Largeur automatique de la colonne', '↔ Ancho automático de columna', '↔ Larghezza automatica colonna'),
    ('↔ Αυτόματο πλάτος σε όλες', '', '↔ Auto-fit all', '↔ Lățime automată la toate', '↔ Alle Spalten anpassen', '↔ Largeur automatique partout', '↔ Ancho automático en todas', '↔ Larghezza automatica per tutte'),
    ('⊞ Ανάπτυξη όλων', '', '⊞ Expand all', '⊞ Extinde tot', '⊞ Alle aufklappen', '⊞ Tout développer', '⊞ Expandir todo', '⊞ Espandi tutto'),
    ('⊟ Σύμπτυξη όλων', '', '⊟ Collapse all', '⊟ Restrânge tot', '⊟ Alle zuklappen', '⊟ Tout réduire', '⊟ Contraer todo', '⊟ Comprimi tutto'),
    ('🧩 Ανάλυση σε όλο το έργο', '', '🧩 Breakdown across the project', '🧩 Defalcare în tot proiectul', '🧩 Aufgliederung im ganzen Projekt', '🧩 Décomposition sur tout le projet', '🧩 Desglose en todo el proyecto', '🧩 Suddivisione in tutto il progetto'),
    ('Βάρος κάθε υπο-εργασίας:', '', 'Weight of each sub-task:', 'Ponderea fiecărei sub-lucrări:', 'Gewicht jeder Teilarbeit:', 'Poids de chaque sous-tâche :', 'Peso de cada subtarea:', 'Peso di ogni sotto-attività:'),
    ("<b style='font-size:15px'>2. Σε ποιες εργασίες;</b>", '', "<b style='font-size:15px'>2. Which tasks?</b>", "<b style='font-size:15px'>2. Ce lucrări?</b>", "<b style='font-size:15px'>2. Welche Arbeiten?</b>", "<b style='font-size:15px'>2. Quelles tâches ?</b>", "<b style='font-size:15px'>2. ¿Qué tareas?</b>", "<b style='font-size:15px'>2. Quali attività?</b>"),
    ('✅ Όλες', '', '✅ All', '✅ Toate', '✅ Alle', '✅ Toutes', '✅ Todas', '✅ Tutte'),
    ('⬜ Καμία', '', '⬜ None', '⬜ Niciuna', '⬜ Keine', '⬜ Aucune', '⬜ Ninguna', '⬜ Nessuna'),
    ('🆕 Μόνο όσες δεν έχουν ανάλυση', '', '🆕 Only those without a breakdown', '🆕 Doar cele fără defalcare', '🆕 Nur ohne Aufgliederung', '🆕 Seulement celles sans décomposition', '🆕 Solo las que no tienen desglose', '🆕 Solo quelle senza suddivisione'),
    ('✔ Εφαρμογή', '', '✔ Apply', '✔ Aplică', '✔ Anwenden', '✔ Appliquer', '✔ Aplicar', '✔ Applica'),
    ('➕ Θα δημιουργηθούν {0} υπο-εργασίες σε {1} εργασίες', '', '➕ {0} sub-tasks will be created in {1} tasks', '➕ Se vor crea {0} sub-lucrări în {1} lucrări', '➕ {0} Teilarbeiten werden in {1} Arbeiten angelegt', '➕ {0} sous-tâches seront créées dans {1} tâches', '➕ Se crearán {0} subtareas en {1} tareas', '➕ Verranno create {0} sotto-attività in {1} attività'),
    ('Γράψτε την ανάλυση και τσεκάρετε εργασίες', '', 'Write the breakdown and tick tasks', 'Scrieți defalcarea și bifați lucrările', 'Aufgliederung eingeben und Arbeiten ankreuzen', 'Saisissez la décomposition et cochez les tâches', 'Escriba el desglose y marque tareas', 'Scrivi la suddivisione e spunta le attività'),
    ('Δεν υπάρχει κάτι νέο να προστεθεί.', '', 'Nothing new to add.', 'Nimic nou de adăugat.', 'Nichts Neues hinzuzufügen.', 'Rien de nouveau à ajouter.', 'Nada nuevo que añadir.', 'Niente di nuovo da aggiungere.'),
    ('Πάρα πολλοί συνδυασμοί (>300).', '', 'Too many combinations (>300).', 'Prea multe combinații (>300).', 'Zu viele Kombinationen (>300).', 'Trop de combinaisons (>300).', 'Demasiadas combinaciones (>300).', 'Troppe combinazioni (>300).'),
    ('➕  Ανάλυση εργασίας', '', '➕  Task breakdown', '➕  Defalcarea lucrării', '➕  Aufgliederung der Arbeit', '➕  Décomposition de la tâche', '➕  Desglose de la tarea', "➕  Suddivisione dell'attività"),
    ('➕  Ανάλυση σε πολλές εργασίες', '', '➕  Breakdown in many tasks', '➕  Defalcare în mai multe lucrări', '➕  Aufgliederung in vielen Arbeiten', '➕  Décomposition sur plusieurs tâches', '➕  Desglose en varias tareas', '➕  Suddivisione in più attività'),
    ('Προβολή:', '', 'View:', 'Vizualizare:', 'Ansicht:', 'Affichage :', 'Vista:', 'Vista:'),
    ('📋 Εργασία ▸ Ανάλυση', '', '📋 Task ▸ Breakdown', '📋 Lucrare ▸ Defalcare', '📋 Arbeit ▸ Aufgliederung', '📋 Tâche ▸ Décomposition', '📋 Tarea ▸ Desglose', '📋 Attività ▸ Suddivisione'),
    ('🧩 Ανάλυση ▸ Εργασία (π.χ. όλη η ΠΥΛΗ 830)', '', '🧩 Breakdown ▸ Task (e.g. all of GATE 830)', '🧩 Defalcare ▸ Lucrare (ex. toată POARTA 830)', '🧩 Aufgliederung ▸ Arbeit (z. B. ganzes TOR 830)', '🧩 Décomposition ▸ Tâche (p. ex. tout le PORTAIL 830)', '🧩 Desglose ▸ Tarea (p. ej. toda la PUERTA 830)', '🧩 Suddivisione ▸ Attività (es. tutto il VARCO 830)'),
    ('🔍 Αναζήτηση (π.χ. ΦΑΣΗ Α)…', '', '🔍 Search (e.g. PHASE A)…', '🔍 Căutare (ex. FAZA A)…', '🔍 Suche (z. B. PHASE A)…', '🔍 Recherche (p. ex. PHASE A)…', '🔍 Buscar (p. ej. FASE A)…', '🔍 Cerca (es. FASE A)…'),
    ('Κρύψε τα ολοκληρωμένα', '', 'Hide completed', 'Ascunde cele finalizate', 'Abgeschlossene ausblenden', 'Masquer les terminées', 'Ocultar terminadas', 'Nascondi completate'),
    ('Σύμπτυξη σε 1ο επίπεδο', '', 'Collapse to 1st level', 'Restrânge la primul nivel', 'Auf 1. Ebene zuklappen', 'Réduire au 1er niveau', 'Contraer al 1.er nivel', 'Comprimi al 1° livello'),
    ('Τέλος', '', 'End', 'Sfârșit', 'Ende', 'Fin', 'Fin', 'Fine'),
    ('Εργασία / ανάλυση', '', 'Task / breakdown', 'Lucrare / defalcare', 'Arbeit / Aufgliederung', 'Tâche / décomposition', 'Tarea / desglose', 'Attività / suddivisione'),
    ('Υπο-εργ.', '', 'Sub-tasks', 'Sub-lucrări', 'Teilarb.', 'Sous-tâches', 'Subtareas', 'Sotto-att.'),
    ('✔ Τέλος', '', '✔ Finish', '✔ Sfârșit', '✔ Ende', '✔ Fin', '✔ Fin', '✔ Fine'),
    ('📓 Ημέρα', '', '📓 Day', '📓 Zi', '📓 Tag', '📓 Jour', '📓 Día', '📓 Giorno'),
    ('— χωρίς ανάλυση', '', '— no breakdown', '— fără defalcare', '— ohne Aufgliederung', '— sans décomposition', '— sin desglose', '— senza suddivisione'),
    ('Διαλέξτε πρώτα μία ή περισσότερες γραμμές από το δέντρο.', '', 'Select one or more rows of the tree first.', 'Selectați întâi unul sau mai multe rânduri.', 'Zuerst eine oder mehrere Zeilen wählen.', "Sélectionnez d'abord une ou plusieurs lignes.", 'Seleccione primero una o varias filas.', 'Seleziona prima una o più righe.'),
    ('➕ {0} υπο-εργασίες σε {1} εργασί{2}', '', '➕ {0} sub-tasks in {1} task(s)', '➕ {0} sub-lucrări în {1} lucrări', '➕ {0} Teilarbeiten in {1} Arbeit(en)', '➕ {0} sous-tâches dans {1} tâche(s)', '➕ {0} subtareas en {1} tarea(s)', '➕ {0} sotto-attività in {1} attività'),
    ('✏ Διορθώθηκε', '', '✏ Edited', '✏ Editat', '✏ Bearbeitet', '✏ Modifié', '✏ Editado', '✏ Modificato'),
    ('Διαλέξτε ένα επίπεδο της ανάλυσης (όχι εργασία).', '', 'Select a breakdown level (not a task).', 'Selectați un nivel al defalcării (nu o lucrare).', 'Eine Ebene der Aufgliederung wählen (keine Arbeit).', 'Choisissez un niveau de décomposition (pas une tâche).', 'Seleccione un nivel del desglose (no una tarea).', "Seleziona un livello della suddivisione (non un'attività)."),
    ('⬆ Ανέβηκε ένα επίπεδο', '', '⬆ Moved one level up', '⬆ Mutat un nivel mai sus', '⬆ Eine Ebene höher verschoben', "⬆ Remonté d'un niveau", '⬆ Subido un nivel', '⬆ Spostato su di un livello'),
    ('Η ανάλυση μετακινείται μόνο μέσα στην ίδια εργασία', '', 'The breakdown only moves within the same task', 'Defalcarea se mută doar în aceeași lucrare', 'Aufgliederung nur innerhalb derselben Arbeit verschiebbar', 'La décomposition ne se déplace que dans la même tâche', 'El desglose solo se mueve dentro de la misma tarea', 'La suddivisione si sposta solo nella stessa attività'),
    ('↕ Μετακινήθηκε', '', '↕ Moved', '↕ Mutat', '↕ Verschoben', '↕ Déplacé', '↕ Movido', '↕ Spostato'),
    ('Να κλείσουν {0} γραμμές με ημερομηνία σήμερα;', '', "Close {0} rows with today's date?", 'Închideți {0} rânduri cu data de azi?', '{0} Zeilen mit heutigem Datum abschließen?', "Clôturer {0} lignes à la date d'aujourd'hui ?", '¿Cerrar {0} filas con fecha de hoy?', 'Chiudere {0} righe con la data di oggi?'),
    ('✔ {0} τελείωσαν', '', '✔ {0} finished', '✔ {0} terminate', '✔ {0} fertig', '✔ {0} terminées', '✔ {0} terminadas', '✔ {0} finite'),
    ('Να ξεκινήσουν {0} γραμμές σήμερα;', '', 'Start {0} rows today?', 'Începeți {0} rânduri azi?', '{0} Zeilen heute starten?', "Commencer {0} lignes aujourd'hui ?", '¿Iniciar {0} filas hoy?', 'Iniziare {0} righe oggi?'),
    ('▶ {0} ξεκίνησαν', '', '▶ {0} started', '▶ {0} începute', '▶ {0} begonnen', '▶ {0} commencées', '▶ {0} iniciadas', '▶ {0} iniziate'),
    ('Να σβηστούν έναρξη / τέλος / πρόοδος σε {0} γραμμές;', '', 'Clear start / finish / progress in {0} rows?', 'Ștergeți început / sfârșit / progres în {0} rânduri?', 'Start / Ende / Fortschritt in {0} Zeilen löschen?', 'Effacer début / fin / avancement sur {0} lignes ?', '¿Borrar inicio / fin / avance en {0} filas?', 'Cancellare inizio / fine / avanzamento in {0} righe?'),
    ('Ποσοστό για {0} γραμμ{1} (0–100):', '', 'Percentage for {0} row(s) (0–100):', 'Procent pentru {0} rânduri (0–100):', 'Prozent für {0} Zeile(n) (0–100):', 'Pourcentage pour {0} ligne(s) (0–100) :', 'Porcentaje para {0} fila(s) (0–100):', 'Percentuale per {0} righe (0–100):'),
    ('🗑 {0} υπο-εργασίες', '', '🗑 {0} sub-tasks', '🗑 {0} sub-lucrări', '🗑 {0} Teilarbeiten', '🗑 {0} sous-tâches', '🗑 {0} subtareas', '🗑 {0} sotto-attività'),
    ('Η εργασία δεν έχει ανάλυση για αντιγραφή.', '', 'The task has no breakdown to copy.', 'Lucrarea nu are defalcare de copiat.', 'Die Arbeit hat keine Aufgliederung zum Kopieren.', "La tâche n'a pas de décomposition à copier.", 'La tarea no tiene desglose para copiar.', "L'attività non ha una suddivisione da copiare."),
    ('📋 Η ανάλυση μπήκε σε {0} εργασίες', '', '📋 The breakdown was added to {0} tasks', '📋 Defalcarea a fost adăugată la {0} lucrări', '📋 Aufgliederung in {0} Arbeiten übernommen', '📋 Décomposition ajoutée à {0} tâches', '📋 El desglose se añadió a {0} tareas', '📋 Suddivisione aggiunta a {0} attività'),
    ('➕ Ανάλυση εδώ…', '', '➕ Breakdown here…', '➕ Defalcare aici…', '➕ Aufgliederung hier…', '➕ Décomposition ici…', '➕ Desglose aquí…', '➕ Suddivisione qui…'),
    ('💡 Σύρετε ένα επίπεδο με το ποντίκι για να το βάλετε αλλού', '', '💡 Drag a level with the mouse to move it elsewhere', '💡 Trageți un nivel cu mouse-ul pentru a-l muta', '💡 Ebene mit der Maus an eine andere Stelle ziehen', '💡 Faites glisser un niveau pour le déplacer', '💡 Arrastre un nivel con el ratón para moverlo', '💡 Trascina un livello con il mouse per spostarlo'),
    ('🔢 Σειρά εργασιών', '', '🔢 Task order', '🔢 Ordinea lucrărilor', '🔢 Reihenfolge der Arbeiten', '🔢 Ordre des tâches', '🔢 Orden de tareas', '🔢 Ordine delle attività'),
    ('💾 Αποθήκευση της σειράς ως πρότυπο…', '', '💾 Save the order as a template…', '💾 Salvează ordinea ca șablon…', '💾 Reihenfolge als Vorlage speichern…', "💾 Enregistrer l'ordre comme modèle…", '💾 Guardar el orden como plantilla…', "💾 Salva l'ordine come modello…"),
    ('Εφαρμογή', '', 'Apply', 'Aplică', 'Anwenden', 'Appliquer', 'Aplicar', 'Applica'),
    ('Πρότυπο', '', 'Template', 'Șablon', 'Vorlage', 'Modèle', 'Plantilla', 'Modello'),
    ('Όνομα προτύπου:', '', 'Template name:', 'Nume șablon:', 'Vorlagenname:', 'Nom du modèle :', 'Nombre de plantilla:', 'Nome modello:'),
    ('Θεμέλιο – ', '', 'Foundation – ', 'Fundație – ', 'Fundament – ', 'Fondation – ', 'Cimiento – ', 'Fondazione –'),
    ('Σύνδεση', '', 'Link', 'Legătură', 'Verknüpfung', 'Lien', 'Vínculo', 'Collegamento'),
    ('Καθυστ.', '', 'Lag', 'Decalaj', 'Verzug', 'Décalage', 'Desfase', 'Ritardo'),
    ('🧪 Έλεγχος (πύλη)', '', '🧪 Check (gate)', '🧪 Control (poartă)', '🧪 Prüfung (Tor)', '🧪 Contrôle (étape)', '🧪 Control (puerta)', '🧪 Controllo (varco)'),
    ('📋 Πρότυπο σειράς εργασιών', '', '📋 Task sequence template', '📋 Șablon secvență lucrări', '📋 Vorlage Arbeitsfolge', '📋 Modèle de séquence de tâches', '📋 Plantilla de secuencia de tareas', '📋 Modello di sequenza attività'),
    ('π.χ. Θεμέλιο αποζεύκτη', '', 'e.g. Disconnector foundation', 'ex. Fundație separator', 'z. B. Trenner-Fundament', 'p. ex. Fondation de sectionneur', 'p. ej. Cimiento de seccionador', 'es. Fondazione sezionatore'),
    ('📚 Από βιβλιοθήκη', '', '📚 From library', '📚 Din bibliotecă', '📚 Aus Bibliothek', '📚 Depuis la bibliothèque', '📚 Desde biblioteca', '📚 Dalla libreria'),
    (' ημ.', '', ' d', ' z', ' T', ' j', ' d', ' gg'),
    (' (εδώ: με «{0}»)', '', ' (here: with "{0}")', ' (aici: cu „{0}”)', ' (hier: mit „{0}“)', ' (ici : avec « {0} »)', ' (aquí: con «{0}»)', ' (qui: con «{0}»)'),
    ('Σύνδεση με την προηγούμενη εργασία', '', 'Link with the previous task', 'Legătură cu lucrarea anterioară', 'Verknüpfung mit der vorherigen Arbeit', 'Lien avec la tâche précédente', 'Vínculo con la tarea anterior', "Collegamento con l'attività precedente"),
    ('Δώστε ένα όνομα στο πρότυπο.', '', 'Give the template a name.', 'Dați un nume șablonului.', 'Vorlage benennen.', 'Donnez un nom au modèle.', 'Dé un nombre a la plantilla.', 'Dai un nome al modello.'),
    ('Προσθέστε τουλάχιστον μία εργασία.', '', 'Add at least one task.', 'Adăugați cel puțin o lucrare.', 'Mindestens eine Arbeit hinzufügen.', 'Ajoutez au moins une tâche.', 'Añada al menos una tarea.', "Aggiungi almeno un'attività."),
    ('📋 Εργασίες από πρότυπο σειράς', '', '📋 Tasks from a sequence template', '📋 Lucrări din șablon de secvență', '📋 Arbeiten aus Folge-Vorlage', '📋 Tâches depuis un modèle de séquence', '📋 Tareas desde plantilla de secuencia', '📋 Attività da modello di sequenza'),
    ('{0}  ({1} εργασίες)', '', '{0}  ({1} tasks)', '{0}  ({1} lucrări)', '{0}  ({1} Arbeiten)', '{0}  ({1} tâches)', '{0}  ({1} tareas)', '{0}  ({1} attività)'),
    ('1️⃣ Πρότυπο:', '', '1️⃣ Template:', '1️⃣ Șablon:', '1️⃣ Vorlage:', '1️⃣ Modèle :', '1️⃣ Plantilla:', '1️⃣ Modello:'),
    ('2️⃣ Σε ποια θεμέλια:', '', '2️⃣ Which foundations:', '2️⃣ Ce fundații:', '2️⃣ Welche Fundamente:', '2️⃣ Quelles fondations :', '2️⃣ Qué cimientos:', '2️⃣ Quali fondazioni:'),
    ('ή νέα θεμέλια, π.χ. Ζυγός 1, Ζυγός 2 (με κόμμα)', '', 'or new foundations, e.g. Bay 1, Bay 2 (comma-separated)', 'sau fundații noi, ex. Travee 1, Travee 2 (cu virgulă)', 'oder neue Fundamente, z. B. Feld 1, Feld 2 (mit Komma)', 'ou nouvelles fondations, p. ex. Travée 1, Travée 2 (virgules)', 'o nuevos cimientos, p. ej. Vano 1, Vano 2 (con comas)', 'o nuove fondazioni, es. Campata 1, Campata 2 (con virgole)'),
    ('3️⃣ Έναρξη:', '', '3️⃣ Start:', '3️⃣ Început:', '3️⃣ Start:', '3️⃣ Début :', '3️⃣ Inicio:', '3️⃣ Inizio:'),
    ('Όλα τα θεμέλια ξεκινούν μαζί', '', 'All foundations start together', 'Toate fundațiile încep împreună', 'Alle Fundamente beginnen gleichzeitig', 'Toutes les fondations commencent ensemble', 'Todos los cimientos empiezan a la vez', 'Tutte le fondazioni iniziano insieme'),
    ('Το ίδιο συνεργείο πάει από θεμέλιο σε θεμέλιο (κλιμακωτά)', '', 'The same crew moves from foundation to foundation (staggered)', 'Aceeași echipă trece de la o fundație la alta (eșalonat)', 'Derselbe Trupp zieht von Fundament zu Fundament (gestaffelt)', 'La même équipe passe de fondation en fondation (échelonné)', 'La misma cuadrilla pasa de cimiento en cimiento (escalonado)', 'La stessa squadra passa da fondazione a fondazione (scaglionato)'),
    ('Συνεργεία:', '', 'Crews:', 'Echipe:', 'Trupps:', 'Équipes :', 'Cuadrillas:', 'Squadre:'),
    ('📋 Δημιουργία', '', '📋 Create', '📋 Creare', '📋 Erstellen', '📋 Créer', '📋 Crear', '📋 Crea'),
    ('Τσεκάρετε θεμέλια ή γράψτε νέα.', '', 'Tick foundations or write new ones.', 'Bifați fundații sau scrieți altele noi.', 'Fundamente ankreuzen oder neue eingeben.', 'Cochez des fondations ou saisissez-en de nouvelles.', 'Marque cimientos o escriba nuevos.', 'Spunta le fondazioni o scrivine di nuove.'),
    ('👷 Εργολάβοι & ειδικότητες', '', '👷 Subcontractors & trades', '👷 Subcontractanți & specialități', '👷 Subunternehmer & Gewerke', '👷 Sous-traitants & corps de métier', '👷 Subcontratistas y oficios', '👷 Subappaltatori e mestieri'),
    ('Ειδικότητες (με κόμμα)', '', 'Trades (comma-separated)', 'Specialități (cu virgulă)', 'Gewerke (mit Komma)', 'Corps de métier (virgules)', 'Oficios (con comas)', 'Mestieri (con virgole)'),
    ('Τηλέφωνο', '', 'Phone', 'Telefon', 'Telefon', 'Téléphone', 'Teléfono', 'Telefono'),
    ('➕ Νέος εργολάβος', '', '➕ New subcontractor', '➕ Subcontractant nou', '➕ Neuer Subunternehmer', '➕ Nouveau sous-traitant', '➕ Nuevo subcontratista', '➕ Nuovo subappaltatore'),
    ('🗑 Αφαίρεση', '', '🗑 Remove', '🗑 Elimină', '🗑 Entfernen', '🗑 Retirer', '🗑 Quitar', '🗑 Rimuovi'),
    ('Ειδικότητες: ', '', 'Trades: ', 'Specialități: ', 'Gewerke: ', 'Corps de métier : ', 'Oficios: ', 'Mestieri:'),
    ('📅 Ημερομηνίες φάσης', '', '📅 Phase dates', '📅 Datele fazei', '📅 Phasendaten', '📅 Dates de la phase', '📅 Fechas de la fase', '📅 Date della fase'),
    ('Η λήξη είναι πριν από την έναρξη.', '', 'The end is before the start.', 'Sfârșitul este înainte de început.', 'Das Ende liegt vor dem Start.', 'La fin est avant le début.', 'El fin es anterior al inicio.', "La fine è prima dell'inizio."),
    ('🧪 Ποιοτικός έλεγχος', '', '🧪 Quality check', '🧪 Control de calitate', '🧪 Qualitätsprüfung', '🧪 Contrôle qualité', '🧪 Control de calidad', '🧪 Controllo qualità'),
    ('✅ Πέρασε', '', '✅ Passed', '✅ Admis', '✅ Bestanden', '✅ Réussi', '✅ Superado', '✅ Superato'),
    ('❌ Απέτυχε', '', '❌ Failed', '❌ Respins', '❌ Nicht bestanden', '❌ Échoué', '❌ Fallido', '❌ Non superato'),
    ('Αποτέλεσμα:', '', 'Result:', 'Rezultat:', 'Ergebnis:', 'Résultat :', 'Resultado:', 'Risultato:'),
    ('π.χ. Ev2 = 92 MPa · συμπύκνωση 98%', '', 'e.g. Ev2 = 92 MPa · compaction 98%', 'ex. Ev2 = 92 MPa · compactare 98%', 'z. B. Ev2 = 92 MPa · Verdichtung 98%', 'p. ex. Ev2 = 92 MPa · compactage 98%', 'p. ej. Ev2 = 92 MPa · compactación 98%', 'es. Ev2 = 92 MPa · compattazione 98%'),
    ('Μέτρηση:', '', 'Measurement:', 'Măsurătoare:', 'Messwert:', 'Mesure :', 'Medición:', 'Misura:'),
    ('π.χ. ≥ 80 MPa · ≥ 95% Proctor', '', 'e.g. ≥ 80 MPa · ≥ 95% Proctor', 'ex. ≥ 80 MPa · ≥ 95% Proctor', 'z. B. ≥ 80 MPa · ≥ 95% Proctor', 'p. ex. ≥ 80 MPa · ≥ 95% Proctor', 'p. ej. ≥ 80 MPa · ≥ 95% Proctor', 'es. ≥ 80 MPa · ≥ 95% Proctor'),
    ('Όριο / απαίτηση:', '', 'Limit / requirement:', 'Limită / cerință:', 'Grenzwert / Anforderung:', 'Limite / exigence :', 'Límite / requisito:', 'Limite / requisito:'),
    ('Εργαστήριο / επιβλέπων', '', 'Laboratory / supervisor', 'Laborator / supraveghetor', 'Labor / Bauleitung', 'Laboratoire / contrôleur', 'Laboratorio / supervisor', 'Laboratorio / direttore lavori'),
    ('📎 Πιστοποιητικά / φωτογραφίες:', '', '📎 Certificates / photos:', '📎 Certificate / fotografii:', '📎 Zertifikate / Fotos:', '📎 Certificats / photos :', '📎 Certificados / fotos:', '📎 Certificati / foto:'),
    ('📎 Προσθήκη αρχείων…', '', '📎 Add files…', '📎 Adăugare fișiere…', '📎 Dateien hinzufügen…', '📎 Ajouter des fichiers…', '📎 Añadir archivos…', '📎 Aggiungi file…'),
    ('📂 Άνοιγμα', '', '📂 Open', '📂 Deschide', '📂 Öffnen', '📂 Ouvrir', '📂 Abrir', '📂 Apri'),
    ("<span style='color:%s'>Ιστορικό: %s</span>", '', "<span style='color:%s'>History: %s</span>", "<span style='color:%s'>Istoric: %s</span>", "<span style='color:%s'>Verlauf: %s</span>", "<span style='color:%s'>Historique : %s</span>", "<span style='color:%s'>Historial: %s</span>", "<span style='color:%s'>Cronologia: %s</span>"),
    ('   (δεν υπάρχει σε αυτόν τον υπολογιστή)', '', '   (not on this computer)', '   (nu există pe acest calculator)', '   (nicht auf diesem Computer)', '   (absent de cet ordinateur)', '   (no está en este equipo)', '   (non presente su questo computer)'),
    ('Πιστοποιητικά / φωτογραφίες', '', 'Certificates / photos', 'Certificate / fotografii', 'Zertifikate / Fotos', 'Certificats / photos', 'Certificados / fotos', 'Certificati / foto'),
    ('PDF / εικόνες (*.pdf *.PDF ', 'f', 'PDF / images (*.pdf *.PDF ', 'PDF / imagini (*.pdf *.PDF ', 'PDF / Bilder (*.pdf *.PDF ', 'PDF / images (*.pdf *.PDF ', 'PDF / imágenes (*.pdf *.PDF ', 'PDF / immagini (*.pdf *.PDF'),
    ('<b>{0}</b><br>Πρόγραμμα: {1} – {2}', '', '<b>{0}</b><br>Schedule: {1} – {2}', '<b>{0}</b><br>Grafic: {1} – {2}', '<b>{0}</b><br>Plan: {1} – {2}', '<b>{0}</b><br>Planning : {1} – {2}', '<b>{0}</b><br>Programa: {1} – {2}', '<b>{0}</b><br>Programma: {1} – {2}'),
    ('<br>Πραγματικό: {0} – {1}', '', '<br>Actual: {0} – {1}', '<br>Real: {0} – {1}', '<br>Ist: {0} – {1}', '<br>Réel : {0} – {1}', '<br>Real: {0} – {1}', '<br>Effettivo: {0} – {1}'),
    ('<br>Πρόβλεψη λήξης: {0}', '', '<br>Forecast end: {0}', '<br>Sfârșit estimat: {0}', '<br>Prognose Ende: {0}', '<br>Fin prévue : {0}', '<br>Fin prevista: {0}', '<br>Fine prevista: {0}'),
    ('<br><i>Σύρετε για νέα έναρξη · την άκρη για νέα διάρκεια</i>', '', '<br><i>Drag for a new start · the edge for a new duration</i>', '<br><i>Trageți pentru un nou început · marginea pentru o nouă durată</i>', '<br><i>Ziehen für neuen Start · Rand für neue Dauer</i>', '<br><i>Glissez pour un nouveau début · le bord pour une nouvelle durée</i>', '<br><i>Arrastre para nuevo inicio · el borde para nueva duración</i>', '<br><i>Trascina per un nuovo inizio · il bordo per una nuova durata</i>'),
    ('📊 {0}: νέα έναρξη {1}', '', '📊 {0}: new start {1}', '📊 {0}: început nou {1}', '📊 {0}: neuer Start {1}', '📊 {0} : nouveau début {1}', '📊 {0}: nuevo inicio {1}', '📊 {0}: nuovo inizio {1}'),
    ('📊 {0}: διάρκεια {1} εργάσιμες', '', '📊 {0}: duration {1} working days', '📊 {0}: durată {1} zile lucrătoare', '📊 {0}: Dauer {1} Arbeitstage', '📊 {0} : durée {1} jours ouvrés', '📊 {0}: duración {1} días laborables', '📊 {0}: durata {1} giorni lavorativi'),
    ('📅 Εισαγωγή χρονοδιαγράμματος', '', '📅 Import schedule', '📅 Import grafic', '📅 Zeitplan importieren', '📅 Importer un planning', '📅 Importar cronograma', '📅 Importa cronoprogramma'),
    ('Πού να μπει;', '', 'Where should it go?', 'Unde să fie pus?', 'Wohin?', 'Où le placer ?', '¿Dónde ponerlo?', 'Dove inserirlo?'),
    ('🆕 Νέο έργο', '', '🆕 New project', '🆕 Proiect nou', '🆕 Neues Projekt', '🆕 Nouveau projet', '🆕 Nuevo proyecto', '🆕 Nuovo progetto'),
    ('🔄 Ενημέρωση του έργου «{0}» (η πρόοδος μένει)', '', '🔄 Update project "{0}" (progress is kept)', '🔄 Actualizare proiect „{0}” (progresul rămâne)', '🔄 Projekt „{0}“ aktualisieren (Fortschritt bleibt)', "🔄 Mettre à jour le projet « {0} » (l'avancement est conservé)", '🔄 Actualizar el proyecto «{0}» (el avance se conserva)', "🔄 Aggiorna il progetto «{0}» (l'avanzamento resta)"),
    ('⚖ Ανάλογα με τη διάρκεια (αυτόματα 1–10)', '', '⚖ By duration (automatic 1–10)', '⚖ După durată (automat 1–10)', '⚖ Nach Dauer (automatisch 1–10)', '⚖ Selon la durée (auto 1–10)', '⚖ Según la duración (automático 1–10)', '⚖ In base alla durata (automatico 1–10)'),
    ('Ίδια για όλες (5)', '', 'Same for all (5)', 'La fel pentru toate (5)', 'Gleich für alle (5)', 'Identique pour toutes (5)', 'Igual para todas (5)', 'Uguale per tutte (5)'),
    ('🧱 Από τις ομάδες του χρονοδιαγράμματος', '', "🧱 From the schedule's groups", '🧱 Din grupurile graficului', '🧱 Aus den Gruppen des Zeitplans', '🧱 Depuis les groupes du planning', '🧱 Desde los grupos del cronograma', '🧱 Dai gruppi del cronoprogramma'),
    ('Όλες σε μία ζώνη', '', 'All in one zone', 'Toate într-o zonă', 'Alle in einer Zone', 'Toutes dans une zone', 'Todas en una zona', 'Tutte in una zona'),
    ('Να περάσει και η % ολοκλήρωσης από το χρονοδιάγραμμα', '', 'Also take the % complete from the schedule', 'Preia și % de finalizare din grafic', 'Auch den Fertigstellungsgrad aus dem Zeitplan übernehmen', "Reprendre aussi le % d'achèvement du planning", 'Tomar también el % completado del cronograma', 'Prendi anche la % di completamento dal cronoprogramma'),
    ('Βαρύτητα:', '', 'Weight:', 'Pondere:', 'Gewichtung:', 'Poids :', 'Peso:', 'Peso:'),
    ('Θεμέλια / ζώνες:', '', 'Foundations / zones:', 'Fundații / zone:', 'Fundamente / Zonen:', 'Fondations / zones :', 'Cimientos / zonas:', 'Fondazioni / zone:'),
    ('Ζώνη', '', 'Zone', 'Zonă', 'Zone', 'Zone', 'Zona', 'Zona'),
    ('Αλλαγή στο έργο', '', 'Change in project', 'Modificare în proiect', 'Änderung im Projekt', 'Changement dans le projet', 'Cambio en el proyecto', 'Modifica nel progetto'),
    ('✔ Εισαγωγή', '', '✔ Import', '✔ Import', '✔ Importieren', '✔ Importer', '✔ Importar', '✔ Importa'),
    ('🆕 νέα εργασία', '', '🆕 new task', '🆕 lucrare nouă', '🆕 neue Arbeit', '🆕 nouvelle tâche', '🆕 nueva tarea', '🆕 nuova attività'),
    ('✏️ όνομα: «{0}» → «{1}»', '', '✏️ name: "{0}" → "{1}"', '✏️ nume: „{0}” → „{1}”', '✏️ Name: „{0}“ → „{1}“', '✏️ nom : « {0} » → « {1} »', '✏️ nombre: «{0}» → «{1}»', '✏️ nome: «{0}» → «{1}»'),
    ('= χωρίς αλλαγή', '', '= no change', '= fără modificare', '= keine Änderung', '= aucun changement', '= sin cambios', '= nessuna modifica'),
    ('Διπλό κλικ για μετονομασία της ζώνης', '', 'Double-click to rename the zone', 'Dublu-clic pentru redenumirea zonei', 'Doppelklick zum Umbenennen der Zone', 'Double-clic pour renommer la zone', 'Doble clic para renombrar la zona', 'Doppio clic per rinominare la zona'),
    (' · {0} δεν υπάρχουν πια στο χρονοδιάγραμμα (μένουν στο έργο)', '', ' · {0} are no longer in the schedule (they stay in the project)', ' · {0} nu mai sunt în grafic (rămân în proiect)', ' · {0} sind nicht mehr im Zeitplan (bleiben im Projekt)', ' · {0} ne sont plus dans le planning (restent dans le projet)', ' · {0} ya no están en el cronograma (quedan en el proyecto)', ' · {0} non sono più nel cronoprogramma (restano nel progetto)'),
    ('Ιαν', '', 'Jan', 'Ian', 'Jan', 'janv', 'ene', 'gen'),
    ('Φεβ', '', 'Feb', 'Feb', 'Feb', 'févr', 'feb', 'feb'),
    ('Μαρ', '', 'Mar', 'Mar', 'Mär', 'mars', 'mar', 'mar'),
    ('Απρ', '', 'Apr', 'Apr', 'Apr', 'avr', 'abr', 'apr'),
    ('Μαΐ', '', 'May', 'Mai', 'Mai', 'mai', 'may', 'mag'),
    ('Ιουν', '', 'Jun', 'Iun', 'Jun', 'juin', 'jun', 'giu'),
    ('Ιουλ', '', 'Jul', 'Iul', 'Jul', 'juil', 'jul', 'lug'),
    ('Αυγ', '', 'Aug', 'Aug', 'Aug', 'août', 'ago', 'ago'),
    ('Σεπ', '', 'Sep', 'Sep', 'Sep', 'sept', 'sep', 'set'),
    ('Οκτ', '', 'Oct', 'Oct', 'Okt', 'oct', 'oct', 'ott'),
    ('Νοε', '', 'Nov', 'Noi', 'Nov', 'nov', 'nov', 'nov'),
    ('Δεκ', '', 'Dec', 'Dec', 'Dez', 'déc', 'dic', 'dic'),
    ('<b>{0} {1}</b><br>{2} → {3} · {4} ημ.', '', '<b>{0} {1}</b><br>{2} → {3} · {4} d', '<b>{0} {1}</b><br>{2} → {3} · {4} z', '<b>{0} {1}</b><br>{2} → {3} · {4} T', '<b>{0} {1}</b><br>{2} → {3} · {4} j', '<b>{0} {1}</b><br>{2} → {3} · {4} d', '<b>{0} {1}</b><br>{2} → {3} · {4} gg'),
    ('<br>Ολοκλήρωση: {0}%', '', '<br>Complete: {0}%', '<br>Finalizat: {0}%', '<br>Fertig: {0}%', '<br>Achevé : {0}%', '<br>Completado: {0}%', '<br>Completato: {0}%'),
    ('<br>Πόροι: {0}', '', '<br>Resources: {0}', '<br>Resurse: {0}', '<br>Ressourcen: {0}', '<br>Ressources : {0}', '<br>Recursos: {0}', '<br>Risorse: {0}'),
    ("<br><span style='color:#e74c3c'>Κρίσιμη διαδρομή</span>", '', "<br><span style='color:#e74c3c'>Critical path</span>", "<br><span style='color:#e74c3c'>Drum critic</span>", "<br><span style='color:#e74c3c'>Kritischer Pfad</span>", "<br><span style='color:#e74c3c'>Chemin critique</span>", "<br><span style='color:#e74c3c'>Ruta crítica</span>", "<br><span style='color:#e74c3c'>Percorso critico</span>"),
    ('<br>Βασικό: {0} → {1}', '', '<br>Baseline: {0} → {1}', '<br>Referință: {0} → {1}', '<br>Basisplan: {0} → {1}', '<br>Référence : {0} → {1}', '<br>Línea base: {0} → {1}', '<br>Baseline: {0} → {1}'),
    ('📂 Άνοιγμα…', '', '📂 Open…', '📂 Deschide…', '📂 Öffnen…', '📂 Ouvrir…', '📂 Abrir…', '📂 Apri…'),
    ('Άνοιγμα .mpp / .xml / .mpx / .xer (ή σύρετε το αρχείο εδώ)', '', 'Open .mpp / .xml / .mpx / .xer (or drag the file here)', 'Deschide .mpp / .xml / .mpx / .xer (sau trageți fișierul aici)', '.mpp / .xml / .mpx / .xer öffnen (oder Datei hierher ziehen)', 'Ouvrir .mpp / .xml / .mpx / .xer (ou glissez le fichier ici)', 'Abrir .mpp / .xml / .mpx / .xer (o arrastre el archivo aquí)', 'Apri .mpp / .xml / .mpx / .xer (o trascina il file qui)'),
    ('Ξαναδιάβασμα του αρχείου', '', 'Re-read the file', 'Recitește fișierul', 'Datei neu einlesen', 'Relire le fichier', 'Volver a leer el archivo', 'Rileggi il file'),
    ('📥 Στο έργο…', '', '📥 To project…', '📥 În proiect…', '📥 Ins Projekt…', '📥 Vers le projet…', '📥 Al proyecto…', '📥 Nel progetto…'),
    ('Εισαγωγή / ενημέρωση του έργου από αυτό το χρονοδιάγραμμα', '', 'Import / update the project from this schedule', 'Import / actualizare proiect din acest grafic', 'Projekt aus diesem Zeitplan importieren / aktualisieren', 'Importer / mettre à jour le projet depuis ce planning', 'Importar / actualizar el proyecto desde este cronograma', 'Importa / aggiorna il progetto da questo cronoprogramma'),
    ('🔍 Αναζήτηση εργασίας…', '', '🔍 Search task…', '🔍 Căutare lucrare…', '🔍 Arbeit suchen…', '🔍 Rechercher une tâche…', '🔍 Buscar tarea…', '🔍 Cerca attività…'),
    ('Ανάπτυξη όλων', '', 'Expand all', 'Extinde tot', 'Alle aufklappen', 'Tout développer', 'Expandir todo', 'Espandi tutto'),
    ('Σύμπτυξη σε ομάδες', '', 'Collapse to groups', 'Restrânge la grupuri', 'Auf Gruppen zuklappen', 'Réduire aux groupes', 'Contraer a grupos', 'Comprimi ai gruppi'),
    ('Εβδομάδες', '', 'Weeks', 'Săptămâni', 'Wochen', 'Semaines', 'Semanas', 'Settimane'),
    ('Μήνες', '', 'Months', 'Luni', 'Monate', 'Mois', 'Meses', 'Mesi'),
    ('Όλο το έργο', '', 'Whole project', 'Tot proiectul', 'Ganzes Projekt', 'Tout le projet', 'Todo el proyecto', 'Tutto il progetto'),
    ('Κλίμακα (ή Ctrl + ροδέλα πάνω στο Gantt)', '', 'Scale (or Ctrl + wheel over the Gantt)', 'Scară (sau Ctrl + rotiță pe Gantt)', 'Maßstab (oder Strg + Mausrad im Gantt)', 'Échelle (ou Ctrl + molette sur le Gantt)', 'Escala (o Ctrl + rueda sobre el Gantt)', 'Scala (o Ctrl + rotella sul Gantt)'),
    ('🎯 Σήμερα', '', '🎯 Today', '🎯 Azi', '🎯 Heute', "🎯 Aujourd'hui", '🎯 Hoy', '🎯 Oggi'),
    ('Κρίσιμη', '', 'Critical', 'Critic', 'Kritisch', 'Critique', 'Crítica', 'Critico'),
    ('Κόκκινες οι εργασίες της κρίσιμης διαδρομής', '', 'Critical-path tasks in red', 'Lucrările de pe drumul critic cu roșu', 'Arbeiten des kritischen Pfads in Rot', 'Tâches du chemin critique en rouge', 'Tareas de la ruta crítica en rojo', 'Attività del percorso critico in rosso'),
    ('Βασικό', '', 'Baseline', 'Referință', 'Basisplan', 'Référence', 'Línea base', 'Baseline'),
    ('Gantt σε PDF (A3 οριζόντιο) – ό,τι φαίνεται στο δέντρο', '', 'Gantt to PDF (A3 landscape) – whatever is shown in the tree', 'Gantt în PDF (A3 orizontal) – ce se vede în arbore', 'Gantt als PDF (A3 quer) – was im Baum sichtbar ist', "Gantt en PDF (A3 paysage) – ce qui est affiché dans l'arbre", 'Gantt a PDF (A3 horizontal) – lo que se ve en el árbol', "Gantt in PDF (A3 orizzontale) – ciò che è visibile nell'albero"),
    ('📂  Άνοιγμα χρονοδιαγράμματος', '', '📂  Open schedule', '📂  Deschide grafic', '📂  Zeitplan öffnen', '📂  Ouvrir un planning', '📂  Abrir cronograma', '📂  Apri cronoprogramma'),
    ('📅 Άνοιγμα χρονοδιαγράμματος', '', '📅 Open schedule', '📅 Deschide grafic', '📅 Zeitplan öffnen', '📅 Ouvrir un planning', '📅 Abrir cronograma', '📅 Apri cronoprogramma'),
    ('⏳ Άνοιγμα {0}…', '', '⏳ Opening {0}…', '⏳ Se deschide {0}…', '⏳ Öffne {0}…', '⏳ Ouverture de {0}…', '⏳ Abriendo {0}…', '⏳ Apertura di {0}…'),
    ('Διάρκεια', '', 'Duration', 'Durată', 'Dauer', 'Durée', 'Duración', 'Durata'),
    ('Προκάτοχοι', '', 'Predecessors', 'Predecesori', 'Vorgänger', 'Prédécesseurs', 'Predecesoras', 'Predecessori'),
    ('Πόροι', '', 'Resources', 'Resurse', 'Ressourcen', 'Ressources', 'Recursos', 'Risorse'),
    ('  ·  {0} εργασίες', '', '  ·  {0} tasks', '  ·  {0} lucrări', '  ·  {0} Arbeiten', '  ·  {0} tâches', '  ·  {0} tareas', '  ·  {0} attività'),
    (' ({0} κρίσιμες)', '', ' ({0} critical)', ' ({0} critice)', ' ({0} kritisch)', ' ({0} critiques)', ' ({0} críticas)', ' ({0} critiche)'),
    ('  ·  κατάσταση {0}', '', '  ·  status {0}', '  ·  stare {0}', '  ·  Stand {0}', '  ·  état {0}', '  ·  estado {0}', '  ·  stato {0}'),
    ('  ·  🔗 συνδεδεμένο με το έργο', '', '  ·  🔗 linked to the project', '  ·  🔗 legat de proiect', '  ·  🔗 mit dem Projekt verknüpft', '  ·  🔗 lié au projet', '  ·  🔗 vinculado al proyecto', '  ·  🔗 collegato al progetto'),
    ('Gantt σε PDF', '', 'Gantt to PDF', 'Gantt în PDF', 'Gantt als PDF', 'Gantt en PDF', 'Gantt a PDF', 'Gantt in PDF'),
    ('Το αρχείο είναι ανοιχτό. Κλείστε το και ξαναδοκιμάστε.', '', 'The file is open. Close it and try again.', 'Fișierul este deschis. Închideți-l și reîncercați.', 'Die Datei ist geöffnet. Schließen und erneut versuchen.', 'Le fichier est ouvert. Fermez-le et réessayez.', 'El archivo está abierto. Ciérrelo y vuelva a intentarlo.', 'Il file è aperto. Chiudilo e riprova.'),
    ('Έργο', '', 'Project', 'Proiect', 'Projekt', 'Projet', 'Proyecto', 'Progetto'),
    ('Θεμέλια', '', 'Foundations', 'Fundații', 'Fundamente', 'Fondations', 'Cimientos', 'Fondazioni'),
    ('Εργασίες', '', 'Tasks', 'Lucrări', 'Arbeiten', 'Tâches', 'Tareas', 'Attività'),
    ('Έτοιμο', '', 'Ready', 'Gata', 'Fertig', 'Prêt', 'Listo', 'Pronto'),
    ('🧙 Οδηγός νέου έργου', '', '🧙 New project wizard', '🧙 Asistent proiect nou', '🧙 Assistent neues Projekt', '🧙 Assistant nouveau projet', '🧙 Asistente de nuevo proyecto', '🧙 Procedura guidata nuovo progetto'),
    ('<h2>1. Πώς λέγεται το έργο;</h2>', '', '<h2>1. What is the project called?</h2>', '<h2>1. Cum se numește proiectul?</h2>', '<h2>1. Wie heißt das Projekt?</h2>', "<h2>1. Comment s'appelle le projet ?</h2>", '<h2>1. ¿Cómo se llama el proyecto?</h2>', '<h2>1. Come si chiama il progetto?</h2>'),
    ('π.χ. BESS Αμύνταιο II – Θεμέλια', '', 'e.g. BESS Amyntaio II – Foundations', 'ex. BESS Amyntaio II – Fundații', 'z. B. BESS Amyntaio II – Fundamente', 'p. ex. BESS Amyntaio II – Fondations', 'p. ej. BESS Amyntaio II – Cimientos', 'es. BESS Amyntaio II – Fondazioni'),
    ('Τοποθεσία:', '', 'Location:', 'Locație:', 'Ort:', 'Lieu :', 'Ubicación:', 'Località:'),
    ('Κύριος έργου:', '', 'Owner:', 'Beneficiar:', 'Bauherr:', "Maître d'ouvrage :", 'Promotor:', 'Committente:'),
    ('Ανάδοχος:', '', 'Contractor:', 'Antreprenor:', 'Auftragnehmer:', 'Entrepreneur :', 'Contratista:', 'Appaltatore:'),
    ('Πόσα:', '', 'How many:', 'Câte:', 'Wie viele:', 'Combien :', 'Cuántos:', 'Quanti:'),
    ('Όνομα (πρόθεμα):', '', 'Name (prefix):', 'Nume (prefix):', 'Name (Präfix):', 'Nom (préfixe) :', 'Nombre (prefijo):', 'Nome (prefisso):'),
    ('Αρίθμηση από:', '', 'Numbering from:', 'Numerotare de la:', 'Nummerierung ab:', 'Numérotation à partir de :', 'Numeración desde:', 'Numerazione da:'),
    ('Θα γίνουν:', '', 'Will be:', 'Vor fi:', 'Werden:', 'Seront :', 'Serán:', 'Saranno:'),
    ('{0}   ·  βαρ. {1}  ·  {2} ημ.', '', '{0}   ·  wt. {1}  ·  {2} d', '{0}   ·  pond. {1}  ·  {2} z', '{0}   ·  Gew. {1}  ·  {2} T', '{0}   ·  poids {1}  ·  {2} j', '{0}   ·  peso {1}  ·  {2} d', '{0}   ·  peso {1}  ·  {2} gg'),
    ('Ποιες ημέρες δουλεύετε:', '', 'Which days do you work:', 'În ce zile lucrați:', 'An welchen Tagen arbeiten Sie:', 'Quels jours travaillez-vous :', 'Qué días trabajan:', 'In quali giorni lavorate:'),
    ('◀ Πίσω', '', '◀ Back', '◀ Înapoi', '◀ Zurück', '◀ Retour', '◀ Atrás', '◀ Indietro'),
    ('Επόμενο ▶', '', 'Next ▶', 'Următor ▶', 'Weiter ▶', 'Suivant ▶', 'Siguiente ▶', 'Avanti ▶'),
    ('Οδηγός', '', 'Wizard', 'Asistent', 'Assistent', 'Assistant', 'Asistente', 'Procedura guidata'),
    ('Γράψτε ένα όνομα για το έργο.', '', 'Enter a name for the project.', 'Introduceți un nume pentru proiect.', 'Namen für das Projekt eingeben.', 'Saisissez un nom pour le projet.', 'Escriba un nombre para el proyecto.', 'Inserisci un nome per il progetto.'),
    ('Τσεκάρετε τουλάχιστον μία εργασία.', '', 'Tick at least one task.', 'Bifați cel puțin o lucrare.', 'Mindestens eine Arbeit ankreuzen.', 'Cochez au moins une tâche.', 'Marque al menos una tarea.', "Spunta almeno un'attività."),
    ('✔ Δημιουργία έργου', '', '✔ Create project', '✔ Creare proiect', '✔ Projekt erstellen', '✔ Créer le projet', '✔ Crear proyecto', '✔ Crea progetto'),
    ('παλιές εκδόσεις', '', 'old versions', 'versiuni vechi', 'alte Versionen', 'anciennes versions', 'versiones antiguas', 'versioni precedenti'),
    ('📱 Σύνδεση κινητού', '', '📱 Connect phone', '📱 Conectare telefon', '📱 Handy verbinden', '📱 Connecter un téléphone', '📱 Conectar móvil', '📱 Collega telefono'),
    ('1. Εφαρμογή Android', '', '1. Android app', '1. Aplicația Android', '1. Android-App', '1. Application Android', '1. Aplicación Android', '1. App Android'),
    ('2. Σύνδεση με τον server', '', '2. Connect to the server', '2. Conectare la server', '2. Mit dem Server verbinden', '2. Connexion au serveur', '2. Conectar al servidor', '2. Connessione al server'),
    ('(QR μη διαθέσιμο)', '', '(QR not available)', '(QR indisponibil)', '(QR nicht verfügbar)', '(QR indisponible)', '(QR no disponible)', '(QR non disponibile)'),
    ('<b>Διευθύνσεις:</b><br>', '', '<b>Addresses:</b><br>', '<b>Adrese:</b><br>', '<b>Adressen:</b><br>', '<b>Adresses :</b><br>', '<b>Direcciones:</b><br>', '<b>Indirizzi:</b><br>'),
    ('Βαρ.', '', 'Wt.', 'Pond.', 'Gew.', 'Poids', 'Peso', 'Peso'),
    ('Ημέρες', '', 'Days', 'Zile', 'Tage', 'Jours', 'Días', 'Giorni'),
    ('Προγρ.', '', 'Plan.', 'Plan.', 'Plan', 'Prévu', 'Prev.', 'Prev.'),
    ('Πρόοδος', '', 'Progress', 'Progres', 'Fortschritt', 'Avancement', 'Avance', 'Avanzamento'),
    ('Συμβολή', '', 'Contribution', 'Contribuție', 'Beitrag', 'Contribution', 'Contribución', 'Contributo'),
    ('Κατάσταση', '', 'Status', 'Stare', 'Status', 'État', 'Estado', 'Stato'),
    ('Πρόγραμμα', '', 'Schedule', 'Grafic', 'Plan', 'Planning', 'Programa', 'Programma'),
    ('Πρόβλεψη', '', 'Forecast', 'Estimare', 'Prognose', 'Prévision', 'Previsión', 'Previsione'),
    ('ρύθμιση χρήστη', '', 'user setting', 'setare utilizator', 'Benutzereinstellung', 'réglage utilisateur', 'ajuste de usuario', 'impostazione utente'),
    ('ανοιχτό για επεξεργασία από {0}', '', 'open for editing by {0}', 'deschis pentru editare de {0}', 'zur Bearbeitung geöffnet von {0}', 'ouvert en modification par {0}', 'abierto para edición por {0}', 'aperto in modifica da {0}'),
    ('{0} v{1} – Πρόοδος εργασιών εργοταξίου', '', '{0} v{1} – Site task progress', '{0} v{1} – Progresul lucrărilor de șantier', '{0} v{1} – Baufortschritt', '{0} v{1} – Avancement des travaux de chantier', '{0} v{1} – Avance de obra', '{0} v{1} – Avanzamento lavori di cantiere'),
    ('   [ΜΟΝΟ ΑΝΑΓΝΩΣΗ]', '', '   [READ ONLY]', '   [DOAR CITIRE]', '   [NUR LESEN]', '   [LECTURE SEULE]', '   [SOLO LECTURA]', '   [SOLA LETTURA]'),
    ('από', '', 'from', 'din', 'von', 'de', 'de', 'da'),
    ('Κύρια', '', 'Main', 'Principal', 'Haupt', 'Principale', 'Principal', 'Principale'),
    ('🧙 Νέο έργο', '', '🧙 New project', '🧙 Proiect nou', '🧙 Neues Projekt', '🧙 Nouveau projet', '🧙 Nuevo proyecto', '🧙 Nuovo progetto'),
    ('📓 Γράψε τι έγινε', '', '📓 Log what happened', '📓 Notează ce s-a făcut', '📓 Erfassen, was passiert ist', '📓 Noter ce qui a été fait', '📓 Anotar lo que se hizo', '📓 Annota cosa è stato fatto'),
    ('↷ Επανάληψη', '', '↷ Redo', '↷ Refacere', '↷ Wiederholen', '↷ Rétablir', '↷ Rehacer', '↷ Ripeti'),
    ('Επανάληψη ό,τι αναιρέθηκε (Ctrl+Y)', '', 'Redo what was undone (Ctrl+Y)', 'Refă ce s-a anulat (Ctrl+Y)', 'Rückgängig Gemachtes wiederholen (Strg+Y)', 'Rétablir ce qui a été annulé (Ctrl+Y)', 'Rehacer lo deshecho (Ctrl+Y)', 'Ripeti ciò che è stato annullato (Ctrl+Y)'),
    ('📤 Εξαγωγή ▾', '', '📤 Export ▾', '📤 Export ▾', '📤 Export ▾', '📤 Exporter ▾', '📤 Exportar ▾', '📤 Esporta ▾'),
    ('📥 Εισαγωγή ▾', '', '📥 Import ▾', '📥 Import ▾', '📥 Import ▾', '📥 Importer ▾', '📥 Importar ▾', '📥 Importa ▾'),
    ('📱 Κινητά', '', '📱 Phones', '📱 Telefoane', '📱 Handys', '📱 Téléphones', '📱 Móviles', '📱 Telefoni'),
    ('🔄 Συγχρονισμός', '', '🔄 Sync', '🔄 Sincronizare', '🔄 Synchronisieren', '🔄 Synchroniser', '🔄 Sincronizar', '🔄 Sincronizza'),
    ('❓ Βοήθεια', '', '❓ Help', '❓ Ajutor', '❓ Hilfe', '❓ Aide', '❓ Ayuda', '❓ Aiuto'),
    ('🆕 Ενημέρωση', '', '🆕 Update', '🆕 Actualizare', '🆕 Update', '🆕 Mise à jour', '🆕 Actualización', '🆕 Aggiornamento'),
    ('Αρχείο', '', 'File', 'Fișier', 'Datei', 'Fichier', 'Archivo', 'File'),
    ('🧙 Νέο έργο (οδηγός)', '', '🧙 New project (wizard)', '🧙 Proiect nou (asistent)', '🧙 Neues Projekt (Assistent)', '🧙 Nouveau projet (assistant)', '🧙 Nuevo proyecto (asistente)', '🧙 Nuovo progetto (guidato)'),
    ('Νέο κενό έργο (χωρίς οδηγό)', '', 'New blank project (no wizard)', 'Proiect nou gol (fără asistent)', 'Neues leeres Projekt (ohne Assistent)', 'Nouveau projet vide (sans assistant)', 'Nuevo proyecto vacío (sin asistente)', 'Nuovo progetto vuoto (senza procedura)'),
    ('Στοιχεία έργου', '', 'Project details', 'Detalii proiect', 'Projektdaten', 'Détails du projet', 'Datos del proyecto', 'Dati del progetto'),
    ('Διπλότυπο έργου', '', 'Duplicate project', 'Duplicare proiect', 'Projekt duplizieren', 'Dupliquer le projet', 'Duplicar proyecto', 'Duplica progetto'),
    ('Διαγραφή έργου', '', 'Delete project', 'Ștergere proiect', 'Projekt löschen', 'Supprimer le projet', 'Eliminar proyecto', 'Elimina progetto'),
    ('📂 Φάκελος με τις βάσεις των έργων', '', '📂 Folder with the project databases', '📂 Dosarul cu bazele de date ale proiectelor', '📂 Ordner mit den Projektdatenbanken', '📂 Dossier des bases de projets', '📂 Carpeta con las bases de los proyectos', '📂 Cartella con i database dei progetti'),
    ('Ρυθμίσεις (φάκελος / μόνο ανάγνωση)…', '', 'Settings (folder / read only)…', 'Setări (dosar / doar citire)…', 'Einstellungen (Ordner / nur lesen)…', 'Paramètres (dossier / lecture seule)…', 'Ajustes (carpeta / solo lectura)…', 'Impostazioni (cartella / sola lettura)…'),
    ('Άνοιγμα φακέλου δεδομένων', '', 'Open data folder', 'Deschide dosarul de date', 'Datenordner öffnen', 'Ouvrir le dossier de données', 'Abrir carpeta de datos', 'Apri cartella dati'),
    ('Έξοδος', '', 'Exit', 'Ieșire', 'Beenden', 'Quitter', 'Salir', 'Esci'),
    ('Εξαγωγή', '', 'Export', 'Export', 'Export', 'Exporter', 'Exportar', 'Esporta'),
    ('Προβολή', '', 'View', 'Vizualizare', 'Ansicht', 'Affichage', 'Ver', 'Visualizza'),
    ('Επεξεργασία', '', 'Edit', 'Editare', 'Bearbeiten', 'Édition', 'Editar', 'Modifica'),
    ('🕘 Ιστορικό αλλαγών (επιστροφή σε προηγούμενο σημείο)', '', '🕘 Change history (go back to an earlier point)', '🕘 Istoric modificări (revenire la un punct anterior)', '🕘 Änderungsverlauf (zu früherem Stand zurück)', '🕘 Historique des modifications (revenir à un point antérieur)', '🕘 Historial de cambios (volver a un punto anterior)', '🕘 Cronologia modifiche (torna a un punto precedente)'),
    ('Βοήθεια', '', 'Help', 'Ajutor', 'Hilfe', 'Aide', 'Ayuda', 'Aiuto'),
    ('Οδηγός χρήσης', '', 'User guide', 'Ghid de utilizare', 'Benutzerhandbuch', "Guide d'utilisation", 'Guía de uso', "Guida all'uso"),
    ('🔄 Έλεγχος για ενημερώσεις', '', '🔄 Check for updates', '🔄 Verificare actualizări', '🔄 Nach Updates suchen', '🔄 Rechercher des mises à jour', '🔄 Buscar actualizaciones', '🔄 Controlla aggiornamenti'),
    ('Σχετικά', '', 'About', 'Despre', 'Über', 'À propos', 'Acerca de', 'Informazioni'),
    ('Έργο:', '', 'Project:', 'Proiect:', 'Projekt:', 'Projet :', 'Proyecto:', 'Progetto:'),
    ('🏠 Σήμερα', '', '🏠 Today', '🏠 Azi', '🏠 Heute', "🏠 Aujourd'hui", '🏠 Hoy', '🏠 Oggi'),
    ('➕ Προσθήκη εργασίας ▾', '', '➕ Add task ▾', '➕ Adăugare lucrare ▾', '➕ Arbeit hinzufügen ▾', '➕ Ajouter une tâche ▾', '➕ Añadir tarea ▾', '➕ Aggiungi attività ▾'),
    ('✏️ Επεξεργασία', '', '✏️ Edit', '✏️ Editare', '✏️ Bearbeiten', '✏️ Modifier', '✏️ Editar', '✏️ Modifica'),
    ('Ή διπλό κλικ στη γραμμή', '', 'Or double-click the row', 'Sau dublu-clic pe rând', 'Oder Doppelklick auf die Zeile', 'Ou double-clic sur la ligne', 'O doble clic en la fila', 'Oppure doppio clic sulla riga'),
    ('▶ Έναρξη σήμερα', '', '▶ Start today', '▶ Începe azi', '▶ Heute starten', "▶ Commencer aujourd'hui", '▶ Iniciar hoy', '▶ Inizia oggi'),
    ('✔ Ολοκλήρωση σήμερα', '', '✔ Finish today', '✔ Termină azi', '✔ Heute abschließen', "✔ Terminer aujourd'hui", '✔ Terminar hoy', '✔ Completa oggi'),
    ('📓 Εγγραφή ημέρας', '', '📓 Day entry', '📓 Înregistrare zi', '📓 Tageseintrag', '📓 Saisie du jour', '📓 Registro del día', '📓 Registrazione giorno'),
    ('Νέα εγγραφή ημερολογίου για την επιλεγμένη εργασία', '', 'New diary entry for the selected task', 'Înregistrare nouă în jurnal pentru lucrarea selectată', 'Neuer Tagebucheintrag für die gewählte Arbeit', 'Nouvelle entrée de journal pour la tâche choisie', 'Nueva entrada de diario para la tarea seleccionada', "Nuova voce di giornale per l'attività selezionata"),
    ('📋 Αντιγραφή', '', '📋 Copy', '📋 Copiere', '📋 Kopieren', '📋 Copier', '📋 Copiar', '📋 Copia'),
    ('↺ Επαναφορά', '', '↺ Reset', '↺ Resetare', '↺ Zurücksetzen', '↺ Réinitialiser', '↺ Restablecer', '↺ Ripristina'),
    ('Σβήνει έναρξη/λήξη/πρόοδο', '', 'Clears start/finish/progress', 'Șterge început/sfârșit/progres', 'Löscht Start/Ende/Fortschritt', 'Efface début/fin/avancement', 'Borra inicio/fin/avance', 'Cancella inizio/fine/avanzamento'),
    ('🔢 Σειρά', '', '🔢 Order', '🔢 Ordine', '🔢 Reihenfolge', '🔢 Ordre', '🔢 Orden', '🔢 Ordine'),
    ('🗑 Διαγραφή', '', '🗑 Delete', '🗑 Ștergere', '🗑 Löschen', '🗑 Supprimer', '🗑 Eliminar', '🗑 Elimina'),
    ('Άνοιγμα όλης της ανάλυσης (όλα τα επίπεδα)', '', 'Open the whole breakdown (all levels)', 'Deschide toată defalcarea (toate nivelurile)', 'Ganze Aufgliederung öffnen (alle Ebenen)', 'Ouvrir toute la décomposition (tous niveaux)', 'Abrir todo el desglose (todos los niveles)', 'Apri tutta la suddivisione (tutti i livelli)'),
    ('Κλείσιμο της ανάλυσης', '', 'Close the breakdown', 'Închide defalcarea', 'Aufgliederung schließen', 'Fermer la décomposition', 'Cerrar el desglose', 'Chiudi la suddivisione'),
    ('📋 Εργασίες', '', '📋 Tasks', '📋 Lucrări', '📋 Arbeiten', '📋 Tâches', '📋 Tareas', '📋 Attività'),
    ('🧩 Ανάλυση έργου', '', '🧩 Project breakdown', '🧩 Defalcarea proiectului', '🧩 Projektaufgliederung', '🧩 Décomposition du projet', '🧩 Desglose del proyecto', '🧩 Suddivisione del progetto'),
    ('🧱 Νέα θεμέλια (μαζικά)', '', '🧱 New foundations (bulk)', '🧱 Fundații noi (în masă)', '🧱 Neue Fundamente (mehrere)', '🧱 Nouvelles fondations (en lot)', '🧱 Nuevos cimientos (en bloque)', '🧱 Nuove fondazioni (in blocco)'),
    ('➕ Εργασίες σε θεμέλια', '', '➕ Tasks on foundations', '➕ Lucrări pe fundații', '➕ Arbeiten an Fundamenten', '➕ Tâches sur fondations', '➕ Tareas en cimientos', '➕ Attività sulle fondazioni'),
    ('✏️ Μετονομασία', '', '✏️ Rename', '✏️ Redenumire', '✏️ Umbenennen', '✏️ Renommer', '✏️ Renombrar', '✏️ Rinomina'),
    ('📋 Αντιγραφή θεμελίου', '', '📋 Copy foundation', '📋 Copiere fundație', '📋 Fundament kopieren', '📋 Copier la fondation', '📋 Copiar cimiento', '📋 Copia fondazione'),
    ('Νέο θεμέλιο με τις ίδιες εργασίες (χωρίς πρόοδο)', '', 'New foundation with the same tasks (no progress)', 'Fundație nouă cu aceleași lucrări (fără progres)', 'Neues Fundament mit denselben Arbeiten (ohne Fortschritt)', 'Nouvelle fondation avec les mêmes tâches (sans avancement)', 'Nuevo cimiento con las mismas tareas (sin avance)', 'Nuova fondazione con le stesse attività (senza avanzamento)'),
    ('🗑 Διαγραφή θεμελίου', '', '🗑 Delete foundation', '🗑 Ștergere fundație', '🗑 Fundament löschen', '🗑 Supprimer la fondation', '🗑 Eliminar cimiento', '🗑 Elimina fondazione'),
    ('🧱 Θεμέλια', '', '🧱 Foundations', '🧱 Fundații', '🧱 Fundamente', '🧱 Fondations', '🧱 Cimientos', '🧱 Fondazioni'),
    ('📓 Νέα εγγραφή', '', '📓 New entry', '📓 Înregistrare nouă', '📓 Neuer Eintrag', '📓 Nouvelle entrée', '📓 Nueva entrada', '📓 Nuova voce'),
    ('Όλες', '', 'All', 'Toate', 'Alle', 'Toutes', 'Todas', 'Tutte'),
    ('⛔ Μη εργάσιμες ημέρες', '', '⛔ Non-working days', '⛔ Zile nelucrătoare', '⛔ Arbeitsfreie Tage', '⛔ Jours non travaillés', '⛔ Días no laborables', '⛔ Giorni non lavorativi'),
    ('Ημερομηνία', '', 'Date', 'Dată', 'Datum', 'Date', 'Fecha', 'Data'),
    ('Ανθρ.ώρες', '', 'Man-hours', 'Ore-om', 'Mannstd.', 'Heures-homme', 'Horas-hombre', 'Ore-uomo'),
    ('Μηχανήματα', '', 'Machinery', 'Utilaje', 'Maschinen', 'Engins', 'Maquinaria', 'Macchinari'),
    ('Καιρός', '', 'Weather', 'Vreme', 'Wetter', 'Météo', 'Tiempo', 'Meteo'),
    ('Σημειώσεις', '', 'Notes', 'Note', 'Notizen', 'Notes', 'Notas', 'Note'),
    ('📓 Ημερολόγιο', '', '📓 Diary', '📓 Jurnal', '📓 Bautagebuch', '📓 Journal', '📓 Diario', '📓 Giornale'),
    ('👷 Εργολάβοι && ειδικότητες…', '', '👷 Subcontractors && trades…', '👷 Subcontractanți && specialități…', '👷 Subunternehmer && Gewerke…', '👷 Sous-traitants && corps de métier…', '👷 Subcontratistas && oficios…', '👷 Subappaltatori && mestieri…'),
    ('Ομαδοποίηση:', '', 'Grouping:', 'Grupare:', 'Gruppierung:', 'Regroupement :', 'Agrupación:', 'Raggruppamento:'),
    ('Εργολάβος ▸ Ειδικότητα', '', 'Subcontractor ▸ Trade', 'Subcontractant ▸ Specialitate', 'Subunternehmer ▸ Gewerk', 'Sous-traitant ▸ Métier', 'Subcontratista ▸ Oficio', 'Subappaltatore ▸ Mestiere'),
    ('Ειδικότητα ▸ Εργολάβος', '', 'Trade ▸ Subcontractor', 'Specialitate ▸ Subcontractant', 'Gewerk ▸ Subunternehmer', 'Métier ▸ Sous-traitant', 'Oficio ▸ Subcontratista', 'Mestiere ▸ Subappaltatore'),
    ('Ημέρα ▸ Εργολάβος', '', 'Day ▸ Subcontractor', 'Zi ▸ Subcontractant', 'Tag ▸ Subunternehmer', 'Jour ▸ Sous-traitant', 'Día ▸ Subcontratista', 'Giorno ▸ Subappaltatore'),
    ('Εργασία ▸ Εργολάβος', '', 'Task ▸ Subcontractor', 'Lucrare ▸ Subcontractant', 'Arbeit ▸ Subunternehmer', 'Tâche ▸ Sous-traitant', 'Tarea ▸ Subcontratista', 'Attività ▸ Subappaltatore'),
    ('Ανθρωποημέρες', '', 'Man-days', 'Zile-om', 'Manntage', 'Jours-homme', 'Jornadas', 'Giorni-uomo'),
    ('Ανθρωποώρες', '', 'Man-hours', 'Ore-om', 'Mannstunden', 'Heures-homme', 'Horas-hombre', 'Ore-uomo'),
    ('Μ.Ο. άτομα / ημέρα', '', 'Avg. workers / day', 'Medie persoane / zi', 'Ø Personen / Tag', 'Moy. personnes / jour', 'Media personas / día', 'Media persone / giorno'),
    ('Από', '', 'From', 'De la', 'Von', 'Du', 'Desde', 'Da'),
    ('Έως', '', 'To', 'Până la', 'Bis', 'Au', 'Hasta', 'A'),
    ('👷 Προσωπικό', '', '👷 Personnel', '👷 Personal', '👷 Personal', '👷 Personnel', '👷 Personal', '👷 Personale'),
    ('📊 Διαγράμματα', '', '📊 Charts', '📊 Grafice', '📊 Diagramme', '📊 Graphiques', '📊 Gráficos', '📊 Grafici'),
    ('🌦 Ενημέρωση καιρού (όλο το έργο)', '', '🌦 Update weather (whole project)', '🌦 Actualizare vreme (tot proiectul)', '🌦 Wetter aktualisieren (ganzes Projekt)', '🌦 Mettre à jour la météo (tout le projet)', '🌦 Actualizar tiempo (todo el proyecto)', '🌦 Aggiorna meteo (tutto il progetto)'),
    ('💡 Πρόταση ημερών διακοπής', '', '💡 Suggest stoppage days', '💡 Propune zile de oprire', '💡 Stillstandstage vorschlagen', "💡 Proposer des jours d'arrêt", '💡 Proponer días de parada', '💡 Proponi giorni di fermo'),
    ('➕ Ημέρα διακοπής', '', '➕ Stoppage day', '➕ Zi de oprire', '➕ Stillstandstag', "➕ Jour d'arrêt", '➕ Día de parada', '➕ Giorno di fermo'),
    ('🗑 Αφαίρεση διακοπής', '', '🗑 Remove stoppage', '🗑 Elimină oprirea', '🗑 Stillstand entfernen', "🗑 Retirer l'arrêt", '🗑 Quitar parada', '🗑 Rimuovi fermo'),
    ('Ημέρα', '', 'Day', 'Zi', 'Tag', 'Jour', 'Día', 'Giorno'),
    ('Βροχή mm', '', 'Rain mm', 'Ploaie mm', 'Regen mm', 'Pluie mm', 'Lluvia mm', 'Pioggia mm'),
    ('🌦 Καιρός && Διακοπές', '', '🌦 Weather && Stoppages', '🌦 Vreme && Opriri', '🌦 Wetter && Stillstände', '🌦 Météo && Arrêts', '🌦 Tiempo && Paradas', '🌦 Meteo && Fermi'),
    ('➕ Νέα εργασία μενού', '', '➕ New menu task', '➕ Lucrare nouă în meniu', '➕ Neue Menü-Arbeit', '➕ Nouvelle tâche du menu', '➕ Nueva tarea de menú', '➕ Nuova attività del menu'),
    ('↺ Προεπιλογές', '', '↺ Defaults', '↺ Implicite', '↺ Standardwerte', '↺ Valeurs par défaut', '↺ Valores predeterminados', '↺ Predefiniti'),
    ('Ποσ./θεμέλιο', '', 'Qty/foundation', 'Cant./fundație', 'Menge/Fundament', 'Qté/fondation', 'Cant./cimiento', 'Q.tà/fondazione'),
    ('📋 Εφαρμογή σε θεμέλια…', '', '📋 Apply to foundations…', '📋 Aplică pe fundații…', '📋 Auf Fundamente anwenden…', '📋 Appliquer aux fondations…', '📋 Aplicar a cimientos…', '📋 Applica alle fondazioni…'),
    ('➕ Νέο πρότυπο', '', '➕ New template', '➕ Șablon nou', '➕ Neue Vorlage', '➕ Nouveau modèle', '➕ Nueva plantilla', '➕ Nuovo modello'),
    ('⧉ Αντίγραφο', '', '⧉ Duplicate', '⧉ Duplicat', '⧉ Duplikat', '⧉ Dupliquer', '⧉ Duplicar', '⧉ Duplica'),
    ('📚 Βιβλιοθήκη εργασιών', '', '📚 Task library', '📚 Biblioteca de lucrări', '📚 Arbeitsbibliothek', '📚 Bibliothèque de tâches', '📚 Biblioteca de tareas', '📚 Libreria attività'),
    ('📅 Χρονοδιάγραμμα', '', '📅 Schedule', '📅 Grafic', '📅 Zeitplan', '📅 Planning', '📅 Cronograma', '📅 Cronoprogramma'),
    ('📴 Χωρίς server', '', '📴 No server', '📴 Fără server', '📴 Kein Server', '📴 Pas de serveur', '📴 Sin servidor', '📴 Nessun server'),
    ('Συγχρονισμός με server / κινητά – πατήστε για ρυθμίσεις', '', 'Sync with server / phones – click for settings', 'Sincronizare cu server / telefoane – clic pentru setări', 'Sync mit Server / Handys – klicken für Einstellungen', 'Synchro avec serveur / téléphones – cliquez pour les réglages', 'Sincronización con servidor / móviles – clic para ajustes', 'Sincronizzazione con server / telefoni – clic per impostazioni'),
    ('🔒 ΜΟΝΟ ΑΝΑΓΝΩΣΗ ({0})', '', '🔒 READ ONLY ({0})', '🔒 DOAR CITIRE ({0})', '🔒 NUR LESEN ({0})', '🔒 LECTURE SEULE ({0})', '🔒 SOLO LECTURA ({0})', '🔒 SOLA LETTURA ({0})'),
    ('✏️ Επεξεργασία · {0} · {1}', '', '✏️ Editing · {0} · {1}', '✏️ Editare · {0} · {1}', '✏️ Bearbeitung · {0} · {1}', '✏️ Modification · {0} · {1}', '✏️ Edición · {0} · {1}', '✏️ Modifica · {0} · {1}'),
    ('Μόνο ανάγνωση', '', 'Read only', 'Doar citire', 'Nur lesen', 'Lecture seule', 'Solo lectura', 'Sola lettura'),
    ('Η εφαρμογή είναι σε λειτουργία μόνο ανάγνωσης.', '', 'The app is in read-only mode.', 'Aplicația este în modul doar citire.', 'Die App ist im Nur-Lesen-Modus.', "L'application est en lecture seule.", 'La aplicación está en modo solo lectura.', "L'app è in modalità sola lettura."),
    ('🔄 Όλα συγχρονίστηκαν', '', '🔄 Everything synced', '🔄 Totul sincronizat', '🔄 Alles synchronisiert', '🔄 Tout est synchronisé', '🔄 Todo sincronizado', '🔄 Tutto sincronizzato'),
    (' · φορτώθηκαν αλλαγές από άλλον υπολογιστή', '', ' · changes loaded from another computer', ' · s-au încărcat modificări de pe alt calculator', ' · Änderungen von anderem Computer geladen', " · modifications chargées d'un autre ordinateur", ' · cambios cargados desde otro equipo', ' · modifiche caricate da un altro computer'),
    (' · γίνεται και αυτόματα κάθε 20″', '', ' · also done automatically every 20″', ' · se face și automat la fiecare 20″', ' · auch automatisch alle 20″', ' · fait aussi automatiquement toutes les 20″', ' · también automático cada 20″', ' · avviene anche automaticamente ogni 20″'),
    (' · server/κινητά', '', ' · server/phones', ' · server/telefoane', ' · Server/Handys', ' · serveur/téléphones', ' · servidor/móviles', ' · server/telefoni'),
    ('📅 Αυτόματα: ', '', '📅 Automatic: ', '📅 Automat: ', '📅 Automatisch: ', '📅 Automatique : ', '📅 Automático: ', '📅 Automatico:'),
    ('🔁 {0} εργασ{1} από το ημερολόγιο', '', '🔁 {0} task(s) from the diary', '🔁 {0} lucrări din jurnal', '🔁 {0} Arbeit(en) aus dem Tagebuch', '🔁 {0} tâche(s) depuis le journal', '🔁 {0} tarea(s) desde el diario', '🔁 {0} attività dal giornale'),
    ('{0} εργασ{1} μετακινήθηκ{2} (λόγω συνδέσεων)', '', '{0} task(s) moved (due to links)', '{0} lucrări mutate (din cauza legăturilor)', '{0} Arbeit(en) verschoben (wegen Verknüpfungen)', '{0} tâche(s) déplacée(s) (à cause des liens)', '{0} tarea(s) movida(s) (por vínculos)', '{0} attività spostate (per i collegamenti)'),
    ('βαρύτητα σε {0}', '', 'weight on {0}', 'pondere la {0}', 'Gewicht bei {0}', 'poids sur {0}', 'peso en {0}', 'peso su {0}'),
    ('έργο', '', 'project', 'proiect', 'Projekt', 'projet', 'proyecto', 'progetto'),
    ('Αντίγραφο βάσης έργου', '', 'Project database copy', 'Copie bază de date proiect', 'Kopie der Projektdatenbank', 'Copie de la base du projet', 'Copia de la base del proyecto', 'Copia del database del progetto'),
    ('Βάση έργου SiteLeader (*.sqlite)', '', 'SiteLeader project database (*.sqlite)', 'Bază de date proiect SiteLeader (*.sqlite)', 'SiteLeader-Projektdatenbank (*.sqlite)', 'Base de projet SiteLeader (*.sqlite)', 'Base de proyecto SiteLeader (*.sqlite)', 'Database progetto SiteLeader (*.sqlite)'),
    ('Βάση έργου', '', 'Project database', 'Bază de date proiect', 'Projektdatenbank', 'Base du projet', 'Base del proyecto', 'Database del progetto'),
    ('Άνοιγμα βάσης έργου', '', 'Open project database', 'Deschide baza de date a proiectului', 'Projektdatenbank öffnen', 'Ouvrir une base de projet', 'Abrir base del proyecto', 'Apri database del progetto'),
    ('Το αρχείο δεν είναι βάση έργου SiteLeader.', '', 'The file is not a SiteLeader project database.', 'Fișierul nu este o bază de date SiteLeader.', 'Die Datei ist keine SiteLeader-Projektdatenbank.', "Le fichier n'est pas une base de projet SiteLeader.", 'El archivo no es una base de proyecto SiteLeader.', 'Il file non è un database di progetto SiteLeader.'),
    ('📥 Άνοιξε η βάση «{0}»', '', '📥 Database "{0}" opened', '📥 S-a deschis baza „{0}”', '📥 Datenbank „{0}“ geöffnet', '📥 Base « {0} » ouverte', '📥 Base «{0}» abierta', '📥 Database «{0}» aperto'),
    ('— Όλα —', '', '— All —', '— Toate —', '— Alle —', '— Toutes —', '— Todas —', '— Tutte —'),
    ('↩ Σειρά εργασιών όπως στο εργοτάξιο', '', '↩ Task order as on site', '↩ Ordinea lucrărilor ca pe șantier', '↩ Reihenfolge wie auf der Baustelle', '↩ Ordre des tâches comme sur le chantier', '↩ Orden de tareas como en obra', '↩ Ordine delle attività come in cantiere'),
    ('{0} «{1}» · 3ο κλικ: πίσω στη σειρά του εργοταξίου', '', '{0} "{1}" · 3rd click: back to site order', '{0} „{1}” · al 3-lea clic: înapoi la ordinea șantierului', '{0} „{1}“ · 3. Klick: zurück zur Baustellen-Reihenfolge', "{0} « {1} » · 3e clic : retour à l'ordre du chantier", '{0} «{1}» · 3.er clic: volver al orden de obra', "{0} «{1}» · 3° clic: torna all'ordine di cantiere"),
    ('🔼 Α→Ω', '', '🔼 A→Z', '🔼 A→Z', '🔼 A→Z', '🔼 A→Z', '🔼 A→Z', '🔼 A→Z'),
    ('🔽 Ω→Α', '', '🔽 Z→A', '🔽 Z→A', '🔽 Z→A', '🔽 Z→A', '🔽 Z→A', '🔽 Z→A'),
    ('↩ Σειρά εργοταξίου', '', '↩ Site order', '↩ Ordinea șantierului', '↩ Baustellen-Reihenfolge', '↩ Ordre du chantier', '↩ Orden de obra', '↩ Ordine di cantiere'),
    ('📅 {0}: ενημερώθηκε · {1}: ', '', '📅 {0}: updated · {1}: ', '📅 {0}: actualizat · {1}: ', '📅 {0}: aktualisiert · {1}: ', '📅 {0} : mis à jour · {1} : ', '📅 {0}: actualizado · {1}: ', '📅 {0}: aggiornato · {1}:'),
    ('{0} – {1} ({2} ημ.)', '', '{0} – {1} ({2} d)', '{0} – {1} ({2} z)', '{0} – {1} ({2} T)', '{0} – {1} ({2} j)', '{0} – {1} ({2} d)', '{0} – {1} ({2} gg)'),
    ('από {0} · {1}%', '', 'since {0} · {1}%', 'din {0} · {1}%', 'seit {0} · {1}%', 'depuis {0} · {1}%', 'desde {0} · {1}%', 'da {0} · {1}%'),
    ('δεν ξεκίνησε', '', 'not started', 'neînceput', 'nicht begonnen', 'non commencé', 'sin iniciar', 'non iniziato'),
    ('❌ Ο έλεγχος απέτυχε: {0}', '', '❌ The check failed: {0}', '❌ Controlul a eșuat: {0}', '❌ Prüfung nicht bestanden: {0}', '❌ Le contrôle a échoué : {0}', '❌ El control falló: {0}', '❌ Il controllo è fallito: {0}'),
    ('Μετονομασία ομάδας', '', 'Rename group', 'Redenumire grup', 'Gruppe umbenennen', 'Renommer le groupe', 'Renombrar grupo', 'Rinomina gruppo'),
    ('✏️ «{0}» → «{1}» ({2} θεμέλι{3})', '', '✏️ "{0}" → "{1}" ({2} foundation(s))', '✏️ „{0}” → „{1}” ({2} fundații)', '✏️ „{0}“ → „{1}“ ({2} Fundament(e))', '✏️ « {0} » → « {1} » ({2} fondation(s))', '✏️ «{0}» → «{1}» ({2} cimiento(s))', '✏️ «{0}» → «{1}» ({2} fondazioni)'),
    ('Επιλέξτε πρώτα μια εργασία από τον πίνακα.', '', 'Select a task from the table first.', 'Selectați întâi o lucrare din tabel.', 'Zuerst eine Arbeit in der Tabelle wählen.', "Sélectionnez d'abord une tâche dans le tableau.", 'Seleccione primero una tarea de la tabla.', "Seleziona prima un'attività dalla tabella."),
    ('Έναρξη: π.χ. 1/12 ή σήμερα · κενό = δεν ξεκίνησε', '', 'Start: e.g. 1/12 or today · empty = not started', 'Început: ex. 1/12 sau azi · gol = neînceput', 'Start: z. B. 1/12 oder heute · leer = nicht begonnen', "Début : p. ex. 1/12 ou aujourd'hui · vide = non commencé", 'Inicio: p. ej. 1/12 u hoy · vacío = sin iniciar', 'Inizio: es. 1/12 o oggi · vuoto = non iniziato'),
    ('Λήξη: π.χ. 5/12 ή σήμερα · κενό = σε εξέλιξη', '', 'End: e.g. 5/12 or today · empty = in progress', 'Sfârșit: ex. 5/12 sau azi · gol = în curs', 'Ende: z. B. 5/12 oder heute · leer = in Arbeit', "Fin : p. ex. 5/12 ou aujourd'hui · vide = en cours", 'Fin: p. ej. 5/12 u hoy · vacío = en curso', 'Fine: es. 5/12 o oggi · vuoto = in corso'),
    ('Πρόοδος 0–100 (100 = ολοκληρώθηκε σήμερα)', '', 'Progress 0–100 (100 = finished today)', 'Progres 0–100 (100 = terminat azi)', 'Fortschritt 0–100 (100 = heute fertig)', "Avancement 0–100 (100 = terminé aujourd'hui)", 'Avance 0–100 (100 = terminado hoy)', 'Avanzamento 0–100 (100 = finito oggi)'),
    ('Συνολική ποσότητα της εργασίας', '', 'Total quantity of the task', 'Cantitatea totală a lucrării', 'Gesamtmenge der Arbeit', 'Quantité totale de la tâche', 'Cantidad total de la tarea', "Quantità totale dell'attività"),
    ('  ·  Enter = αποθήκευση, Esc = ακύρωση', '', '  ·  Enter = save, Esc = cancel', '  ·  Enter = salvare, Esc = anulare', '  ·  Enter = speichern, Esc = abbrechen', '  ·  Entrée = enregistrer, Échap = annuler', '  ·  Enter = guardar, Esc = cancelar', '  ·  Invio = salva, Esc = annulla'),
    ('Ανανεώθηκε αυτόματα {0}', '', 'Auto-refreshed {0}', 'Reîmprospătat automat {0}', 'Automatisch aktualisiert {0}', 'Actualisé automatiquement {0}', 'Actualizado automáticamente {0}', 'Aggiornato automaticamente {0}'),
    ('  ·  {0} ημ. διακοπής', '', '  ·  {0} stoppage days', '  ·  {0} zile de oprire', '  ·  {0} Stillstandstage', "  ·  {0} jours d'arrêt", '  ·  {0} días de parada', '  ·  {0} giorni di fermo'),
    ('  ·  📅 Χρονοδιάγραμμα {0} – {1}', '', '  ·  📅 Schedule {0} – {1}', '  ·  📅 Grafic {0} – {1}', '  ·  📅 Zeitplan {0} – {1}', '  ·  📅 Planning {0} – {1}', '  ·  📅 Cronograma {0} – {1}', '  ·  📅 Cronoprogramma {0} – {1}'),
    (' (εκτίμηση {0})', '', ' (estimate {0})', ' (estimare {0})', ' (Prognose {0})', ' (estimation {0})', ' (estimación {0})', ' (stima {0})'),
    ('Υπέρβαση κατά {0} ημέρες', '', 'Overrun by {0} days', 'Depășire cu {0} zile', 'Überschreitung um {0} Tage', 'Dépassement de {0} jours', 'Retraso de {0} días', 'Sforamento di {0} giorni'),
    ('⏳ Περιμένει: ', '', '⏳ Waiting for: ', '⏳ Așteaptă: ', '⏳ Wartet auf: ', '⏳ Attend : ', '⏳ Espera: ', '⏳ Attende:'),
    ('Ξεκίνησε πριν ολοκληρωθούν: ', '', 'Started before these finished: ', 'A început înainte de finalizarea: ', 'Begonnen, bevor fertig waren: ', 'Commencée avant la fin de : ', 'Empezó antes de terminar: ', 'Iniziata prima del completamento di:'),
    (', {0} ημ.', '', ', {0} d', ', {0} z', ', {0} T', ', {0} j', ', {0} d', ', {0} gg'),
    ('Χωρίς συνδέσεις', '', 'No links', 'Fără legături', 'Keine Verknüpfungen', 'Aucun lien', 'Sin vínculos', 'Nessun collegamento'),
    ('{0}{1}   ({2} εργασ{3})', '', '{0}{1}   ({2} task(s))', '{0}{1}   ({2} lucrări)', '{0}{1}   ({2} Arbeit(en))', '{0}{1}   ({2} tâche(s))', '{0}{1}   ({2} tarea(s))', '{0}{1}   ({2} attività)'),
    ('   ·   Περίοδος: {0} – {1} ({2} ημ.)', '', '   ·   Period: {0} – {1} ({2} d)', '   ·   Perioadă: {0} – {1} ({2} z)', '   ·   Zeitraum: {0} – {1} ({2} T)', '   ·   Période : {0} – {1} ({2} j)', '   ·   Periodo: {0} – {1} ({2} d)', '   ·   Periodo: {0} – {1} ({2} gg)'),
    ('Πρόγραμμα σήμερα: {0}%   ·   SPI {1}   ·   ', '', 'Planned today: {0}%   ·   SPI {1}   ·   ', 'Planificat azi: {0}%   ·   SPI {1}   ·   ', 'Soll heute: {0}%   ·   SPI {1}   ·   ', "Prévu aujourd'hui : {0}%   ·   SPI {1}   ·   ", 'Previsto hoy: {0}%   ·   SPI {1}   ·   ', 'Previsto oggi: {0}%   ·   SPI {1}   ·'),
    ('Πρόγραμμα σήμερα: {0}%   ·   ', '', 'Planned today: {0}%   ·   ', 'Planificat azi: {0}%   ·   ', 'Soll heute: {0}%   ·   ', "Prévu aujourd'hui : {0}%   ·   ", 'Previsto hoy: {0}%   ·   ', 'Previsto oggi: {0}%   ·'),
    ('⚠ Καθυστέρηση {0} ημέρες', '', '⚠ Delay {0} days', '⚠ Întârziere {0} zile', '⚠ Verzug {0} Tage', '⚠ Retard de {0} jours', '⚠ Retraso de {0} días', '⚠ Ritardo di {0} giorni'),
    ('✔ Εντός / μπροστά από το πρόγραμμα', '', '✔ On / ahead of schedule', '✔ În grafic / înaintea graficului', '✔ Im / vor dem Plan', '✔ Dans les délais / en avance', '✔ En plazo / adelantado', '✔ In linea / in anticipo'),
    ('Θεμέλιο / ζώνη', '', 'Foundation / zone', 'Fundație / zonă', 'Fundament / Zone', 'Fondation / zone', 'Cimiento / zona', 'Fondazione / zona'),
    ('Σύνολο', '', 'Total', 'Total', 'Summe', 'Total', 'Total', 'Totale'),
    ('Επιλέξτε πρώτα ένα θεμέλιο (γραμμή) από τον πίνακα.', '', 'Select a foundation (row) from the table first.', 'Selectați întâi o fundație (rând) din tabel.', 'Zuerst ein Fundament (Zeile) in der Tabelle wählen.', "Sélectionnez d'abord une fondation (ligne) dans le tableau.", 'Seleccione primero un cimiento (fila) de la tabla.', 'Seleziona prima una fondazione (riga) dalla tabella.'),
    ('Προστέθηκαν {0} εργασίες', '', '{0} tasks added', 'S-au adăugat {0} lucrări', '{0} Arbeiten hinzugefügt', '{0} tâches ajoutées', 'Se añadieron {0} tareas', 'Aggiunte {0} attività'),
    ('Μετονομασία', '', 'Rename', 'Redenumire', 'Umbenennen', 'Renommer', 'Renombrar', 'Rinomina'),
    ('Νέο όνομα:', '', 'New name:', 'Nume nou:', 'Neuer Name:', 'Nouveau nom :', 'Nuevo nombre:', 'Nuovo nome:'),
    ('Αντιγραφή θεμελίου', '', 'Copy foundation', 'Copiere fundație', 'Fundament kopieren', 'Copier la fondation', 'Copiar cimiento', 'Copia fondazione'),
    ('Όνομα νέου θεμελίου:', '', 'New foundation name:', 'Numele noii fundații:', 'Name des neuen Fundaments:', 'Nom de la nouvelle fondation :', 'Nombre del nuevo cimiento:', 'Nome della nuova fondazione:'),
    ('Πρέπει να υπάρχει τουλάχιστον ένα θεμέλιο / ζώνη.', '', 'There must be at least one foundation / zone.', 'Trebuie să existe cel puțin o fundație / zonă.', 'Mindestens ein Fundament / eine Zone ist nötig.', 'Il faut au moins une fondation / zone.', 'Debe haber al menos un cimiento / zona.', 'Deve esserci almeno una fondazione / zona.'),
    ('Χωρίς κατηγορία', '', 'Uncategorised', 'Fără categorie', 'Ohne Kategorie', 'Sans catégorie', 'Sin categoría', 'Senza categoria'),
    ('{0}   (βαρ. {1})', '', '{0}   (wt. {1})', '{0}   (pond. {1})', '{0}   (Gew. {1})', '{0}   (poids {1})', '{0}   (peso {1})', '{0}   (peso {1})'),
    ('➕ Όλες οι εργασίες της κατηγορίας ({0})…', '', '➕ All tasks of the category ({0})…', '➕ Toate lucrările categoriei ({0})…', '➕ Alle Arbeiten der Kategorie ({0})…', '➕ Toutes les tâches de la catégorie ({0})…', '➕ Todas las tareas de la categoría ({0})…', '➕ Tutte le attività della categoria ({0})…'),
    ('🧱 Μαζική προσθήκη σε θεμέλια…', '', '🧱 Bulk add to foundations…', '🧱 Adăugare în masă pe fundații…', '🧱 Mehrfach zu Fundamenten hinzufügen…', '🧱 Ajout en lot aux fondations…', '🧱 Añadir en bloque a cimientos…', '🧱 Aggiunta in blocco alle fondazioni…'),
    ('✏️ Νέα εργασία (εκτός λίστας)…', '', '✏️ New task (not in the list)…', '✏️ Lucrare nouă (în afara listei)…', '✏️ Neue Arbeit (nicht in der Liste)…', '✏️ Nouvelle tâche (hors liste)…', '✏️ Nueva tarea (fuera de la lista)…', '✏️ Nuova attività (fuori elenco)…'),
    ('Να προστεθεί η «{0}» και στο μενού εργασιών;', '', 'Also add "{0}" to the task menu?', 'Adăugați „{0}” și în meniul de lucrări?', '„{0}“ auch ins Arbeitsmenü aufnehmen?', 'Ajouter aussi « {0} » au menu des tâches ?', '¿Añadir también «{0}» al menú de tareas?', 'Aggiungere «{0}» anche al menu attività?'),
    ('Βιβλιοθήκη', '', 'Library', 'Bibliotecă', 'Bibliothek', 'Bibliothèque', 'Biblioteca', 'Libreria'),
    ('Η εργασία είναι ήδη σε εξέλιξη', '', 'The task is already in progress', 'Lucrarea este deja în curs', 'Die Arbeit läuft bereits', 'La tâche est déjà en cours', 'La tarea ya está en curso', "L'attività è già in corso"),
    ('Η εργασία είχε ολοκληρωθεί. Να ξαναξεκινήσει σήμερα;', '', 'The task had been completed. Restart it today?', 'Lucrarea fusese finalizată. O reporniți azi?', 'Die Arbeit war abgeschlossen. Heute neu starten?', "La tâche était terminée. La relancer aujourd'hui ?", 'La tarea estaba terminada. ¿Reiniciarla hoy?', "L'attività era completata. Riavviarla oggi?"),
    ('Επαναφορά', '', 'Reset', 'Resetare', 'Zurücksetzen', 'Réinitialiser', 'Restablecer', 'Ripristina'),
    ('📋 Αντιγραφή εργασίας', '', '📋 Copy task', '📋 Copiere lucrare', '📋 Arbeit kopieren', '📋 Copier la tâche', '📋 Copiar tarea', '📋 Copia attività'),
    ('Θεμέλιο / τμήμα:', '', 'Foundation / section:', 'Fundație / tronson:', 'Fundament / Abschnitt:', 'Fondation / section :', 'Cimiento / tramo:', 'Fondazione / tratto:'),
    ('Να αντιγραφεί και η πρόοδος (έναρξη, λήξη, %)', '', 'Also copy the progress (start, end, %)', 'Copiază și progresul (început, sfârșit, %)', 'Auch den Fortschritt kopieren (Start, Ende, %)', "Copier aussi l'avancement (début, fin, %)", 'Copiar también el avance (inicio, fin, %)', "Copia anche l'avanzamento (inizio, fine, %)"),
    ('📋 Δημιουργήθηκε η «{0}»', '', '📋 "{0}" created', '📋 S-a creat „{0}”', '📋 „{0}“ erstellt', '📋 « {0} » créée', '📋 «{0}» creada', '📋 «{0}» creata'),
    ('🔢 Νέα σειρά σε {0} θεμέλι{1}', '', '🔢 New order in {0} foundation(s)', '🔢 Ordine nouă în {0} fundații', '🔢 Neue Reihenfolge in {0} Fundament(en)', '🔢 Nouvel ordre dans {0} fondation(s)', '🔢 Nuevo orden en {0} cimiento(s)', '🔢 Nuovo ordine in {0} fondazioni'),
    (' · συνδέθηκαν στη σειρά', '', ' · linked in sequence', ' · legate în ordine', ' · der Reihe nach verknüpft', ' · liées en séquence', ' · vinculadas en secuencia', ' · collegate in sequenza'),
    ('↪ Η «{0}» μεταφέρθηκε στο «{1}»', '', '↪ "{0}" moved to "{1}"', '↪ „{0}” mutat în „{1}”', '↪ „{0}“ nach „{1}“ verschoben', '↪ « {0} » déplacée vers « {1} »', '↪ «{0}» movida a «{1}»', '↪ «{0}» spostata in «{1}»'),
    ('Διαγραφή της εργασίας «{0}» ({1});', '', 'Delete task "{0}" ({1})?', 'Ștergeți lucrarea „{0}” ({1})?', 'Arbeit „{0}“ ({1}) löschen?', 'Supprimer la tâche « {0} » ({1}) ?', '¿Eliminar la tarea «{0}» ({1})?', "Eliminare l'attività «{0}» ({1})?"),
    ('Διαγραφή', '', 'Delete', 'Ștergere', 'Löschen', 'Supprimer', 'Eliminar', 'Elimina'),
    ('— χωρίς εργολάβο —', '', '— no subcontractor —', '— fără subcontractant —', '— ohne Subunternehmer —', '— sans sous-traitant —', '— sin subcontratista —', '— senza subappaltatore —'),
    ('— χωρίς ειδικότητα —', '', '— no trade —', '— fără specialitate —', '— ohne Gewerk —', '— sans métier —', '— sin oficio —', '— senza mestiere —'),
    ('  ·  Μ.Ο. {0} άτομα/ημέρα', '', '  ·  Avg. {0} workers/day', '  ·  Medie {0} persoane/zi', '  ·  Ø {0} Personen/Tag', '  ·  Moy. {0} personnes/jour', '  ·  Media {0} personas/día', '  ·  Media {0} persone/giorno'),
    ('⛔ ΔΙΑΚΟΠΗ – δεν μετράει', '', '⛔ STOPPAGE – does not count', '⛔ OPRIRE – nu se socotește', '⛔ STILLSTAND – zählt nicht', '⛔ ARRÊT – ne compte pas', '⛔ PARADA – no cuenta', '⛔ FERMO – non conta'),
    ('🎌 ΑΡΓΙΑ', '', '🎌 HOLIDAY', '🎌 SĂRBĂTOARE', '🎌 FEIERTAG', '🎌 JOUR FÉRIÉ', '🎌 FESTIVO', '🎌 FESTIVO'),
    ('😴 Ρεπό', '', '😴 Day off', '😴 Zi liberă', '😴 Ruhetag', '😴 Repos', '😴 Descanso', '😴 Riposo'),
    ('   (⚠ υπάρχουν εγγραφές εργασίας)', '', '   (⚠ there are work entries)', '   (⚠ există înregistrări de lucru)', '   (⚠ es gibt Arbeitseinträge)', '   (⚠ il y a des saisies de travail)', '   (⚠ hay registros de trabajo)', '   (⚠ ci sono registrazioni di lavoro)'),
    ('Δεξί κλικ: αλλαγή αιτίας / αφαίρεση διακοπής', '', 'Right-click: change reason / remove stoppage', 'Clic dreapta: schimbă motivul / elimină oprirea', 'Rechtsklick: Grund ändern / Stillstand entfernen', "Clic droit : changer le motif / retirer l'arrêt", 'Clic derecho: cambiar motivo / quitar parada', 'Clic destro: cambia motivo / rimuovi fermo'),
    ('Δεξί κλικ: δήλωση διακοπής ή νέα εγγραφή αυτή την ημέρα', '', 'Right-click: declare stoppage or new entry on this day', 'Clic dreapta: declarare oprire sau înregistrare nouă în această zi', 'Rechtsklick: Stillstand melden oder neuer Eintrag an diesem Tag', 'Clic droit : déclarer un arrêt ou nouvelle saisie ce jour', 'Clic derecho: declarar parada o nueva entrada este día', 'Clic destro: dichiara fermo o nuova voce in questo giorno'),
    ('✏️ Διπλό κλικ ή απλώς πληκτρολογήστε για αλλαγή', '', '✏️ Double-click or just type to change', '✏️ Dublu-clic sau tastați direct pentru a modifica', '✏️ Doppelklick oder einfach tippen zum Ändern', '✏️ Double-clic ou tapez directement pour modifier', '✏️ Doble clic o escriba directamente para cambiar', '✏️ Doppio clic o digita per modificare'),
    ('• {0} · {1}: {2} άτ. × {3} ώρ.', '', '• {0} · {1}: {2} wkr × {3} h', '• {0} · {1}: {2} pers. × {3} h', '• {0} · {1}: {2} Pers. × {3} Std.', '• {0} · {1} : {2} pers. × {3} h', '• {0} · {1}: {2} pers. × {3} h', '• {0} · {1}: {2} pers. × {3} h'),
    ('  ·  ⛔ {0} διακοπές', '', '  ·  ⛔ {0} stoppages', '  ·  ⛔ {0} opriri', '  ·  ⛔ {0} Stillstände', '  ·  ⛔ {0} arrêts', '  ·  ⛔ {0} paradas', '  ·  ⛔ {0} fermi'),
    ('  ·  🎌 {0} αργίες', '', '  ·  🎌 {0} holidays', '  ·  🎌 {0} sărbători', '  ·  🎌 {0} Feiertage', '  ·  🎌 {0} jours fériés', '  ·  🎌 {0} festivos', '  ·  🎌 {0} festività'),
    ('Προσθέστε πρώτα εργασίες.', '', 'Add tasks first.', 'Adăugați întâi lucrări.', 'Zuerst Arbeiten hinzufügen.', "Ajoutez d'abord des tâches.", 'Añada tareas primero.', 'Aggiungi prima le attività.'),
    ('Διαλέξτε πρώτα μια εγγραφή από τον πίνακα.', '', 'Select an entry from the table first.', 'Selectați întâi o înregistrare din tabel.', 'Zuerst einen Eintrag in der Tabelle wählen.', "Sélectionnez d'abord une saisie dans le tableau.", 'Seleccione primero una entrada de la tabla.', 'Seleziona prima una voce dalla tabella.'),
    ('📋 Αντίγραφο εγγραφής – αλλάξτε ό,τι θέλετε', '', '📋 Entry copy – change whatever you like', '📋 Copie înregistrare – modificați ce doriți', '📋 Kopie des Eintrags – beliebig ändern', '📋 Copie de la saisie – modifiez ce que vous voulez', '📋 Copia de la entrada – cambie lo que quiera', '📋 Copia della voce – modifica ciò che vuoi'),
    ('📋 Νέα εγγραφή από αντίγραφο: {0}', '', '📋 New entry from copy: {0}', '📋 Înregistrare nouă din copie: {0}', '📋 Neuer Eintrag aus Kopie: {0}', '📋 Nouvelle saisie depuis copie : {0}', '📋 Nueva entrada desde copia: {0}', '📋 Nuova voce da copia: {0}'),
    ('✔ Αφαίρεση διακοπής αυτής της ημέρας', '', "✔ Remove this day's stoppage", '✔ Elimină oprirea din această zi', '✔ Stillstand dieses Tages entfernen', "✔ Retirer l'arrêt de ce jour", '✔ Quitar la parada de este día', '✔ Rimuovi il fermo di questo giorno'),
    ('⛔ Δήλωση {0} ως μη εργάσιμης…', '', '⛔ Declare {0} as non-working…', '⛔ Declarați {0} ca nelucrătoare…', '⛔ {0} als arbeitsfrei melden…', '⛔ Déclarer {0} non travaillé…', '⛔ Declarar {0} como no laborable…', '⛔ Dichiara {0} non lavorativo…'),
    ('📋 Αντιγραφή (Ctrl+D)', '', '📋 Copy (Ctrl+D)', '📋 Copiere (Ctrl+D)', '📋 Kopieren (Strg+D)', '📋 Copier (Ctrl+D)', '📋 Copiar (Ctrl+D)', '📋 Copia (Ctrl+D)'),
    ('✏️ Αλλαγή αιτίας διακοπής…', '', '✏️ Change stoppage reason…', '✏️ Schimbă motivul opririi…', '✏️ Stillstandsgrund ändern…', "✏️ Changer le motif d'arrêt…", '✏️ Cambiar motivo de parada…', '✏️ Cambia motivo del fermo…'),
    ('✔ Αφαίρεση διακοπής (η μέρα γίνεται εργάσιμη)', '', '✔ Remove stoppage (the day becomes working)', '✔ Elimină oprirea (ziua devine lucrătoare)', '✔ Stillstand entfernen (Tag wird Arbeitstag)', "✔ Retirer l'arrêt (le jour redevient travaillé)", '✔ Quitar parada (el día pasa a laborable)', '✔ Rimuovi fermo (il giorno torna lavorativo)'),
    ('⛔ Δήλωση διακοπής αυτή την ημέρα…', '', '⛔ Declare stoppage on this day…', '⛔ Declarare oprire în această zi…', '⛔ Stillstand an diesem Tag melden…', '⛔ Déclarer un arrêt ce jour…', '⛔ Declarar parada este día…', '⛔ Dichiara fermo in questo giorno…'),
    ('📓 Νέα εγγραφή αυτή την ημέρα…', '', '📓 New entry on this day…', '📓 Înregistrare nouă în această zi…', '📓 Neuer Eintrag an diesem Tag…', '📓 Nouvelle saisie ce jour…', '📓 Nueva entrada este día…', '📓 Nuova voce in questo giorno…'),
    ('✔ {0}: η διακοπή αφαιρέθηκε – η ημέρα μετράει κανονικά', '', '✔ {0}: stoppage removed – the day counts normally', '✔ {0}: oprirea eliminată – ziua se socotește normal', '✔ {0}: Stillstand entfernt – der Tag zählt normal', '✔ {0} : arrêt retiré – le jour compte normalement', '✔ {0}: parada quitada – el día cuenta normalmente', '✔ {0}: fermo rimosso – il giorno conta normalmente'),
    ('Αιτία για {0}:', '', 'Reason for {0}:', 'Motiv pentru {0}:', 'Grund für {0}:', 'Motif pour {0} :', 'Motivo para {0}:', 'Motivo per {0}:'),
    ('⛔ Διακοπή', '', '⛔ Stoppage', '⛔ Oprire', '⛔ Stillstand', '⛔ Arrêt', '⛔ Parada', '⛔ Fermo'),
    ('Δεν κατάλαβα την τιμή «{0}».', '', 'I did not understand the value "{0}".', 'Nu am înțeles valoarea „{0}”.', 'Den Wert „{0}“ nicht verstanden.', 'Valeur « {0} » non comprise.', 'No entendí el valor «{0}».', 'Valore «{0}» non compreso.'),
    ('✏️ Το ημερολόγιο ενημερώθηκε', '', '✏️ The diary was updated', '✏️ Jurnalul a fost actualizat', '✏️ Das Tagebuch wurde aktualisiert', '✏️ Le journal a été mis à jour', '✏️ El diario se actualizó', '✏️ Il giornale è stato aggiornato'),
    ('Αφαίρεση της διακοπής {0};', '', 'Remove the stoppage on {0}?', 'Eliminați oprirea din {0}?', 'Stillstand am {0} entfernen?', "Retirer l'arrêt du {0} ?", '¿Quitar la parada del {0}?', 'Rimuovere il fermo del {0}?'),
    ('Διαγραφή της εγγραφής ημερολογίου;', '', 'Delete the diary entry?', 'Ștergeți înregistrarea din jurnal?', 'Tagebucheintrag löschen?', 'Supprimer la saisie du journal ?', '¿Eliminar la entrada del diario?', 'Eliminare la voce del giornale?'),
    ('🌦 Ο καιρός είναι ήδη ενημερωμένος για όλο το έργο', '', '🌦 The weather is already up to date for the whole project', '🌦 Vremea este deja actualizată pentru tot proiectul', '🌦 Wetter ist für das ganze Projekt bereits aktuell', '🌦 La météo est déjà à jour pour tout le projet', '🌦 El tiempo ya está actualizado para todo el proyecto', '🌦 Il meteo è già aggiornato per tutto il progetto'),
    ('🌦 Λήψη καιρού {0} – {1}…', '', '🌦 Downloading weather {0} – {1}…', '🌦 Descărcare vreme {0} – {1}…', '🌦 Wetter wird geladen {0} – {1}…', '🌦 Téléchargement météo {0} – {1}…', '🌦 Descargando tiempo {0} – {1}…', '🌦 Download meteo {0} – {1}…'),
    ('🌦 Καιρός έργου: {0} ημέρες ({1} – {2})', '', '🌦 Project weather: {0} days ({1} – {2})', '🌦 Vremea proiectului: {0} zile ({1} – {2})', '🌦 Projektwetter: {0} Tage ({1} – {2})', '🌦 Météo du projet : {0} jours ({1} – {2})', '🌦 Tiempo del proyecto: {0} días ({1} – {2})', '🌦 Meteo del progetto: {0} giorni ({1} – {2})'),
    (' · +{0} νέες', '', ' · +{0} new', ' · +{0} noi', ' · +{0} neu', ' · +{0} nouveaux', ' · +{0} nuevos', ' · +{0} nuovi'),
    ('Πρόταση', '', 'Suggestion', 'Propunere', 'Vorschlag', 'Suggestion', 'Sugerencia', 'Proposta'),
    ('Πατήστε πρώτα «🌦 Λήψη καιρού».', '', 'Press "🌦 Get weather" first.', 'Apăsați întâi „🌦 Descărcare vreme”.', 'Zuerst „🌦 Wetter laden“ drücken.', "Appuyez d'abord sur « 🌦 Récupérer la météo ».", 'Pulse primero «🌦 Obtener tiempo».', 'Premi prima «🌦 Scarica meteo».'),
    ('Πρόταση ημερών διακοπής', '', 'Suggested stoppage days', 'Zile de oprire propuse', 'Vorgeschlagene Stillstandstage', "Jours d'arrêt proposés", 'Días de parada propuestos', 'Giorni di fermo proposti'),
    ('Τσεκάρετε όσες ημέρες πράγματι ΔΕΝ δουλέψατε:', '', 'Tick the days you really did NOT work:', 'Bifați zilele în care chiar NU ați lucrat:', 'Tage ankreuzen, an denen wirklich NICHT gearbeitet wurde:', 'Cochez les jours réellement NON travaillés :', 'Marque los días en que realmente NO trabajaron:', 'Spunta i giorni in cui davvero NON avete lavorato:'),
    ('Ημέρα διακοπής', '', 'Stoppage day', 'Zi de oprire', 'Stillstandstag', "Jour d'arrêt", 'Día de parada', 'Giorno di fermo'),
    ('π.χ. Βροχή, αργία, απεργία…', '', 'e.g. Rain, holiday, strike…', 'ex. Ploaie, sărbătoare, grevă…', 'z. B. Regen, Feiertag, Streik…', 'p. ex. Pluie, jour férié, grève…', 'p. ej. Lluvia, festivo, huelga…', 'es. Pioggia, festività, sciopero…'),
    ('Αιτία:', '', 'Reason:', 'Motiv:', 'Grund:', 'Motif :', 'Motivo:', 'Motivo:'),
    ('✔ Το έργο «{0}» είναι έτοιμο: {1} θεμέλια, {2} εργασίες', '', '✔ Project "{0}" is ready: {1} foundations, {2} tasks', '✔ Proiectul „{0}” este gata: {1} fundații, {2} lucrări', '✔ Projekt „{0}“ ist bereit: {1} Fundamente, {2} Arbeiten', '✔ Le projet « {0} » est prêt : {1} fondations, {2} tâches', '✔ El proyecto «{0}» está listo: {1} cimientos, {2} tareas', '✔ Il progetto «{0}» è pronto: {1} fondazioni, {2} attività'),
    (' (αντίγραφο)', '', ' (copy)', ' (copie)', ' (Kopie)', ' (copie)', ' (copia)', ' (copia)'),
    ('Διπλότυπο', '', 'Duplicate', 'Duplicat', 'Duplikat', 'Dupliquer', 'Duplicar', 'Duplica'),
    ('Υπάρχει μόνο ένα έργο – δημιουργήστε άλλο πρώτα.', '', 'There is only one project – create another first.', 'Există un singur proiect – creați altul întâi.', 'Es gibt nur ein Projekt – zuerst ein weiteres anlegen.', "Il n'y a qu'un projet – créez-en un autre d'abord.", 'Solo hay un proyecto – cree otro primero.', "C'è un solo progetto – creane prima un altro."),
    ('Αποθήκευση PDF', '', 'Save PDF', 'Salvare PDF', 'PDF speichern', 'Enregistrer le PDF', 'Guardar PDF', 'Salva PDF'),
    ('🧰 Κύρια γραμμή εργαλείων', '', '🧰 Main toolbar', '🧰 Bara principală de instrumente', '🧰 Hauptsymbolleiste', "🧰 Barre d'outils principale", '🧰 Barra de herramientas principal', '🧰 Barra strumenti principale'),
    ('📊 Γραμμή κατάστασης (κάτω)', '', '📊 Status bar (bottom)', '📊 Bara de stare (jos)', '📊 Statusleiste (unten)', "📊 Barre d'état (bas)", '📊 Barra de estado (abajo)', '📊 Barra di stato (in basso)'),
    ('🏗 Γραμμή έργου (έργο / θεμέλιο / πληροφορίες)', '', '🏗 Project bar (project / foundation / info)', '🏗 Bara proiectului (proiect / fundație / informații)', '🏗 Projektleiste (Projekt / Fundament / Infos)', '🏗 Barre du projet (projet / fondation / infos)', '🏗 Barra del proyecto (proyecto / cimiento / info)', '🏗 Barra del progetto (progetto / fondazione / info)'),
    ('🗂 Καρτέλες', '', '🗂 Tabs', '🗂 File', '🗂 Tabs', '🗂 Onglets', '🗂 Pestañas', '🗂 Schede'),
    ('👁 Εμφάνιση όλων', '', '👁 Show all', '👁 Afișează tot', '👁 Alle anzeigen', '👁 Tout afficher', '👁 Mostrar todo', '👁 Mostra tutto'),
    ('📊 Gantt στις Εργασίες', '', '📊 Gantt in Tasks', '📊 Gantt în Lucrări', '📊 Gantt in Arbeiten', '📊 Gantt dans Tâches', '📊 Gantt en Tareas', '📊 Gantt in Attività'),
    ('🧩 Πάνελ ανάλυσης δεξιά στις Εργασίες', '', '🧩 Breakdown panel on the right in Tasks', '🧩 Panoul defalcării în dreapta, în Lucrări', '🧩 Aufgliederungsfeld rechts in Arbeiten', '🧩 Panneau de décomposition à droite dans Tâches', '🧩 Panel de desglose a la derecha en Tareas', '🧩 Pannello suddivisione a destra in Attività'),
    ('⛔ Μη εργάσιμες ημέρες στο ημερολόγιο', '', '⛔ Non-working days in the diary', '⛔ Zile nelucrătoare în jurnal', '⛔ Arbeitsfreie Tage im Tagebuch', '⛔ Jours non travaillés dans le journal', '⛔ Días no laborables en el diario', '⛔ Giorni non lavorativi nel giornale'),
    ('⊞ Άνοιγμα όλης της ανάλυσης', '', '⊞ Open the whole breakdown', '⊞ Deschide toată defalcarea', '⊞ Ganze Aufgliederung öffnen', '⊞ Ouvrir toute la décomposition', '⊞ Abrir todo el desglose', '⊞ Apri tutta la suddivisione'),
    ('⊟ Κλείσιμο της ανάλυσης', '', '⊟ Close the breakdown', '⊟ Închide defalcarea', '⊟ Aufgliederung schließen', '⊟ Fermer la décomposition', '⊟ Cerrar el desglose', '⊟ Chiudi la suddivisione'),
    ('🔠 Μέγεθος γραμμάτων', '', '🔠 Font size', '🔠 Mărime font', '🔠 Schriftgröße', '🔠 Taille du texte', '🔠 Tamaño de letra', '🔠 Dimensione testo'),
    ('Μικρά', '', 'Small', 'Mic', 'Klein', 'Petit', 'Pequeño', 'Piccolo'),
    ('Κανονικά', '', 'Normal', 'Normal', 'Normal', 'Normal', 'Normal', 'Normale'),
    ('Μεγάλα', '', 'Large', 'Mare', 'Groß', 'Grand', 'Grande', 'Grande'),
    ('Πολύ μεγάλα', '', 'Very large', 'Foarte mare', 'Sehr groß', 'Très grand', 'Muy grande', 'Molto grande'),
    ('🌓 Θέμα', '', '🌓 Theme', '🌓 Temă', '🌓 Design', '🌓 Thème', '🌓 Tema', '🌓 Tema'),
    ('🖥 Πλήρης οθόνη', '', '🖥 Full screen', '🖥 Ecran complet', '🖥 Vollbild', '🖥 Plein écran', '🖥 Pantalla completa', '🖥 Schermo intero'),
    ('🔠 Γράμματα {0} pt', '', '🔠 Font {0} pt', '🔠 Font {0} pt', '🔠 Schrift {0} pt', '🔠 Texte {0} pt', '🔠 Letra {0} pt', '🔠 Testo {0} pt'),
    ('Θέμα', '', 'Theme', 'Temă', 'Design', 'Thème', 'Tema', 'Tema'),
    ('📄 Πλήρης αναφορά έργου…', '', '📄 Full project report…', '📄 Raport complet al proiectului…', '📄 Vollständiger Projektbericht…', '📄 Rapport complet du projet…', '📄 Informe completo del proyecto…', '📄 Report completo del progetto…'),
    ('📅 Εβδομαδιαία αναφορά…', '', '📅 Weekly report…', '📅 Raport săptămânal…', '📅 Wochenbericht…', '📅 Rapport hebdomadaire…', '📅 Informe semanal…', '📅 Report settimanale…'),
    ('🗄 Βάση έργου (SQLite – πλήρες αντίγραφο)…', '', '🗄 Project database (SQLite – full copy)…', '🗄 Bază de date proiect (SQLite – copie completă)…', '🗄 Projektdatenbank (SQLite – vollständige Kopie)…', '🗄 Base du projet (SQLite – copie complète)…', '🗄 Base del proyecto (SQLite – copia completa)…', '🗄 Database del progetto (SQLite – copia completa)…'),
    ('🧾 Έργο σε JSON (αντίγραφο / μεταφορά)…', '', '🧾 Project as JSON (copy / transfer)…', '🧾 Proiect în JSON (copie / transfer)…', '🧾 Projekt als JSON (Kopie / Übertragung)…', '🧾 Projet en JSON (copie / transfert)…', '🧾 Proyecto en JSON (copia / traslado)…', '🧾 Progetto in JSON (copia / trasferimento)…'),
    ('📅 Χρονοδιάγραμμα MS Project / Primavera (.mpp .xml .xer)…', '', '📅 MS Project / Primavera schedule (.mpp .xml .xer)…', '📅 Grafic MS Project / Primavera (.mpp .xml .xer)…', '📅 Zeitplan MS Project / Primavera (.mpp .xml .xer)…', '📅 Planning MS Project / Primavera (.mpp .xml .xer)…', '📅 Cronograma MS Project / Primavera (.mpp .xml .xer)…', '📅 Cronoprogramma MS Project / Primavera (.mpp .xml .xer)…'),
    ('📗 Εργασίες από Excel…', '', '📗 Tasks from Excel…', '📗 Lucrări din Excel…', '📗 Arbeiten aus Excel…', '📗 Tâches depuis Excel…', '📗 Tareas desde Excel…', '📗 Attività da Excel…'),
    ('📋 Πρότυπο Excel για εισαγωγή (κενό αρχείο)…', '', '📋 Excel import template (blank file)…', '📋 Șablon Excel pentru import (fișier gol)…', '📋 Excel-Importvorlage (leere Datei)…', "📋 Modèle Excel d'import (fichier vide)…", '📋 Plantilla Excel de importación (archivo vacío)…', '📋 Modello Excel per importazione (file vuoto)…'),
    ('🗄 Βάση έργου (SQLite) – άνοιγμα αντιγράφου…', '', '🗄 Project database (SQLite) – open a copy…', '🗄 Bază de date proiect (SQLite) – deschide o copie…', '🗄 Projektdatenbank (SQLite) – Kopie öffnen…', '🗄 Base du projet (SQLite) – ouvrir une copie…', '🗄 Base del proyecto (SQLite) – abrir una copia…', '🗄 Database del progetto (SQLite) – apri una copia…'),
    ('🧾 Έργο από JSON…', '', '🧾 Project from JSON…', '🧾 Proiect din JSON…', '🧾 Projekt aus JSON…', '🧾 Projet depuis JSON…', '🧾 Proyecto desde JSON…', '🧾 Progetto da JSON…'),
    ('Εξαγωγή Gantt (PDF)', '', 'Export Gantt (PDF)', 'Export Gantt (PDF)', 'Gantt exportieren (PDF)', 'Exporter le Gantt (PDF)', 'Exportar Gantt (PDF)', 'Esporta Gantt (PDF)'),
    ('Εξαγωγή Excel', '', 'Export Excel', 'Export Excel', 'Excel exportieren', 'Exporter en Excel', 'Exportar Excel', 'Esporta Excel'),
    ('📅 Χρονοδιάγραμμα (MS Project κ.ά.)', '', '📅 Schedule (MS Project etc.)', '📅 Grafic (MS Project etc.)', '📅 Zeitplan (MS Project usw.)', '📅 Planning (MS Project etc.)', '📅 Cronograma (MS Project etc.)', '📅 Cronoprogramma (MS Project ecc.)'),
    ('Άνοιγμα χρονοδιαγράμματος…', '', 'Open schedule…', 'Deschide grafic…', 'Zeitplan öffnen…', 'Ouvrir un planning…', 'Abrir cronograma…', 'Apri cronoprogramma…'),
    ('Το αρχείο δεν έχει εργασίες με ημερομηνίες.', '', 'The file has no tasks with dates.', 'Fișierul nu are lucrări cu date.', 'Die Datei enthält keine Arbeiten mit Daten.', "Le fichier n'a pas de tâches datées.", 'El archivo no tiene tareas con fechas.', 'Il file non contiene attività con date.'),
    ('📅 Έναρξη {0}  →  Λήξη {1}', '', '📅 Start {0}  →  End {1}', '📅 Început {0}  →  Sfârșit {1}', '📅 Start {0}  →  Ende {1}', '📅 Début {0}  →  Fin {1}', '📅 Inicio {0}  →  Fin {1}', '📅 Inizio {0}  →  Fine {1}'),
    ('🧱 {0} θεμέλια / ζώνες  ·  {1}', '', '🧱 {0} foundations / zones  ·  {1}', '🧱 {0} fundații / zone  ·  {1}', '🧱 {0} Fundamente / Zonen  ·  {1}', '🧱 {0} fondations / zones  ·  {1}', '🧱 {0} cimientos / zonas  ·  {1}', '🧱 {0} fondazioni / zone  ·  {1}'),
    ('➕ {0} νέες εργασίες', '', '➕ {0} new tasks', '➕ {0} lucrări noi', '➕ {0} neue Arbeiten', '➕ {0} nouvelles tâches', '➕ {0} tareas nuevas', '➕ {0} nuove attività'),
    ('🔄 {0} ενημερώθηκαν ({1} με νέες ημερομηνίες)', '', '🔄 {0} updated ({1} with new dates)', '🔄 {0} actualizate ({1} cu date noi)', '🔄 {0} aktualisiert ({1} mit neuen Daten)', '🔄 {0} mises à jour ({1} avec nouvelles dates)', '🔄 {0} actualizadas ({1} con fechas nuevas)', '🔄 {0} aggiornate ({1} con nuove date)'),
    ('Εισαγωγή από Excel', '', 'Import from Excel', 'Import din Excel', 'Import aus Excel', 'Importer depuis Excel', 'Importar desde Excel', 'Importa da Excel'),
    ('Εισαγωγή', '', 'Import', 'Import', 'Import', 'Importer', 'Importar', 'Importa'),
    ('Εισήχθησαν {0} εργασίες.', '', '{0} tasks imported.', 'S-au importat {0} lucrări.', '{0} Arbeiten importiert.', '{0} tâches importées.', 'Se importaron {0} tareas.', 'Importate {0} attività.'),
    ('Εξαγωγή CSV', '', 'Export CSV', 'Export CSV', 'CSV exportieren', 'Exporter en CSV', 'Exportar CSV', 'Esporta CSV'),
    ('Εκτελ.', '', 'Done', 'Exec.', 'Ausgef.', 'Fait', 'Ejec.', 'Eseg.'),
    ('Προγρ. ημέρες', '', 'Planned days', 'Zile plan.', 'Plantage', 'Jours prévus', 'Días prev.', 'Giorni prev.'),
    ('Συμβολή %', '', 'Contribution %', 'Contribuție %', 'Beitrag %', 'Contribution %', 'Contribución %', 'Contributo %'),
    ('Εξαγωγή έργου', '', 'Export project', 'Export proiect', 'Projekt exportieren', 'Exporter le projet', 'Exportar proyecto', 'Esporta progetto'),
    ('Εξήχθη: {0}', '', 'Exported: {0}', 'Exportat: {0}', 'Exportiert: {0}', 'Exporté : {0}', 'Exportado: {0}', 'Esportato: {0}'),
    ('Εισαγωγή έργου', '', 'Import project', 'Import proiect', 'Projekt importieren', 'Importer un projet', 'Importar proyecto', 'Importa progetto'),
    ('Δεν είναι αρχείο έργου SiteLeader / SiteProgress', '', 'Not a SiteLeader / SiteProgress project file', 'Nu este un fișier de proiect SiteLeader / SiteProgress', 'Keine SiteLeader- / SiteProgress-Projektdatei', 'Pas un fichier de projet SiteLeader / SiteProgress', 'No es un archivo de proyecto SiteLeader / SiteProgress', 'Non è un file di progetto SiteLeader / SiteProgress'),
    ('Κινητά', '', 'Phones', 'Telefoane', 'Handys', 'Téléphones', 'Móviles', 'Telefoni'),
    ('Να εμφανιστεί το QR για σύνδεση κινητού;', '', 'Show the QR to connect a phone?', 'Afișați codul QR pentru conectarea telefonului?', 'QR-Code zum Verbinden eines Handys anzeigen?', 'Afficher le QR pour connecter un téléphone ?', '¿Mostrar el QR para conectar un móvil?', 'Mostrare il QR per collegare un telefono?'),
    ('Η εφαρμογή θα επανεκκινήσει για να εφαρμοστούν οι αλλαγές.', '', 'The app will restart to apply the changes.', 'Aplicația va reporni pentru a aplica modificările.', 'Die App startet neu, um die Änderungen zu übernehmen.', "L'application va redémarrer pour appliquer les changements.", 'La aplicación se reiniciará para aplicar los cambios.', "L'app si riavvierà per applicare le modifiche."),
    ('Πρότυπα', '', 'Templates', 'Șabloane', 'Vorlagen', 'Modèles', 'Plantillas', 'Modelli'),
    ('{0} ημ.', '', '{0} d', '{0} z', '{0} T', '{0} j', '{0} d', '{0} gg'),
    ('{0} σημεία', '', '{0} points', '{0} puncte', '{0} Punkte', '{0} points', '{0} puntos', '{0} punti'),
    ('Προεπιλογές', '', 'Defaults', 'Implicite', 'Standardwerte', 'Valeurs par défaut', 'Predeterminados', 'Predefiniti'),
    ('Επαναφορά του μενού εργασιών στις αρχικές;', '', 'Reset the task menu to the defaults?', 'Resetați meniul de lucrări la valorile implicite?', 'Arbeitsmenü auf Standard zurücksetzen?', 'Réinitialiser le menu des tâches ?', '¿Restablecer el menú de tareas a los valores iniciales?', 'Ripristinare il menu attività ai predefiniti?'),
    ('<p><small>Δεδομένα: <code>{0}</code></small></p>', '', '<p><small>Data: <code>{0}</code></small></p>', '<p><small>Date: <code>{0}</code></small></p>', '<p><small>Daten: <code>{0}</code></small></p>', '<p><small>Données : <code>{0}</code></small></p>', '<p><small>Datos: <code>{0}</code></small></p>', '<p><small>Dati: <code>{0}</code></small></p>'),
    ('Κατάλαβα', '', 'Got it', 'Am înțeles', 'Verstanden', 'Compris', 'Entendido', 'Ho capito'),
    ('❌ Απέτυχε: {0} – οι επόμενες εργασίες περιμένουν νέο έλεγχο', '', '❌ Failed: {0} – the next tasks wait for a new check', '❌ Eșuat: {0} – lucrările următoare așteaptă un nou control', '❌ Nicht bestanden: {0} – Folgearbeiten warten auf neue Prüfung', '❌ Échec : {0} – les tâches suivantes attendent un nouveau contrôle', '❌ Fallido: {0} – las siguientes tareas esperan un nuevo control', '❌ Fallito: {0} – le attività successive attendono un nuovo controllo'),
    ('🎉 Όλες οι εργασίες του θεμελίου έχουν ολοκληρωθεί', '', '🎉 All tasks of the foundation are complete', '🎉 Toate lucrările fundației sunt finalizate', '🎉 Alle Arbeiten des Fundaments sind abgeschlossen', '🎉 Toutes les tâches de la fondation sont terminées', '🎉 Todas las tareas del cimiento están terminadas', '🎉 Tutte le attività della fondazione sono completate'),
    ('▶ Ξεκίνησαν {0} εργασίες', '', '▶ {0} tasks started', '▶ Au început {0} lucrări', '▶ {0} Arbeiten begonnen', '▶ {0} tâches commencées', '▶ {0} tareas iniciadas', '▶ {0} attività iniziate'),
    ('✔ Ολοκληρώθηκαν {0} εργασίες', '', '✔ {0} tasks finished', '✔ Au fost finalizate {0} lucrări', '✔ {0} Arbeiten abgeschlossen', '✔ {0} tâches terminées', '✔ {0} tareas terminadas', '✔ {0} attività completate'),
    ('⛔ {0}: {1} – η ημέρα δεν μετράει', '', '⛔ {0}: {1} – the day does not count', '⛔ {0}: {1} – ziua nu se socotește', '⛔ {0}: {1} – der Tag zählt nicht', '⛔ {0} : {1} – le jour ne compte pas', '⛔ {0}: {1} – el día no cuenta', '⛔ {0}: {1} – il giorno non conta'),
    ('έργα', '', 'projects', 'proiecte', 'Projekte', 'projets', 'proyectos', 'progetti'),
    ('+{0} εργασ{1}', '', '+{0} task(s)', '+{0} lucrări', '+{0} Arbeit(en)', '+{0} tâche(s)', '+{0} tarea(s)', '+{0} attività'),
    ('−{0} εργασ{1}', '', '−{0} task(s)', '−{0} lucrări', '−{0} Arbeit(en)', '−{0} tâche(s)', '−{0} tarea(s)', '−{0} attività'),
    ('σειρά', '', 'order', 'ordine', 'Reihenfolge', 'ordre', 'orden', 'ordine'),
    ('ημερολόγιο', '', 'diary', 'jurnal', 'Tagebuch', 'journal', 'diario', 'giornale'),
    ('θεμέλια', '', 'foundations', 'fundații', 'Fundamente', 'fondations', 'cimientos', 'fondazioni'),
    ('διακοπές', '', 'stoppages', 'opriri', 'Stillstände', 'arrêts', 'paradas', 'fermi'),
    ('στοιχεία έργου', '', 'project details', 'detalii proiect', 'Projektdaten', 'détails du projet', 'datos del proyecto', 'dati del progetto'),
    ('βιβλιοθήκη', '', 'library', 'bibliotecă', 'Bibliothek', 'bibliothèque', 'biblioteca', 'libreria'),
    ('πρότυπα', '', 'templates', 'șabloane', 'Vorlagen', 'modèles', 'plantillas', 'modelli'),
    ('αλλαγή', '', 'change', 'modificare', 'Änderung', 'modification', 'cambio', 'modifica'),
    ('Αναίρεση', '', 'Undo', 'Anulare', 'Rückgängig', 'Annuler', 'Deshacer', 'Annulla'),
    ('Δεν υπάρχει κάτι για αναίρεση', '', 'Nothing to undo', 'Nimic de anulat', 'Nichts rückgängig zu machen', 'Rien à annuler', 'Nada que deshacer', 'Niente da annullare'),
    ('↶ Αναίρεση{0}{1}   ·   ↷ Επανάληψη: Ctrl+Y', '', '↶ Undo{0}{1}   ·   ↷ Redo: Ctrl+Y', '↶ Anulare{0}{1}   ·   ↷ Refacere: Ctrl+Y', '↶ Rückgängig{0}{1}   ·   ↷ Wiederholen: Strg+Y', '↶ Annuler{0}{1}   ·   ↷ Rétablir : Ctrl+Y', '↶ Deshacer{0}{1}   ·   ↷ Rehacer: Ctrl+Y', '↶ Annulla{0}{1}   ·   ↷ Ripeti: Ctrl+Y'),
    (' {0} βημάτων', '', ' {0} steps', ' {0} pași', ' {0} Schritte', ' {0} étapes', ' {0} pasos', ' {0} passi'),
    ('Δεν υπάρχει κάτι για επανάληψη', '', 'Nothing to redo', 'Nimic de refăcut', 'Nichts zu wiederholen', 'Rien à rétablir', 'Nada que rehacer', 'Niente da ripetere'),
    ('↷ Επανάληψη: {0}', '', '↷ Redo: {0}', '↷ Refacere: {0}', '↷ Wiederholen: {0}', '↷ Rétablir : {0}', '↷ Rehacer: {0}', '↷ Ripeti: {0}'),
    ('{0} ({1}) · διαθέσιμα βήματα: {2}', '', '{0} ({1}) · available steps: {2}', '{0} ({1}) · pași disponibili: {2}', '{0} ({1}) · verfügbare Schritte: {2}', '{0} ({1}) · étapes disponibles : {2}', '{0} ({1}) · pasos disponibles: {2}', '{0} ({1}) · passi disponibili: {2}'),
    ('(καμία αλλαγή ακόμα)', '', '(no changes yet)', '(încă nicio modificare)', '(noch keine Änderungen)', "(aucune modification pour l'instant)", '(aún sin cambios)', '(ancora nessuna modifica)'),
    ('   ({0} βήματα πίσω)', '', '   ({0} steps back)', '   ({0} pași înapoi)', '   ({0} Schritte zurück)', '   ({0} étapes en arrière)', '   ({0} pasos atrás)', '   ({0} passi indietro)'),
    ('Ενημερώσεις', '', 'Updates', 'Actualizări', 'Updates', 'Mises à jour', 'Actualizaciones', 'Aggiornamenti'),
    ('🆕 Ενημέρωση v{0}', '', '🆕 Update v{0}', '🆕 Actualizare v{0}', '🆕 Update v{0}', '🆕 Mise à jour v{0}', '🆕 Actualización v{0}', '🆕 Aggiornamento v{0}'),
    ('✔ Έχετε την τελευταία έκδοση (v{0}).', '', '✔ You have the latest version (v{0}).', '✔ Aveți ultima versiune (v{0}).', '✔ Sie haben die neueste Version (v{0}).', '✔ Vous avez la dernière version (v{0}).', '✔ Tiene la última versión (v{0}).', "✔ Hai l'ultima versione (v{0})."),
    ('Νέα έκδοση', '', 'New version', 'Versiune nouă', 'Neue Version', 'Nouvelle version', 'Nueva versión', 'Nuova versione'),
    ('Ενημέρωση', '', 'Update', 'Actualizare', 'Update', 'Mise à jour', 'Actualizar', 'Aggiorna'),
    ('⬇ Λήψη v{0}…', '', '⬇ Downloading v{0}…', '⬇ Descărcare v{0}…', '⬇ Lade v{0}…', '⬇ Téléchargement v{0}…', '⬇ Descargando v{0}…', '⬇ Download v{0}…'),
    ('🔄 Σύνδεση…', '', '🔄 Connecting…', '🔄 Conectare…', '🔄 Verbinde…', '🔄 Connexion…', '🔄 Conectando…', '🔄 Connessione…'),
    ('🔴 Server: η θύρα είναι πιασμένη', '', '🔴 Server: the port is in use', '🔴 Server: portul este ocupat', '🔴 Server: Port belegt', '🔴 Serveur : le port est occupé', '🔴 Servidor: el puerto está ocupado', '🔴 Server: la porta è occupata'),
    ('🔴 Λάθος PIN server', '', '🔴 Wrong server PIN', '🔴 PIN server greșit', '🔴 Falsche Server-PIN', '🔴 PIN serveur erroné', '🔴 PIN del servidor incorrecto', '🔴 PIN del server errato'),
    ('🟠 Εκτός σύνδεσης – θα ξαναδοκιμάσει', '', '🟠 Offline – will retry', '🟠 Deconectat – se va reîncerca', '🟠 Offline – neuer Versuch folgt', '🟠 Hors ligne – nouvel essai', '🟠 Sin conexión – se reintentará', '🟠 Offline – nuovo tentativo'),
    ('🟢 Συγχρονισμένο {0}', '', '🟢 Synced {0}', '🟢 Sincronizat {0}', '🟢 Synchronisiert {0}', '🟢 Synchronisé {0}', '🟢 Sincronizado {0}', '🟢 Sincronizzato {0}'),
    ('Εκκίνηση…', '', 'Starting…', 'Pornire…', 'Start…', 'Démarrage…', 'Iniciando…', 'Avvio…'),
    ('Φόρτωση Gantt και αναφορών…', '', 'Loading Gantt and reports…', 'Se încarcă Gantt și rapoartele…', 'Lade Gantt und Berichte…', 'Chargement du Gantt et des rapports…', 'Cargando Gantt e informes…', 'Caricamento Gantt e report…'),
    ('Έλεγχος συγχρονισμού…', '', 'Checking sync…', 'Verificare sincronizare…', 'Prüfe Synchronisierung…', 'Vérification de la synchro…', 'Comprobando sincronización…', 'Verifica sincronizzazione…'),
    ('Σχεδόν έτοιμο…', '', 'Almost ready…', 'Aproape gata…', 'Fast fertig…', 'Presque prêt…', 'Casi listo…', 'Quasi pronto…'),
    ('✔ Έτοιμο – καλή δουλειά!', '', '✔ Ready – good work!', '✔ Gata – spor la treabă!', '✔ Fertig – gute Arbeit!', '✔ Prêt – bon travail !', '✔ Listo – ¡buen trabajo!', '✔ Pronto – buon lavoro!'),
    ('✔ Η εγκατάσταση ολοκληρώθηκε – καλή δουλειά!', '', '✔ Installation complete – good work!', '✔ Instalare finalizată – spor la treabă!', '✔ Installation abgeschlossen – gute Arbeit!', '✔ Installation terminée – bon travail !', '✔ Instalación completada – ¡buen trabajo!', '✔ Installazione completata – buon lavoro!'),
    ('Φόρτωση ρυθμίσεων και θέματος…', '', 'Loading settings and theme…', 'Se încarcă setările și tema…', 'Lade Einstellungen und Design…', 'Chargement des réglages et du thème…', 'Cargando ajustes y tema…', 'Caricamento impostazioni e tema…'),
    ('Άνοιγμα έργων και βάσεων δεδομένων…', '', 'Opening projects and databases…', 'Se deschid proiectele și bazele de date…', 'Öffne Projekte und Datenbanken…', 'Ouverture des projets et des bases…', 'Abriendo proyectos y bases de datos…', 'Apertura progetti e database…'),
    ('Προετοιμασία πινάκων, Gantt και αναφορών…', '', 'Preparing tables, Gantt and reports…', 'Se pregătesc tabelele, Gantt și rapoartele…', 'Bereite Tabellen, Gantt und Berichte vor…', 'Préparation des tableaux, du Gantt et des rapports…', 'Preparando tablas, Gantt e informes…', 'Preparazione tabelle, Gantt e report…'),
    ('<p>Δεν υπάρχει ακόμα έργο. Φτιάξτε το από το πρόγραμμα του υπολογιστή (SiteLeader) ή το κινητό.</p>', '', '<p>No project yet. Create it from the desktop program (SiteLeader) or the phone.</p>'),
    ('Το αρχείο έχει κωδικό. Ανοίξτε το στο MS Project και αποθηκεύστε το χωρίς κωδικό.', '', 'The file is password-protected. Open it in MS Project and save it without a password.'),
    ('Σφάλμα ανάγνωσης:\n', 'f', 'Read error:\n'),
    ('🖼 Σύρετε εδώ λογότυπο\n(οποιαδήποτε εικόνα)', '', '🖼 Drop a logo here\n(any image)'),
    ('\nΒγαίνει αυτόματα από τη διάρκεια. Αν την αλλάξετε, μένει όπως τη βάλατε.', 'f', '\nCalculated automatically from the duration. If you change it, it stays as you set it.'),
    ('Ποιοτικός έλεγχος = πύλη: οι επόμενες εργασίες δεν ξεκινούν αν δεν περάσει', '', 'Quality check = gate: the next tasks do not start unless it passes'),
    ('<i>Με ποσότητα, η πρόοδος βγαίνει αυτόματα από τις εγγραφές του ημερολογίου.</i>', '', '<i>With a quantity, progress is calculated automatically from the diary entries.</i>'),
    ('Τσεκάρετε τις εργασίες που πρέπει να ολοκληρωθούν ΠΡΙΝ ξεκινήσει αυτή:', '', 'Tick the tasks that must be finished BEFORE this one starts:'),
    ('Τέλος → Έναρξη: ξεκινά όταν τελειώσει η άλλη (το συνηθισμένο)\nΈναρξη → Έναρξη: ξεκινά μαζί (ή λίγες ημέρες μετά) την έναρξη της άλλης\nΤέλος → Τέλος: τελειώνει μαζί με την άλλη\nΈναρξη → Τέλος: τελειώνει όταν ξεκινά η άλλη', '', 'Finish → Start: starts when the other finishes (the usual)\nStart → Start: starts together with (or a few days after) the start of the other\nFinish → Finish: finishes together with the other\nStart → Finish: finishes when the other starts'),
    ('📅 Οι ημερομηνίες προγράμματος υπολογίζονται αυτόματα από τις συνδέσεις (μπορείτε να το κλείσετε από ⚙ Στοιχεία έργου).', '', '📅 Schedule dates are calculated automatically from the links (you can turn this off in ⚙ Project details).'),
    ('Όλα τα σημεία πρέπει να είναι τσεκαρισμένα για να κλείσει η εργασία.', '', 'All points must be ticked for the task to close.'),
    ('Η εικόνα δεν ανοίγει:\n{0}\n{1}', '', 'The image cannot be opened:\n{0}\n{1}'),
    ('Η εργασία δεν μπορεί να κλείσει – εκκρεμούν σημεία ελέγχου:\n\n• ', 'f', 'The task cannot be closed – checkpoints are pending:\n\n• '),
    ('\n\nΤσεκάρετέ τα στην καρτέλα «Λίστα ελέγχου».', 'f', '\n\nTick them in the "Checklist" tab.'),
    ('Δεν έχουν ολοκληρωθεί οι προαπαιτούμενες εργασίες:\n\n• ', 'f', 'The prerequisite tasks are not finished:\n\n• '),
    ("\n\nΣυνέχεια παρ' όλα αυτά;", 'f', '\n\nContinue anyway?'),
    ('📅 Αυτόματες ημερομηνίες από τις συνδέσεις (όπως στο MS Project)', '', '📅 Automatic dates from the links (as in MS Project)'),
    ("<small style='color:{0}'>PNG, JPG, SVG, WEBP, HEIC…<br>κόβονται αυτόματα τα κενά<br>και μικραίνει για το PDF</small>", '', "<small style='color:{0}'>PNG, JPG, SVG, WEBP, HEIC…<br>blank margins are trimmed automatically<br>and it is shrunk for the PDF</small>"),
    ('Η εικόνα δεν ανοίγει:\n{0}', '', 'The image cannot be opened:\n{0}'),
    ('Αλυσίδα εξαρτήσεων: κάθε εργασία περιμένει την προηγούμενη στο ίδιο θεμέλιο', '', 'Dependency chain: each task waits for the previous one on the same foundation'),
    ('Ώρες εργασίας της ημέρας (από το ωράριο του έργου) – αλλάζει και σε όλες τις γραμμές', '', "Working hours of the day (from the project's schedule) – also changes all lines"),
    ('Η εργασία δεν μπορεί να κλείσει – εκκρεμούν:\n\n• ', 'f', 'The task cannot be closed – pending:\n\n• '),
    ('Η εργασία ξεκινά αλλά δεν έχουν ολοκληρωθεί:\n\n• ', 'f', 'The task starts but these are not finished:\n\n• '),
    ('\n\nΣυνέχεια;', 'f', '\n\nContinue?'),
    ('🔗 Σύνδεση σε server (πλακέτα Raspberry Pi / Luckfox, ή άλλος υπολογιστής) – προτείνεται', '', '🔗 Connect to a server (Raspberry Pi / Luckfox board, or another computer) – recommended'),
    ('🖥 Αυτός ο υπολογιστής είναι ο server (τα κινητά συνδέονται όσο είναι ανοιχτός)', '', '🖥 This computer is the server (phones connect while it is on)'),
    ('<i>Τα Windows θα ρωτήσουν για το τείχος προστασίας → «Να επιτρέπεται».</i>', '', '<i>Windows will ask about the firewall → "Allow".</i>'),
    ('Λειτουργία μόνο ανάγνωσης σε αυτόν τον υπολογιστή (π.χ. επιβλέπων)', '', 'Read-only mode on this computer (e.g. supervisor)'),
    ('✖ Δεν βρέθηκε server. Είναι η πλακέτα ανοιχτή και στο ίδιο WiFi;', '', '✖ No server found. Is the board on and on the same WiFi?'),
    ('Γράψτε τη διεύθυνση του server ή πατήστε «🔍 Εύρεση αυτόματα».', '', 'Enter the server address or press "🔍 Find automatically".'),
    ('<h3>✔ {0}{1}</h3>Τσεκάρετε ό,τι ελέγχθηκε. Η εργασία κλείνει όταν είναι <b>όλα</b> τσεκαρισμένα.', '', '<h3>✔ {0}{1}</h3>Tick what was checked. The task closes when <b>everything</b> is ticked.'),
    ('Τσεκάρετε τις εργασίες που ξεκινούν. Πάνω-πάνω όσες είναι <b>έτοιμες</b> (έχει τελειώσει ό,τι προηγείται).', '', 'Tick the tasks that start. At the top are the <b>ready</b> ones (everything before them is finished).'),
    ('Τσεκάρετε τις εργασίες που τελείωσαν. Αν έχουν λίστα ελέγχου, θα σας ζητηθεί.', '', 'Tick the tasks that finished. If they have a checklist, you will be asked.'),
    ('<h2>⛔ Δεν δουλέψαμε</h2>Η ημέρα δεν θα μετράει στις ημέρες των εργασιών.', '', '<h2>⛔ We did not work</h2>The day will not count in the task days.'),
    ("<b style='font-size:15px'>🧱 Θεμέλια / ζώνες</b>  <span style='color:{0}'>— πάτησε ένα πλακίδιο για λεπτομέρειες, ή το κουμπί για το επόμενο βήμα</span>", '', "<b style='font-size:15px'>🧱 Foundations / zones</b>  <span style='color:{0}'>— click a tile for details, or the button for the next step</span>"),
    ('🆕 <b>Νέα έκδοση v{0}</b> είναι διαθέσιμη. Η ενημέρωση γίνεται με ένα κλικ (τα δεδομένα σας μένουν ως έχουν).', '', '🆕 <b>New version v{0}</b> is available. Updating takes one click (your data stays as it is).'),
    ('📅 Το χρονοδιάγραμμα <b>{0}</b> άλλαξε. Να περάσουν οι νέες ημερομηνίες; (η πρόοδος που έχετε γράψει μένει)', '', '📅 The schedule <b>{0}</b> has changed. Apply the new dates? (the progress you have entered is kept)'),
    ('👋 <b>Καλωσήρθες!</b> Ο οδηγός σε βάζει σε λειτουργία σε 1 λεπτό: όνομα έργου → πόσα θεμέλια → ποιες εργασίες → πότε ξεκινάτε. Έχεις χρονοδιάγραμμα <b>MS Project</b>; Σύρε το .mpp μέσα στο παράθυρο.', '', '👋 <b>Welcome!</b> The wizard gets you going in 1 minute: project name → how many foundations → which tasks → when you start. Have an <b>MS Project</b> schedule? Drag the .mpp into the window.'),
    ('<b>Βήμα 2:</b> Πρόσθεσε εργασίες στα θεμέλια (π.χ. όλη τη Θεμελίωση).', '', '<b>Step 2:</b> Add tasks to the foundations (e.g. all of Foundation works).'),
    ('<b>Βήμα 3:</b> Όταν ξεκινήσει η πρώτη εργασία, πάτησε <b>▶</b> στο πλακίδιο του θεμελίου ή «▶ Ξεκινάει κάτι». Η εφαρμογή γράφει μόνη της το ημερολόγιο.', '', '<b>Step 3:</b> When the first task starts, press <b>▶</b> on the foundation tile or "▶ Something starts". The app writes the diary by itself.'),
    ('📍 Γράψε την <b>τοποθεσία</b> του έργου (π.χ. «Πτολ» → διάλεξε): ο καιρός όλου του έργου βγαίνει αυτόματα.', '', '📍 Enter the project <b>location</b> (e.g. "Ptol" → choose): the weather for the whole project comes automatically.'),
    ('📓 Σήμερα δεν έχει γραφτεί τίποτα ακόμα. Τι έγινε; (ή «⛔ Δεν δουλέψαμε»)', '', '📓 Nothing has been logged today yet. What happened? (or "⛔ We did not work")'),
    ('⚠ <b>Καθυστέρηση {0} ημέρες</b> σε σχέση με το πρόγραμμα. Δες την καμπύλη S για το πού χάνεται χρόνος.', '', '⚠ <b>Delay of {0} days</b> compared to the schedule. See the S-curve for where time is lost.'),
    ('📅 Τέλος εβδομάδας: βγάλε την <b>εβδομαδιαία αναφορά</b> για τον εργοδότη.', '', '📅 End of week: create the <b>weekly report</b> for the client.'),
    ('📱 Θες να γράφουν και τα συνεργεία από το <b>κινητό</b>; Σύνδεσε server (Raspberry Pi / Luckfox, ή αυτός ο υπολογιστής).', '', '📱 Want the crews to log from their <b>phone</b> too? Connect a server (Raspberry Pi / Luckfox, or this computer).'),
    ("<div style='font-size:16px;color:{0};padding:40px'>🧱 Δεν υπάρχουν ακόμα θεμέλια με εργασίες.<br><br>Πάτα <b>🧙 Ξεκίνα τον οδηγό</b> στην κίτρινη μπάρα – σε 1 λεπτό είναι όλα έτοιμα.</div>", '', "<div style='font-size:16px;color:{0};padding:40px'>🧱 There are no foundations with tasks yet.<br><br>Press <b>🧙 Start the wizard</b> in the yellow bar – everything is ready in 1 minute.</div>"),
    ("<span style='color:{0}'>➡ <b>Επόμενο κουτί = ένα επίπεδο πιο μέσα</b> (π.χ. ΠΥΛΗ 830 › ΖΥΓΟΣ 3).<br>↔ <b>Δίπλα-δίπλα (ίδιο επίπεδο) = με κόμμα στο ίδιο κουτί</b>, π.χ. <b>ΠΥΛΗ 830</b> › <b>ΖΥΓΟΣ 3</b> › <b>ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ</b> = 3 θέσεις.</span>", '', "<span style='color:{0}'>➡ <b>Next box = one level deeper</b> (e.g. GATE 830 › BAY 3).<br>↔ <b>Side by side (same level) = with a comma in the same box</b>, e.g. <b>GATE 830</b> › <b>BAY 3</b> › <b>PHASE A, PHASE B, PHASE C</b> = 3 items.</span>"),
    ("Η ανάλυση της <b>{0}</b> ({1} υπο-εργασίες) να μπει και σε:<br><span style='color:", 'f', "Also apply the breakdown of <b>{0}</b> ({1} sub-tasks) to:<br><span style='color:"),
    ("'>(χωρίς πρόοδο · όσες υπάρχουν ήδη δεν διπλασιάζονται)</span>", 'f', "'>(no progress · existing ones are not duplicated)</span>"),
    ('Κλικ: ταξινόμηση Α→Ω / Ω→Α / αρχική σειρά  ·  διπλό κλικ στο διαχωριστικό: αυτόματο πλάτος  ·  δεξί κλικ: μενού', '', 'Click: sort A→Z / Z→A / original order  ·  double-click the divider: auto width  ·  right-click: menu'),
    ("<b style='font-size:15px'>1. Γράψτε την ανάλυση</b><br><span style='color:{0}'>➡ Επόμενο κουτί = ένα επίπεδο πιο μέσα · ↔ δίπλα-δίπλα = με <b>κόμμα</b> στο ίδιο κουτί, π.χ. <b>ΠΥΛΗ 830, ΠΥΛΗ 870</b> › <b>ΖΥΓΟΣ 3</b> › <b>ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ</b></span>", '', "<b style='font-size:15px'>1. Write the breakdown</b><br><span style='color:{0}'>➡ Next box = one level deeper · ↔ side by side = with a <b>comma</b> in the same box, e.g. <b>GATE 830, GATE 870</b> › <b>BAY 3</b> › <b>PHASE A, PHASE B, PHASE C</b></span>"),
    ('Σπάστε την εργασία σε κομμάτια, π.χ. ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α', '', 'Split the task into pieces, e.g. GATE 830 › BAY 3 › PHASE A'),
    ("<span style='color:{0}'>🧩 <b>Ανάλυση εργασίας</b> · διαλέξτε μια εργασία από τον πίνακα</span>", '', "<span style='color:{0}'>🧩 <b>Task breakdown</b> · choose a task from the table</span>"),
    ("<span style='color:{0}'>Χωρίς ανάλυση ακόμα.<br><br>Πατήστε <b>➕ Ανάλυση εργασίας</b>, π.χ.<br><b>ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α</b><br><br>ή <b>📋</b> για να πάρετε έτοιμη ανάλυση σε πολλές εργασίες από την καρτέλα <b>🧩 Ανάλυση έργου</b>.</span>", '', "<span style='color:{0}'>No breakdown yet.<br><br>Press <b>➕ Task breakdown</b>, e.g.<br><b>GATE 830 › BAY 3 › PHASE A</b><br><br>or <b>📋</b> to apply a ready breakdown to many tasks from the <b>🧩 Project breakdown</b> tab.</span>"),
    ("<span style='color:{0};font-size:14px'>Δεν υπάρχουν εργασίες.</span>", '', "<span style='color:{0};font-size:14px'>There are no tasks.</span>"),
    ("<span style='font-size:15px;color:{0}'>🧩 <b>Ανάλυση έργου</b></span>  <span style='color:{1}'>· {2} εργασίες · {3} υπο-εργασίες · ✔ {4}/{5} · <b style='color:{6}'>{7}%</b></span>", '', "<span style='font-size:15px;color:{0}'>🧩 <b>Project breakdown</b></span>  <span style='color:{1}'>· {2} tasks · {3} sub-tasks · ✔ {4}/{5} · <b style='color:{6}'>{7}%</b></span>"),
    ('💡 Διαλέξτε γραμμές (Ctrl/Shift) και πατήστε ▶ / ✔ / ◐ – σε ομάδα εφαρμόζεται σε όλα από κάτω · σύρετε ένα επίπεδο για να το μετακινήσετε · δεξί κλικ για μενού · κλικ στους τίτλους = ταξινόμηση', '', '💡 Select rows (Ctrl/Shift) and press ▶ / ✔ / ◐ – on a group it applies to everything below · drag a level to move it · right-click for the menu · click the headers = sorting'),
    ('Νέο όνομα για «{0}»\n(αλλάζει σε όλες τις υπο-εργασίες από κάτω):', '', 'New name for "{0}"\n(changes in all sub-tasks below):'),
    ('Να διαγραφούν {0} υπο-εργασίες;\n(Οι εργασίες του χρονοδιαγράμματος μένουν.)', '', 'Delete {0} sub-tasks?\n(The schedule tasks remain.)'),
    ('Βάλτε τις εργασίες με τη σειρά που γίνονται στο εργοτάξιο. Σύρετε με το ποντίκι ή χρησιμοποιήστε τα ▲ ▼.', '', 'Put the tasks in the order they are done on site. Drag with the mouse or use ▲ ▼.'),
    ('🔗 Σύνδεση στη σειρά: η καθεμία ξεκινά όταν τελειώσει η προηγούμενη', '', '🔗 Link in sequence: each one starts when the previous one finishes'),
    ('Οι ημερομηνίες προγράμματος ξαναϋπολογίζονται αυτόματα.\nΣυνδέσεις με εργασίες άλλων θεμελίων μένουν όπως είναι.', '', 'Schedule dates are recalculated automatically.\nLinks to tasks of other foundations stay as they are.'),
    ('Ίδια σειρά και σε όλα τα άλλα θεμέλια που έχουν τις ίδιες εργασίες', '', 'Same order on all other foundations that have the same tasks'),
    ('Για να τη βάζετε με ένα κλικ σε νέα θεμέλια (📋 Από πρότυπο σειράς)', '', 'To apply it with one click on new foundations (📋 From sequence template)'),
    ('Αποθηκεύτηκε το πρότυπο «{0}» ({1} εργασίες).\nΤο βρίσκετε στο «➕ Προσθήκη εργασίας ▾ → 📋 Από πρότυπο σειράς».', '', 'Template "{0}" saved ({1} tasks).\nYou will find it in "➕ Add task ▾ → 📋 From sequence template".'),
    ('Οι εργασίες γίνονται με αυτή τη σειρά. Κάθε μία συνδέεται με την προηγούμενη. Ένας <b>🧪 έλεγχος</b> λειτουργεί σαν πύλη: η επόμενη εργασία δεν ξεκινά αν δεν περάσει.', '', 'The tasks are done in this order. Each one is linked to the previous one. A <b>🧪 check</b> works like a gate: the next task does not start unless it passes.'),
    ('Παράλειψη εργασιών που υπάρχουν ήδη στο θεμέλιο (μόνο σύνδεση)', '', 'Skip tasks that already exist on the foundation (link only)'),
    ('Οι εργολάβοι εμφανίζονται στην εγγραφή ημερολογίου. Οι ειδικότητες (π.χ. Σιδεράδες, Καλουπατζήδες) γράφονται με κόμμα· η πρώτη προτείνεται αυτόματα. Όποιον γράψετε στο ημερολόγιο προστίθεται και εδώ μόνος του.', '', 'Subcontractors appear in the diary entry. Trades (e.g. Steel fixers, Formwork carpenters) are comma-separated; the first one is suggested automatically. Anyone you enter in the diary is added here automatically.'),
    ("<br><span style='color:{0}'>Ισχύει για όλες τις {1} υπο-εργασίες από κάτω</span>", '', "<br><span style='color:{0}'>Applies to all {1} sub-tasks below</span>"),
    ("<span style='color:{0}'>Η εργασία παίρνει αυτόματα από την πρώτη έναρξη έως την τελευταία λήξη των φάσεων· ολοκληρώνεται όταν κλείσουν όλες.</span>", '', "<span style='color:{0}'>The task automatically spans from the first start to the last end of its phases; it is complete when all of them are closed.</span>"),
    ("<div style='font-size:17px;font-weight:bold;color:{0}'>📅 {1}</div><div style='font-size:14px;color:{2};margin-top:4px'>Έναρξη <b style='color:{3}'>{4}</b> → Λήξη <b style='color:{5}'>{6}</b>  ·  <b style='color:{7}'>{8}</b> εργασίες  ·  <b style='color:{9}'>{10}</b> ομάδες", '', "<div style='font-size:17px;font-weight:bold;color:{0}'>📅 {1}</div><div style='font-size:14px;color:{2};margin-top:4px'>Start <b style='color:{3}'>{4}</b> → End <b style='color:{5}'>{6}</b>  ·  <b style='color:{7}'>{8}</b> tasks  ·  <b style='color:{9}'>{10}</b> groups"),
    ('Ενημέρωση του έργου «{0}»: αλλάζουν οι ημερομηνίες, η πρόοδος που έχετε γράψει μένει', '', 'Update project "{0}": the dates change, the progress you entered is kept'),
    ("<span style='color:{0}'>Ξετσεκάρετε ό,τι δεν θέλετε · διπλό κλικ στη «Ζώνη» για μετονομασία (αλλάζει σε όλη την ομάδα)</span>", '', '<span style=\'color:{0}\'>Untick what you don\'t want · double-click the "Zone" to rename (changes the whole group)</span>'),
    ('Δείξε μόνο ό,τι αλλάζει (νέες εργασίες / νέες ημερομηνίες / νέα ονόματα)', '', 'Show only what changes (new tasks / new dates / new names)'),
    ('\n\nΞετσεκάρετε για να μείνει όπως είναι στο έργο.', 'f', '\n\nUntick to keep it as it is in the project.'),
    ('<b>Ενημέρωση έργου:</b> 🆕 {0} νέες · 📅 {1} με νέες ημερομηνίες · ✏️ {2} νέα ονόματα · = {3} ίδιες', '', '<b>Project update:</b> 🆕 {0} new · 📅 {1} with new dates · ✏️ {2} new names · = {3} unchanged'),
    ("<br><span style='color:{0}'>Πρόοδος, ημερολόγιο, ανάλυση, φωτογραφίες, δικά σου ονόματα, βαρύτητες, σειρά και δικές σου συνδέσεις <b>δεν αλλάζουν</b>. Ξετσεκάρετε ό,τι δεν θέλετε να ενημερωθεί.</span>", '', "<br><span style='color:{0}'>Progress, diary, breakdown, photos, your own names, weights, order and your own links <b>do not change</b>. Untick whatever you do not want updated.</span>"),
    ('Γκρι γραμμή: το αρχικό (βασικό) χρονοδιάγραμμα, αν υπάρχει στο αρχείο', '', 'Grey bar: the original (baseline) schedule, if it is in the file'),
    ("<div style='font-size:18px;color:{0}'>📅 Προβολή χρονοδιαγράμματος</div><div style='font-size:14px;color:{1};margin-top:8px'>Ανοίξτε ένα αρχείο MS Project (.mpp, .xml, .mpx) ή Primavera (.xer)<br>– ή απλώς σύρετέ το εδώ.</div>", '', "<div style='font-size:18px;color:{0}'>📅 Schedule view</div><div style='font-size:14px;color:{1};margin-top:8px'>Open an MS Project file (.mpp, .xml, .mpx) or Primavera (.xer)<br>– or simply drag it here.</div>"),
    ('Σφάλμα:\n{0}', '', 'Error:\n{0}'),
    ("📅  Έχω ήδη χρονοδιάγραμμα MS Project (.mpp / .xml) – φέρ' το έτοιμο", '', '📅  I already have an MS Project schedule (.mpp / .xml) – bring it in'),
    ('Εργασίες, ομάδες/θεμέλια, ημερομηνίες έναρξης-λήξης και εξαρτήσεις περνούν αυτόματα', '', 'Tasks, groups/foundations, start-end dates and dependencies are imported automatically'),
    ("<span style='color:{0}'>— ή φτιάξ' το από την αρχή σε 5 βήματα: —</span>", '', "<span style='color:{0}'>— or build it from scratch in 5 steps: —</span>"),
    ('<h2>2. Πόσα θεμέλια / ζώνες έχει;</h2>Κάθε θεμέλιο θα έχει τις ίδιες εργασίες.', '', '<h2>2. How many foundations / zones are there?</h2>Each foundation will have the same tasks.'),
    ('<h2>3. Ποιες εργασίες γίνονται σε κάθε θεμέλιο;</h2>Τσεκάρετε, και σύρετε για να αλλάξει η σειρά εκτέλεσης.', '', '<h2>3. Which tasks are done on each foundation?</h2>Tick them, and drag to change the execution order.'),
    ('<i>Βαρύτητα, διάρκεια και λίστες ελέγχου αλλάζουν αργότερα στη «📚 Βιβλιοθήκη».</i>', '', '<i>Weight, duration and checklists can be changed later in the "📚 Library".</i>'),
    ('<h2>4. Πότε ξεκινάτε;</h2>Με αυτά βγαίνει το πρόγραμμα και η καμπύλη S.', '', '<h2>4. When do you start?</h2>This produces the schedule and the S-curve.'),
    ("<h2>5. Έτοιμο!</h2><p style='font-size:14px'>Θα δημιουργηθεί το έργο <b>{0}</b> με <b>{1}</b> θεμέλια × <b>{2}</b> εργασίες = <b>{3}</b> εργασίες, με αυτόματο πρόγραμμα από <b>{4}</b>.</p><p style='font-size:14px'>Μετά:<br>• πατάς <b>▶ / ✔</b> στα πλακίδια όταν ξεκινά ή τελειώνει κάτι,<br>• γράφεις <b>📓 τι έγινε</b> (ποσότητες, συνεργείο),<br>• βγάζεις <b>📄 PDF</b> με ένα κλικ.</p>", '', "<h2>5. Ready!</h2><p style='font-size:14px'>Project <b>{0}</b> will be created with <b>{1}</b> foundations × <b>{2}</b> tasks = <b>{3}</b> tasks, with an automatic schedule from <b>{4}</b>.</p><p style='font-size:14px'>Then:<br>• press <b>▶ / ✔</b> on the tiles when something starts or finishes,<br>• log <b>📓 what happened</b> (quantities, crew),<br>• create a <b>📄 PDF</b> with one click.</p>"),
    ('Ο υπολογιστής έχει ανοιχτό παράθυρο – θα ξαναδοκιμάσει σε λίγο', '', 'The computer has a window open – it will retry shortly'),
    ('<h2>📱 Σύνδεση κινητού</h2><b>1.</b> Κατεβάστε την εφαρμογή (QR αριστερά) · <b>2.</b> Στην εφαρμογή «📷 Σκανάρισμα QR» → σκανάρετε το QR δεξιά. Τέλος.', '', '<h2>📱 Connect phone</h2><b>1.</b> Download the app (QR on the left) · <b>2.</b> In the app "📷 Scan QR" → scan the QR on the right. Done.'),
    ('\n<h2>{0} v{1} – Οδηγός χρήσης</h2>\n<h3>Η καθημερινή δουλειά (καρτέλα 🏠 Σήμερα)</h3>\n<ol style="line-height:160%">\n<li><b>Ξεκινάει κάτι;</b> Πάτα <b>▶</b> στο πλακίδιο του θεμελίου, ή «▶ Ξεκινάει κάτι» και τσέκαρε.</li>\n<li><b>Τελείωσε κάτι;</b> Πάτα <b>✔ Τέλος → επόμενο</b> στο πλακίδιο: κλείνει η εργασία και ξεκινά η επόμενη.\n    Αν έχει λίστα ελέγχου, σου τη δείχνει πρώτα.</li>\n<li><b>📓 Γράψε τι έγινε:</b> ποσότητα (m³, kg…), συνεργείο, άτομα, μηχανήματα. Τα προηγούμενα συνεργεία προτείνονται μόνα τους.</li>\n<li><b>⛔ Δεν δουλέψαμε:</b> βροχή, παγετός, αργία – η μέρα δεν μετράει.</li>\n<li><b>↶ Αναίρεση</b> (Ctrl+Z) / <b>↷ Επανάληψη</b> (Ctrl+Y): κάθε λάθος πάτημα διορθώνεται με ένα κλικ · Επεξεργασία → Ιστορικό αλλαγών για επιστροφή σε προηγούμενο σημείο.</li>\n</ol>\n<p>Η κίτρινη μπάρα πάνω-πάνω σου λέει πάντα <b>το επόμενο βήμα</b>. Κάθε έναρξη/ολοκλήρωση γράφεται <b>αυτόματα</b> στο ημερολόγιο.</p>\n<h3>Νέο έργο</h3>\n<p><b>🧙 Νέο έργο</b> → 5 ερωτήσεις (όνομα, πόσα θεμέλια, ποιες εργασίες, πότε ξεκινάτε) → όλα έτοιμα με πρόγραμμα.</p>\n<h3>🧩 Ανάλυση εργασίας (καθημερινή δουλειά)</h3>\n<p>Οι εργασίες του χρονοδιαγράμματος (π.χ. <b>ΕΚΣΚΑΦΗ</b>) σπάνε σε υπο-εργασίες με επίπεδα, π.χ.\n<b>ΠΥΛΗ 830 › ΖΥΓΟΣ 3 › ΦΑΣΗ Α</b>. Στην καρτέλα <b>📋 Εργασίες</b> διαλέξτε εργασία → δεξιά <b>➕ Ανάλυση</b>.\nΠολλά μαζί με κόμμα: «ΦΑΣΗ Α, ΦΑΣΗ Β, ΦΑΣΗ Γ». Μετά ▶ / ✔ / % σε κάθε υπο-εργασία (ή σε ολόκληρη ομάδα).\nΗ πρόοδος της εργασίας βγαίνει αυτόματα από την ανάλυση · 📋 η ίδια ανάλυση περνάει με ένα κλικ και σε άλλες εργασίες.</p>\n<p><b>🧩 Ανάλυση έργου</b> (καρτέλα): όλο το έργο σε ένα δέντρο · «➕ Ανάλυση σε πολλές εργασίες» για να μπει η ίδια\nανάλυση παντού · προβολή «Ανάλυση ▸ Εργασία» για να δείτε π.χ. όλη την ΠΥΛΗ 830 · κλικ στους τίτλους = ταξινόμηση,\nδιπλό κλικ στο διαχωριστικό = αυτόματο πλάτος.</p>\n<h3>🗄 Αποθήκευση</h3>\n<p>Κάθε αλλαγή σώζεται <b>αμέσως</b> (δεν υπάρχει κουμπί «Αποθήκευση»). Κάθε έργο έχει τη <b>δική του βάση</b>\n(<code>projects/&lt;id&gt;.sqlite</code>). Από «Αρχείο → 🗄 Βάση έργου» βγάζετε αντίγραφο ή ανοίγετε βάση από αλλού.</p>\n<h3>📅 Χρονοδιάγραμμα MS Project</h3>\n<p>Πάτα <b>📅 MS Project</b> ή απλώς <b>σύρε το .mpp</b> μέσα στο παράθυρο. Περνούν αυτόματα: εργασίες, ομάδες → θεμέλια/ζώνες,\nημερομηνίες έναρξης-λήξης, εξαρτήσεις, ημέρες εργασίας (π.χ. Δευ–Σαβ) και η <b>λήξη του χρονοδιαγράμματος</b>.\nΒαρύτητα αυτόματα ανάλογα με τη διάρκεια. Όταν αλλάξει το αρχείο (νέα αναθεώρηση), η κίτρινη μπάρα προτείνει\n<b>🔄 Ενημέρωση</b>: αλλάζουν μόνο οι ημερομηνίες, η πρόοδος μένει. Δέχεται .mpp, .xml, .mpx, Primavera .xer κ.ά.\n(την 1η φορά κατεβαίνει μόνο του ό,τι χρειάζεται).</p>\n<p><b>📅 Καρτέλα «Χρονοδιάγραμμα»</b>: προβολή του .mpp σαν MS Project (δέντρο + Gantt, κρίσιμη διαδρομή, εξαρτήσεις,\nβασικό). Ctrl + ροδέλα = ζουμ · Shift + ροδέλα = οριζόντια κύλιση · 📄 PDF για εκτύπωση.</p>\n<h3>Κινητά & server</h3>\n<ul style="line-height:160%">\n<li><b>Πλακέτα</b> (Raspberry Pi Zero 2 W / Luckfox Pico): μία εντολή εγκατάστασης – δες το README στο GitHub. Μένει ανοιχτή 24/7.</li>\n<li>Ρυθμίσεις → <b>🔗 Σύνδεση σε server</b> → «🔍 Εύρεση αυτόματα». Ο συγχρονισμός γίνεται μόνος του κάθε 30″.</li>\n<li>Χωρίς πλακέτα: <b>🖥 Αυτός ο υπολογιστής είναι ο server</b>.</li>\n<li><b>📱 Κινητά</b> → QR: κατεβάζεις την εφαρμογή και σκανάρεις τη σύνδεση.</li>\n</ul>\n<h3>Αναφορές</h3>\n<p><b>📄 PDF Report</b> · <b>📅 Εβδομαδιαία</b> · <b>📊 Excel</b> – με ένα κλικ.</p>\n<h3>Τύπος προόδου</h3>\n<p>Συνολική πρόοδος = Σ(βαρύτητα × πρόοδος) ÷ Σ(βαρύτητα). SPI = πραγματική ÷ προγραμματισμένη (κάτω από 1 = καθυστέρηση).</p>\n<p>🔄 Οι ενημερώσεις έρχονται αυτόματα από το GitHub (Βοήθεια → Έλεγχος για ενημερώσεις).</p>\n<hr><p>{2}<br>{3}</p>\n', 'f', '\n<h2>{0} v{1} – User guide</h2>\n<h3>Daily work (🏠 Today tab)</h3>\n<ol style="line-height:160%">\n<li><b>Something starts?</b> Press <b>▶</b> on the foundation tile, or "▶ Something starts" and tick.</li>\n<li><b>Something finished?</b> Press <b>✔ Finish → next</b> on the tile: the task closes and the next one starts.\n    If it has a checklist, it is shown first.</li>\n<li><b>📓 Log what happened:</b> quantity (m³, kg…), crew, workers, machinery. Previous crews are suggested automatically.</li>\n<li><b>⛔ We did not work:</b> rain, frost, holiday – the day does not count.</li>\n<li><b>↶ Undo</b> (Ctrl+Z) / <b>↷ Redo</b> (Ctrl+Y): every wrong click is fixed with one click · Edit → Change history to go back to an earlier point.</li>\n</ol>\n<p>The yellow bar at the top always tells you <b>the next step</b>. Every start/finish is written to the diary <b>automatically</b>.</p>\n<h3>New project</h3>\n<p><b>🧙 New project</b> → 5 questions (name, how many foundations, which tasks, when you start) → everything ready with a schedule.</p>\n<h3>🧩 Task breakdown (daily work)</h3>\n<p>Schedule tasks (e.g. <b>EXCAVATION</b>) are split into sub-tasks with levels, e.g.\n<b>GATE 830 › BAY 3 › PHASE A</b>. In the <b>📋 Tasks</b> tab choose a task → on the right <b>➕ Breakdown</b>.\nSeveral at once with commas: "PHASE A, PHASE B, PHASE C". Then ▶ / ✔ / % on each sub-task (or on a whole group).\nTask progress is calculated automatically from the breakdown · 📋 the same breakdown can be applied to other tasks with one click.</p>\n<p><b>🧩 Project breakdown</b> (tab): the whole project in one tree · "➕ Breakdown in many tasks" to apply the same\nbreakdown everywhere · "Breakdown ▸ Task" view to see e.g. all of GATE 830 · click the headers = sorting,\ndouble-click the divider = auto width.</p>\n<h3>🗄 Saving</h3>\n<p>Every change is saved <b>immediately</b> (there is no "Save" button). Each project has its <b>own database</b>\n(<code>projects/&lt;id&gt;.sqlite</code>). From "Export / Import → 🗄 Project database" you make a copy or open a database from elsewhere.</p>\n<h3>📅 MS Project schedule</h3>\n<p>Use <b>📥 Import → 📅 Schedule</b> or simply <b>drag the .mpp</b> into the window. Imported automatically: tasks, groups → foundations/zones,\nstart-end dates, dependencies, working days (e.g. Mon–Sat) and the <b>schedule end</b>.\nWeight is set automatically by duration. When the file changes (new revision), the yellow bar offers\n<b>🔄 Update</b>: only the dates change, progress stays. Accepts .mpp, .xml, .mpx, Primavera .xer etc.\n(the first time, whatever is needed is downloaded automatically).</p>\n<p><b>📅 "Schedule" tab</b>: view of the .mpp like MS Project (tree + Gantt, critical path, dependencies,\nbaseline). Ctrl + wheel = zoom · Shift + wheel = horizontal scroll · 📄 PDF for printing.</p>\n<h3>Phones & server</h3>\n<ul style="line-height:160%">\n<li><b>Board</b> (Raspberry Pi Zero 2 W / Luckfox Pico): one install command – see the README on GitHub. It stays on 24/7.</li>\n<li>Settings → <b>🔗 Connect to a server</b> → "🔍 Find automatically". Sync happens by itself every 30″.</li>\n<li>Without a board: <b>🖥 This computer is the server</b>.</li>\n<li><b>📱 Phones</b> → QR: download the app and scan the connection.</li>\n</ul>\n<h3>Reports</h3>\n<p><b>📄 PDF Report</b> · <b>📅 Weekly</b> · <b>📊 Excel</b> – with one click (reports are in Greek).</p>\n<h3>Progress formula</h3>\n<p>Overall progress = Σ(weight × progress) ÷ Σ(weight). SPI = actual ÷ planned (below 1 = delay).</p>\n<p>🔄 Updates come automatically from GitHub (Help → Check for updates).</p>\n<hr><p>{2}<br>{3}</p>\n'),
    ('Σφάλμα διαγράμματος:\n{0}', '', 'Chart error:\n{0}'),
    ('Τα δεδομένα είναι {0}.\n\nΑνοίξατε σε λειτουργία ΜΟΝΟ ΑΝΑΓΝΩΣΗΣ – η οθόνη ανανεώνεται αυτόματα με τις αλλαγές.', '', 'The data is {0}.\n\nYou opened in READ-ONLY mode – the screen refreshes automatically with the changes.'),
    ('Γίνεται και μόνο του (κάθε 20″, όταν γυρίζεις στο παράθυρο και σε κάθε αλλαγή):\nαποθήκευση · server/κινητά · αλλαγές από άλλο PC · καιρός · ημερολόγιο → εργασίες · χρονοδιάγραμμα', '', 'It also happens by itself (every 20″, when you return to the window and on every change):\nsave · server/phones · changes from another PC · weather · diary → tasks · schedule'),
    ('Αντίγραφο ολόκληρης της εργασίας (με ανάλυση & checklist) με νέο όνομα', '', 'Copy of the whole task (with breakdown & checklist) under a new name'),
    ('Σειρά εργασιών του θεμελίου (π.χ. Τοπογράφος → Εκσκαφή → Εξυγίανση…) με σύνδεση στη σειρά. Ή σύρετε μια εργασία με το ποντίκι μέσα στον πίνακα.', '', 'Task order of the foundation (e.g. Surveyor → Excavation → Soil improvement…) linked in sequence. Or drag a task with the mouse inside the table.'),
    ('Διάγραμμα Gantt δίπλα στις εργασίες: σύρετε μια μπάρα για νέα έναρξη, την άκρη της για νέα διάρκεια · Ctrl+ροδέλα: ζουμ', '', 'Gantt chart next to the tasks: drag a bar for a new start, its edge for a new duration · Ctrl+wheel: zoom'),
    ('Διπλό κλικ στο διαχωριστικό: αυτόματο πλάτος · δεξί κλικ: εμφάνιση/απόκρυψη στηλών', '', 'Double-click the divider: auto width · right-click: show/hide columns'),
    ('Συνολική\nπρόοδος', '', 'Overall\nprogress'),
    ('Κάθε κελί = μία εργασία ενός θεμελίου (% προόδου). Διπλό κλικ για επεξεργασία. 🟩 ολοκληρώθηκε · 🟧 σε εξέλιξη · ⬜ δεν ξεκίνησε', '', 'Each cell = one task of a foundation (% progress). Double-click to edit. 🟩 complete · 🟧 in progress · ⬜ not started'),
    ('Αντίγραφο της επιλεγμένης εγγραφής (ίδια εργασία, προσωπικό, μηχανήματα) – αλλάζετε ό,τι θέλετε και αποθηκεύετε (Ctrl+D)', '', 'Copy of the selected entry (same task, personnel, machinery) – change whatever you like and save (Ctrl+D)'),
    ('Δείχνει μέσα στο ημερολόγιο τις διακοπές («Δεν δουλέψαμε»), τις αργίες του χρονοδιαγράμματος και τα ρεπό (Κυριακές) – πάντα ενημερωμένα αυτόματα.\nΔεξί κλικ σε μια μέρα: δήλωση / αλλαγή / αφαίρεση διακοπής.', '', 'Shows stoppages ("We did not work"), schedule holidays and days off (Sundays) inside the diary – always updated automatically.\nRight-click on a day: declare / change / remove a stoppage.'),
    ('Αναδρομικά από την πρώτη ημέρα του έργου έως σήμερα – γίνεται και αυτόματα', '', 'Retroactively from the first day of the project until today – also done automatically'),
    ('🌦 Ο καιρός κατεβαίνει <b>αυτόματα</b> για όλη την περίοδο του έργου (και αναδρομικά). Τσεκάρετε «Διακοπή» για ημέρες που ΔΕΝ δουλέψατε – δεν μετράνε στις ημέρες εργασιών.', '', '🌦 The weather is downloaded <b>automatically</b> for the whole project period (retroactively too). Tick "Stoppage" for days you did NOT work – they do not count in the task days.'),
    ('Αυτές οι εργασίες εμφανίζονται στο μενού «➕ Προσθήκη εργασίας». Διπλό κλικ για αλλαγή (βαρύτητα, μονάδα, ποσότητα ανά θεμέλιο, διάρκεια, λίστα ελέγχου).', '', 'These tasks appear in the "➕ Add task" menu. Double-click to change (weight, unit, quantity per foundation, duration, checklist).'),
    ('📋 Πρότυπα σειράς εργασιών (ολόκληρη η σειρά ενός θεμελίου με συνδέσεις και 🧪 ελέγχους)', '', '📋 Task sequence templates (the whole sequence of a foundation with links and 🧪 checks)'),
    ('Σφάλμα αποθήκευσης:\n{0}', '', 'Save error:\n{0}'),
    ('Αποθηκεύτηκε αυτόματα {0} ({1} αλλαγές)\nΒάση του έργου: {2} ({3} KB)', '', 'Saved automatically {0} ({1} changes)\nProject database: {2} ({3} KB)'),
    ('✔ Αντίγραφο της βάσης:\n{0}\n\nΑνοίγει σε άλλον υπολογιστή από «Αρχείο → Βάση έργου → Άνοιγμα βάσης έργου». (Οι φωτογραφίες δεν περιλαμβάνονται.)', '', '✔ Database copy:\n{0}\n\nOpen it on another computer from "Import → 🗄 Project database". (Photos are not included.)'),
    ('Δεν διαβάζεται:\n{0}', '', 'Cannot be read:\n{0}'),
    ('Το έργο «{0}» υπάρχει ήδη.\n\nΝαι = αντικατάσταση με αυτό το αρχείο\nΌχι = να μπει ως νέο αντίγραφο', '', 'Project "{0}" already exists.\n\nYes = replace with this file\nNo = add as a new copy'),
    ('Δεν κατάλαβα την ημερομηνία «{0}».\nΓράψτε π.χ. 1/12, 01/12/2026 ή σήμερα.', '', 'I did not understand the date "{0}".\nWrite e.g. 1/12, 01/12/2026 or today.'),
    ('Εκκρεμούν σημεία της λίστας ελέγχου:\n\n• ', 'f', 'Checklist points are pending:\n\n• '),
    ("\n\nΝα κλείσει παρ' όλα αυτά;", 'f', '\n\nClose it anyway?'),
    ('Νέο όνομα για «{0}»\n(αλλάζει σε όλα τα θεμέλια που ανήκουν εδώ):', '', 'New name for "{0}"\n(changes in all foundations belonging here):'),
    ('Η εργασία έχει φάσεις: έναρξη, λήξη και πρόοδος βγαίνουν από τις φάσεις (διπλό κλικ σε κάθε φάση)', '', 'The task has phases: start, end and progress come from the phases (double-click each phase)'),
    ('Οι αλλαγές στην ανάλυση γίνονται από το πάνελ «🧩 Ανάλυση» δεξιά', '', 'Breakdown changes are made in the "🧩 Breakdown" panel on the right'),
    ('\nΜέτρηση: {0}', 'f', '\nMeasurement: {0}'),
    ('\nΌριο: {0}', 'f', '\nLimit: {0}'),
    ('\n(διπλό κλικ: αποτέλεσμα ελέγχου)', 'f', '\n(double-click: check result)'),
    ('Μετά από:\n', 'f', 'After:\n'),
    ('Με βάση την πρόοδο και τις συνδέσεις τελειώνει {0} εργάσιμες αργότερα από το πρόγραμμα ({1})', '', 'Based on progress and links it finishes {0} working days later than scheduled ({1})'),
    ('Εργασίες: {0}   ·   ✔ {1}   ·   ◐ {2}   ·   ○ {3}   ·   Σύνολο βαρύτητας: {4}{5}', '', 'Tasks: {0}   ·   ✔ {1}   ·   ◐ {2}   ·   ○ {3}   ·   Total weight: {4}{5}'),
    ('Χωρίς πρόγραμμα – ορίστε προγρ. ημερομηνίες για σύγκριση (καμπύλη S)', '', 'No schedule – set planned dates for comparison (S-curve)'),
    ('Δημιουργήθηκαν {0} θεμέλια.\n\nΝα προστεθούν τώρα εργασίες σε αυτά;', '', '{0} foundations created.\n\nAdd tasks to them now?'),
    ('Διαγραφή του «{0}» και των {1} εργασιών του;\nΔεν αναιρείται.', '', 'Delete "{0}" and its {1} tasks?\nThis cannot be undone.'),
    ('📋 Από πρότυπο σειράς (π.χ. θεμέλιο: τοπογράφος → … → σκυροδέτηση)…', '', '📋 From sequence template (e.g. foundation: surveyor → … → concreting)…'),
    ('Να σβηστούν έναρξη, λήξη και πρόοδος της εργασίας;\n(Οι εγγραφές ημερολογίου μένουν.)', '', 'Clear start, end and progress of the task?\n(Diary entries remain.)'),
    ('Αντίγραφο της «{0}» ({1}) με όλα τα στοιχεία της: ανάλυση, checklist, ποσότητες, βάρος, προγραμματισμό, εξαρτήσεις.', '', 'Copy of "{0}" ({1}) with all its data: breakdown, checklist, quantities, weight, scheduling, dependencies.'),
    ('Αφήστε την εργασία πάνω σε έναν ζυγό / θεμέλιο ή σε μια εργασία', '', 'Drop the task on a bay / foundation or on a task'),
    ('\nΘα διαγραφούν και {0} εγγραφές ημερολογίου.', 'f', '\n{0} diary entries will also be deleted.'),
    ('{0} ημέρες με προσωπικό  ·  {1} εργολάβοι  ·  {2} ανθρωποημέρες  ·  {3} ανθρωποώρες', '', '{0} days with personnel  ·  {1} subcontractors  ·  {2} man-days  ·  {3} man-hours'),
    ('{0} εγγραφές  ·  σύνολο ανθρωποημερών: {1}  ·  ανθρωποώρες: {2}  ·  {3}', '', '{0} entries  ·  total man-days: {1}  ·  man-hours: {2}  ·  {3}'),
    ('Η {0} είναι δηλωμένη ως διακοπή («{1}»).\n\nΔουλέψατε τελικά; Να αφαιρεθεί η διακοπή ώστε η μέρα να μετράει;', '', '{0} is declared as a stoppage ("{1}").\n\nDid you work after all? Remove the stoppage so the day counts?'),
    ('Δεν έχει οριστεί τοποθεσία για το έργο.\nΆνοιγμα «Στοιχεία έργου» τώρα;', '', 'No location has been set for the project.\nOpen "Project details" now?'),
    ('Αποτυχία λήψης καιρού (χρειάζεται internet):\n{0}', '', 'Weather download failed (internet needed):\n{0}'),
    ('Ο καιρός ενημερώθηκε για όλη την περίοδο του έργου.\n\nΝα προταθούν ημέρες διακοπής (βροχή / παγετός);', '', 'The weather was updated for the whole project period.\n\nSuggest stoppage days (rain / frost)?'),
    ('Δεν βρέθηκαν ημέρες με βροχή/παγετό πάνω από τα όρια του έργου.\n(Όρια: Στοιχεία έργου → «Πρόταση διακοπής»)', '', 'No days with rain/frost above the project limits were found.\n(Limits: Project details → "Stoppage suggestion")'),
    ('Να μηδενιστούν πρόοδος, ημερομηνίες, ημερολόγιο και φωτογραφίες στο αντίγραφο;', '', 'Reset progress, dates, diary and photos in the copy?'),
    ('Οριστική διαγραφή του έργου «{0}» με {1} εργασίες;\nΔεν αναιρείται.', '', 'Permanently delete project "{0}" with {1} tasks?\nThis cannot be undone.'),
    ('Το αρχείο είναι ανοιχτό σε άλλο πρόγραμμα. Κλείστε το και ξαναδοκιμάστε.', '', 'The file is open in another program. Close it and try again.'),
    ('Σφάλμα δημιουργίας PDF:\n{0}', '', 'PDF creation error:\n{0}'),
    ('Το νέο θέμα εφαρμόζεται πλήρως με επανεκκίνηση.\nΝα γίνει επανεκκίνηση τώρα;', '', 'The new theme is fully applied after a restart.\nRestart now?'),
    ('Το αρχείο είναι ανοιχτό στο Excel. Κλείστε το και ξαναδοκιμάστε.', '', 'The file is open in Excel. Close it and try again.'),
    ('Δεν βρέθηκε το αρχείο:\n{0}', '', 'File not found:\n{0}'),
    ('Δεν ήταν δυνατή η ανάγνωση του αρχείου:\n\n{0}\n\nΣυμβουλή: στο MS Project «Αρχείο → Αποθήκευση ως → XML» και ξαναδοκιμάστε με το .xml.', '', 'The file could not be read:\n\n{0}\n\nTip: in MS Project use "File → Save as → XML" and try again with the .xml.'),
    ('⚠ {0} εργασίες δεν υπάρχουν πια στο χρονοδιάγραμμα (δεν σβήστηκαν – δείτε τις)', '', '⚠ {0} tasks are no longer in the schedule (they were not deleted – check them)'),
    ('Τώρα πατάτε ▶ / ✔ στα πλακίδια όπως πάντα: η καμπύλη S, η καθυστέρηση και η εκτίμηση λήξης βγαίνουν αυτόματα από το χρονοδιάγραμμα.', '', 'Now press ▶ / ✔ on the tiles as always: the S-curve, the delay and the end estimate come automatically from the schedule.'),
    ('Να μπουν εξαρτήσεις με τη σειρά των γραμμών, ανά θεμέλιο;\n(Κάθε εργασία περιμένει την προηγούμενη του ίδιου θεμελίου)', '', 'Add dependencies in row order, per foundation?\n(Each task waits for the previous one of the same foundation)'),
    ('Ο φάκελος έχει ήδη δεδομένα SiteLeader – θα χρησιμοποιηθούν αυτά.', '', 'The folder already has SiteLeader data – that will be used.'),
    ('Ο νέος φάκελος είναι κενός.\nΝα αντιγραφούν εκεί τα τρέχοντα δεδομένα και οι φωτογραφίες;', '', 'The new folder is empty.\nCopy the current data and photos there?'),
    ('Αποτυχία αντιγραφής:\n{0}', '', 'Copy failed:\n{0}'),
    ('Διαγραφή του προτύπου «{0}»;\n(Δεν επηρεάζει τα έργα.)', '', 'Delete template "{0}"?\n(It does not affect the projects.)'),
    ('Δεν υπάρχουν πρότυπα – φτιάξτε ένα από τη «📚 Βιβλιοθήκη εργασιών».', '', 'There are no templates – create one from the "📚 Task library".'),
    ('📋 Δημιουργήθηκαν {0} εργασίες σε {1} θεμέλι{2} – συνδεδεμένες στη σειρά, με ημερομηνίες', '', '📋 {0} tasks created in {1} foundation(s) – linked in sequence, with dates'),
    ('Διαγραφή της «{0}» από το μενού;\n(Δεν επηρεάζει τα έργα.)', '', 'Delete "{0}" from the menu?\n(It does not affect the projects.)'),
    ('<h3>{0} v{1}</h3><p>Παρακολούθηση προόδου εργασιών εργοταξίου: θεμέλια, ποσότητες, ημερολόγιο, καμπύλη S, καιρός, φωτογραφίες, PDF & Excel.</p><p>{2}<br>{3}</p>', '', '<h3>{0} v{1}</h3><p>Site task progress tracking: foundations, quantities, diary, S-curve, weather, photos, PDF & Excel.</p><p>{2}<br>{3}</p>'),
    ('Δεν έχει περάσει ο έλεγχος:\n\n• ', 'f', 'The check has not passed:\n\n• '),
    ("\n\nΚανονικά η εργασία ξεκινά μόνο αφού περάσει.\nΝα ξεκινήσει παρ' όλα αυτά;", 'f', '\n\nNormally the task starts only after it passes.\nStart it anyway?'),
    ('Πρώτα πρέπει να τελειώσουν:\n\n• ', 'f', 'These must finish first:\n\n• '),
    ("\n\nΝα ξεκινήσει παρ' όλα αυτά;", 'f', '\n\nStart it anyway?'),
    ('Η «{0}» έχει {1} ανοιχτές υπο-εργασίες.\n\nΝα κλείσουν όλες μαζί με την εργασία;', '', '"{0}" has {1} open sub-tasks.\n\nClose them all together with the task?'),
    ('Κάποιες εργασίες περιμένουν άλλες να τελειώσουν:\n\n• ', 'f', 'Some tasks are waiting for others to finish:\n\n• '),
    ("\n\nΝα ξεκινήσουν παρ' όλα αυτά;", 'f', '\n\nStart them anyway?'),
    ('Το GitHub δεν απαντά (internet;)\n{0}', '', 'GitHub does not respond (internet?)\n{0}'),
    ('Νέα έκδοση {0} v{1} (τώρα v{2}).\n\n{3}\n\nΕνημέρωση τώρα; Η εφαρμογή θα ξανανοίξει μόνη της – τα δεδομένα σας μένουν ως έχουν.', '', 'New version {0} v{1} (now v{2}).\n\n{3}\n\nUpdate now? The app will reopen by itself – your data stays as it is.'),
    ('Η λήψη απέτυχε – τίποτα δεν άλλαξε.\n{0}', '', 'The download failed – nothing changed.\n{0}'),
    ('Δεν ξεκίνησε ο server στη θύρα {0}:\n{1}', '', 'The server did not start on port {0}:\n{1}'),
    ('Για να συνδεθούν κινητά χρειάζεται server:\n\n• μια πλακέτα Raspberry Pi / Luckfox (ανοιχτή 24/7), ή\n• αυτός ο υπολογιστής (όσο είναι ανοιχτός).\n\nΆνοιγμα ρυθμίσεων τώρα;', '', 'Phones need a server to connect:\n\n• a Raspberry Pi / Luckfox board (on 24/7), or\n• this computer (while it is on).\n\nOpen settings now?'),
]


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(logo_pixmap(256)))
    cfg = load_config()
    if LANG != "el":
        try:
            from PyQt6.QtCore import QTranslator, QLibraryInfo, QLocale
            _qt = QTranslator(app)
            if _qt.load("qtbase_" + LANG, QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
                app.installTranslator(_qt)
            app._qt_tr = _qt
            QLocale.setDefault(QLocale({"en": "en_GB", "ro": "ro_RO", "de": "de_DE", "fr": "fr_FR",
                                        "es": "es_ES", "it": "it_IT"}.get(LANG, "en_GB")))
        except Exception:
            pass
    sp = None
    if cfg.get("splash", True) and not any(a in sys.argv for a in ("--no-splash",)):
        sp = Splash("✔ Η εγκατάσταση ολοκληρώθηκε – καλή δουλειά!" if "--after-install" in sys.argv else "")
        sp.show()
        sp.step(0.12, "Φόρτωση ρυθμίσεων και θέματος…")
    apply_theme(app, cfg.get("theme", "auto"))
    app.setFont(QFont("Segoe UI", int(cfg.get("font_pt", 10))))
    app._uifix = UiFix(app)
    app.installEventFilter(app._uifix)
    if sp:
        sp.step(0.35, "Άνοιγμα έργων και βάσεων δεδομένων…")
    w = MainWindow()
    if sp:
        sp.step(0.8, "Προετοιμασία πινάκων, Gantt και αναφορών…")
        sp.finish(w)
    else:
        w.show()
    QTimer.singleShot(0, w.fit_layout)
    code = app.exec()
    if not w.readonly:
        remove_lock(w.store.dir, w.me)
    sys.exit(code)


if __name__ == "__main__":
    main()
