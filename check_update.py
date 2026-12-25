#!/usr/bin/env python3
"""Vergleicht einen neuen Katalog mit dem veröffentlichten Stand und lehnt unzulässige Änderungen ab.

Aufruf: python3 check_update.py ALT.json NEU.json [--ci]
Regeln: Nichts verschwindet. Jede inhaltliche Änderung braucht im Änderungsprotokoll dieser
Version mindestens zwei Belege von unabhängigen Seiten. Belegte Positionen sind fest.
Ausnahme: Für neue Geister und neue Varianten genügt eine offizielle Epic-Quelle.
Den Event-Wochenplan legt nur der Betreiber fest; Ausfälle und Sondertermine brauchen Epic oder zwei Seiten. --ci überspringt nur die Uhrzeitprüfung."""
import json, sys
from datetime import datetime, timezone
from urllib.parse import unquote, urlparse

BLOCKED = ("reddit.com", "youtube.com", "youtu.be", "tiktok.com", "discord.com", "discord.gg", "facebook.com", "instagram.com", "twitch.tv")
OFFICIAL = {"fortnite", "fortnitestatus", "fncreate", "fortnitede", "epicgames"}
EPIC = ("fortnite.com", "epicgames.com", "unrealengine.com")
SAME = ("master3307", "ronvanherk", "spritechecklist")
MAX_NEW = 60

def origin(url):
    """Herkunft einer Quelle oder None, wenn sie nicht als Beleg zählt."""
    u = urlparse(url); host = (u.hostname or "").lower().removeprefix("www.")
    if u.scheme != "https" or not host or any(host == b or host.endswith("." + b) for b in BLOCKED): return None
    for s in SAME:
        if s in url.lower(): return s
    if host in ("x.com", "twitter.com"):
        return "epic" if u.path.strip("/").split("/")[0].lower() in OFFICIAL else None
    if any(host == d or host.endswith("." + d) for d in EPIC): return "epic"
    parts = host.split(".")
    return ".".join(parts[-3:] if len(parts) > 2 and len(parts[-2]) <= 3 and len(parts[-1]) == 2 else parts[-2:])

def official(url):
    """Von Epic selbst veröffentlicht: nur die Hauptseiten und offiziellen Konten. Foren, Inseln, Shop- und Community-Seiten
    können von Spielern oder Dritten stammen und genügen deshalb nicht allein."""
    u = urlparse(url); host = (u.hostname or "").lower().removeprefix("www."); path = unquote(u.path).lower()
    if origin(url) != "epic": return False
    if host in ("x.com", "twitter.com"): return True
    return host in ("fortnite.com", "epicgames.com") and "@" not in path and not any(
        p.startswith(("island", "community", "forum")) for p in path.split("/"))

def load(p): return json.load(open(p, encoding="utf-8"))

