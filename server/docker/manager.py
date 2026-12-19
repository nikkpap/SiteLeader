#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════
#  🗄 SiteLeader Manager – service + web GUI for the SiteLeader server on a NAS (Docker)
#  • Auto-update from GitHub: new image (ghcr.io) and/or new app version (.pyw),
#    only within the allowed hours, with a check that the server came back up (rollback if not).
#  • GUI: status, update, restart, stop/start, backup, logs, history, settings.
#  • Login with the SiteLeader Admin password/PIN (or the server control password).
#  Only Python stdlib · talks to Docker over /var/run/docker.sock.
#  Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM
# ═══════════════════════════════════════════════════════════════════════════
import datetime as dt
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "1.1.1"
SOCK = os.environ.get("DOCKER_SOCK", "/var/run/docker.sock")
DATA = os.environ.get("SITELEADER_DATA", "/data")
SERVER = os.environ.get("SERVER_CONTAINER", "siteleader")
ME = os.environ.get("MANAGER_NAME", "siteleader-manager")
IMAGE = os.environ.get("SITELEADER_IMAGE", "ghcr.io/nikkpap/siteleader-server:latest")
SL_PORT = int(os.environ.get("SITELEADER_PORT", "8766"))
PORT = int(os.environ.get("MANAGER_PORT", "8767"))
BIND = os.environ.get("MANAGER_BIND", "127.0.0.1")
FRAME_ANC = os.environ.get("MANAGER_FRAME_ANCESTORS", "*")
REPO = "nikkpap/SiteLeader"
CFG_F = os.path.join(DATA, "manager.json")
LOG_F = os.path.join(DATA, "manager.log")
DEFAULT_CFG = {"auto": True, "every_h": 3, "win_from": 2, "win_to": 6, "bad": [], "keys": []}
LOCK = threading.RLock()
STATE = {"busy": "", "last_check": 0, "check": {}, "progress": ""}
_LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # 127.0.0.1 → ποτέ μέσω proxy


def now_s():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = f"{now_s()} {msg}"
    print(line, flush=True)
    try:
        with open(LOG_F, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        if os.path.getsize(LOG_F) > 512 * 1024:          # keep it small
            with open(LOG_F, encoding="utf-8") as f:
                keep = f.readlines()[-1500:]
            with open(LOG_F, "w", encoding="utf-8") as f:
                f.writelines(keep)
    except OSError:
        pass


def cfg_load():
    try:
        with open(CFG_F, encoding="utf-8") as f:
            c = json.load(f)
    except Exception:
        c = {}
    return {**DEFAULT_CFG, **c}


def cfg_save(c):
    tmp = CFG_F + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CFG_F)


def vtuple(v):
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("v").split(".")[:3])
    except Exception:
        return (0,)


# ── Docker Engine API (unix socket) ──
class _UConn(http.client.HTTPConnection):
    def __init__(self, timeout=60):
        super().__init__("localhost", timeout=timeout)

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(SOCK)
        self.sock = s


def dk(method, path, body=None, timeout=60, raw=False, ok=(200, 201, 204, 304)):
    c = _UConn(timeout)
    try:
        c.request(method, path, body=None if body is None else json.dumps(body),
                  headers={"Content-Type": "application/json", "Host": "docker"})
        r = c.getresponse()
        data = r.read()
        if r.status not in ok:
            try:
                msg = json.loads(data).get("message", "")
            except Exception:
                msg = data[:200].decode("utf-8", "replace")
            raise RuntimeError(f"Docker {r.status}: {msg}")
        if raw:
            return data
        return json.loads(data) if data.strip() else {}
    finally:
        c.close()


def q(s):
    return urllib.parse.quote(s, safe="")


def container(name):
    try:
        return dk("GET", f"/containers/{q(name)}/json")
    except RuntimeError as ex:
        if "404" in str(ex):
            return None
        raise


def image_info(ref):
    try:
        return dk("GET", f"/images/{q(ref)}/json")
    except RuntimeError:
        return None


def demux(data):
    """Logs without TTY come framed (8-byte header) → plain text."""
    out, i = [], 0
    while i + 8 <= len(data) and data[i] in (0, 1, 2) and data[i + 1:i + 4] == b"\0\0\0":
        n = int.from_bytes(data[i + 4:i + 8], "big")
        out.append(data[i + 8:i + 8 + n])
        i += 8 + n
    if i == 0:
        return data.decode("utf-8", "replace")
    return b"".join(out).decode("utf-8", "replace")


def logs(name, tail=300):
    return demux(dk("GET", f"/containers/{q(name)}/logs?stdout=1&stderr=1&timestamps=0&tail={int(tail)}", raw=True))


def exec_run(name, cmd, timeout=900):
    e = dk("POST", f"/containers/{q(name)}/exec", {"Cmd": cmd, "AttachStdout": True, "AttachStderr": True, "Tty": True})
    out = dk("POST", f"/exec/{e['Id']}/start", {"Detach": False, "Tty": True}, timeout=timeout, raw=True)
    return out.decode("utf-8", "replace")


def pull(ref=IMAGE):
    name, _, tag = ref.rpartition(":")
    if "/" in tag or not name:
        name, tag = ref, "latest"
    STATE["progress"] = "⬇ Λήψη νέου image…"
    raw = dk("POST", f"/images/create?fromImage={q(name)}&tag={q(tag)}", timeout=1800, raw=True)
    for ln in raw.decode("utf-8", "replace").splitlines():
        try:
            j = json.loads(ln)
        except Exception:
            continue
        if j.get("error"):
            raise RuntimeError("pull: " + j["error"])
    return image_info(ref)


