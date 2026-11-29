#!/usr/bin/env python3
"""Bulles dessinées en image : texte français horizontal incrusté dans une texture
de cadre de DEMO/balloon.efo (conteneur YABX de textures DDS DXT5).

Test : on redessine une texture existante à taille identique, en écrasant ses
octets sur place (le conteneur n'est pas modifié).

  bulle_img.py liste   <balloon.efo>
  bulle_img.py extraire <balloon.efo> <NOM.DDS> <sortie.png>
  bulle_img.py ecrire  <balloon.efo.orig> <sortie.efo> <NOM.DDS> "<texte>" [aperçu.png]
"""
import io, re, struct, sys
from PIL import Image, ImageDraw, ImageFont

POLICE = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'
MAGIC = b'DDS \x7c\x00\x00\x00'


def textures(b):
    """[(nom, offset du DDS, largeur, hauteur, taille des données)]"""
    pos, i = [], 0
    while (i := b.find(MAGIC, i)) >= 0:
        pos.append(i); i += 4
    noms = [(m.start(), m.group().decode()) for m in re.finditer(rb'[A-Za-z0-9_]+\.DDS', b)]
    out = []
    for p in pos:
        h, w = struct.unpack_from('<II', b, p + 12)
        assert b[p + 84:p + 88] == b'DXT5'
        nom = next(n for o, n in noms if o > p)          # le nom suit la texture
        taille = 128 + ((w + 3) // 4) * ((h + 3) // 4) * 16
        out.append((nom, p, w, h, taille))
    return out


def trouver(b, nom):
    return next(t for t in textures(b) if t[0] == nom)


def image(b, nom):
    _, p, w, h, taille = trouver(b, nom)
    return Image.open(io.BytesIO(bytes(b[p:p + taille]))).convert('RGBA')


def interieur(im):
    """Pour chaque ligne : (x gauche, x droite) de la zone blanche intérieure."""
    w, h = im.size
    px = im.load()
    lignes = []
    for y in range(h):
        xs = [x for x in range(w) if px[x, y][3] > 200 and sum(px[x, y][:3]) > 690]
        lignes.append((xs[0], xs[-1]) if len(xs) > 10 else None)
    return lignes


def mise_en_page(texte, lignes, taille_max=30, taille_min=14, marge=10):
    ys = [y for y, l in enumerate(lignes) if l]
    y0, y1 = ys[0], ys[-1]
    for t in range(taille_max, taille_min - 1, -1):
        f = ImageFont.truetype(POLICE, t)
        interligne = int(t * 1.18)
        mots = texte.split(' ')          # pas split() : l'espace fine insécable doit lier
        # nombre de lignes à essayer : on centre verticalement le bloc
        for nl in range(1, 12):
            haut = nl * interligne
            top = (y0 + y1) // 2 - haut // 2 - (y1 - y0) // 30   # à peine au-dessus du centre (pointe en bas)
            if top < y0 + marge or top + haut > y1 - marge:
                break
            res, k = [], 0
            for i in range(nl):
                ya, yb = top + i * interligne, top + (i + 1) * interligne
                bandes = [lignes[y] for y in range(ya, yb) if lignes[y]]
                if len(bandes) < yb - ya:
                    break
                xa = max(l[0] for l in bandes) + marge
                xb = min(l[1] for l in bandes) - marge
                ligne = ''
                while k < len(mots):
                    essai = (ligne + ' ' + mots[k]).strip()
                    if f.getlength(essai.replace('\u202f', ' ')) <= xb - xa:   # espace fine : pas dans toutes les polices
                        ligne = essai; k += 1
                    else:
                        break
                res.append((ligne, (xa + xb) / 2, ya))
            if k == len(mots) and all(r[0] for r in res):
                return f, res
    raise ValueError(f'texte trop long pour ce cadre : {texte!r}')


def dessiner(im, texte):
    im = im.copy()
    f, res = mise_en_page(texte, interieur(im))
    d = ImageDraw.Draw(im)
    for ligne, xc, y in res:
        d.text((xc, y), ligne, font=f, fill=(20, 20, 20, 255), anchor='ma')
    return im


def encoder(im):
    buf = io.BytesIO()
    im.save(buf, 'DDS', pixel_format='DXT5')
    return buf.getvalue()


def ecrire(src, dst, nom, texte, apercu=None):
    b = bytearray(open(src, 'rb').read())
    _, p, w, h, taille = trouver(b, nom)
    im = dessiner(image(b, nom), texte)
    dds = encoder(im)
    assert len(dds) == taille, (len(dds), taille)
    assert dds[12:20] == b[p + 12:p + 20]                # mêmes dimensions
    b[p + 128:p + taille] = dds[128:]                    # en-tête DDS d'origine conservé
    open(dst, 'wb').write(b)
    if apercu:
        fond = Image.new('RGBA', im.size, (90, 110, 130, 255))
        fond.alpha_composite(Image.open(io.BytesIO(dds)).convert('RGBA'))
        fond.save(apercu)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'liste':
        for t in textures(open(sys.argv[2], 'rb').read()):
            print(*t)
    elif cmd == 'extraire':
        image(open(sys.argv[2], 'rb').read(), sys.argv[3]).save(sys.argv[4])
    elif cmd == 'ecrire':
        ecrire(*sys.argv[2:6], sys.argv[6] if len(sys.argv) > 6 else None)
