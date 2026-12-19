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
# Events: fester Wochenplan des Betreibers plus belegte Ausfälle und Sondertermine.
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
hhmm = lambda x: isinstance(x, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x)
ev = c.get("events")
if ev is not None:
    from datetime import date
    try:
        from zoneinfo import ZoneInfo; ZoneInfo(ev.get("timeZone") or "")
    except Exception: err.append("events: timeZone ungültig")
    items = ev.get("items") if isinstance(ev.get("items"), list) else []
    if not items: err.append("events: items fehlt oder ist leer")
    eids = [e.get("id") for e in items]
    err += [f"Event doppelt: {x}" for x in set(eids) if eids.count(x) > 1]
    for e in items:
        n = e.get("id")
        if not isinstance(n, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", n): err.append(f"Event {n}: ungültige ID"); continue
        if not isinstance(e.get("name"), str) or not 0 < len(e["name"].strip()) <= 60: err.append(f"Event {n}: name fehlt")
        if e.get("info") is not None and (not isinstance(e["info"], str) or len(e["info"]) > 200): err.append(f"Event {n}: info ungültig")
        slots = set()
        if not e.get("windows"): err.append(f"Event {n}: keine Zeitfenster")
        for w in e.get("windows") or []:
            if w.get("day") not in DAYS or not hhmm(w.get("start")) or type(w.get("minutes")) is not int or not 1 <= w["minutes"] <= 10080: err.append(f"Event {n}: ungültiges Zeitfenster {w}")
            elif (w["day"], w["start"]) in slots: err.append(f"Event {n}: Zeitfenster doppelt")
            else: slots.add((w["day"], w["start"]))
        seen = set()
        for x in e.get("exceptions", []):
            try: d = date.fromisoformat(x.get("date") or "")
            except ValueError: err.append(f"Event {n}: Ausnahme ohne gültiges Datum"); continue
            if x.get("type") not in ("cancelled", "extra") or not hhmm(x.get("start")): err.append(f"Event {n}: Ausnahme {x.get('date')} ungültig"); continue
            if (x["date"], x["start"]) in seen: err.append(f"Event {n}: Ausnahme {x['date']} {x['start']} doppelt")
            seen.add((x["date"], x["start"]))
            if x["type"] == "cancelled" and (DAYS[d.weekday()], x["start"]) not in slots: err.append(f"Event {n}: Ausfall {x['date']} {x['start']} passt zu keinem regulären Termin")
            if x["type"] == "extra" and (type(x.get("minutes")) is not int or not 1 <= x["minutes"] <= 10080): err.append(f"Event {n}: Sondertermin {x['date']} ohne gültige Dauer")
            if x.get("note") is not None and (not isinstance(x["note"], str) or len(x["note"]) > 200): err.append(f"Event {n}: note zu lang")
for s, (g, v) in tot.items(): print(f"{s}: {g} Geister, {v} Varianten")
if ev is not None: print("Events:", ", ".join(e.get("name", "?") for e in ev.get("items", [])))
if err: print("\n".join("FEHLER " + e for e in err)); sys.exit(1)
print("Katalog ist gültig, Version", c["catalogVersion"])