def _strip_image_defaults(cfg, old_img):
    """Ό,τι ήρθε από το ΠΑΛΙΟ image (Cmd, Env, Labels…) δεν περνά στο νέο – παίρνει τις τιμές του νέου image."""
    ic = (old_img or {}).get("Config") or {}
    for k in ("Cmd", "Entrypoint", "WorkingDir", "User", "Healthcheck", "StopSignal"):
        if k in cfg and cfg.get(k) == ic.get(k):
            cfg.pop(k, None)
    if cfg.get("Env") and ic.get("Env"):
        cfg["Env"] = [e for e in cfg["Env"] if e not in ic["Env"]]
    if cfg.get("Labels") and ic.get("Labels"):
        cfg["Labels"] = {k: v for k, v in cfg["Labels"].items() if ic["Labels"].get(k) != v}
    for k in ("ExposedPorts", "Volumes"):
        if cfg.get(k) and ic.get(k):
            cfg[k] = {x: v for x, v in cfg[k].items() if x not in ic[k]} or None
            if cfg[k] is None:
                cfg.pop(k)


def recreate(name, wait_ok=None, timeout=120):
    """Ξαναφτιάχνει το container με το νέο image και ίδιες ρυθμίσεις. Αν δεν σηκωθεί → επιστροφή στο παλιό."""
    info = container(name)
    if not info:
        raise RuntimeError(f"Δεν βρέθηκε το container «{name}»")
    cfg = dict(info["Config"])
    hc = info["HostConfig"]
    _strip_image_defaults(cfg, image_info(info["Image"]))
    cfg["Image"] = IMAGE if cfg.get("Image", "").startswith(IMAGE.rsplit(":", 1)[0]) else cfg.get("Image")
    nm = hc.get("NetworkMode") or ""
    if nm == "host" or nm.startswith("container:"):
        cfg.pop("Hostname", None)
        cfg.pop("Domainname", None)
        cfg.pop("MacAddress", None)
    nets = (info.get("NetworkSettings") or {}).get("Networks") or {}
    first, rest = None, []
    if nm not in ("host", "none") and not nm.startswith("container:"):
        for n_, v in nets.items():
            ep = {"IPAMConfig": v.get("IPAMConfig"), "Aliases": [a for a in (v.get("Aliases") or []) if a != info["Id"][:12]]}
            if first is None:
                first = (n_, ep)
            else:
                rest.append((n_, ep))
    body = dict(cfg, HostConfig=hc)
    if first:
        body["NetworkingConfig"] = {"EndpointsConfig": {first[0]: first[1]}}
    old = f"{name}-old-{int(time.time())}"
    STATE["progress"] = f"↻ Νέο container «{name}»…"
    dk("POST", f"/containers/{q(name)}/stop?t=25", timeout=60)
    dk("POST", f"/containers/{q(name)}/rename?name={q(old)}")
    try:
        new = dk("POST", f"/containers/create?name={q(name)}", body)
        for n_, ep in rest:
            dk("POST", f"/networks/{q(n_)}/connect", {"Container": new["Id"], "EndpointConfig": ep})
        dk("POST", f"/containers/{new['Id']}/start")
        if wait_ok and not wait_ok(timeout):
            raise RuntimeError("ο server δεν απάντησε μετά την ενημέρωση")
    except Exception as ex:
        log(f"✖ {name}: {ex} → επιστροφή στο προηγούμενο")
        try:
            dk("DELETE", f"/containers/{q(name)}?force=1")
        except Exception:
            pass
        dk("POST", f"/containers/{q(old)}/rename?name={q(name)}")
        dk("POST", f"/containers/{q(name)}/start")
        raise
    try:
        dk("DELETE", f"/containers/{q(old)}?force=1")
    except Exception as ex:
        log(f"⚠ δεν σβήστηκε το {old}: {ex}")


# ── SiteLeader server ──
def sl_status(timeout=4):
    try:
        with _LOCAL.open(f"http://127.0.0.1:{SL_PORT}/api/status", timeout=timeout) as r:
            j = json.loads(r.read().decode("utf-8"))
        return j if j.get("app") == "SiteLeader" else None
    except Exception:
        return None


def wait_server(timeout=120):
    end = time.time() + timeout
    time.sleep(5)
    while time.time() < end:
        if sl_status(3):
            return True
        time.sleep(3)
    return False


def github_latest():
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": f"SiteLeader-Manager/{VERSION}"})
    with urllib.request.urlopen(req, timeout=25) as r:
        j = json.loads(r.read().decode("utf-8"))
    return (j.get("tag_name") or "").lstrip("v"), (j.get("body") or "")[:3000], j.get("published_at", "")


