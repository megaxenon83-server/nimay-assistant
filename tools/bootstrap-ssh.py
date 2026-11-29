"""Engangsscript: installerer Nimay sin offentlige SSH-nokkel pa en vert via passord.

Bruk:  $env:NIMAY_PW='<passord>'; python tools/bootstrap-ssh.py <host> <bruker> <pubbane>
Passordet skrives aldri til disk.
"""
import os
import sys

import paramiko

host, user, pubpath = sys.argv[1], sys.argv[2], sys.argv[3]
password = os.environ["NIMAY_PW"]
pub = open(pubpath, encoding="utf-8").read().strip()
assert pub.startswith("ssh-ed25519 "), "uventet nokkelformat"

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(host, username=user, password=password, timeout=20,
               allow_agent=False, look_for_keys=False)

remote = (
    "mkdir -p ~/.ssh && chmod 700 ~/.ssh && touch ~/.ssh/authorized_keys && "
    "chmod 600 ~/.ssh/authorized_keys && "
    "grep -qF '%s' ~/.ssh/authorized_keys || printf '%%s\\n' '%s' >> ~/.ssh/authorized_keys; "
    "echo INSTALLED; hostname; uname -sr"
) % (pub, pub)

_, out, err = client.exec_command(remote, timeout=30)
print(out.read().decode("utf-8", "replace"))
e = err.read().decode("utf-8", "replace")
if e.strip():
    print("STDERR:", e)
client.close()
