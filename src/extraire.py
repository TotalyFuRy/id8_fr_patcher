#!/usr/bin/env python3
"""Extrait depuis VOTRE copie du jeu ce dont les outils de traduction ont besoin.
Rien de ce qui est extrait ne doit être versionné (voir .gitignore).

  python extraire.py "<dossier du jeu>"            écrans d'interface -> src/extracted/
  python extraire.py "<dossier du jeu>" --png      + toutes les textures en PNG -> src/textures/

Les archives sont lues depuis les sauvegardes .orig si elles existent (jeu déjà patché),
sinon depuis les fichiers du jeu. Il faut la version japonaise SBZZ d'origine.
Dépendance pour --png : Pillow (pip install pillow).
"""
import argparse, hashlib, io, os, sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, 'tools'))
import xaf

ARCHIVES = ['ACROBATA', 'ACROBATA_PATCH']
# empreintes SHA-256 des archives japonaises d'origine (SBZZ)
EMPREINTES = {
    'ACROBATA': '661ccfac77b75ef66c4ea077d955e77525a78573d0b3e38d30df15136cd3c22a',
    'ACROBATA_PATCH': '7f48d27c6e0acd9fc3b469d81d5979495665a875120f99a6f2bae7ce295639af',
}


def source(jeu, nom):
    p = os.path.join(jeu, 'data', nom + '.xaf')
    return p + '.orig' if os.path.exists(p + '.orig') else p


def sha(chemin):
    h = hashlib.sha256()
    with open(chemin, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def extraire(jeu):
    for nom in ARCHIVES:
        src = source(jeu, nom)
        if not os.path.exists(src):
            sys.exit(f'Introuvable : {src}')
        attendu = EMPREINTES.get(nom)
        if attendu and sha(src) != attendu:
            print(f'  ! {os.path.basename(src)} ne correspond pas à la version SBZZ d\'origine attendue')
        dest = os.path.join(ICI, 'extracted', nom)
        n = xaf.extract_all(src, dest)
        print(f'{nom} : {n} fichiers -> {dest}')


def png():
    from PIL import Image
    import tex_extraire
    dest = os.path.join(ICI, 'textures')
    os.makedirs(dest, exist_ok=True)
    vus = set()
    for f in tex_extraire.fichiers():
        b = open(f, 'rb').read()
        for nom, p, w, h, fcc, taille in tex_extraire.textures(b):
            if not nom or nom in vus:
                continue
            vus.add(nom)
            try:
                Image.open(io.BytesIO(b[p:p + taille])).convert('RGBA').save(os.path.join(dest, nom + '.png'))
            except Exception as e:
                print(f'  ? {nom} : {e}')
    print(f'{len(vus)} textures -> {dest}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Extraction des écrans et textures du jeu (pour les outils)')
    ap.add_argument('jeu', help='dossier du jeu (contient data/)')
    ap.add_argument('--png', action='store_true', help='exporter aussi toutes les textures en PNG')
    a = ap.parse_args()
    extraire(a.jeu)
    if a.png:
        png()