def remote_digest():
    """Digest του :latest στο ghcr.io (χωρίς λήψη)."""
    repo = IMAGE.split("/", 1)[1].rsplit(":", 1)[0]
    tag = IMAGE.rsplit(":", 1)[1] if ":" in IMAGE.split("/")[-1] else "latest"
    with urllib.request.urlopen(f"https://ghcr.io/token?scope=repository:{repo}:pull", timeout=20) as r:
        tok = json.loads(r.read().decode("utf-8"))["token"]
    req = urllib.request.Request(f"https://ghcr.io/v2/{repo}/manifests/{tag}", method="HEAD", headers={
        "Authorization": f"Bearer {tok}",
        "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, "
                  "application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.headers.get("Docker-Content-Digest", "")


def local_digests(image_id):
    i = image_info(image_id) or {}
    return [d.split("@", 1)[1] for d in i.get("RepoDigests") or [] if "@" in d]


def check(force=False):
    """Τι υπάρχει νεότερο; → dict"""
    if not force and time.time() - STATE["last_check"] < 300 and STATE["check"]:
        return STATE["check"]
    r = {"time": now_s(), "errors": []}
    st = sl_status()
    r["running"] = (st or {}).get("version", "")
    try:
        r["latest"], r["notes"], r["published"] = github_latest()
    except Exception as ex:
        r["latest"] = ""
        r["errors"].append(f"GitHub: {ex}")
    r["app_update"] = bool(r["running"] and r["latest"] and vtuple(r["latest"]) > vtuple(r["running"]))
    try:
        info = container(SERVER)
        rd = remote_digest()
        r["image_update"] = bool(info and rd and rd not in local_digests(info["Image"]))
        r["remote_digest"] = rd[:19]
    except Exception as ex:
        r["image_update"] = False
        r["errors"].append(f"ghcr.io: {ex}")
    c = cfg_load()
    r["blocked"] = r.get("latest", "") in c.get("bad", [])
    STATE.update(check=r, last_check=time.time())
    return r


def in_window(c):
    h = dt.datetime.now().hour
    a, b = int(c.get("win_from", 2)), int(c.get("win_to", 6))
    if a == b:
        return True                               # χωρίς περιορισμό ώρας
    return a <= h < b if a < b else (h >= a or h < b)


def do_update(who="auto", force=False):
    """Ενημέρωση: νέο image (αν υπάρχει) → αλλιώς νέα έκδοση εφαρμογής → μετά και ο manager."""
    if not LOCK.acquire(blocking=False):
        return {"ok": False, "msg": "Τρέχει ήδη άλλη εργασία"}
    STATE["busy"] = "update"
    try:
        r = check(True)
        before = r.get("running", "")
        done = []
        if r.get("image_update") or force:
            log(f"⬇ [{who}] Νέο image για τον server…")
            img = pull()
            info = container(SERVER)
            if info and img and info["Image"] != img["Id"]:
                recreate(SERVER, wait_server)
                done.append("image")
        st = sl_status()
        cur = (st or {}).get("version", before)
        if r.get("latest") and vtuple(r["latest"]) > vtuple(cur):
            if r["latest"] in cfg_load().get("bad", []) and not force:
                log(f"⏭ v{r['latest']} είχε αποτύχει παλιότερα – παραλείπεται (μόνο χειροκίνητα)")
            else:
                STATE["progress"] = f"⬇ SiteLeader v{r['latest']}…"
                log(f"⬇ [{who}] SiteLeader v{cur} → v{r['latest']}")
                out = exec_run(SERVER, ["/usr/local/sbin/siteleader-update", "--force"])
                log("   " + " | ".join(x.strip() for x in out.splitlines() if x.strip())[-400:])
                time.sleep(4)
                if not wait_server(150):
                    log(f"✖ Ο server δεν άνοιξε με v{r['latest']} → επιστροφή στην προηγούμενη")
                    rollback_app(r["latest"])
                    return {"ok": False, "msg": f"Η v{r['latest']} δεν άνοιξε – έγινε επιστροφή στην v{cur}"}
                done.append("app")
        new = (sl_status() or {}).get("version", "")
        msg = (f"✔ Ενημερώθηκε: v{before} → v{new}" if done else f"✔ Όλα ενημερωμένα (v{new or before})")
        log(f"{msg} [{who}]")
        STATE["last_check"] = 0
        self_update_if_needed()
        return {"ok": True, "msg": msg, "done": done}
    except Exception as ex:
        log(f"✖ Ενημέρωση [{who}]: {ex}")
        return {"ok": False, "msg": f"✖ {ex}"}
    finally:
        STATE["busy"] = STATE["progress"] = ""
        LOCK.release()


def rollback_app(bad):
    c = cfg_load()
    c["bad"] = sorted(set(c.get("bad", [])) | {bad})[-10:]
    cfg_save(c)
    app = os.path.join(DATA, "app")
    try:
        cur, prev = os.path.join(app, "SiteLeader.py"), os.path.join(app, "SiteLeader.prev.py")
        if os.path.exists(cur):
            os.replace(cur, os.path.join(app, f"SiteLeader.bad-{bad}.py"))
        if os.path.exists(prev):
            shutil.copy2(prev, cur)
        dk("POST", f"/containers/{q(SERVER)}/restart?t=10", timeout=60)
        wait_server(120)
    except Exception as ex:
        log(f"✖ επιστροφή: {ex}")


def self_update_if_needed():
    """Ο ίδιος ο manager: αν το image του είναι παλιό, ένα βοηθητικό container τον ξαναφτιάχνει."""
    try:
        me, img = container(ME), image_info(IMAGE)
        if not me or not img or me["Image"] == img["Id"]:
            return
        log("↻ Ενημέρωση και του manager…")
        h = dk("POST", f"/containers/create?name={q(ME + '-updater-' + str(int(time.time())))}", {
            "Image": IMAGE, "Cmd": ["manager-selfupdate"],
            "Env": [f"MANAGER_NAME={ME}", f"SITELEADER_IMAGE={IMAGE}"],
            "HostConfig": {"AutoRemove": True, "Binds": [f"{SOCK}:{SOCK}"], "NetworkMode": "host"}})
        dk("POST", f"/containers/{h['Id']}/start")
    except Exception as ex:
        log(f"⚠ manager self-update: {ex}")


def backup_now():
    os.makedirs(os.path.join(DATA, "backups"), exist_ok=True)
    fn = os.path.join(DATA, "backups", f"siteleader-nas-{dt.datetime.now():%Y%m%d-%H%M%S}.zip")
    skip_dirs = {"backups", "bin", "cache", "app", "import", "__pycache__"}
    skip_files = {"rclone.conf", "manager.json"}
    n = 0
    with zipfile.ZipFile(fn + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for root, dirs, files in os.walk(DATA):
            rel = os.path.relpath(root, DATA)
            if rel == ".":
                dirs[:] = [d for d in dirs if d not in skip_dirs]
            for f in files:
                if rel == "." and (f in skip_files or f.endswith((".part", ".tmp", ".log"))):
                    continue
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, DATA).replace("\\", "/"))
                n += 1
    os.replace(fn + ".part", fn)
    log(f"💾 Backup: {os.path.basename(fn)} ({n} αρχεία)")
    return fn


def backups():
    d = os.path.join(DATA, "backups")
    out = []
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.endswith(".zip"):
                p = os.path.join(d, f)
                out.append({"name": f, "size": os.path.getsize(p), "time": int(os.path.getmtime(p))})
    return sorted(out, key=lambda x: -x["time"])[:40]


_DU = {"t": 0, "v": 0}


def data_size():
    if time.time() - _DU["t"] > 600:
        tot = 0
        for root, _d, files in os.walk(DATA):
            for f in files:
                try:
                    tot += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        _DU.update(t=time.time(), v=tot)
    return _DU["v"]


def status():
    info = container(SERVER)
    st = sl_status()
    s = {"manager": VERSION, "server": None, "app": st, "busy": STATE["busy"], "progress": STATE["progress"],
         "check": STATE["check"], "cfg": {k: v for k, v in cfg_load().items() if k != "keys"}}
    if info:
        stt = info.get("State") or {}
        s["server"] = {"state": stt.get("Status"), "health": (stt.get("Health") or {}).get("Status", ""),
                       "started": stt.get("StartedAt", "")[:19].replace("T", " "), "restarts": info.get("RestartCount", 0),
                       "image": info["Image"][7:19], "created": info.get("Created", "")[:19].replace("T", " ")}
    du = shutil.disk_usage(DATA)
    s["disk"] = {"free": du.free, "total": du.total, "data": data_size()}
    return s


# ── 🔐 είσοδος: ίδιος κωδικός με τον Admin του SiteLeader ──
SESS = {}
FAILS = {}


def _h(key, salt):
    return hashlib.pbkdf2_hmac("sha256", key.encode(), salt.encode(), 60000).hex()


def check_key(key, ip):
    n, until = FAILS.get(ip, (0, 0))
    if until > time.time():
        return False, f"Πολλά λάθη – δοκίμασε σε {int(until - time.time()) // 60 + 1}΄"
    ok = False
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{SL_PORT}/api/admin/login", method="POST",
                                     data=json.dumps({"key": key}).encode(), headers={"Content-Type": "application/json",
                                                                                     "X-Device": urllib.parse.quote("🗄 NAS Manager")})
        with _LOCAL.open(req, timeout=10) as r:
            ok = bool(json.loads(r.read().decode("utf-8")).get("ok"))
        if ok:                                    # θυμάται το αποτύπωμα → είσοδος και όταν ο server είναι κάτω
            c = cfg_load()
            salt = secrets.token_hex(8)
            keys = [k for k in c.get("keys", []) if _h(key, k["s"]) != k["h"]][-4:]
            c["keys"] = keys + [{"s": salt, "h": _h(key, salt)}]
            cfg_save(c)
    except Exception:
        ok = any(hmac.compare_digest(_h(key, k["s"]), k["h"]) for k in cfg_load().get("keys", []))
    if not ok:
        n += 1
        FAILS[ip] = (n, time.time() + 600 if n >= 5 else 0)
        return False, "Λάθος κωδικός (ο κωδικός / PIN του Admin του SiteLeader)"
    FAILS.pop(ip, None)
    return True, ""


