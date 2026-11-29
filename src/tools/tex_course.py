#!/usr/bin/env python3
"""Atlas des bandeaux d'ouverture de course (RACopen010_course_body_n_D7.dds, dans
RACopen_a_D8.abr) : chaque case japonaise (col, sens, météo, jour/nuit) est recouverte
d'un bandeau neuf dans le même style (bande sombre texturée, liserés clairs, bouts en
biais) portant le texte français. Les cases vides et dégradés de l'atlas sont gardés.

  tex_course.py <atlas_orig.png|.dds> <sortie.png> [aperçu.png]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

POLICE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'KOMIKAX_.ttf')

# (x0, y0, x1, y1) de chaque case (détectées dans l'atlas), forme, texte
# forme : 'col' = bande coupée à gauche + biais à droite (noms de cols),
#         'mot' = biais des deux côtés (sens, météo, jour/nuit)
CASES = [
    ((0, 104, 280, 196), 'col', 'LAC AKINA'),
    ((0, 204, 280, 296), 'col', 'USUI'),
    ((0, 304, 280, 396), 'col', 'MYOGI'),
    ((0, 404, 280, 496), 'col', 'AKAGI'),
    ((0, 504, 280, 596), 'col', 'AKINA'),
    ((0, 604, 280, 696), 'col', 'IROHAZAKA'),
    ((0, 704, 280, 796), 'col', 'HAPPOGAHARA'),
    ((0, 804, 280, 896), 'col', 'TSUKUBA'),
    ((0, 904, 280, 996), 'col', 'NAGAO'),
    ((288, 4, 572, 96), 'col', 'TSUBAKI LINE'),
    ((288, 104, 572, 196), 'col', 'SADAMINE'),
    ((288, 204, 572, 296), 'col', 'TSUCHISAKA'),
    ((288, 304, 572, 396), 'col', 'NANAMAGARI'),
    ((288, 404, 572, 496), 'col', 'AKINA (NEIGE)'),
    ((288, 504, 572, 596), 'col', 'TSUCHISAKA (NEIGE)'),
    ((288, 604, 572, 696), 'col', 'TSUKUBA (NEIGE)'),
    ((300, 804, 532, 896), 'mot', 'SOLEIL'),
    ((300, 904, 532, 996), 'mot', 'PLUIE'),
    ((592, 104, 852, 196), 'mot', 'DESCENTE'),
    ((592, 204, 852, 296), 'mot', 'MONTÉE'),
    ((592, 304, 852, 396), 'mot', 'ANTI-HORAIRE'),
    ((592, 504, 976, 596), 'long', 'JOUR'),
    ((592, 604, 976, 696), 'long', 'NUIT'),
    ((872, 4, 1132, 96), 'mot', 'HORAIRE'),
    ((872, 104, 1132, 196), 'mot', 'ALLER'),
    ((872, 204, 1132, 296), 'mot', 'RETOUR'),
    ((872, 304, 1132, 396), 'mot', 'SENS INVERSE'),
]

def _r(col, y):
    x0, x1 = {0: (0, 280), 1: (288, 572), 'm': (300, 532), 2: (592, 852), 'l': (592, 976), 3: (872, 1132)}[col]
    return (x0, y, x1, y + 92)


# CRSmain010_decision_body_n_D8 / _grow_ : bandeau affiché au chargement de la course
CASES_DECISION = [
    (_r(0, 104), 'col', 'LAC AKINA'), (_r(0, 204), 'col', 'USUI'), (_r(0, 304), 'col', 'MYOGI'),
    (_r(0, 404), 'col', 'AKAGI'), (_r(0, 504), 'col', 'AKINA'), (_r(0, 604), 'col', 'IROHAZAKA'),
    (_r(0, 704), 'col', 'HAKONE'), (_r(0, 804), 'col', 'TSUKUBA'), (_r(0, 904), 'col', 'SADAMINE'),
    (_r(1, 4), 'col', 'TSUCHISAKA'), (_r(1, 104), 'col', 'MOMIJI LINE'), (_r(1, 204), 'col', 'HAPPOGAHARA'),
    (_r(1, 304), 'col', 'NANAMAGARI'), (_r(1, 404), 'col', 'NAGAO'), (_r(1, 504), 'col', 'TSUBAKI LINE'),
    (_r(1, 604), 'col', 'AKINA (NEIGE)'),
    (_r('m', 804), 'mot', 'SOLEIL'), (_r('m', 904), 'mot', 'PLUIE'),
    (_r(2, 104), 'mot', 'DESCENTE'), (_r(2, 204), 'mot', 'MONTÉE'), (_r(2, 304), 'mot', 'ANTI-HORAIRE'),
    (_r('l', 504), 'long', 'JOUR'), (_r('l', 604), 'long', 'NUIT'),
    (_r(3, 4), 'mot', 'HORAIRE'), (_r(3, 104), 'mot', 'ALLER'), (_r(3, 204), 'mot', 'RETOUR'),
    (_r(3, 304), 'mot', 'SENS INVERSE'),
]

CLAIR_HAUT = (206, 239, 247, 255)
CLAIR_BAS = (231, 247, 231, 255)


def motif(atlas):
    """Texture de remplissage prise dans le bandeau vide long de l'atlas."""
    return atlas.crop((640, 444, 960, 458)).convert('RGBA')


