#!/usr/bin/env python3
"""🗄 SiteLeader NAS → DSM package (.spk): icon in the DSM main menu that opens the NAS Manager.
python3 build_spk.py <manager-url> [version]   →  SiteLeader_NAS_v<version>.spk
Nikolaos K. Paridis (aka nikkpap) · ALU DEV TEAM"""
import io, json, os, sys, tarfile, time
from PIL import Image, ImageDraw

URL = sys.argv[1] if len(sys.argv) > 1 else "https://rhea.tail1451f3.ts.net:8443"
VER = sys.argv[2] if len(sys.argv) > 2 else "1.1.0"
APP = "SYNO.SDS.SiteLeader.Manager"


def icon(n):
    s = 4                                     # supersampling → λείες γωνίες
    W = n * s
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = lambda x0, y0, x1, y1, rad, c: d.rounded_rectangle([x0 * W / 64, y0 * W / 64, x1 * W / 64, y1 * W / 64], rad * W / 64, fill=c)
    r(0, 0, 64, 64, 14, (20, 33, 61, 255))
    r(12, 12, 52, 26, 3, (37, 99, 235, 255))
    r(12, 30, 52, 44, 3, (22, 163, 74, 255))
    for cy in (19, 37):
        d.ellipse([(18 - 2.2) * W / 64, (cy - 2.2) * W / 64, (18 + 2.2) * W / 64, (cy + 2.2) * W / 64], fill="white")
        r(26, cy - 1.5, 46, cy + 1.5, 1.5, (255, 255, 255, 170))
    r(16, 48, 48, 53, 2.5, (245, 158, 11, 255))
    return im.resize((n, n), Image.LANCZOS)


def png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def add(tar, name, data, mode=0o644):
    ti = tarfile.TarInfo(name); ti.size = len(data); ti.mode = mode; ti.mtime = int(time.time())
    tar.addfile(ti, io.BytesIO(data))


# «legacy» = ανοίγει ΜΕΣΑ σε παράθυρο του DSM (όπως οι εφαρμογές της Synology), όχι σε νέα καρτέλα
cfg = {".url": {APP: {
    "type": "legacy", "title": "SiteLeader", "desc": "Διαχείριση SiteLeader server: κατάσταση, ενημερώσεις, backup, μηνύματα",
    "icon": "images/icon_{0}.png", "url": URL, "allUsers": False, "allowMultiInstance": False,
    "width": 1180, "height": 760, "minWidth": 720, "minHeight": 520,
    "grantPrivilege": "local", "advanceGrantPrivilege": True}}}
pkg = io.BytesIO()
with tarfile.open(fileobj=pkg, mode="w:gz") as t:
    add(t, "ui/config", json.dumps(cfg, ensure_ascii=False, indent=1).encode())
    for n in (16, 24, 32, 48, 64, 72, 256):
        add(t, f"ui/images/icon_{n}.png", png(icon(n)))
info = {
    "package": "SiteLeaderNAS", "version": VER, "os_min_ver": "7.0-40000", "arch": "noarch",
    "displayname": "SiteLeader", "description": "Εικονίδιο στο DSM για τον SiteLeader NAS Manager (κατάσταση, ενημερώσεις, backup). "
    "Ο ίδιος ο server και ο manager τρέχουν στο Container Manager.",
    "maintainer": "Nikolaos K. Paridis (aka nikkpap)", "maintainer_url": "https://github.com/nikkpap/SiteLeader",
    "distributor": "ALU DEV TEAM", "support_url": "https://github.com/nikkpap/SiteLeader",
    "dsmuidir": "ui", "dsmappname": APP, "thirdparty": "yes", "startable": "no", "silent_install": "yes",
    "silent_upgrade": "yes", "silent_uninstall": "yes", "ctl_stop": "no",
}
INFO = "".join(f'{k}="{v}"\n' for k, v in info.items()).encode()
ok = b"#!/bin/sh\nexit 0\n"
out = f"SiteLeader_NAS_v{VER}.spk"
with tarfile.open(out, "w") as t:                 # .spk = απλό (μη συμπιεσμένο) tar
    add(t, "INFO", INFO)
    add(t, "package.tgz", pkg.getvalue())
    add(t, "PACKAGE_ICON.PNG", png(icon(64)))
    add(t, "PACKAGE_ICON_256.PNG", png(icon(256)))
    add(t, "conf/privilege", json.dumps({"defaults": {"run-as": "package"}}).encode())
    for s_ in ("preinst", "postinst", "preuninst", "postuninst", "preupgrade", "postupgrade", "start-stop-status"):
        add(t, f"scripts/{s_}", ok, 0o755)
print("✔", out, os.path.getsize(out), "bytes →", URL)