def new_session():
    t = secrets.token_urlsafe(32)
    now = time.time()
    for k in [k for k, v in SESS.items() if v < now]:
        SESS.pop(k)
    SESS[t] = now + 12 * 3600
    return t


# ── 🔄 service: έλεγχος κάθε Ν ώρες, ενημέρωση μόνο μέσα στις επιτρεπτές ώρες ──
def daemon():
    time.sleep(60)
    last = 0
    while True:
        try:
            c = cfg_load()
            if time.time() - last > max(1, float(c.get("every_h", 3))) * 3600:
                last = time.time()
                r = check(True)
                if r.get("app_update") or r.get("image_update"):
                    log(f"🔔 Υπάρχει ενημέρωση (εφαρμογή: {r.get('app_update')}, image: {r.get('image_update')})")
            r = STATE["check"]
            if c.get("auto") and (r.get("app_update") or r.get("image_update")) and not r.get("blocked") and in_window(c):
                do_update("auto")
        except Exception as ex:
            log(f"⚠ service: {ex}")
        time.sleep(300)


PAGE = r"""<!doctype html><html lang="el"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#14213d">
<link rel="manifest" href="manifest.json"><link rel="icon" href="icon.svg"><title>SiteLeader NAS Manager</title>
<style>
:root{--bg:#eef1f6;--side:#14213d;--card:#fff;--tx:#1b2333;--mu:#6b778c;--ac:#2563eb;--ok:#16a34a;--wa:#d97706;--er:#dc2626;--bd:#e2e8f0;--hov:#1f2f55}
@media(prefers-color-scheme:dark){:root{--bg:#0e1420;--card:#172033;--tx:#e6ebf3;--mu:#93a1b8;--bd:#26324a}}
*{box-sizing:border-box}html,body{height:100%}body{margin:0;font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tx)}
#shell{display:flex;height:100%}
nav{width:210px;flex:none;background:var(--side);color:#cfd8ea;display:flex;flex-direction:column}
nav .brand{display:flex;gap:10px;align-items:center;padding:14px 14px 10px;color:#fff;font-weight:700;font-size:15px}
nav .brand img{width:30px;height:30px}nav a{display:flex;gap:10px;align-items:center;padding:10px 16px;color:#cfd8ea;text-decoration:none;cursor:pointer;border-left:3px solid transparent}
nav a:hover{background:var(--hov)}nav a.on{background:var(--hov);color:#fff;border-left-color:#60a5fa;font-weight:600}
nav .grow{flex:1}nav .foot{font-size:11px;padding:12px 14px;color:#8fa0bf}
main{flex:1;min-width:0;overflow:auto;padding:18px}
.top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px}.top h1{font-size:20px;margin:0;flex:1}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
.c{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:16px;min-width:0}.c h2{font-size:15px;margin:0 0 10px}
.tiles{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin-bottom:14px}
.tile{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:14px}.tile b{display:block;font-size:20px;margin-top:4px}
.tile small{color:var(--mu)}
.row{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px dashed var(--bd)}.row span:first-child{color:var(--mu)}
.row span:last-child{text-align:right;overflow-wrap:anywhere}
button{font:inherit;border:0;border-radius:8px;padding:9px 14px;background:var(--ac);color:#fff;cursor:pointer;margin:4px 6px 0 0}
button.g{background:var(--ok)}button.o{background:var(--wa)}button.r{background:var(--er)}button.s{background:transparent;color:var(--ac);border:1px solid var(--ac)}
button:disabled{opacity:.45;cursor:default}
pre{background:#0b1220;color:#cfe3ff;border-radius:10px;padding:12px;margin:0;height:calc(100vh - 170px);min-height:240px;overflow:auto;font-size:12px;white-space:pre-wrap;word-break:break-word}
.pill{display:inline-block;padding:3px 10px;border-radius:99px;font-weight:600;font-size:12px}
.ok{background:#dcfce7;color:#166534}.wa{background:#fef3c7;color:#92400e}.er{background:#fee2e2;color:#991b1b}
input,select{font:inherit;padding:7px;border-radius:8px;border:1px solid var(--bd);background:var(--card);color:var(--tx);max-width:100%}
.bar{height:8px;background:var(--bd);border-radius:9px;overflow:hidden;margin:6px 0}.bar>i{display:block;height:100%;background:var(--ac)}
table{width:100%;border-collapse:collapse}td,th{padding:8px 6px;border-bottom:1px solid var(--bd);text-align:left}th{color:var(--mu);font-weight:600;font-size:13px}
small{color:var(--mu)}.notes{white-space:pre-wrap;max-height:300px;overflow:auto;font-size:13px;background:var(--bg);border-radius:8px;padding:10px}
#login{max-width:380px;margin:12vh auto}#login input{width:100%;margin:8px 0}
#toast{position:fixed;right:18px;bottom:18px;background:#14213d;color:#fff;padding:10px 16px;border-radius:10px;display:none;max-width:92vw;z-index:9;box-shadow:0 6px 20px #0004}
.page{display:none}.page.on{display:block}
@media(max-width:700px){#shell{flex-direction:column}nav{width:auto;flex-direction:row;overflow-x:auto}nav .brand,nav .foot,nav .grow{display:none}
nav a{border-left:0;border-bottom:3px solid transparent;white-space:nowrap;padding:10px 12px}nav a.on{border-bottom-color:#60a5fa}pre{height:60vh}}
</style></head><body>
<div id="login" class="c" style="display:none"><h2>🔐 SiteLeader NAS Manager</h2><small>Ο κωδικός / PIN του <b>Admin</b> του SiteLeader.</small>
<input id="key" type="password" placeholder="Κωδικός" autocomplete="current-password" onkeydown="if(event.key=='Enter')login()">
<button onclick="login()" style="width:100%">Είσοδος</button><p id="lerr" style="color:var(--er)"></p></div>
<div id="shell" style="display:none">
<nav><div class="brand"><img src="icon.svg" alt="">SiteLeader NAS</div>
<a data-p="ov" class="on">📊 Επισκόπηση</a><a data-p="up">🔄 Ενημερώσεις</a><a data-p="ct">🐳 Server</a>
<a data-p="bk">💾 Backups</a><a data-p="lg">📜 Μηνύματα</a><a data-p="hi">🗒 Ιστορικό</a><a data-p="se">⚙ Ρυθμίσεις</a>
<div class="grow"></div><a onclick="logout()">🚪 Έξοδος</a><div class="foot" id="foot">Nikolaos K. Paridis (aka nikkpap)<br>ALU DEV TEAM</div></nav>
<main>
<div class="top"><h1 id="ttl">📊 Επισκόπηση</h1><span id="hb" class="pill"></span></div>
<section class="page on" id="p-ov"><div class="tiles" id="tiles"></div><div class="grid"><div class="c"><h2>🏗 SiteLeader</h2><div id="st"></div></div>
<div class="c"><h2>💽 Δίσκος</h2><div id="dk"></div></div><div class="c"><h2>⚡ Γρήγορα</h2>
<button class="g" onclick="act('update','Να γίνει ενημέρωση τώρα; Ο server θα κλείσει για ~1 λεπτό.')">⬆ Ενημέρωση τώρα</button>
<button onclick="act('restart','Επανεκκίνηση του server;')">↻ Επανεκκίνηση</button><button class="s" onclick="act('backup')">💾 Backup τώρα</button>
<p id="prog"></p></div></div></section>
<section class="page" id="p-up"><div class="grid"><div class="c"><h2>🔄 Κατάσταση ενημερώσεων</h2><div id="up"></div>
<button class="g" onclick="act('update','Να γίνει ενημέρωση τώρα; Ο server θα κλείσει για ~1 λεπτό.')">⬆ Ενημέρωση τώρα</button>
<button class="s" onclick="act('check')">🔍 Έλεγχος τώρα</button><p id="prog2"></p></div>
<div class="c"><h2>📝 Τι νέο έχει η τελευταία έκδοση</h2><div class="notes" id="notes">—</div></div></div></section>
<section class="page" id="p-ct"><div class="grid"><div class="c"><h2>🐳 Container «siteleader»</h2><div id="ct"></div>
<button onclick="act('restart','Επανεκκίνηση του server; Οι συσκευές ξανασυνδέονται μόνες τους.')">↻ Επανεκκίνηση</button>
<button class="o" onclick="act('stop','Να σταματήσει ο server; Κανείς δεν θα μπορεί να συγχρονίσει.')">■ Διακοπή</button>
<button class="g" onclick="act('start')">▶ Εκκίνηση</button></div>
<div class="c"><h2>🌐 Σύνδεση</h2><div id="urls"></div></div></div></section>
<section class="page" id="p-bk"><div class="c"><h2>💾 Backups στο NAS <button class="s" onclick="act('backup')">+ Backup τώρα</button></h2>
<small>Φάκελος: docker/siteleader/data/backups · Το «☁ Cloud» ανεβάζει επιπλέον backups στο OneDrive/Drive.</small><div id="bk"></div></div></section>
<section class="page" id="p-lg"><div class="c"><h2>📜 Μηνύματα server <label style="font-weight:400;font-size:13px"><input type="checkbox" id="live" checked> ζωντανά</label>
<button class="s" onclick="loadLogs()">↻</button></h2><pre id="lg">…</pre></div></section>
<section class="page" id="p-hi"><div class="c"><h2>🗒 Ιστορικό manager (ενημερώσεις, ενέργειες, είσοδοι)</h2><pre id="hist">…</pre></div></section>
<section class="page" id="p-se"><div class="grid"><div class="c"><h2>🕒 Αυτόματη ενημέρωση</h2>
<label><input type="checkbox" id="cAuto"> Ενεργή (service στο NAS)</label><br><br>
Έλεγχος κάθε <select id="cEvery"><option>1</option><option>3</option><option>6</option><option>12</option><option>24</option></select> ώρες<br><br>
Ενημέρωση μόνο μεταξύ <select id="cFrom"></select> και <select id="cTo"></select><br><small>Ίδιες ώρες = οποιαδήποτε ώρα. Προτείνεται νύχτα, για να μην κλείνει την ώρα της δουλειάς.</small><br>
<button class="g" onclick="saveCfg()">✔ Αποθήκευση</button></div>
<div class="c"><h2>ℹ Πληροφορίες</h2><div id="info"></div></div></div></section>
</main></div><div id="toast"></div>
<script>
let T=localStorage.getItem('slm')||'',S=null,page='ov';const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmtB=b=>{const K=1024;return b>=K**4?(b/K**4).toFixed(2)+' TB':b>=K**3?(b/K**3).toFixed(1)+' GB':b>=K**2?(b/K**2).toFixed(1)+' MB':(b/K).toFixed(0)+' KB'};   // όπως το DSM
const row=(a,b)=>`<div class="row"><span>${a}</span><span>${b}</span></div>`;
function toast(m){const t=$('toast');t.textContent=m;t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',6000)}
async function api(p,o={}){o.headers=Object.assign({'X-Token':T,'Content-Type':'application/json'},o.headers||{});
 const r=await fetch('api/'+p,o);if(r.status==401){show(false);throw new Error('auth')}return r}
function show(ok){$('login').style.display=ok?'none':'block';$('shell').style.display=ok?'flex':'none';if(!ok)$('key').focus()}
async function login(){$('lerr').textContent='…';const r=await fetch('api/login',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({key:$('key').value})});const j=await r.json();if(j.ok){T=j.token;localStorage.setItem('slm',T);$('key').value='';
 $('lerr').textContent='';show(true);load()}else $('lerr').textContent=j.msg||'Λάθος'}
function logout(){localStorage.removeItem('slm');T='';show(false)}
document.querySelectorAll('nav a[data-p]').forEach(a=>a.onclick=()=>go(a.dataset.p));
function go(p){page=p;document.querySelectorAll('nav a[data-p]').forEach(a=>a.classList.toggle('on',a.dataset.p==p));
 document.querySelectorAll('.page').forEach(s=>s.classList.toggle('on',s.id=='p-'+p));
 $('ttl').textContent=document.querySelector(`nav a[data-p="${p}"]`).textContent;location.hash=p;
 if(p=='lg')loadLogs();if(p=='hi')loadHist();if(p=='bk')loadBk()}
for(let h=0;h<24;h++)for(const s of ['cFrom','cTo'])$(s).insertAdjacentHTML('beforeend',`<option value="${h}">${String(h).padStart(2,'0')}:00</option>`);
let cfgSet=false;
function tile(t,v,s){return `<div class="tile"><small>${t}</small><b>${v}</b><small>${s||''}</small></div>`}
async function load(){try{S=await (await api('status')).json();const a=S.app||{},v=S.server||{},c=S.check||{},d=S.disk;
 const up=v.state=='running'&&S.app;$('hb').className='pill '+(up?'ok':v.state=='running'?'wa':'er');
 $('hb').textContent=up?'🟢 Σε λειτουργία':v.state=='running'?'🟡 Ξεκινά…':'🔴 '+(v.state||'δεν βρέθηκε');
 const nu=c.app_update||c.image_update;
 $('tiles').innerHTML=tile('Server',up?'🟢 OK':'🔴 '+esc(v.state||'—'),v.started?'από '+esc(v.started):'')
  +tile('Έκδοση',a.version?'v'+esc(a.version):'—',nu?'⬆ υπάρχει νεότερη':'✔ ενημερωμένο')
  +tile('Έργα',a.projects??'—',a.users?'με χρήστες':'')+tile('☁ Cloud',a.cloud?(a.cloud.on?'✔ ON':'— OFF'):'—',a.cloud&&a.cloud.pending?a.cloud.pending+' σε αναμονή':'')
  +tile('Ελεύθερος χώρος',fmtB(d.free),'από '+fmtB(d.total));
 $('st').innerHTML=row('Κατάσταση',esc(v.state||'—')+(v.health?' · '+esc(v.health):''))+row('Έκδοση',a.version?'v'+esc(a.version):'—')
  +row('Μηχάνημα',esc(a.host||'—'))+row('Χρήστες',a.users?'✔':'—')+row('PIN/είσοδος',a.pin?'✔':'—')
  +row('Επανεκκινήσεις container',esc(v.restarts??'—'));
 $('dk').innerHTML=row('Δεδομένα SiteLeader',fmtB(d.data))+row('Ελεύθερα',fmtB(d.free))+row('Σύνολο',fmtB(d.total))
  +`<div class="bar"><i style="width:${(100-100*d.free/d.total).toFixed(0)}%"></i></div><small>${(100-100*d.free/d.total).toFixed(0)}% σε χρήση</small>`;
 $('up').innerHTML=row('Τρέχουσα','v'+esc(c.running||a.version||'—'))+row('Στο GitHub',c.latest?'v'+esc(c.latest):'—')
  +row('Νέο image',c.image_update?'<span class="pill wa">διαθέσιμο</span>':'✔ ίδιο')
  +row('Κατάσταση',nu?'<span class="pill wa">⬆ Υπάρχει ενημέρωση</span>':'<span class="pill ok">✔ Ενημερωμένο</span>')
  +row('Αυτόματα',S.cfg.auto?`✔ ${String(S.cfg.win_from).padStart(2,'0')}:00–${String(S.cfg.win_to).padStart(2,'0')}:00`:'— κλειστό')
  +row('Τελευταίος έλεγχος',esc(c.time||'—'))+(c.blocked?row('⚠','Η v'+esc(c.latest)+' είχε αποτύχει – μόνο χειροκίνητα'):'')
  +((c.errors||[]).length?`<small style="color:var(--er)">${esc(c.errors.join(' · '))}</small>`:'');
 $('notes').textContent=c.notes||'—';
 $('ct').innerHTML=row('Κατάσταση',esc(v.state||'—'))+row('Υγεία',esc(v.health||'—'))+row('Ξεκίνησε',esc(v.started||'—'))
  +row('Δημιουργήθηκε',esc(v.created||'—'))+row('Image',esc(v.image||'—'))+row('Επανεκκινήσεις',esc(v.restarts??'—'));
 $('urls').innerHTML=(a.urls||[]).map(u=>row(esc(u.kind),`<a href="${esc(u.url)}" target="_blank">${esc(u.url)}</a>`)).join('')
  +(a.urls&&a.urls[0]?row('Web app',`<a href="${esc(a.urls[0].url)}/app/" target="_blank">${esc(a.urls[0].url)}/app/</a>`):'');
 $('info').innerHTML=row('NAS Manager','v'+esc(S.manager))+row('SiteLeader','v'+esc(a.version||'—'))+row('Image',esc(v.image||'—'))
  +row('Repo','<a href="https://github.com/nikkpap/SiteLeader" target="_blank">nikkpap/SiteLeader</a>');
 const busy=S.busy?('⏳ '+(S.progress||'Εργασία σε εξέλιξη…')):'';$('prog').textContent=busy;$('prog2').textContent=busy;
 document.querySelectorAll('main button').forEach(b=>{if(!b.closest('#p-se')&&!b.closest('#p-lg'))b.disabled=!!S.busy});
 if(!cfgSet){const g=S.cfg;$('cAuto').checked=!!g.auto;$('cEvery').value=String(g.every_h);$('cFrom').value=g.win_from;$('cTo').value=g.win_to;cfgSet=true}
}catch(e){if(e.message!='auth')$('hb').textContent='⚠ '+e.message}}
async function loadBk(){const bk=await (await api('backups')).json();$('bk').innerHTML=bk.backups.length?'<table><tr><th>Αρχείο</th><th>Ημερομηνία</th><th>Μέγεθος</th><th></th></tr>'
 +bk.backups.map(b=>`<tr><td>${esc(b.name)}</td><td>${new Date(b.time*1000).toLocaleString('el-GR')}</td><td>${fmtB(b.size)}</td>
 <td style="text-align:right;white-space:nowrap"><button class="s" onclick="dl('${encodeURIComponent(b.name)}')">⬇</button><button class="r" onclick="del('${encodeURIComponent(b.name)}')">🗑</button></td></tr>`).join('')+'</table>':'<p><small>Κανένα ακόμα</small></p>'}
async function loadLogs(){try{const p=$('lg'),end=p.scrollTop+p.clientHeight>=p.scrollHeight-30;p.textContent=await (await api('logs')).text();if(end)p.scrollTop=1e9}catch(e){}}
async function loadHist(){try{const p=$('hist');p.textContent=await (await api('history')).text()||'—';p.scrollTop=1e9}catch(e){}}
async function dl(n){const r=await api('backup?name='+n);const b=await r.blob();const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=decodeURIComponent(n);a.click()}
async function del(n){if(!confirm('Διαγραφή του '+decodeURIComponent(n)+';'))return;const j=await (await api('action',{method:'POST',body:JSON.stringify({action:'delbackup',name:decodeURIComponent(n)})})).json();toast(j.msg);loadBk()}
async function act(a,conf){if(conf&&!confirm(conf))return;toast('⏳ …');try{const j=await (await api('action',{method:'POST',body:JSON.stringify({action:a})})).json();
 toast(j.msg||(j.ok?'✔':'✖'))}catch(e){}load();if(a=='backup')loadBk();setTimeout(loadLogs,4000)}
async function saveCfg(){const j=await (await api('config',{method:'POST',body:JSON.stringify({auto:$('cAuto').checked,every_h:+$('cEvery').value,
 win_from:+$('cFrom').value,win_to:+$('cTo').value})})).json();toast(j.msg||'✔');load()}
if(T){show(true);load()}else show(false);
const h0=location.hash.slice(1);if(h0&&$('p-'+h0))go(h0);
setInterval(()=>{if(!T)return;load();if(page=='lg'&&$('live').checked)loadLogs()},4000);
</script></body></html>"""

