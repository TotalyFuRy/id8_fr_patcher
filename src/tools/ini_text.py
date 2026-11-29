#!/usr/bin/env python3
"""Textes des .ini UTF-8 de data/GAME (missions, rivaux, événements…) : lignes « Clé = valeur ».

  ini_text.py build <dossier data du jeu> <ini_fr.json> <sortie (build/GAME)>

ini_fr.json : {"<fichier dans data/GAME>": {"cles": ["Text01", …],
                "textes": {"japonais": "français"}, "regles": [["regex", "remplacement"], …]}}
Une valeur est traduite par « textes » si elle y est, sinon par la première règle qui
s'applique à toute la valeur. Le reste du fichier (commentaires, fins de ligne) est gardé.
"""
import json, os, re, sys


def build(data, tr, sortie):
    T = json.load(open(tr, encoding='utf-8'))
    os.makedirs(sortie, exist_ok=True)
    for nom, cfg in T.items():
        src = os.path.join(data, 'GAME', nom)
        if os.path.exists(src + '.orig'):
            src += '.orig'
        texte = open(src, 'rb').read().decode('utf-8')
        cles = '|'.join(map(re.escape, cfg['cles']))
        n = [0, 0]

        def rempl(m):
            v = m.group(3)
            fr = cfg.get('textes', {}).get(v)
            if fr is None:
                for rx, rp in cfg.get('regles', []):
                    if re.fullmatch(rx, v):
                        fr = re.sub(rx, rp, v); break
            if fr is None:
                if re.search('[぀-ヿ一-鿿]', v):
                    n[1] += 1; print(f'  {nom} : non traduit « {v} »')
                return m.group(0)
            n[0] += 1
            return m.group(1) + m.group(2) + fr
        texte = re.sub(r'(?m)^((?:%s)\s*)(=\s*)([^\r\n]*)' % cles, rempl, texte)
        open(os.path.join(sortie, nom), 'wb').write(texte.encode('utf-8'))
        print(f'{nom} : {n[0]} valeurs traduites, {n[1]} restées en japonais')


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4])
