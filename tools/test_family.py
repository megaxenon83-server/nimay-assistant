"""Tester handleliste-avkryssing, sletting og tenkelyder."""
import json
import urllib.request

B = "http://192.168.50.3:8088"


def call(path, body=None, tok=None, method=None, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(B + path, data=data, method=method or ("POST" if data else "GET"))
    if data:
        r.add_header("Content-Type", "application/json")
    if tok:
        r.add_header("Authorization", "Bearer " + tok)
    resp = urllib.request.urlopen(r, timeout=120)
    data = resp.read()
    return data if raw else json.loads(data)


tok = call("/api/login", {"navn": "eier", "pin": "9912"})["token"]

print("=== legg til to varer ===")
print(call("/api/family/handleliste", {"varer": ["te", "sukker"]}, tok))

print("\n=== kryss av 'te' ===")
print(call("/api/family/handleliste/ferdig", {"vare": "te", "ferdig": True}, tok))

print("\n=== slett 'sukker' ===")
print(call("/api/family/handleliste/sukker", tok, method="DELETE"))

print("\n=== tilstand ===")
st = call("/api/family/state", tok=tok)
print("handleliste:", st["handleliste"])
print("ferdige:", st["ferdige"])

print("\n=== tenkelyd ===")
wav = call("/api/filler", {}, tok, raw=True)
r = urllib.request.urlopen(urllib.request.Request(B + "/api/filler", data=b"{}", method="POST",
                                                  headers={"Authorization": "Bearer " + tok,
                                                           "Content-Type": "application/json"}),
                           timeout=120)
print("wav:", len(wav), "byte | filler:", r.headers.get("X-Nimay-Filler"))