MANIFEST = {"name": "SiteLeader NAS", "short_name": "SL NAS", "start_url": ".", "display": "standalone",
            "background_color": "#14213d", "theme_color": "#14213d",
            "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}]}
ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#14213d"/>'
        '<rect x="14" y="14" width="36" height="12" rx="3" fill="#2563eb"/><rect x="14" y="30" width="36" height="12" rx="3" fill="#16a34a"/>'
        '<circle cx="20" cy="20" r="2" fill="#fff"/><circle cx="20" cy="36" r="2" fill="#fff"/><rect x="18" y="46" width="28" height="4" rx="2" fill="#f59e0b"/></svg>')


class H(BaseHTTPRequestHandler):
    server_version = f"SiteLeaderManager/{VERSION}"

    def log_message(self, *a):
        pass

    def _ip(self):
        ip = self.client_address[0]
        if ip.startswith("127.") and self.headers.get("X-Forwarded-For"):
            ip = self.headers["X-Forwarded-For"].split(",")[0].strip()
        return ip

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        # 🗄 ανοίγει και ΜΕΣΑ σε παράθυρο του DSM (πακέτο SiteLeader) – η είσοδος θέλει πάντα κωδικό
        self.send_header("Content-Security-Policy", f"frame-ancestors {FRAME_ANC}")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        t = self.headers.get("X-Token", "")
        return bool(t) and SESS.get(t, 0) > time.time()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, qs = u.path, urllib.parse.parse_qs(u.query)
        if p in ("/", "/index.html"):
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if p == "/manifest.json":
            return self._send(200, MANIFEST)
        if p == "/icon.svg":
            return self._send(200, ICON, "image/svg+xml")
        if p == "/api/ping":
            return self._send(200, {"ok": True, "app": "SiteLeader-Manager", "version": VERSION})
        if not self._auth():
            return self._send(401, {"ok": False, "msg": "login"})
        try:
            if p == "/api/status":
                return self._send(200, status())
            if p == "/api/logs":
                return self._send(200, logs(SERVER, 400), "text/plain; charset=utf-8")
            if p == "/api/history":
                try:
                    with open(LOG_F, encoding="utf-8") as f:
                        return self._send(200, "".join(f.readlines()[-120:]), "text/plain; charset=utf-8")
                except OSError:
                    return self._send(200, "", "text/plain; charset=utf-8")
            if p == "/api/backups":
                return self._send(200, {"ok": True, "backups": backups()})
            if p == "/api/backup":
                name = os.path.basename((qs.get("name") or [""])[0])
                full = os.path.join(DATA, "backups", name)
                if not name.endswith(".zip") or not os.path.isfile(full):
                    return self._send(404, {"ok": False})
                with open(full, "rb") as f:
                    data = f.read()
                return self._send(200, data, "application/zip", {"Content-Disposition": f'attachment; filename="{name}"'})
        except Exception as ex:
            return self._send(500, {"ok": False, "msg": str(ex)})
        return self._send(404, {"ok": False})

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        try:
            j = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
        except Exception:
            j = {}
        if p == "/api/login":
            ok, msg = check_key(str(j.get("key", "")), self._ip())
            if ok:
                log(f"🔐 Είσοδος από {self._ip()}")
                return self._send(200, {"ok": True, "token": new_session()})
            return self._send(200, {"ok": False, "msg": msg})
        if not self._auth():
            return self._send(401, {"ok": False, "msg": "login"})
        try:
            if p == "/api/config":
                c = cfg_load()
                c.update(auto=bool(j.get("auto")), every_h=max(1, min(24, int(j.get("every_h", 3)))),
                         win_from=int(j.get("win_from", 2)) % 24, win_to=int(j.get("win_to", 6)) % 24)
                cfg_save(c)
                log(f"⚙ Ρυθμίσεις: αυτόματα={'ON' if c['auto'] else 'OFF'}, κάθε {c['every_h']}h, "
                    f"{c['win_from']:02d}:00–{c['win_to']:02d}:00")
                return self._send(200, {"ok": True, "msg": "✔ Αποθηκεύτηκε"})
            if p == "/api/action":
                a = j.get("action")
                who = f"χειροκίνητα ({self._ip()})"
                if a == "check":
                    r = check(True)
                    return self._send(200, {"ok": True, "msg": "⬆ Υπάρχει ενημέρωση" if r.get("app_update") or r.get("image_update")
                                            else "✔ Όλα ενημερωμένα"})
                if a == "update":
                    if STATE["busy"]:
                        return self._send(200, {"ok": False, "msg": "Τρέχει ήδη εργασία"})
                    c = cfg_load()
                    if c.get("bad"):                    # χειροκίνητα = ξαναδοκιμάζει και ό,τι είχε αποτύχει
                        c["bad"] = []
                        cfg_save(c)
                    threading.Thread(target=do_update, args=(who,), daemon=True).start()
                    return self._send(200, {"ok": True, "msg": "⏳ Η ενημέρωση ξεκίνησε – δες την πρόοδο εδώ"})
                if a in ("restart", "stop", "start"):
                    dk("POST", f"/containers/{q(SERVER)}/{a}" + ("?t=20" if a != "start" else ""), timeout=90)
                    log(f"{'↻' if a == 'restart' else '■' if a == 'stop' else '▶'} {a} server [{who}]")
                    return self._send(200, {"ok": True, "msg": {"restart": "↻ Επανεκκίνηση…", "stop": "■ Σταμάτησε",
                                                                "start": "▶ Ξεκινά…"}[a]})
                if a == "delbackup":
                    name = os.path.basename(str(j.get("name", "")))
                    full = os.path.join(DATA, "backups", name)
                    if not name.endswith(".zip") or not os.path.isfile(full):
                        return self._send(200, {"ok": False, "msg": "Δεν βρέθηκε"})
                    os.remove(full)
                    log(f"🗑 Backup διαγράφηκε: {name} [{who}]")
                    return self._send(200, {"ok": True, "msg": f"🗑 {name}"})
                if a == "backup":
                    fn = backup_now()
                    return self._send(200, {"ok": True, "msg": f"💾 {os.path.basename(fn)}"})
        except Exception as ex:
            log(f"✖ {p}: {ex}")
            return self._send(200, {"ok": False, "msg": f"✖ {ex}"})
        return self._send(404, {"ok": False})


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--recreate":
        name = sys.argv[2] if len(sys.argv) > 2 else ME
        time.sleep(3)
        try:
            recreate(name)
            log(f"✔ Ο manager ενημερώθηκε ({name})")
        except Exception as ex:
            log(f"✖ manager self-update: {ex}")
        return
    if not os.path.exists(SOCK):
        log(f"✖ Δεν υπάρχει {SOCK} – πρόσθεσε στο compose: - /var/run/docker.sock:/var/run/docker.sock")
    log(f"▶ SiteLeader Manager v{VERSION} → http://{BIND}:{PORT}  (server: {SERVER})")
    threading.Thread(target=daemon, daemon=True).start()
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()


if __name__ == "__main__":
    main()
