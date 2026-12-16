# sprite-catalog

Versionierte Liste der sammelbaren Fortnite-Geister (Sprites) für die App Sprite Tracker. Inoffiziell, keine Verbindung zu Epic Games. Enthält nur Fakten und eigene Symbole, keine Originalgrafiken und keine persönlichen Daten.

## Pflege

Eine geplante Aufgabe recherchiert täglich und trägt Änderungen ein. Von Hand geht es genauso:

1. `catalog.json` ändern.
2. `catalogVersion` erhöhen (Schema `JJJJMMTTnn`), `publishedAt` auf die aktuelle UTC-Zeit setzen, `checkedAt` und `gameVersion` anpassen.
3. Bei inhaltlichen Änderungen einen Eintrag vorn in `changelog` ergänzen.
4. `./publish.sh --dry-run` prüft alles, `./publish.sh "Kurzbeschreibung"` veröffentlicht.

**Grundsatz:** Nichts erfinden. In `sprites` steht nur, was mindestens zwei unabhängige Seiten bestätigen. Alles andere gehört nach `pending`. Bei Fähigkeit und Fundort ist eine einzelne Quelle erlaubt, dann aber mit `single_source`. Ohne Beleg bleibt das Feld `null`. Texte immer selbst formulieren, nie abschreiben.

| Vorhaben | Vorgehen | Schlüssel im Änderungsprotokoll |
|---|---|---|
| Neuer Geist | Eintrag in `sprites` mit neuer, dauerhafter `id` | `id` und je Variante `id/variante` |
| Neue Variante | Bei Bedarf Typ in `variantTypes`, dann unter `appearances[].variants` | `id/variante` |
| Aus der Season entfernt | In der laufenden `appearances` die Varianten zusätzlich unter `removed` nennen, nie löschen. Die App verschiebt sie ins Archiv | `id/variante:removed` |
| Wieder erhältlich | Aus `removed` nehmen | `id/variante:back` |
| Neue Season | Eintrag in `seasons`, `end` der alten setzen, `currentSeasonId` ändern. Die alte wandert von selbst ins Archiv | `season:id`, `current:id` |
| Rückkehrer | Weiteren Eintrag in `appearances` ergänzen, alte behalten | je Variante `id/variante` |
| Umbenennung | `idAliases`: `{"alte-id": "neue-id"}`. So zieht der Fortschritt mit um | `rename:alte-id` |
| Korrektur | Feld ändern | `id:feld` |
| Noch unbestätigt | Eintrag in `pending` | keiner |
| Widerlegter Fund | Aus `pending` nehmen und Schlüssel in `rejected` aufnehmen | keiner |

Beispiele:

```json
{"version": 2026121701, "date": "2026-12-17", "gameVersion": "v44.10", "changes": [
  {"text": "Neuer Geist: Name (Normal, Infinite)", "keys": ["name", "name/normal", "name/infinite"],
   "evidence": ["https://seite-a.example/…", "https://seite-b.example/…"]}]}
```

```json
{"id": "name", "name": "Name", "season": "inf-s1", "variants": ["normal"],
 "source": "Seite A", "sourceUrl": "https://seite-a.example/…", "seenOn": "2026-12-17"}
```

`check_update.py` setzt die Regeln durch: Bestätigtes lässt sich nicht löschen, jede Änderung braucht Belege von zwei verschiedenen Seiten, soziale Medien zählen nicht (außer offizielle Epic-Konten), und auffällig große Änderungen werden abgelehnt.
