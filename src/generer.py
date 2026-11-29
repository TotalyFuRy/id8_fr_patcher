#!/usr/bin/env python3
"""Génération complète de la traduction depuis VOTRE copie du jeu, puis du patch.

  python generer.py "<dossier du jeu>" [--sortie id8_fr.id8patch]

Étapes : extraction (si src/extracted/ manque) -> textures (src/tex_fr/) -> archives
d'interface -> exécutable (UTF-16 puis Shift-JIS) -> bulles du mode histoire -> fichiers des
voitures -> .ini de data/GAME -> patch. Tout est écrit dans src/ (build/, tex_fr/),
jamais dans le dossier du jeu : les originaux (ou leurs sauvegardes .orig) sont seulement lus.

Prérequis : Python 3, Pillow (pip install pillow), polices dans src/fonts/ ou installées
sur le système (Komika Axis, Komika Text Bold Italic, Montserrat).
"""
import argparse, hashlib, os, subprocess, sys

ICI = os.path.dirname(os.path.abspath(__file__))
EXE_SHA = 'ce8e3c35cf41b08c922e42400187ddd525d27c2f1aae6d634659f918c63d7fec'   # exe SBZZ d'origine
ATLAS_COURSE = [('CRSmain010_decision_body_n_D8', 'decision'),      # bandeaux de course
                ('CRSmain010_decision_grow_n_D8', 'decision_lueur'),
                ('RACopen010_course_body_n_D7', 'open')]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def trouver_exe(jeu):
    """Exécutable d'origine, quel que soit son nom (_redumped_, _dumped_)."""
    for nom in sorted(os.listdir(jeu)):
        if nom.lower().endswith('.exe'):
            p = os.path.join(jeu, nom)
            src = p + '.orig' if os.path.exists(p + '.orig') else p
            if os.path.getsize(src) == 25677824 and sha(src) == EXE_SHA:
                return nom, src
    sys.exit("Exécutable SBZZ d'origine introuvable dans " + jeu)


def lancer(*args):
    print('>', ' '.join(os.path.basename(a) if os.sep in a else a for a in args), flush=True)
    subprocess.run([sys.executable, '-I'] + list(args), cwd=ICI, check=True)


def main():
    ap = argparse.ArgumentParser(description='Génération de la traduction et du patch')
    ap.add_argument('jeu', help='dossier du jeu (contient data/)')
    ap.add_argument('--sortie', default=os.path.join(ICI, 'id8_fr.id8patch'))
    a = ap.parse_args()
    J = os.path.abspath(a.jeu)
    G, D = os.path.join(J, 'data'), os.path.join(J, 'data', 'DEMO')
    B = os.path.join(ICI, 'build')
    t = lambda *p: os.path.join(ICI, 'tools', *p)
    exe_nom, exe_src = trouver_exe(J)

    if not os.path.isdir(os.path.join(ICI, 'extracted')):
        lancer(os.path.join(ICI, 'extraire.py'), J)
    os.makedirs(os.path.join(ICI, 'tex_fr'), exist_ok=True)
    os.makedirs(B, exist_ok=True)
    # 1. textures d'interface -> tex_fr/
    lancer(t('tex_titres.py'), 'tex_fr')
    for nom, mode in ATLAS_COURSE:
        tmp = os.path.join(B, nom + '.orig.png')
        lancer(t('tex_extraire.py'), 'png', nom, tmp)
        lancer(t('tex_course.py'), tmp, os.path.join('tex_fr', nom + '.png'), '-', mode)
        os.remove(tmp)
    # 2. archives d'interface (textes + textures)
    lancer(t('ui_text.py'), 'build', G, 'ui_fr.json', B)
    # 3. exécutable : UTF-16 puis Shift-JIS
    exe_out = os.path.join(B, exe_nom)
    lancer(t('exe_text.py'), 'build', exe_src, 'exe_fr.json', exe_out)
    lancer(t('exe_sjis.py'), 'appliquer', exe_out)
    # 4. bulles du mode histoire
    lancer(t('bulles_dessin.py'), 'build', D, 'bulles_fr.json', B)
    # 5. fichiers des voitures, 6. .ini de data/GAME
    lancer(t('csv_text.py'), 'build', G, 'csv_fr.json', os.path.join(B, 'CAR_INFO'))
    lancer(t('ini_text.py'), 'build', G, 'ini_fr.json', os.path.join(B, 'GAME'))
    # 7. patch (différences seulement)
    lancer(t('faire_patch.py'), J, B, os.path.abspath(a.sortie), exe_nom)


if __name__ == '__main__':
    main()
