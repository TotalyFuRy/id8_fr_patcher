#!/usr/bin/env python3
"""Extrait en PNG les textures DDS des écrans d'interface (dossier extracted/).

  tex_extraire.py liste  [motif]            liste nom, taille, format, écrans
  tex_extraire.py png    <nom> <sortie.png> [fond]   (fond : aperçu sur fond bleu)

Le nom de la texture suit ses données DDS dans le fichier .abr.
Formats : DXT1/DXT5, et BGRA 32 bits non compressé (fourcc nul).
"""
import io, os, re, struct, sys
from PIL import Image

RACINE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'extracted')
DDS = b'DDS \x7c\x00\x00\x00'


def textures(b):
    pos, i = [], 0
    while (i := b.find(DDS, i)) >= 0:
        pos.append(i); i += 4
    noms = [(m.start(), m.group(1).decode()) for m in re.finditer(rb'([A-Za-z0-9_]+)\.dds', b)]
    for p in pos:
        nom = next((n for o, n in noms if o > p), None)
        h, w = struct.unpack_from('<II', b, p + 12)
        fcc = bytes(b[p + 84:p + 88])
        bloc = {b'DXT1': 8, b'DXT5': 16}.get(fcc)
        taille = 128 + (((w + 3) // 4) * ((h + 3) // 4) * bloc if bloc else w * h * 4)
        yield nom, p, w, h, fcc, taille


def fichiers():
    """Écrans .abr et ressources .efo (dossier Resource/ : textures chargées à la demande,
    ex. les boutons de mode MODmain020_panel_*)."""
    for r, _, fs in os.walk(RACINE):
        for f in fs:
            if f.endswith('.abr') or f.endswith('.efo'):
                yield os.path.join(r, f)


def image(nom):
    for f in fichiers():
        b = open(f, 'rb').read()
        if (nom + '.dds').encode() not in b:
            continue
        for n, p, w, h, fcc, taille in textures(b):
            if n == nom:
                return Image.open(io.BytesIO(b[p:p + taille])).convert('RGBA')
    raise KeyError(nom)


if __name__ == '__main__':
    if sys.argv[1] == 'liste':
        motif = re.compile(sys.argv[2] if len(sys.argv) > 2 else '.', re.I)
        vus = {}
        for f in fichiers():
            b = open(f, 'rb').read()
            for n, p, w, h, fcc, taille in textures(b):
                if n and motif.search(n):
                    vus.setdefault(n, [w, h, fcc, set()])[3].add(os.path.basename(f))
        for n, (w, h, fcc, s) in sorted(vus.items()):
            print(n, w, h, fcc.decode('latin1').strip('\0') or 'BGRA', len(s), sorted(s)[:3])
    elif sys.argv[1] == 'png':
        im = image(sys.argv[2])
        if len(sys.argv) > 4:
            bg = Image.new('RGBA', im.size, (40, 60, 90, 255)); bg.alpha_composite(im); im = bg
        im.save(sys.argv[3])
