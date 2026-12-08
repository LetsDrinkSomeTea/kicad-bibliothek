# kicad-bibliothek

Gemeinsame KiCad-Bibliothek (KiCad 10) für meine Platinen: Symbole, Footprints, 3D-Modelle und die
Erfahrungswerte für die JLCPCB-Bestückung. Nickname in KiCad: **`ldst`**. Alle Teile: [KATALOG.md](KATALOG.md).

| Pfad | Inhalt |
|---|---|
| `ldst.kicad_sym` | **atomare** Symbole: Footprint, MPN und LCSC-Nummer sind fest eingetragen |
| `ldst.pretty/` | Footprints: eigene/LCSC-Teile und Kopien der genutzten KiCad-Stock-Footprints |
| `3dmodels/` | 3D-Modelle zu eigenen Footprints |
| `jlc-drehung.csv` | Drehkorrektur für die JLC-Bestückung (CPL) je LCSC-Teil oder Footprint, mit Prüfdatum |
| `tools/` | `aus_projekt.py` (Bauteile eines Projekts übernehmen), `pruefen.py` (Pins ↔ Pads, Footprints vorhanden), `katalog.py` (KATALOG.md erzeugen) |

## In einem Projekt einbinden

Als git-Submodul, so ist das Projekt auf einem festen Stand eingefroren und auch für andere vollständig:

```sh
git submodule add https://github.com/LetsDrinkSomeTea/kicad-bibliothek.git pcb/lib/ldst
```

Die KiCad-Projekte liegen dabei in einem Unterordner daneben (`pcb/<platine>/`), denn Footprints verweisen auf
3D-Modelle über `${KIPRJMOD}/../lib/ldst/3dmodels/`. Bibliothekstabellen im Projektordner:

```
(fp_lib_table (version 7)
  (lib (name "ldst") (type "KiCad") (uri "${KIPRJMOD}/../lib/ldst/ldst.pretty") (options "") (descr "")))
(sym_lib_table (version 7)
  (lib (name "ldst") (type "KiCad") (uri "${KIPRJMOD}/../lib/ldst/ldst.kicad_sym") (options "") (descr "")))
```

Klonen mit `git clone --recursive`, oder danach `git submodule update --init`. Neue Bibliotheksstände holt man
bewusst: `git -C pcb/lib/ldst pull` und den neuen Stand im Projekt committen.

Warum Kopien von Stock-Footprints? Projekte bleiben ohne installierte KiCad-Bibliotheken prüfbar (DRC/ERC in
CI oder headless), und ein Footprint ändert sich nicht unbemerkt mit einem KiCad-Update.

## Regeln

- **Format:** KiCad 10 stabil. Dateien aus einem KiCad-Nightly vor dem Commit nicht speichern
  (Prüfen: `docker run --rm -v $PWD:/bib kicad/kicad:10.0 kicad-cli sym export svg -o /tmp /bib/ldst.kicad_sym`).
- **Neues Teil:** Footprint gegen das Datenblatt prüfen (Pin 1, Pad-Maße, Polung), Symbol mit `Footprint`, `MPN`,
  `LCSC` und `Datasheet` anlegen, `python3 tools/pruefen.py && python3 tools/katalog.py` ausführen.
- **Aus einem Projekt übernehmen:** `python3 tools/aus_projekt.py --sch … --bom … --mpn … --fp-lib <alter-nickname>`.
- **JLC-Drehung:** nach jeder Bestellung die Bestückungsvorschau mit `jlc-drehung.csv` abgleichen; ein Eintrag
  `lcsc` gilt vor `footprint`, leeres Prüfdatum = geschätzt. Teile ohne Eintrag brauchen 0°
  (geprüft u. a. BH-AAA-B5BA021, MLT-8530, 1N4148W, B5819W, TYPE-C-31-M-12, TS-1187A, ESP32-C3-MINI-1, SK12D07VG5).

## Lizenz

CC BY-SA 4.0 mit Ausnahme für Designs, die die Bibliothek verwenden: [LICENSE.md](LICENSE.md).
