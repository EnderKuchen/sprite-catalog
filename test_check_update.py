"""Tests der Schutzregeln: python3 -m unittest"""
import copy, io, contextlib, json, unittest
from datetime import datetime, timezone
from check_update import main, origin
BASE = json.load(open("catalog.json", encoding="utf-8"))
E1, E2 = "https://insider-gaming.com/a", "https://esports.gg/b"
class Rules(unittest.TestCase):
    def setUp(self):
        self.n = copy.deepcopy(BASE); self.n["catalogVersion"] += 1
        self.n["publishedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    def sprite(self, i): return next(s for s in self.n["sprites"] if s["id"] == i)
    def cur(self, i): return next(a for a in self.sprite(i)["appearances"] if a["season"] == self.n["currentSeasonId"])
    def log(self, keys, ev=(E1, E2)):
        self.n["changelog"].insert(0, dict(version=self.n["catalogVersion"], date="2026-12-17", gameVersion="v", changes=[dict(text="t", keys=keys, evidence=list(ev))]))
    def run_(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): r = main(BASE, self.n, False)
        self.out = out.getvalue(); return r == 0
    def ok(self): self.assertTrue(self.run_(), getattr(self, "out", ""))
    def bad(self): self.assertFalse(self.run_())
    def test_stempel_ohne_aenderung(self): self.ok()
    def rename(self, alt):
        s = self.sprite("fin"); s["name"] = "Finn"
        if alt is not None: s["altNames"] = alt
    def test_neuer_name_mit_altem_als_suchbegriff(self): self.rename(["Fin"]); self.log(["fin:name"]); self.ok()
    def test_neuer_name_ohne_alten(self): self.rename(None); self.log(["fin:name"]); self.bad()
    def test_neuer_name_mit_einem_beleg(self): self.rename(["Fin"]); self.log(["fin:name"], [E1]); self.bad()
    def test_suchbegriff_braucht_belege(self): self.sprite("fin")["altNames"] = ["Flosse"]; self.bad()
    def test_suchbegriff_bleibt(self):
        old = copy.deepcopy(BASE); next(s for s in old["sprites"] if s["id"] == "fin")["altNames"] = ["Flosse"]; self.assertFalse(self.run_from(old))
    def slot(self, number=80, verification="verified", sources=("weirdgloop", "spritebroker")):
        known = {x["id"] for x in self.n["sources"]}
        for i, u in (("weirdgloop", "https://fortnite.weirdgloop.org/w/Sprites"), ("spritebroker", "https://spritebroker.com/x"), ("eins", "https://insider-gaming.com/x"), ("zwei", "https://www.insider-gaming.com/y")):
            if i not in known: self.n["sources"].append(dict(id=i, name=i, url=u, checkedAt="2026-12-16"))
        return dict(number=number, verification=verification, sources=list(sources), checkedAt="2026-12-16")
    def run_from(self, before):
        """Vergleicht mit einem eigenen Vorstand statt mit dem veröffentlichten Katalog."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out): r = main(before, self.n, False)
        self.out = out.getvalue(); return r == 0
    def before(self, deck):
        old = copy.deepcopy(BASE); s = next(s for s in old["sprites"] if s["id"] == "fin"); s.pop("deck", None); self.sprite("fin").pop("deck", None)
        if deck: s["deck"] = deck; self.sprite("fin")["deck"] = copy.deepcopy(deck)
        return old
    def test_nummer_mit_zwei_quellen(self): o = self.before(None); self.sprite("fin")["deck"] = self.slot(); self.log(["fin:deck"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_nummer_ohne_protokoll(self): o = self.before(None); self.sprite("fin")["deck"] = self.slot(); self.assertFalse(self.run_from(o))
    def test_nummer_mit_einer_quelle(self): o = self.before(None); self.sprite("fin")["deck"] = self.slot(sources=["weirdgloop"]); self.log(["fin:deck"]); self.assertFalse(self.run_from(o))
    def test_zwei_seiten_desselben_anbieters(self): o = self.before(None); self.sprite("fin")["deck"] = self.slot(sources=["eins", "zwei"]); self.log(["fin:deck"]); self.assertFalse(self.run_from(o))
    def test_ungepruefte_nummer(self): o = self.before(None); self.sprite("fin")["deck"] = self.slot(verification="unverified", sources=["eins"]); self.log(["fin:deck"], [E1]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_geist_ohne_nummer_ist_erlaubt(self): self.assertTrue(self.run_from(self.before(None)), getattr(self, "out", ""))
    def test_belegte_nummer_ist_fest(self):
        o = self.before(self.slot(79)); self.sprite("fin")["deck"]["number"] = 80; self.log(["fin:deck"]); self.assertFalse(self.run_from(o)); self.assertIn("ist fest", self.out)
    def test_belegte_nummer_nicht_herabstufen(self): o = self.before(self.slot(79)); self.sprite("fin")["deck"]["verification"] = "unverified"; self.log(["fin:deck"]); self.assertFalse(self.run_from(o))
    def test_belegte_nummer_nicht_loeschen(self): o = self.before(self.slot(79)); del self.sprite("fin")["deck"]; self.assertFalse(self.run_from(o))
    def test_neues_pruefdatum_ist_keine_aenderung(self): o = self.before(self.slot(79)); self.sprite("fin")["deck"]["checkedAt"] = "2026-12-17"; self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_ungeprueft_wird_belegt(self): o = self.before(self.slot(81, "unverified")); self.sprite("fin")["deck"] = self.slot(79); self.log(["fin:deck"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_ungeprueft_nicht_neu_raten(self): o = self.before(self.slot(81, "unverified")); self.sprite("fin")["deck"]["number"] = 82; self.log(["fin:deck"]); self.assertFalse(self.run_from(o))
    def test_umbenennung_behaelt_nummer(self):
        o = self.before(self.slot(79)); self.sprite("fin")["id"] = "finn"; self.n["idAliases"] = {"fin": "finn"}; self.log(["rename:fin"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_version_muss_steigen(self): self.n["catalogVersion"] -= 1; self.bad()
    def test_variante_mit_zwei_quellen(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"]); self.ok()
    def test_eine_quelle_reicht_nicht(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], [E1]); self.bad()
    EPIC = "https://www.fortnite.com/news/x"
    def gold(self, ev): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], [ev])
    def test_epic_allein_reicht_fuer_neue_variante(self): self.gold(self.EPIC); self.ok()
    def test_offizielles_konto_reicht(self): self.gold("https://x.com/Fortnite/status/1"); self.ok()
    def test_fremdes_konto_reicht_nicht(self): self.gold("https://x.com/FortniteLeaks/status/1"); self.bad()
    def test_aehnlicher_name_ist_nicht_epic(self): self.assertEqual(origin("https://espiritusfortnite.com/en/updates"), "espiritusfortnite.com"); self.gold("https://espiritusfortnite.com/en/updates"); self.bad()
    def test_seiten_von_spielern_reichen_nicht(self):
        for u in ("https://www.fortnite.com/@jemand/1234", "https://www.fortnite.com/%40jemand/1234", "https://www.fortnite.com/de/@jemand/1", "https://www.fortnite.com/creative/island-codes/x",
                  "https://create.fortnite.com/x", "https://store.epicgames.com/de/p/x", "https://dev.epicgames.com/community/x", "https://forums.unrealengine.com/t/x", "https://fortnite.com.example.org/x", "https://fortnite.fandom.com/wiki/x"):
            with self.subTest(u): self.setUp(); self.gold(u); self.bad()
    def test_drittanbieter_brauchen_weiter_zwei(self):
        for ev, gut in (([E1], False), ([E2], False), ([E1, E2], True)):
            with self.subTest(ev): self.setUp(); self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], ev); (self.ok if gut else self.bad)()
    def test_epic_allein_reicht_fuer_neuen_geist(self):
        s = copy.deepcopy(self.sprite("dirk")); s["id"] = "neuling"; s["name"] = "Neuling"; s.pop("deck", None); s.pop("altNames", None)
        s["appearances"] = [a for a in s["appearances"] if a["season"] == self.n["currentSeasonId"]]; s["appearances"][0].pop("position", None)
        self.n["sprites"].append(s); self.log(["neuling"] + [f"neuling/{v}" for v in s["appearances"][0]["variants"]], [self.EPIC]); self.ok()
    def test_epic_allein_reicht_nicht_fuer_entfernung(self): self.cur("dirk")["removed"] = ["normal"]; self.log(["dirk/normal:removed"], [self.EPIC]); self.bad()
    def test_epic_allein_reicht_nicht_fuer_neuen_namen(self): self.rename(["Fin"]); self.log(["fin:name"], [self.EPIC]); self.bad()
    def test_gleiche_seite_zaehlt_einmal(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], [E1, "https://www.insider-gaming.com/c"]); self.bad()
    def test_soziale_medien_zaehlen_nicht(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], [E1, "https://www.reddit.com/r/x"]); self.bad()
    def test_ohne_protokoll(self): self.cur("fin")["variants"].append("gold"); self.bad()
    def test_loeschen_verboten(self): self.n["sprites"] = [s for s in self.n["sprites"] if s["id"] != "dirk"]; self.bad()
    def test_variante_loeschen_verboten(self): self.cur("nox")["variants"].remove("out_of_time"); self.bad()
    def test_entfernen_per_markierung(self): self.cur("dirk")["removed"] = ["normal"]; self.log(["dirk/normal:removed"]); self.ok()
    def test_bestaetigtes_nicht_verwerfbar(self): self.n.setdefault("rejected", []).append("dirk"); self.bad()
    def test_seltenheit_braucht_belege(self): self.sprite("dirk")["rarity"] = "epic"; self.bad()
    def test_umbenennung(self): self.sprite("durrry")["id"] = "durry"; self.n["idAliases"] = {"durrry": "durry"}; self.log(["rename:durrry"]); self.ok()
    def test_unbestaetigt(self): self.n["pending"] = [dict(id="frosty", name="Frosty", season="inf-s1", variants=["normal"], source="x", sourceUrl=E1)]; self.ok()
    def test_unbestaetigtes_nicht_in_sprites(self): self.sprite("dirk")["verification"] = "unverified"; self.bad()
    def test_massenaenderung(self):
        k = []
        for s in self.n["sprites"]:
            if s["id"] not in ("fin",): pass
            for a in s["appearances"][:1]:
                for v in ("gold", "cursed", "fortune"):
                    if v not in a["variants"]: a["variants"].append(v); k.append(f"{s['id']}/{v}")
        self.log(k); self.bad()
    def test_altes_protokoll_unveraenderlich(self): self.n["changelog"][-1]["date"] = "2020-01-01"; self.bad()
    def test_neue_season(self):
        self.n["seasons"].append(dict(id="inf-s2", name="Zwei", label="S2", order=5, start="2027-03-06", end=None)); self.n["currentSeasonId"] = "inf-s2"
        self.log(["season:inf-s2", "current:inf-s2"]); self.ok()
    PLAN = {"timeZone": "Europe/Berlin", "items": [{"id": "power-hours", "name": "Power Hours", "exceptions": [],
             "windows": [{"day": "sat", "start": "20:00", "minutes": 120}, {"day": "sun", "start": "03:00", "minutes": 120}]}]}
    def plan(self, before_exc=()):
        old = copy.deepcopy(BASE); old["events"] = copy.deepcopy(self.PLAN); old["events"]["items"][0]["exceptions"] = list(before_exc)
        self.n["events"] = copy.deepcopy(old["events"]); return old
    def item(self): return self.n["events"]["items"][0]
    def oplog(self, keys): self.n["changelog"].insert(0, dict(version=self.n["catalogVersion"], date="2026-12-19", gameVersion="v", changes=[dict(text="t", keys=keys, evidence=[], by="betreiber")]))
    def test_event_unveraendert(self): self.assertTrue(self.run_from(self.plan()), getattr(self, "out", ""))
    def test_event_loeschen_verboten(self): o = self.plan(); self.n["events"]["items"] = []; self.assertFalse(self.run_from(o))
    def test_wochenplan_nur_vom_betreiber(self): o = self.plan(); self.item()["windows"][0]["start"] = "21:00"; self.log(["event:power-hours"]); self.assertFalse(self.run_from(o))
    def test_wochenplan_vom_betreiber(self): o = self.plan(); self.item()["windows"][0]["start"] = "21:00"; self.oplog(["event:power-hours"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_neues_event_vom_betreiber(self): o = copy.deepcopy(BASE); o.pop("events", None); self.n["events"] = copy.deepcopy(self.PLAN); self.oplog(["event:power-hours"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_absage_mit_epic(self):
        o = self.plan(); self.item()["exceptions"] = [dict(date="2099-01-03", start="20:00", type="cancelled")]
        self.log(["event:power-hours:2099-01-03T20:00"], ["https://x.com/FortniteStatus/status/1"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_absage_mit_einer_fremden_quelle(self):
        o = self.plan(); self.item()["exceptions"] = [dict(date="2099-01-03", start="20:00", type="cancelled")]; self.log(["event:power-hours:2099-01-03T20:00"], [E1]); self.assertFalse(self.run_from(o))
    def test_sondertermin_mit_zwei_quellen(self):
        o = self.plan(); self.item()["exceptions"] = [dict(date="2099-01-04", start="10:00", type="extra", minutes=60)]; self.log(["event:power-hours:2099-01-04T10:00"]); self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_alte_ausnahme_aufraeumen(self): o = self.plan([dict(date="2020-01-04", start="20:00", type="cancelled")]); self.item()["exceptions"] = []; self.assertTrue(self.run_from(o), getattr(self, "out", ""))
    def test_kuenftige_absage_nicht_still_entfernen(self): o = self.plan([dict(date="2099-01-03", start="20:00", type="cancelled")]); self.item()["exceptions"] = []; self.assertFalse(self.run_from(o))
    def test_herkunft(self):
        self.assertEqual("epic", origin("https://x.com/FortniteStatus/status/1")); self.assertIsNone(origin("https://x.com/leaker/1"))
        self.assertEqual("spritechecklist", origin("https://github.com/fortnitespritechecklist/x"))
        self.assertEqual("epic", origin("https://forums.unrealengine.com/t/x")); self.assertIsNone(origin("http://esports.gg"))
