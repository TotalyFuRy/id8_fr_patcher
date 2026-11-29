#!/usr/bin/env python3
"""Applique un lot de traductions par phrase (dict P : japonais sans espaces/codes
de fin -> français) à exe_fr.json. Conserve les espaces de fin et les codes
d'erreur $t…$p[8](NNN)$p$t. Vérifie que les codes $… et %… sont identiques."""
import json, re, runpy, sys
lot, js = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'exe_fr.json'
P = runpy.run_path(lot)['P']
E = json.load(open(js, encoding='utf-8'))
codes = lambda s: [c for c in re.findall(r'\$[a-z](?:\[[^\]]*\])?|%[0-9]*l?[dsx]', s) if c[:2] not in ('$x', '$y', '$t')]
n = 0; used = set()
for x in E:
    if x['fr']:
        continue
    m = re.match(r'^(.*?)(\s*(?:\$t\[[^\]]*\]\$p\[8\]\([0-9]+\)\$p\$t)?\s*)$', x['ja'], re.S)
    core, tail = m.group(1), m.group(2)
    if core in P:
        fr = P[core]
        assert codes(core) == codes(fr), (core, fr)
        x['fr'] = fr + tail; n += 1; used.add(core)
json.dump(E, open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{n} lignes traduites ; phrases du lot jamais utilisées : {sorted(set(P) - used)}')
