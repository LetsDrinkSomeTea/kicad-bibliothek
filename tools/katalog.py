#!/usr/bin/env python3
"""Schreibt KATALOG.md aus ldst.kicad_sym, ldst.pretty und jlc-drehung.csv."""
import csv, glob, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import findall, load, prop  # noqa: E402

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = os.path.join(os.path.expanduser(os.environ.get('KICAD_STOCK', '~/opt/kicad-stock')), 'footprints')
stock = {os.path.basename(f)[:-10]: os.path.basename(os.path.dirname(f))[:-7]
         for f in glob.glob(os.path.join(STOCK, '*.pretty', '*.kicad_mod'))}
rot = list(csv.DictReader(open(os.path.join(R, 'jlc-drehung.csv'))))


def drehung(lcsc, fp):
    for r in rot:
        if (r['Art'] == 'lcsc' and r['Muster'] == lcsc) or (r['Art'] == 'footprint' and re.search(r['Muster'], fp)):
            return f"{r['Korrektur']}°" + ('' if r['geprüft'] else ' ?')
    return '0°'


L = ['# Katalog', '', 'Erzeugt mit `python3 tools/katalog.py`. Nicht von Hand ändern.', '',
     '## Bauteile (atomar: Symbol + Footprint + MPN + LCSC)', '',
     '| Symbol | Wert | Footprint | MPN | LCSC | JLC-Drehung |', '|---|---|---|---|---|---|']
for s in sorted(findall(load(os.path.join(R, 'ldst.kicad_sym')), 'symbol'), key=lambda s: s[1].lower()):
    g = lambda k: str((prop(s, k) or [0, 0, ''])[2])
    c, fp = g('LCSC'), g('Footprint').split(':')[-1]
    L.append(f"| `{s[1]}` | {g('Value')} | `{fp}` | {g('MPN')} | "
             f"{f'[{c}](https://www.lcsc.com/product-detail/{c}.html)' if c else '–'} | {drehung(c, fp) if c else '–'} |")
L += ['', '## Footprints', '', '| Footprint | Herkunft | 3D-Modell |', '|---|---|---|']
for f in sorted(glob.glob(os.path.join(R, 'ldst.pretty', '*.kicad_mod'))):
    n = os.path.basename(f)[:-10]
    m = re.search(r'\(model "([^"]+)"', open(f).read())
    mod = '–' if not m else ('ldst `3dmodels/`' if '/lib/ldst/' in m.group(1) else
                             'KiCad-Stock' if 'KICAD10_3DMODEL_DIR' in m.group(1) else m.group(1).split('/')[0])
    L.append(f"| `{n}` | {'Kopie KiCad 10 (' + stock[n] + ')' if n in stock else 'eigen / LCSC'} | {mod} |")
open(os.path.join(R, 'KATALOG.md'), 'w').write('\n'.join(L) + '\n')
print(f'KATALOG.md: {len(L)} Zeilen')
