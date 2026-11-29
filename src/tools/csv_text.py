#!/usr/bin/env python3
"""Textes des fichiers de voitures (data/CAR/info_csv/utf8_jp_*.txt, UTF-8 — c'est la
version lue par le jeu ; les fichiers sans préfixe en Shift-JIS ne sont pas utilisés).
Champs séparés par « , », ligne terminée par « ; » : le français ne doit contenir ni
virgule ni point-virgule. « $n » = retour à la ligne.

  csv_text.py build <dossier data du jeu> <traductions.json> <sortie (build/CAR_INFO)>

traductions.json : {"<type de fichier>": {"<n° de champ>": {"japonais": "français"}}}
ex. {"car_tuning_info.txt": {"3": {"タワーバー": "Barre anti-rapprochement"}}}
Les fichiers sont lus depuis les .orig s'ils existent (installation précédente).
"""
import json, os, re, sys


def type_de(nom):
    return re.sub(r'^utf8_jp_([A-Z0-9]+_)?', '', nom)


def build(data, tr_path, sortie):
    T = json.load(open(tr_path, encoding='utf-8'))
    for typ, champs in T.items():
        for k, d in champs.items():
            for ja, fr in d.items():
                assert fr == '' or not re.search('[,;]', fr), f'« {fr} » : virgule ou point-virgule interdit'
                assert ja.count('$n') >= 0
    dossier = os.path.join(data, 'CAR', 'info_csv')
    os.makedirs(sortie, exist_ok=True)
    n_fic = n_rem = 0
    for nom in sorted(os.listdir(dossier)):
        if not nom.startswith('utf8_jp_') or not nom.endswith('.txt'):
            continue
        champs = T.get(type_de(nom))
        if not champs:
            continue
        src = os.path.join(dossier, nom + '.orig')
        if not os.path.exists(src):
            src = os.path.join(dossier, nom)
        brut = open(src, 'rb').read().decode('utf-8')
        lignes = brut.split('\n')
        modif = False
        for i, l in enumerate(lignes):
            if l.startswith('//'):
                continue
            fin = re.search(r';?\r?$', l).group()
            corps = l[:len(l) - len(fin)] if fin else l
            cs = corps.split(',')
            for k, d in champs.items():
                k = int(k)
                if k < len(cs) and d.get(cs[k]):
                    cs[k] = d[cs[k]]; modif = True; n_rem += 1
            lignes[i] = ','.join(cs) + fin
        if modif:
            open(os.path.join(sortie, nom), 'wb').write('\n'.join(lignes).encode('utf-8'))
            n_fic += 1
    print(f'{n_rem} champs traduits dans {n_fic} fichiers -> {sortie}')


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4])