def main(old, new, ci):
    err = []; touched = set(); weak = set()
    urls = {x["id"]: x["url"] for x in new["sources"]}
    def fixed(key, what, before, after, sources):
        """Reihenfolge: Nichts verschwindet, Belegtes bleibt, „verified“ braucht zwei unabhängige Quellen."""
        if before is None and after is None: return
        if after is None: err.append(f"{what}: Position wurde gelöscht"); return
        level = after[-1]
        if level == "verified" and len({origin(urls.get(i, "")) for i in sources or []} - {None}) < 2:
            err.append(f"{what}: „verified“ braucht zwei unabhängige Quellen, sonst „unverified“")
        if after == before: return
        if before and before[-1] == "verified": err.append(f"{what}: Die belegte Position {before[0]} ist fest. Widerspruch bitte melden, nicht ändern"); return
        if before and level != "verified": err.append(f"{what}: Eine ungeprüfte Position darf nur durch eine belegte ersetzt werden"); return
        touched.add(key)
        if level != "verified": weak.add(key)
    slot = lambda x: (x["number"], x.get("verification")) if x else None
    def deck(key, what, before, after): fixed(key, what, slot(before), slot(after), (after or {}).get("sources"))
    alias = new.get("idAliases", {}); ren = lambda i: alias.get(i, i)
    so = {s["id"]: s for s in old["sprites"]}; sn = {s["id"]: s for s in new["sprites"]}
    if new["catalogVersion"] <= old["catalogVersion"]: err.append("catalogVersion muss steigen")
    pub = datetime.fromisoformat(new["publishedAt"].replace("Z", "+00:00"))
    if not ci:
        age = (datetime.now(timezone.utc) - pub).total_seconds()
        if not -300 < age < 7200: err.append("publishedAt muss die aktuelle UTC-Zeit sein")
    # 1. Bestandsschutz
    for what in ("seasons", "variantTypes", "sources"):
        for i in {x["id"] for x in old[what]} - {x["id"] for x in new[what]}: err.append(f"{what}: „{i}“ wurde gelöscht")
    for k, v in old.get("idAliases", {}).items():
        if alias.get(k) != v: err.append(f"idAliases: „{k}“ muss bestehen bleiben")
    if not set(old.get("rejected", [])) <= set(new.get("rejected", [])): err.append("rejected darf nicht schrumpfen")
    logs = {c["version"]: c for c in new.get("changelog", [])}
    for c in old.get("changelog", []):
        if logs.get(c["version"]) != c: err.append(f"changelog {c['version']} darf nicht verändert werden")
    verified = set()
    for i, s in so.items():
        n = sn.get(ren(i)); verified.add(i)
        if n is None: err.append(f"Geist „{i}“ wurde gelöscht. Stattdessen „removed“ setzen"); continue
        apps = {a["season"]: a for a in n["appearances"]}
        for a in s["appearances"]:
            b = apps.get(a["season"])
            if b is None: err.append(f"{i}: Season {a['season']} wurde gelöscht"); continue
            for v in a["variants"]:
                verified.add(f"{i}/{v}")
                if alias.get(f"{i}/{v}", f"{ren(i)}/{v}").split("/")[1] not in b["variants"]: err.append(f"{i}/{v} in {a['season']} gelöscht. Stattdessen „removed“ setzen")
    for k in set(new.get("rejected", [])) - set(old.get("rejected", [])):
        if k in verified: err.append(f"rejected: „{k}“ ist bereits bestätigt und darf nicht verworfen werden")
    for k in set(alias) - set(old.get("idAliases", {})):
        if k.split("/")[0] in so: touched.add(f"rename:{k}")
    # 2. Welche inhaltlichen Änderungen brauchen Belege?
    sold = {x["id"]: x for x in old["seasons"]}
    for x in new["seasons"]:
        if x["id"] not in sold: touched.add(f"season:{x['id']}")
        a, b = (sold.get(x["id"]) or {}).get("orderVerification"), x.get("orderVerification")
        fixed(f"order:{x['id']}", f"Reihenfolge {x['id']}", (a,) if a else None, (b,) if b else None, x.get("orderSources"))
    told = {x["id"]: x for x in old["variantTypes"]}
    for x in new["variantTypes"]: deck(f"variant:{x['id']}:deck", f"Variante {x['id']}", told.get(x["id"], {}).get("deck"), x.get("deck"))
    if new["currentSeasonId"] != old["currentSeasonId"]: touched.add(f"current:{new['currentSeasonId']}")
    # Events: Der Wochenplan gehört dem Betreiber. Ausfälle und Sondertermine brauchen Belege.
    plan, dated = set(), set()
    oe, ne = old.get("events") or {}, new.get("events") or {}
    eo = {e["id"]: e for e in oe.get("items", [])}; en = {e["id"]: e for e in ne.get("items", [])}
    for i in set(eo) - set(en): err.append(f"Event „{i}“ wurde gelöscht")
    if oe.get("timeZone") and oe.get("timeZone") != ne.get("timeZone"): touched.add("events:timeZone"); plan.add("events:timeZone")
    today = datetime.now(timezone.utc).date().isoformat()
    exc = lambda e: {f"event:{e['id']}:{x['date']}T{x['start']}": x for x in e.get("exceptions", [])}
    for i, e in en.items():
        b = eo.get(i)
        if b is None or any(b.get(f) != e.get(f) for f in ("name", "info", "windows")): touched.add(f"event:{i}"); plan.add(f"event:{i}")
        xo, xn = exc(b) if b else {}, exc(e)
        for k in set(xo) | set(xn):
            if xo.get(k) == xn.get(k): continue
            if k not in xn and xo[k]["date"] < today: continue  # Vergangene Ausnahmen dürfen weg
            touched.add(k); dated.add(k)
    added = 0; fresh = set()  # Neu erschienen: hier genügt Epic allein
    back = {v: k for k, v in alias.items()}
    for i, n in sn.items():
        s = so.get(i) or so.get(back.get(i, ""))
        if s is None: touched.add(i); fresh.add(i)
        else:
            for f in ("name", "nameDe", "rarity", "ability", "location"):
                if s.get(f) != n.get(f): touched.add(f"{i}:{f}")
            # Frühere Anzeigenamen bleiben als Suchbegriff erhalten.
            for x in [s["name"]] * (s["name"] != n["name"]) + s.get("altNames", []):
                if x not in n.get("altNames", []) and x != n["name"]: err.append(f"{i}: Der frühere Name „{x}“ muss in altNames stehen")
            if set(n.get("altNames", [])) - set(s.get("altNames", [])) - {s["name"]}: touched.add(f"{i}:altNames")
        deck(f"{i}:deck", i, (s or {}).get("deck"), n.get("deck"))
        oa = {a["season"]: a for a in (s or {}).get("appearances", [])}
        for a in n["appearances"]:
            b = oa.get(a["season"], {"variants": []})
            deck(f"{i}:position:{a['season']}", f"{i} in {a['season']}", b.get("position"), a.get("position"))
            for v in a["variants"]:
                if v not in b["variants"]: touched.add(f"{i}/{v}"); fresh.add(f"{i}/{v}"); added += 1
            ra, rb = set(a.get("removed", [])), set(b.get("removed", []))
            if not ra <= set(a["variants"]): err.append(f"{i}: removed enthält unbekannte Varianten")
            touched |= {f"{i}/{v}:removed" for v in ra - rb} | {f"{i}/{v}:back" for v in rb - ra}
        if n.get("verification") != "verified": err.append(f"{i}: In sprites gehört nur Bestätigtes. Sonst nach „pending“")
    # „Nur eine Quelle“ ist bei Fähigkeit und Fundort erlaubt, muss aber so gekennzeichnet sein.
    single = {f"{i}:{f}" for i, n in sn.items() for f in ("ability", "location") if n.get(f) and n.get(f + "Verification") == "single_source"} | weak
    limit = 200 if new["currentSeasonId"] != old["currentSeasonId"] else MAX_NEW
    if added > limit: err.append(f"{added} neue Varianten auf einmal sind unplausibel (Grenze {limit}). Bitte von Hand prüfen")
    # 3. Belege
    entry = logs.get(new["catalogVersion"]); proof = {}; epic = set(); byop = set()
    for c in (entry or {}).get("changes", []):
        o = {origin(u) for u in c.get("evidence", [])} - {None}
        for k in c.get("keys", []): proof.setdefault(k, set()).update(o)
        if any(official(u) for u in c.get("evidence", [])): epic.update(c.get("keys", []))
        if c.get("by") == "betreiber": byop.update(c.get("keys", []))
    for k in sorted(touched):
        if k in plan:
            if k not in byop: err.append(f"„{k}“: Den Event-Wochenplan legt nur der Betreiber fest (Änderungsprotokoll mit \"by\": \"betreiber\")")
            continue
        if k in dated | fresh and k in epic: continue
        need = 1 if k in single else 2
        if len(proof.get(k, ())) < need: err.append(f"„{k}“: {len(proof.get(k, ()))} von {need} unabhängigen Belegen im Änderungsprotokoll")
    for k in sorted(set(proof) - touched): err.append(f"Änderungsprotokoll nennt „{k}“, geändert wurde dort aber nichts")
    if entry and not touched: err.append("Änderungsprotokoll ohne inhaltliche Änderung")
    known = {f"{i}/{v}" for i, n in sn.items() for a in n["appearances"] for v in a["variants"]}
    for p in new.get("pending", []):
        for v in p["variants"]:
            if f"{p['id']}/{v}" in known: err.append(f"pending: „{p['id']}/{v}“ ist schon bestätigt")
        if not p.get("sourceUrl", "").startswith("https://"): err.append(f"pending: „{p['id']}“ ohne sourceUrl")
    print(f"{len(touched)} inhaltliche Änderungen, {len(new.get('pending', []))} unbestätigt")
    for e in err: print("FEHLER", e)
    print("Änderungen zulässig" if not err else "ABGELEHNT"); return 1 if err else 0

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--ci"]
    sys.exit(main(load(a[0]), load(a[1]), "--ci" in sys.argv))
