"""Hent en mappe rekursivt fra en Windows-vert (Nimay) over SFTP.

Bruk: python tools/get_tree.py b580 F:/nimay/samples/voxcpm2-b580 samples/voxcpm2-b580
"""
import json
import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parent
HOSTS = json.loads((ROOT / "hosts.json").read_text(encoding="utf-8"))


def main():
    alias, rdir, ldir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    h = HOSTS[alias]
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(h["host"], username=h["user"], key_filename=h["key"],
                   timeout=25, allow_agent=False, look_for_keys=False)
    sftp = client.open_sftp()
    ldir.mkdir(parents=True, exist_ok=True)
    n = 0

    def walk(rd, ld):
        nonlocal n
        for a in sftp.listdir_attr(rd):
            rp = rd.rstrip("/") + "/" + a.filename
            lp = ld / a.filename
            if a.st_mode & 0o40000:
                lp.mkdir(parents=True, exist_ok=True)
                walk(rp, lp)
            else:
                sftp.get(rp, str(lp))
                n += 1

    walk(rdir, ldir)
    sftp.close()
    client.close()
    print("[get] %d filer -> %s" % (n, ldir))


if __name__ == "__main__":
    main()