def bandeau(w, h, forme, tex):
    """Bandeau RGBA w x h dans le style de l'atlas."""
    marge = 6
    bh = h - 2 * marge
    s = int(bh * 0.55)                       # décalage du biais « / »
    y0, y1 = marge, h - marge
    if forme == 'col':
        poly = [(0, y0), (w - 1 - 18, y0), (w - 1 - 18 - s, y1), (0, y1)]
    else:
        poly = [(s, y0), (w - 1 - 4, y0), (w - 1 - 4 - s, y1), (0, y1)]
    masque = Image.new('L', (w, h), 0)
    ImageDraw.Draw(masque).polygon(poly, fill=255)
    # remplissage : motif répété + dégradé vertical (plus clair en bas, comme l'original)
    fond = Image.new('RGBA', (w, h))
    for yy in range(0, h, tex.height):
        for xx in range(0, w, tex.width):
            fond.paste(tex, (xx, yy))
    grad = Image.new('RGBA', (w, h))
    g = ImageDraw.Draw(grad)
    for yy in range(h):
        t = (yy - y0) / max(1, bh)
        a = int(110 * (1 - t))
        g.line([(0, yy), (w, yy)], fill=(0, 0, 0, max(0, min(255, a))))
    fond.alpha_composite(grad)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # ombre portée
    ombre = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ombre.putalpha(masque.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.8)))
    out.alpha_composite(ombre)
    out.paste(fond, (0, 0), masque)
    d = ImageDraw.Draw(out)
    # liserés : haut (clair + filet sombre), bas (clair épais), biais (clairs)
    d.line([poly[0], poly[1]], fill=CLAIR_HAUT, width=2)
    d.line([(poly[0][0] + 2, y0 + 2), (poly[1][0] - 2, y0 + 2)], fill=(8, 6, 8, 255), width=1)
    d.line([poly[3], poly[2]], fill=CLAIR_BAS, width=3)
    d.line([poly[1], poly[2]], fill=CLAIR_HAUT, width=2)
    if forme != 'col':
        d.line([poly[0], poly[3]], fill=CLAIR_HAUT, width=2)
    else:
        # double trait en biais après le bandeau, comme l'original
        x = poly[1][0] + 8
        d.line([(x, y0 - 4), (x - s - 6, y1 + 4)], fill=CLAIR_HAUT, width=2)
    return out, poly


def texte(img, poly, txt, remplissage=(238, 244, 234, 255), contour=(16, 14, 10, 255),
          taille=None, cy=None, cx=None):
    """Texte clair cerné de sombre, centré dans le bandeau. taille : imposée (sinon ajustée
    à la largeur) ; cy : centre vertical des lettres (sinon milieu de la case)."""
    xa = max(p[0] for p in (poly[0], poly[3])) + 6
    xb = min(p[0] for p in (poly[1], poly[2])) - 6
    hb = poly[3][1] - poly[0][1]
    d = ImageDraw.Draw(img)
    if taille:
        f = ImageFont.truetype(POLICE, taille)
    else:
        for t in range(int(hb * (0.62 if CADRE else 0.55)), 10, -1):
            f = ImageFont.truetype(POLICE, t)
            if f.getlength(txt) + 6 <= xb - xa:
                break
    if cy is None:
        cy = (poly[0][1] + poly[3][1]) / 2 + 1
    # centrage vertical sur le contour réel des lettres (et non sur les métriques de la police)
    _, ht, _, hb2 = f.getbbox(txt, anchor='ls')
    base = cy - (ht + hb2) / 2
    d.text((cx if cx is not None else (xa + xb) / 2, base), txt, font=f, fill=remplissage, anchor='ms',
           stroke_width=3, stroke_fill=contour)
    return f.size


