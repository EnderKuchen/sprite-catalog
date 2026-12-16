# sprite-catalog

Versionierte Liste der sammelbaren Fortnite-Geister (Sprites) für die App Sprite Tracker. Inoffiziell, keine Verbindung zu Epic Games. Enthält nur Fakten und eigene Symbole, keine Originalgrafiken und keine persönlichen Daten.

## Pflege

1. `catalog.json` ändern.
2. `catalogVersion` erhöhen (Schema `JJJJMMTTnn`) sowie `publishedAt`, `checkedAt` und `gameVersion` anpassen.
3. `python3 validate.py` muss ohne Fehler durchlaufen.

**Grundsatz:** Nichts erfinden. `verified` nur, wenn mindestens zwei unabhängige Quellen übereinstimmen, sonst `single_source`. Ohne Beleg bleibt das Feld leer (`null`).

| Vorhaben | Vorgehen |
|---|---|
| Neuer Geist | Eintrag in `sprites` mit neuer, dauerhafter `id` |
| Neue Variante | Typ in `variantTypes`, dann beim Geist unter `appearances[].variants` |
| Neue Season | Eintrag in `seasons`, `end` der alten setzen, `currentSeasonId` ändern. Die alte Season wandert von selbst ins Archiv |
| Rückkehrer | Beim Geist einen weiteren Eintrag in `appearances` ergänzen, den alten behalten |
| Umbenennung | `idAliases`: `{"alte-id": "neue-id"}`. So zieht der Fortschritt mit um |
| Nachweislich falscher Eintrag | Entfernen und ID in `rejected` aufnehmen |
