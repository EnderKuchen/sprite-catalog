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
    def test_version_muss_steigen(self): self.n["catalogVersion"] -= 1; self.bad()
    def test_variante_mit_zwei_quellen(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"]); self.ok()
    def test_eine_quelle_reicht_nicht(self): self.cur("fin")["variants"].append("gold"); self.log(["fin/gold"], [E1]); self.bad()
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
    def test_herkunft(self):
        self.assertEqual("epic", origin("https://x.com/FortniteStatus/status/1")); self.assertIsNone(origin("https://x.com/leaker/1"))
        self.assertEqual("spritechecklist", origin("https://github.com/fortnitespritechecklist/x"))
        self.assertEqual("epic", origin("https://forums.unrealengine.com/t/x")); self.assertIsNone(origin("http://esports.gg"))
