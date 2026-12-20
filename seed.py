"""Fictional demonstration records. Safe to rerun."""
import sys
import json
import urllib.request
from uuid import UUID

url = (sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:5173").rstrip("/") + "/api"


def send(path, **body):
    req = urllib.request.Request(url + "/" + path, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"},
                                 method="PATCH" if "status" in body else "POST")
    return json.load(urllib.request.urlopen(req, timeout=25))


def add(path, number, name, quantity, **extra):
    return send(path, id=str(UUID(int=number)), name=name, quantity=quantity, **extra)


for i, (name, n) in enumerate([("Maple Community Hall", 300), ("Eastbank School", 180), ("Linden Club", 240)]):
    add("donations", i+1, name, n)
for i, (name, area, n) in enumerate([("Hope House","North Park",150),("Willow Refuge","Eastbank",90),
                                    ("Sunrise Home","Lake Road",220),("Cedar House","Hill View",80)]):
    add("shelters", i+5, name, n, location=area)
for i, (name, n) in enumerate([("Anya Roy",120),("Kabir Sen",60),("Mira Das",100)]):
    r = add("deliveries", i+10, name, n, shelter=str(UUID(int=i+5)))
    path = "deliveries/" + r["id"]
    if i < 2 and r["status"] == "Allocated":
        r = send(path, status="In Transit")
    if i == 0 and r["status"] == "In Transit":
        send(path, status="Delivered")
print("Fictional demo data ready")
