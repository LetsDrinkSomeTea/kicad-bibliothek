#!/usr/bin/env python3
"""Prüft die Bibliothek: Footprint vorhanden, jeder Symbol-Pin hat ein Pad, LCSC/MPN gesetzt."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import find, findall, load, prop, walk  # noqa: E402

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fehler = 0
for s in findall(load(os.path.join(R, 'ldst.kicad_sym')), 'symbol'):
    g = lambda k: str((prop(s, k) or [0, 0, ''])[2])
    fp = g('Footprint')
    f = os.path.join(R, 'ldst.pretty', fp.split(':')[-1] + '.kicad_mod')
    if not fp.startswith('ldst:') or not os.path.exists(f):
        print(f'{s[1]}: Footprint {fp!r} nicht in ldst.pretty'); fehler += 1; continue
    pins = {str(find(w, 'number')[1]) for w in walk(s) if w and w[0] == 'pin'}
    pads = set(re.findall(r'\(pad "([^"]+)"', open(f).read()))
    if pins - pads:
        print(f'{s[1]}: Pins ohne Pad {sorted(pins - pads)}'); fehler += 1
    if pads - pins:
        print(f'{s[1]}: (Hinweis) Pads ohne Pin {sorted(pads - pins)}')
    if not g('LCSC') and not g('MPN'):
        print(f'{s[1]}: (Hinweis) ohne LCSC/MPN')
print('OK' if not fehler else f'{fehler} Fehler')
sys.exit(1 if fehler else 0)
