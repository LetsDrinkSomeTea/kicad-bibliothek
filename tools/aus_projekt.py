#!/usr/bin/env python3
"""Übernimmt die Bauteile eines KiCad-Projekts als „atomare“ Symbole in ldst.kicad_sym.

Atomar heißt: Symbol, Footprint, Hersteller-Teilenummer (MPN) und LCSC-Nummer gehören fest zusammen.
Quelle der Grafik ist das im Schaltplan eingebettete Symbol (lib_symbols), also auch für Symbole aus
Stock-Bibliotheken oder alten Importen. Vorhandene Symbole bleiben, außer mit --ersetzen.
Danach prüfen: Pins des Symbols = Pads des Footprints (tools/pruefen.py).

    python3 tools/aus_projekt.py --sch a.kicad_sch [b.kicad_sch ...] --bom a_bom.csv [b_bom.csv ...] \
        [--mpn lcsc-bom.csv] [--fp-lib waage]

BOM-CSV: Spalten Referenz, Wert, Footprint, LCSC (wie KiCad-BOM-Export der Projekte), Referenzen kommagetrennt.
MPN-CSV: LCSC-BOM-Format (Spalten "LCSC Part Number", "Manufacture Part Number").
"""
import argparse
import copy
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Str, Sym, find, findall, load, loads, prop, save, walk  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'ldst.kicad_sym')
KEEP = {'Reference', 'Value', 'Footprint', 'Datasheet', 'Description', 'ki_keywords', 'ki_fp_filters'}


def name_for(val, fp, mpn, ref):
    """Bauteilname in der Bibliothek: Passive nach Wert und Größe, alles andere nach MPN."""
    size = re.search(r'_(\d{4})_\d{4}Metric', fp)
    kind = re.match(r'[A-Z]+', ref).group(0)
    if kind in ('R', 'C', 'FB', 'L') and size:
        return f"{'FB' if kind == 'FB' else kind}_{val.replace('@', '_').replace('/', '_')}_{size.group(1)}"
    n = mpn or val
    return re.sub(r'[^A-Za-z0-9._+-]+', '_', n).strip('_')


def instances(sch_files):
    """Referenz -> (lib_id, lib_symbols-Eintrag)"""
    out = {}
    projekte = {os.path.basename(f)[:-10] for f in sch_files
                if os.path.exists(f[:-10] + '.kicad_pro')}
    for f in sch_files:
        tree = load(f)
        root = tree[0] if isinstance(tree[0], list) else tree
        libsyms = {s[1]: s for s in findall(find(root, 'lib_symbols') or [], 'symbol')}
        for s in findall(root, 'symbol'):
            lid = find(s, 'lib_id')
            if not lid:
                continue
            # Referenz aus den Instanzen (hierarchische Blätter), sonst aus der Eigenschaft
            # (veraltete Instanzen anderer Projekte, z. B. project "", werden ignoriert)
            refs = set()
            for pr in findall(find(s, 'instances') or [], 'project'):
                if str(pr[1]) in projekte:
                    refs |= {str(w[1]) for w in walk(pr) if w and w[0] == 'reference'}
            refs = refs or {str(prop(s, 'Reference')[2])}
            for r in refs:
                if not r.endswith('?'):
                    out[r] = (str(lid[1]), libsyms.get(lid[1]))
    return out


def stock(libid):
    lib, n = libid.split(':')
    d = os.path.join(os.path.expanduser(os.environ.get('KICAD_STOCK', '~/opt/kicad-stock')), 'symbols')
    for x in findall(load(os.path.join(d, lib + '.kicad_sym')), 'symbol'):
        if x[1] == n:
            return libid, x
    raise KeyError(libid)


def atomic(src, libid, name, val, fp, lcsc, mpn):
    s = copy.deepcopy(src)
    base = libid.split(':', 1)[1]
    s[1] = Str(name)
    for sub in findall(s, 'symbol'):
        if sub[1].startswith(base):
            sub[1] = Str(name + sub[1][len(base):])
    for p in list(findall(s, 'property')):
        if p[1] not in KEEP:
            s.remove(p)
    def setp(k, v, hide=True):
        p = prop(s, k)
        if p is None:
            p = loads(f'(property "{k}" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
            last = max(i for i, e in enumerate(s) if isinstance(e, list) and e[0] == 'property')
            s.insert(last + 1, p)
        p[2] = Str(v)
    passiv = re.match(r'(R|C|FB|L)_', name)
    setp('Value', val if passiv or not mpn or mpn.startswith(val) else mpn)
    setp('Footprint', fp)
    setp('Datasheet', f'https://www.lcsc.com/product-detail/{lcsc}.html' if lcsc else '')
    setp('LCSC', lcsc)
    setp('MPN', mpn)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sch', nargs='+', required=True)
    ap.add_argument('--bom', nargs='+', required=True)
    ap.add_argument('--mpn')
    ap.add_argument('--ersetzen', action='store_true', help='vorhandene Symbole gleichen Namens überschreiben')
    ap.add_argument('--fp-lib', default=None, help='Footprint-Bibliothek im Projekt, wird zu ldst: umbenannt')
    a = ap.parse_args()

    mpn = {}
    if a.mpn:
        for r in csv.DictReader(open(a.mpn)):
            mpn[r['LCSC Part Number']] = r['Manufacture Part Number']
    inst = instances(a.sch)
    lib = load(LIB)
    have = {s[1]: s for s in findall(lib, 'symbol')}
    neu = 0
    for b in a.bom:
        for r in csv.DictReader(open(b)):
            if not r['LCSC']:
                continue
            refs = [x.strip() for x in r['Referenz'].split(',') if x.strip() in inst and inst[x.strip()][1] is not None]
            # Symbole aus alten Eagle-Importen nur, wenn es nichts anderes gibt; Passive dann aus der Stock-Bibliothek
            gut = [x for x in refs if 'eagle' not in inst[x][0].lower()]
            ref = (gut or refs or [r['Referenz'].split(',')[0].strip()])[0]
            if not gut and re.match(r'(R|C)\d', ref):
                inst[ref] = stock('Device:' + ref[0])
            if ref not in inst or inst[ref][1] is None:
                print(f'übersprungen: {ref} ({r["Wert"]}) – kein Symbol im Schaltplan', file=sys.stderr)
                continue
            fp = r['Footprint']
            if a.fp_lib and fp.startswith(a.fp_lib + ':'):
                fp = 'ldst:' + fp.split(':', 1)[1]
            m = mpn.get(r['LCSC'], '')
            n = name_for(r['Wert'], fp, m, ref)
            s = atomic(inst[ref][1], inst[ref][0], n, r['Wert'], fp, r['LCSC'], m)
            if n in have and not a.ersetzen:
                continue  # gepflegte Symbole bleiben (z. B. USB-C mit passendem 16-Pin-Symbol)
            if n in have:
                lib[lib.index(have[n])] = s
            else:
                lib.append(s)
                neu += 1
            have[n] = s
    syms = sorted(findall(lib, 'symbol'), key=lambda s: s[1].lower())
    lib = [e for e in lib if not (isinstance(e, list) and e[0] == 'symbol')] + syms
    save(LIB, lib)
    print(f'{len(syms)} Symbole in ldst.kicad_sym ({neu} neu)')


if __name__ == '__main__':
    main()
