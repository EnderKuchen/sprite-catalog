#!/usr/bin/env python3
"""Prüft catalog.json nach denselben Regeln wie die App und gibt die Summen je Season aus."""
import json, re, sys
c = json.load(open("catalog.json", encoding="utf-8")); err = []
seasons = [s["id"] for s in c["seasons"]]; types = [t["id"] for t in c["variantTypes"]]; ids = [s["id"] for s in c["sprites"]]
src = {s["id"] for s in c["sources"]}; level = {"verified", "single_source", "unverified", None}
for what, l in (("Season", seasons), ("Variante", types), ("Geist", ids)):
    err += [f"{what} doppelt: {x}" for x in set(l) if l.count(x) > 1]
if c["schemaVersion"] != 1: err.append("schemaVersion muss 1 sein")
if c["currentSeasonId"] not in seasons: err.append("currentSeasonId unbekannt")
names = {x.lower(): s["id"] for s in c["sprites"] for x in (s["name"], s["id"])}
tot = {s: [0, 0] for s in seasons}
for s in c["sprites"]:
    n = s["id"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", n): err.append(f"{n}: ungültige ID")
    if not s["sources"] or not set(s["sources"]) <= src: err.append(f"{n}: Quelle fehlt")
    if not s["appearances"]: err.append(f"{n}: keine Season")
    alt = s.get("altNames", [])
    if not isinstance(alt, list) or not all(isinstance(x, str) and 0 < len(x.strip()) <= 80 for x in alt) or len(set(alt)) != len(alt) or s["name"] in alt: err.append(f"{n}: altNames ungültig")
    else: err += [f"{n}: „{x}“ heißt schon {names[x.lower()]}" for x in alt if names.get(x.lower(), n) != n]
    for k in ("ability", "location"):
        if bool(s.get(k)) != bool(s.get(k + "Verification")): err.append(f"{n}: {k} ohne Beleg-Angabe")
    for k in ("verification", "abilityVerification", "locationVerification"):
        if s.get(k) not in level: err.append(f"{n}: {k} ungültig")
    if s["icon"].get("symbol") and s["icon"]["symbol"] not in c["symbols"]: err.append(f"{n}: Symbol unbekannt")
    for a in s["appearances"]:
        if a["season"] not in seasons: err.append(f"{n}: Season {a['season']} unbekannt"); continue
        if not a["variants"]: err.append(f"{n}: keine Varianten")
        err += [f"{n}: Variante {v} unbekannt" for v in a["variants"] if v not in types]
        if a.get("availableFrom") and not re.fullmatch(r"\d{4}-\d\d-\d\d", a["availableFrom"]): err.append(f"{n}: Datum")
        tot[a["season"]][0] += 1; tot[a["season"]][1] += len(a["variants"])
def slots(what, rows):
    """Feste Positionen: eindeutig, belegt und datiert. Ohne Position ist erlaubt, geraten nicht."""
    rows = [(n, x) for n, x in rows if x is not None]; nums = [x.get("number") for _, x in rows]
    err.extend(f"{what}: Nummer {n} doppelt" for n in {n for n in nums if nums.count(n) > 1})
    for n, x in rows:
        if type(x.get("number")) is not int or not 1 <= x["number"] <= 9999: err.append(f"{what}/{n}: ungültige Nummer")
        if x.get("verification") not in ("verified", "unverified"): err.append(f"{what}/{n}: verification muss verified oder unverified sein")
        proof(f"{what}/{n}", x.get("sources"), x.get("checkedAt"))
def proof(what, ids, day):
    if not ids or not set(ids) <= src: err.append(f"{what}: Quelle fehlt oder steht nicht in sources")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", day or "") or day > c["checkedAt"]: err.append(f"{what}: Prüfdatum fehlt oder liegt in der Zukunft")
slots("Sprite Deck", [(s["id"], s.get("deck")) for s in c["sprites"]]); slots("Variante", [(t["id"], t.get("deck")) for t in c["variantTypes"]])
for x in c["seasons"]:
    slots(x["id"], [(s["id"], a.get("position")) for s in c["sprites"] for a in s["appearances"] if a["season"] == x["id"]])
    if x.get("orderVerification"): proof(f"Reihenfolge {x['id']}", x.get("orderSources"), x.get("orderCheckedAt"))
for s, (g, v) in tot.items(): print(f"{s}: {g} Geister, {v} Varianten")
if err: print("\n".join("FEHLER " + e for e in err)); sys.exit(1)
print("Katalog ist gültig, Version", c["catalogVersion"])
