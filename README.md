# sprite-catalog

Versionierte Liste der sammelbaren Fortnite-Geister (Sprites) für die App Sprite Tracker. Inoffiziell, keine Verbindung zu Epic Games. Enthält nur Fakten und eigene Symbole, keine Originalgrafiken und keine persönlichen Daten.

## Pflege

Eine geplante Aufgabe recherchiert täglich und trägt Änderungen ein. Von Hand geht es genauso:

1. `catalog.json` ändern.
2. `catalogVersion` erhöhen (Schema `JJJJMMTTnn`), `publishedAt` auf die aktuelle UTC-Zeit setzen, `checkedAt` und `gameVersion` anpassen.
3. Bei inhaltlichen Änderungen einen Eintrag vorn in `changelog` ergänzen.
4. `./publish.sh --dry-run` prüft alles, `./publish.sh "Kurzbeschreibung"` veröffentlicht.

**Grundsatz:** Nichts erfinden. In `sprites` steht nur, was mindestens zwei unabhängige Seiten bestätigen. Für neue Geister und neue Varianten genügt eine offizielle Epic-Quelle, die das Erscheinen im Spiel ausdrücklich nennt. Alles andere gehört nach `pending`. Bei Fähigkeit und Fundort ist eine einzelne Quelle erlaubt, dann aber mit `single_source`. Ohne Beleg bleibt das Feld `null`. Texte immer selbst formulieren, nie abschreiben.

| Vorhaben | Vorgehen | Schlüssel im Änderungsprotokoll |
|---|---|---|
| Neuer Geist | Eintrag in `sprites` mit neuer, dauerhafter `id` | `id` und je Variante `id/variante` |
| Neue Variante | Bei Bedarf Typ in `variantTypes`, dann unter `appearances[].variants` | `id/variante` |
| Aus der Season entfernt | In der laufenden `appearances` die Varianten zusätzlich unter `removed` nennen, nie löschen. Die App verschiebt sie ins Archiv | `id/variante:removed` |
| Wieder erhältlich | Aus `removed` nehmen | `id/variante:back` |
| Neue Season | Eintrag in `seasons`, `end` der alten setzen, `currentSeasonId` ändern. Die alte wandert von selbst ins Archiv | `season:id`, `current:id` |
| Rückkehrer | Weiteren Eintrag in `appearances` ergänzen, alte behalten | je Variante `id/variante` |
| Umbenennung | `idAliases`: `{"alte-id": "neue-id"}`. So zieht der Fortschritt mit um | `rename:alte-id` |
| Neuer Anzeigename | `name` ändern, `id` behalten. Der frühere Name muss in `altNames` stehen, dann findet ihn die Suche weiter | `id:name` |
| Weiterer Suchbegriff | In `altNames` ergänzen, nie löschen | `id:altNames` |
| Position im Spiel | `deck` am Geist oder Variantentyp, `position` in `appearances`, wenn die Season damals anders zählte | `id:deck`, `variant:id:deck`, `id:position:season` |
| Korrektur | Feld ändern | `id:feld` |
| Noch unbestätigt | Eintrag in `pending` | keiner |
| Widerlegter Fund | Aus `pending` nehmen und Schlüssel in `rejected` aufnehmen | keiner |

## Anzeigenamen

Anzeigenamen legt der Betreiber fest. Abweichende Schreibweisen auf anderen Seiten sind kein Grund, `name` zu ändern. Sie werden nur gemeldet. Am 17.12.2026 festgelegt: `grim-reaper` heißt „Grim“ und `jazz-jackrabbit` heißt „Jackrabbit“, die früheren Namen stehen in `altNames`.

## Feste Reihenfolge

```json
"deck": {"number": 80, "verification": "verified", "sources": ["weirdgloop", "spritebroker"], "checkedAt": "2026-12-17"}
```

- `number` ist die Nummer im Sprite Deck des Spiels, nie eine Schätzung. Ohne jede Quelle bleibt `deck` weg. Die App stellt den Geist dann ans Ende und nennt ihn „ungeprüft“.
- `verified` nur, wenn zwei voneinander unabhängige Seiten dieselbe Nummer nennen. Nennt sie nur eine, gilt `unverified`.
- Jede Position nennt ihre Quellen (IDs aus `sources`) und das Prüfdatum. Jede neue Position steht im Änderungsprotokoll.
- Belegte Positionen sind fest und lassen sich weder ändern noch löschen. Ungeprüfte dürfen nur durch belegte ersetzt werden. Nummeriert Epic neu, entscheidet ein Mensch.
- `orderVerification` an der Season sagt, ob die damalige Reihenfolge belegt ist, mit `orderSources` und `orderCheckedAt`. Schlüssel: `order:season`.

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

`check_update.py` setzt die Regeln durch: Bestätigtes lässt sich nicht löschen, jede Änderung braucht Belege von zwei verschiedenen Seiten (neue Geister und Varianten: Epic allein genügt), soziale Medien zählen nicht (außer offizielle Epic-Konten), und auffällig große Änderungen werden abgelehnt.

## Events

Wiederkehrende Ingame-Events für Geister (keine Turniere, keine Rette-die-Welt-Power-Hours). Die App rechnet die Termine selbst aus und zeigt sie in `timeZone` an, Sommer- und Winterzeit inklusive.

```json
"events": {"timeZone": "Europe/Berlin", "items": [
  {"id": "power-hours", "name": "Power Hours", "info": "…",
   "windows": [{"day": "sat", "start": "20:00", "minutes": 120}, {"day": "sun", "start": "03:00", "minutes": 120}],
   "exceptions": [{"date": "2026-12-26", "start": "20:00", "type": "cancelled", "note": "…"},
                  {"date": "2026-12-27", "start": "10:00", "type": "extra", "minutes": 60, "note": "…"}]}]}
```

- `windows` ist der feste Wochenplan. Ihn legt nur der Betreiber fest: Änderungen an `name`, `info`, `windows` oder `timeZone` brauchen im Änderungsprotokoll den Schlüssel `event:id` mit `"by": "betreiber"`. Events werden nie gelöscht.
- `exceptions`: `cancelled` sagt einen regulären Termin ab (Datum und Start des regulären Termins), `extra` ist ein zusätzlicher Termin mit eigener Dauer. Schlüssel `event:id:JJJJ-MM-TTTHH:MM`, Beleg von Epic oder von zwei unabhängigen Seiten. Vergangene Ausnahmen dürfen ohne Beleg entfernt werden.
- Eine Verschiebung ist eine Absage plus ein Sondertermin.