def centre_kanji(atlas, x0, y0, poly):
    """Centre (relatif à la case) du cadre des kanji : pixels opaques sombres de la zone."""
    px = atlas.load()
    xs, ys = [], []
    for y in range(y0 + 4, y0 + 88):
        for x in range(x0 + poly[0][0], x0 + poly[1][0]):
            r, g, b, a = px[x, y]
            if a > 200 and max(r, g, b) < 90:
                xs.append(x - x0); ys.append(y - y0)
    if not xs:
        return (poly[0][0] + poly[1][0]) / 2, BARRE_CY
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


BARRE_CY = 46   # milieu de la barre claire des cases « mot » (y 32 à 60, identique partout)


REF_MODE = 'ANTI-HORAIRE'   # tous les modes (sens, météo, jour/nuit) à la taille de ce mot


CADRE = False   # pas de bandeau ajouté
EFFACER = False # choix de l'utilisateur : on garde kanji et décor d'origine (ça donne
                # du style), le texte français est posé par-dessus, fond transparent


def generer(atlas, cases=None, lueur=False):
    """lueur : variante « grow » (flash) -> texte blanc sur contour gris clair."""
    cases = cases or CASES
    atlas = atlas.convert('RGBA')
    tex = motif(atlas)
    out = atlas.copy()
    taille_mode = None
    for (x0, y0, x1, y1), forme, txt in cases:
        w, h = x1 - x0, y1 - y0
        if forme == 'long':                    # jour / nuit : le mot est au début du dégradé
            w = 220
        if EFFACER:
            out.paste((0, 0, 0, 0), (max(0, x0 - 4), y0 - 4, x0 + w + 4, y1 + 4))
        if CADRE:
            b, poly = bandeau(w, h, 'mot' if forme == 'long' else forme, tex)
        else:
            b = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            m = 8
            # zone visible en jeu = celle des kanji : le segment suivant du bandeau
            # recouvre en biais la fin de chaque case (vu en jeu : « LAC AKIN », « ANTI-HORAI »)
            if forme == 'col':
                xa, xb = 6, 205
            elif forme == 'long':
                xa, xb = 40, 160
            else:
                xa, xb = 45, 205
            poly = [(xa, m), (xb, m), (xb, h - m), (xa, h - m)]
        # tous les textes (cols compris) à la taille de REF_MODE, centrés sur les kanji
        if taille_mode is None:
            pm = [(45, 8), (205, 8), (205, h - 8), (45, h - 8)]
            taille_mode = texte(Image.new('RGBA', (w, h)), pm, REF_MODE)
        kx, ky = centre_kanji(atlas, x0, y0, poly)
        t = taille_mode
        while ImageFont.truetype(POLICE, t).getlength(txt) > (poly[1][0] - poly[0][0]) + 10:
            t -= 1                               # ne déborde pas sur le segment suivant
        if t != taille_mode:
            print(f'  {txt} : réduit à {t} (au lieu de {taille_mode})')
        opts = dict(taille=t, cx=kx, cy=ky)
        if lueur:
            texte(b, poly, txt, (255, 255, 255, 255), (150, 160, 175, 255), **opts)
        else:
            texte(b, poly, txt, **opts)
        out.alpha_composite(b, (x0, y0))
    return out


if __name__ == '__main__':
    # tex_course.py <atlas.png> <sortie.png> [aperçu.png] [open|decision|decision_lueur]
    src = sys.argv[1]
    atlas = Image.open(src)
    mode = sys.argv[4] if len(sys.argv) > 4 else 'open'
    out = generer(atlas, CASES_DECISION if mode.startswith('decision') else CASES,
                  lueur=mode.endswith('lueur'))
    out.save(sys.argv[2])
    if len(sys.argv) > 3 and sys.argv[3] != '-':
        bg = Image.new('RGBA', out.size, (40, 60, 90, 255))
        bg.alpha_composite(out)
        bg.convert('RGB').resize((900, 750)).save(sys.argv[3])
