#!/usr/bin/env python3
"""Push Dustline to the PicoCalc over WiFi using Picoware's built-in `ftp-server` app.

On the PicoCalc: Library > Applications > ftp-server (WiFi must be connected). It shows its IP;
BACK stops it. Then on the Mac:

    python3 tools/push.py                  # auto-find the device (scans the LAN for port 2121)
    python3 tools/push.py --host 192.168.0.50
    python3 tools/push.py --dry-run        # list what would be sent

Every file is uploaded, then downloaded back and compared byte-for-byte before it is reported OK.
Quirks of the stock ftp-server that this respects: one client, one transfer at a time, one command per
packet (so no pipelining), fixed passive data port 2122, no login (anyone on the LAN can write the SD
card while the app is open - close it with BACK when done), no MLSD/RNFR.
"""
import argparse
import ftplib
import io
import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CONF = os.path.expanduser("~/.config/dustline/host")
DEST = "/sd/picoware/apps"          # SD card is mounted at /sd on the device
FILES = ["apps/Dustline.py"]        # plus everything under apps/dust/


def collect():
    out = [(f, f) for f in FILES]
    d = os.path.join(ROOT, "apps", "dust")
    for name in sorted(os.listdir(d)):
        if name.endswith(".py"):
            out.append(("apps/dust/" + name, "dust/" + name))
    return [(os.path.join(ROOT, src), rel.split("/", 1)[-1] if rel == src else rel) for src, rel in out]


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    finally:
        s.close()


def probe(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=0.6) as s:
            s.settimeout(1.0)
            banner = s.recv(128).decode("latin1", "replace")
            return ip if "Picoware" in banner else None
    except OSError:
        return None


def find(port):
    base = local_ip().rsplit(".", 1)[0]
    with ThreadPoolExecutor(64) as ex:
        hits = [h for h in ex.map(lambda i: probe("%s.%d" % (base, i), port), range(1, 255)) if h]
    return hits[0] if hits else None


def ensure_dirs(ftp, path):
    cur = ""
    for part in [p for p in path.split("/") if p]:
        cur += "/" + part
        try:
            ftp.mkd(cur)
        except ftplib.error_perm:
            pass                     # already exists


def push(host, port, dest, dry):
    files = collect()
    if dry:
        for src, rel in files:
            print("would send", rel, os.path.getsize(src), "bytes ->", dest + "/" + rel)
        return 0
    ftp = ftplib.FTP()
    ftp.connect(host, port, timeout=15)
    ftp.login()
    ftp.set_pasv(True)
    ftp.voidcmd("TYPE I")
    ensure_dirs(ftp, dest + "/dust")
    bad = 0
    for src, rel in files:
        data = open(src, "rb").read()
        remote = dest + "/" + rel
        ftp.storbinary("STOR " + remote, io.BytesIO(data))
        buf = io.BytesIO()
        ftp.retrbinary("RETR " + remote, buf.write)
        ok = buf.getvalue() == data
        bad += not ok
        print("%-4s %-22s %6d bytes" % ("OK" if ok else "FAIL", rel, len(data)))
    try:
        ftp.quit()
    except Exception:
        pass
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", help="PicoCalc IP (shown by the ftp-server app); default: saved or auto-found")
    ap.add_argument("--port", type=int, default=2121)
    ap.add_argument("--dest", default=DEST)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    host = a.host or os.environ.get("DUSTLINE_HOST")
    if not host and not a.dry_run:
        saved = open(CONF).read().strip() if os.path.exists(CONF) else None
        host = saved if saved and probe(saved, a.port) else None
        if not host:
            print("scanning the LAN for the ftp-server app on port %d ..." % a.port)
            host = find(a.port)
        if not host:
            print("No PicoCalc found. Start Library > Applications > ftp-server on the device "
                  "(WiFi connected), or pass --host <ip>.")
            return 2
    try:
        bad = push(host, a.port, a.dest, a.dry_run)
    except (OSError, ftplib.Error) as e:
        print("push failed:", type(e).__name__, e)
        return 1
    if not a.dry_run:
        os.makedirs(os.path.dirname(CONF), exist_ok=True)
        open(CONF, "w").write(host)
        print("%s - relaunch Dustline on the device to load it." % ("DONE" if not bad else "%d file(s) FAILED" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
