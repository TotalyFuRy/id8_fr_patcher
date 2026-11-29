#!/usr/bin/env python3
"""Petites étiquettes de mode dessinées dans MODmain010_panel_a_D8 (liste dans les gros
boutons SOLO / EN ÉQUIPE / EN DUEL) et les deux plaques d'information.

Chaque étiquette = texte opaque (alpha 255) sur une barre lumineuse semi-transparente
(alpha < 130, régulière). On efface le texte en reconstruisant la barre (interpolation
ligne par ligne entre les colonnes juste à gauche et à droite du texte), on écrit le
français dans la couleur du texte d'origine, et on remet le cadenas des modes verrouillés.
Appelé par tex_titres.py après la surcouche des gros boutons.
"""
import os
from PIL import Image, ImageDraw, ImageFont

POLICE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'KOMIKAX_.ttf')
PENTE = 0.18

DUEL_NAT, EVT, LEG, TA = 'DUEL NATIONAL', 'ÉVÉNEMENTS', 'LÉGENDE DES ROUTES', 'TIME ATTACK'
KANTO, TAG_NAT, TAG_SALLE, DUEL_SALLE = 'PROJET KANTO', 'TAG NATIONAL', 'TAG EN SALLE', 'DUEL EN SALLE'

# (x0, x1) de la colonne, puis les textes des étiquettes de haut en bas
COLONNES = [
    ((60, 340), [DUEL_NAT, EVT, DUEL_NAT, EVT, EVT, LEG, TA, KANTO, TAG_NAT]),
    ((480, 720), [KANTO, TAG_NAT, KANTO, TAG_NAT, KANTO, TAG_NAT, TAG_SALLE, KANTO, TAG_NAT, TAG_SALLE]),
    ((820, 1180), [DUEL_SALLE, DUEL_SALLE]),
]
# plaques : (y0, y1) et texte ; le texte est à droite de l'icône X
PLAQUES = [((1055, 1084), 'JOUABLE AVEC 2 BORNES LIÉES !'), ((1115, 1144), 'PAS ENCORE DISPONIBLE')]
Y0, Y1 = 1000, 1240


def bandes(px, xa, xb, y0=Y0, y1=Y1):
    rows = [y for y in range(y0, y1) if sum(1 for x in range(xa, xb) if px[x, y][3] > 230) > 3]
    out, d, p = [], None, None
    for y in rows:
        if d is None:
            d = y
        elif y != p + 1:
            out.append((d, p)); d = y
        p = y
    if d is not None:
        out.append((d, p))
    return out


def jaune(p):
    return p[3] > 200 and p[0] > 190 and p[1] > 150 and p[2] < 110


def effacer(out, px, x0, x1, y0, y1):
    """Remplace x0..x1 par l'interpolation entre les colonnes x0-1 et x1+1 (ligne par ligne)."""
    op = out.load()
    for y in range(y0, y1 + 1):
        a, b = px[x0 - 1, y], px[x1 + 1, y]
        for x in range(x0, x1 + 1):
            t = (x - x0 + 1) / (x1 - x0 + 2)
            op[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


TAILLE = 17   # taille unique des étiquettes (px)


def ecrire(out, txt, cx, cy, h, largeur_max, couleur, contour=(0, 0, 0, 255), taille=TAILLE):
    t = taille
    while True:
        f = ImageFont.truetype(POLICE, t)
        w = f.getlength(txt)
        if w + 4 <= largeur_max or t <= 8:
            break
        t -= 1
    W, H = int(w + 20), t + 12
    m = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(m).text((W / 2, H / 2), txt, font=f, fill=couleur, anchor='mm',
                           stroke_width=1, stroke_fill=contour)
    if PENTE:
        m = m.transform(m.size, Image.AFFINE, (1, PENTE, -PENTE * H / 2, 0, 1, 0), resample=Image.BICUBIC)
    out.alpha_composite(m, (int(cx - W / 2), int(cy - H / 2)))


def appliquer(im, out):
    px = im.load()
    for (xa, xb), textes in COLONNES:
        bs = bandes(px, xa, xb)
        if xa == 820:
            bs = [b for b in bs if b[1] - b[0] < 20][:2]       # hors plaques
        assert len(bs) == len(textes), ((xa, xb), bs)
        for (y0, y1), txt in zip(bs, textes):
            xs = [x for x in range(xa, xb) for y in range(y0, y1 + 1) if px[x, y][3] > 230]
            x0, x1 = min(xs), max(xs)
            # couleur du texte d'origine (hors contour noir et cadenas)
            cols = sorted((px[x, y] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                           if px[x, y][3] > 230 and sum(px[x, y][:3]) > 200 and not jaune(px[x, y])),
                          key=lambda p: sum(p[:3]))
            couleur = cols[len(cols) * 2 // 3] if cols else (200, 200, 200, 255)
            gris = max(couleur[:3]) - min(couleur[:3]) < 40
            # cadenas (étiquettes grises verrouillées) : gardé de côté
            cad = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) if jaune(px[x, y])] if gris else []
            cad_img = None
            if len(cad) > 12:
                cx0, cy0 = min(p[0] for p in cad) - 2, min(p[1] for p in cad) - 2
                cx1, cy1 = max(p[0] for p in cad) + 2, max(p[1] for p in cad) + 2
                cad_img = (im.crop((cx0, cy0, cx1 + 1, cy1 + 1)), (cx0, cy0))
            effacer(out, px, x0 - 2, x1 + 2, y0 - 1, y1 + 1)
            larg = max(x1 - x0, 150) * 1.25
            ecrire(out, txt, (x0 + x1) / 2, (y0 + y1) / 2, y1 - y0, larg, couleur[:3] + (255,))
            if cad_img:
                out.alpha_composite(*cad_img)
    for (y0, y1), txt in PLAQUES:
        # intérieur de la plaque seulement (le cadre jaune n'est pas du texte)
        zone = [(x, y) for x in range(910, 1120) for y in range(y0 + 7, y1 - 6) if jaune(px[x, y])]
        if not zone:
            continue
        x0, x1 = min(p[0] for p in zone), max(p[0] for p in zone)
        ty0, ty1 = min(p[1] for p in zone), max(p[1] for p in zone)
        effacer(out, px, x0 - 2, x1 + 2, ty0 - 1, ty1 + 1)
        ecrire(out, txt, (905 + 1125) / 2, (ty0 + ty1) / 2, ty1 - ty0, 1125 - 905, (235, 205, 60, 255), 18)
    return out


# --- aides de commandes (CMN_inst_n_D8) : libellés blancs à côté des icônes -----------
INST = [  # (y0, y1), libellés des colonnes de 100 px (alignés à gauche comme l'original)
    # Le jeu place l'icône suivante juste après la LARGEUR DU JAPONAIS : chaque libellé
    # doit tenir dans cette largeur (vu en jeu : « Modèle » débordait sur START).
    ((214, 236), ['Choix', 'Valider', 'Suite', 'Retour']),
    ((244, 266), ['Catégorie', 'Pièces', 'Affichage', 'Vers modes']),
    ((274, 296), ['Poser/Ôter', 'Marque', 'Modèle', None]),
    ((305, 325), ['Équipe', 'Étape', None, None]),
]


POLICE_PETITE = os.path.join(os.path.dirname(POLICE), 'KOMTXTBI.ttf')   # Komika Text Bold Italic : minuscules


def inst(im):
    """Rend la texture CMN_inst_n_D8 traduite : chaque libellé tient dans la largeur
    du japonais d'origine (resserré horizontalement jusqu'à 70 %, puis police réduite)."""
    from PIL import ImageFilter
    px = im.load()
    out = im.copy()
    for (y0, y1), libs in INST:
        for c, txt in enumerate(libs):
            if not txt:
                continue
            x0 = c * 100
            xs = [x for x in range(x0, x0 + 100) for y in range(y0, y1 + 1) if px[x, y][3] > 60]
            larg = (max(xs) - x0 + 1) if xs else 90           # largeur du japonais depuis x0
            out.paste((0, 0, 0, 0), (x0, y0 - 3, x0 + 100, y1 + 4))
            t = 21
            while True:
                f = ImageFont.truetype(POLICE_PETITE, t)
                nat = f.getlength(txt) + 6
                if nat * 0.70 <= larg or t <= 10:
                    break
                t -= 1
            h = y1 - y0 + 14                                   # marge pour les accents (É)
            m = Image.new('L', (int(nat) + 4, h), 0)
            ImageDraw.Draw(m).text((3, h / 2), txt, font=f, fill=255, anchor='lm')
            if m.width > larg:                                 # resserrer pour tenir
                m = m.resize((larg, h), Image.LANCZOS)
            ombre = Image.new('RGBA', m.size, (0, 0, 0, 255))
            ombre.putalpha(m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5)))
            blanc = Image.new('RGBA', m.size, (226, 242, 242, 255))
            blanc.putalpha(m)
            cal = Image.new('RGBA', m.size, (0, 0, 0, 0))
            cal.alpha_composite(ombre); cal.alpha_composite(blanc)
            out.alpha_composite(cal, (x0, y0 - 6))
    return out


# --- grille « 峠熟練度 » (maîtrise des cols) : HDEprov010_base_n_D8 ---------------------
# Colonnes de 30 px ; le français est écrit TOURNÉ de 90° (se lit de bas en haut).
COLS_GRILLE = ['Lac Akina', 'Usui', 'Myogi', 'Akagi', 'Akina', 'Irohazaka', 'Hakone', 'Tsukuba',
               'Sadamine', 'Tsuchisaka', 'Momiji Line', 'Happogahara', 'Nanamagari', 'Nagao',
               'Tsubaki Line', 'Akina (neige)']
X0_GRILLE, PAS_GRILLE, Y0_GRILLE, Y1_GRILLE = 60, 30, 11, 86


def _tourne(txt, police, taille_max, longueur, epaisseur, couleur, ombre=(0, 0, 0, 255)):
    from PIL import ImageFilter
    t = taille_max
    while ImageFont.truetype(police, t).getlength(txt) + 6 > longueur and t > 8:
        t -= 1
    f = ImageFont.truetype(police, t)
    w, h = int(f.getlength(txt)) + 6, epaisseur
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((w / 2, h / 2), txt, font=f, fill=255, anchor='mm')
    o = Image.new('RGBA', (w, h), ombre)
    o.putalpha(m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2)))
    c = Image.new('RGBA', (w, h), couleur)
    c.putalpha(m)
    cal = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if ombre:
        cal.alpha_composite(o)
    cal.alpha_composite(c)
    return cal.rotate(90, expand=True)      # se lit de bas en haut


def effacer_traits(out, px, x0, x1, y0, y1, clair=True, seuil=45, gras=1):
    """N'efface que les traits du texte (pixels nettement plus clairs — ou plus sombres —
    que la médiane de leur ligne), puis bouche chaque trou en interpolant entre les
    pixels voisins non touchés de la même ligne : le dégradé du fond est conservé."""
    op = out.load()
    lum = lambda p: p[0] + p[1] + p[2]
    masque = set()
    for y in range(y0, y1 + 1):
        ligne = sorted(lum(px[x, y]) for x in range(x0, x1 + 1))
        med = ligne[len(ligne) // 2]
        for x in range(x0, x1 + 1):
            d = lum(px[x, y]) - med
            if (d > seuil * 3) if clair else (d < -seuil * 3):
                for dx in range(-gras, gras + 1):
                    for dy in range(-gras, gras + 1):
                        masque.add((x + dx, y + dy))
    for y in range(y0 - gras, y1 + gras + 1):
        x = x0 - gras
        while x <= x1 + gras:
            if (x, y) in masque:
                a = x
                while (x, y) in masque:
                    x += 1
                g, d = px[a - 1, y], px[x, y]
                n = x - a + 1
                for i in range(a, x):
                    t = (i - a + 1) / n
                    op[i, y] = tuple(int(g[j] + (d[j] - g[j]) * t) for j in range(4))
            x += 1


def grille(im):
    px = im.load()
    out = im.copy()
    for k, nom in enumerate(COLS_GRILLE):
        cx = X0_GRILLE + PAS_GRILLE * k
        effacer_traits(out, px, cx - 12, cx + 12, Y0_GRILLE, Y1_GRILLE, seuil=30, gras=3)   # + contour sombre
        cal = _tourne(nom, POLICE_PETITE, 17, Y1_GRILLE - Y0_GRILLE, 24, (181, 195, 202, 255))   # gris clair des kanji d'origine
        out.alpha_composite(cal, (int(cx - cal.width / 2), int((Y0_GRILLE + Y1_GRILLE) / 2 - cal.height / 2)))
    # en-tête « 峠熟練度 » (texte sombre sur la bande claire de gauche)
    effacer_traits(out, px, 24, 38, 10, 106, clair=False, seuil=25, gras=2)
    cal = _tourne('Maîtrise', POLICE_PETITE, 17, 84, 20, (12, 12, 12, 255), ombre=None)   # noir des kanji d'origine
    out.alpha_composite(cal, (int(31 - cal.width / 2), int(55 - cal.height / 2)))
    return out


def classe(im):
    """« 走り屋クラス » (petit libellé du cadre joueur, HDEcmn000_data_base_n_D8)."""
    px = im.load()
    out = im.copy()
    # texte sombre dans la texture (le jeu l'éclaircit) : plus clair que le fond (≈ 20,40,40)
    pts = [(x, y) for x in range(380, 498) for y in range(26, 54)
           if px[x, y][3] > 150 and sum(px[x, y][:3]) > 230]
    if not pts:
        return out
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    effacer(out, px, x0 - 2, x1 + 2, y0 - 1, y1 + 1)
    coul = sorted((px[x, y] for x, y in pts), key=lambda p: sum(p[:3]))[len(pts) * 3 // 4]
    f = ImageFont.truetype(POLICE_PETITE, int((y1 - y0) * 1.1))
    ImageDraw.Draw(out).text((x1, (y0 + y1) / 2), 'Classe', font=f, fill=coul[:3] + (255,), anchor='rm')
    return out


# --- cartes de pilote du choix de voiture (Resource : GARnewc010_bg_chara_XX_n_D8) -------
# nom (blanc, lignes ≈163-177) + « 搭乗車種 » (rose, ≈181-192) sur une bande sombre.
NOMS_CARTES = {
    1: 'Takumi Fujiwara', 2: 'Keisuke Takahashi', 3: 'Ryosuke Takahashi', 4: 'Itsuki Takeuchi',
    5: 'Koichiro Iketani', 6: 'Kenji', 7: 'Takeshi Nakazato', 8: 'Shingo Shoji',
    9: 'Mako & Sayuki', 10: 'Kenta Nakamura', 11: 'Kyoichi Sudo', 12: 'Seiji Iwaki',
    13: 'Wataru Akiyama', 14: 'Kai Kogashiwa', 15: 'Kai Kogashiwa', 16: 'Daiki Ninomiya',
    17: 'Smiley Sakai', 18: 'Le duo de Tokyo', 19: 'Kyoko Iwase', 20: 'Toshiya Joshima',
    21: 'Kozo Hoshino', 22: 'Bunta Fujiwara', 23: 'Tomoyuki Tachi', 24: 'Kobayakawa',
    25: 'Satoshi Omiya', 26: 'Hideo Minagawa', 27: 'Ryuji Ikeda', 28: 'Hiroya Okuyama',
    29: 'Go Hojo', 30: 'Rin Hojo', 31: 'Shinji Inui', 32: 'Toru Suetsugu',
    33: 'Nobuhiko Akiyama', 34: 'Sakamoto', 35: 'Miki', 36: 'Atsuro Kawai',
    37: "L'homme à l'Evo V", 38: "L'homme à l'Evo VI",
}
LIBELLE_CARTE = 'Sa voiture'


def _texte_centre(out, txt, cx, cy, larg, taille, couleur, police=None, ombre_forte=False, largeur_cible=None):
    from PIL import ImageFilter
    police = police or POLICE_PETITE
    t = taille
    while ImageFont.truetype(police, t).getlength(txt) > larg and t > 7:
        t -= 1
    f = ImageFont.truetype(police, t)
    w, h = int(f.getlength(txt)) + 8, t + 10
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((w / 2, h / 2), txt, font=f, fill=255, anchor='mm')
    if largeur_cible:                          # étirer jusqu'à la largeur du japonais recouvert
        bb = m.getbbox()
        r = min(1.6, max(1.0, largeur_cible / max(1, bb[2] - bb[0])))
        w = int(w * r)
        m = m.resize((w, h), Image.LANCZOS)
    marge = 8 if ombre_forte else 0
    mm = Image.new('L', (w + 2 * marge, h + 2 * marge), 0)
    mm.paste(m, (marge, marge))
    o = Image.new('RGBA', mm.size, (0, 0, 0, 255))
    if ombre_forte:     # texte posé sur du japonais gardé : ombre large qui l'estompe
        o.putalpha(mm.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, v * 2)))
    else:
        o.putalpha(mm.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1)))
    c = Image.new('RGBA', (w, h), couleur)
    c.putalpha(m)
    out.alpha_composite(o, (int(cx - w / 2) - marge, int(cy - h / 2) - marge))
    out.alpha_composite(c, (int(cx - w / 2), int(cy - h / 2)))


def carte(im, nom):
    px = im.load()
    out = im.copy()
    # couleur du libellé rose d'origine
    roses = sorted((px[x, y] for x in range(10, 170) for y in range(180, 194)
                    if px[x, y][3] > 200 and px[x, y][0] > 170 and px[x, y][2] > 140 and px[x, y][1] < 160),
                   key=lambda p: sum(p[:3]))
    rose = roses[len(roses) // 2][:3] + (255,) if roses else (230, 120, 220, 255)
    effacer_traits(out, px, 8, 172, 161, 179, seuil=35, gras=2)
    effacer_traits(out, px, 8, 172, 180, 194, seuil=25, gras=1)
    _texte_centre(out, nom, 90, 170, 160, 17, (250, 250, 250, 255))
    _texte_centre(out, LIBELLE_CARTE, 90, 187, 150, 12, rose)
    return out


# --- boutons de l'écran d'attente : ADVcmn_inst_n_D8 (ランキング / ファクトリー) -----------
ADV_BOUTONS = [  # (x0, y0, x1, y1), texte, texte clair (True) ou sombre (False)
    ((70, 26, 216, 73), 'CLASSEMENT', True),          # x0 = 70 : ne pas mordre sur l'icône
    ((70, 120, 216, 178), 'CLASSEMENT\nTIME ATTACK', True),
    ((70, 216, 216, 282), 'CHOIX DU\nCLASSEMENT', True),
    ((70, 326, 216, 380), 'FACTORY', False),
]


POLICE_PANNEAU = os.path.join(os.path.dirname(POLICE), 'Montserrat-BlackItalic.otf')   # comme le filigrane RANKING/FACTORY


def adv_inst(im):
    px = im.load()
    out = im.copy()
    for (x0, y0, x1, y1), txt, clair in ADV_BOUTONS:
        effacer_traits(out, px, x0, x1, y0, y1, clair=clair, seuil=35, gras=2)
        lig = txt.split('\n')
        hh = (y1 - y0) / len(lig)
        for k, l in enumerate(lig):
            cy = y0 + hh * (k + 0.5)
            if clair:
                _texte_centre(out, l, (x0 + x1) / 2, cy, x1 - x0 - 4, int(hh * 0.58), (245, 248, 250, 255), POLICE_PANNEAU)
            else:
                t = int(hh * 0.52)
                while ImageFont.truetype(POLICE_PANNEAU, t).getlength(l) > x1 - x0 - 4 and t > 8:
                    t -= 1
                f = ImageFont.truetype(POLICE_PANNEAU, t)
                ImageDraw.Draw(out).text(((x0 + x1) / 2, cy), l, font=f, fill=(45, 48, 52, 255), anchor='mm')
    return out


# --- boutons de fin d'étape (Resource : CNT_panel_XX_a_D8) : titre + phrase de 2 lignes ----
# Le titre est traité par tex_titres (SURCOUCHES) ; ici : la phrase dans les deux boutons
# (effacée trait par trait, réécrite dans la couleur d'origine) et la vignette noire.
CNT = {
    '01': ('FIN', 'Terminer\nla partie'),
    '02': ('MODES', 'Changer\nde mode'),
    '11': ('DUEL SUIVANT', 'Étape\nsuivante'),
    '12': ('ÉTAPES', "Changer\nd'étape"),
    '13': ('REVANCHE', 'Retenter\ncette étape'),
    '21': ('RÉESSAYER', 'Même\nparcours'),
    '22': ('EXPÉDITION', 'Autre\nparcours'),
    '31': ('REJOUER', 'Continuer le\nduel national'),
    '41': ('REJOUER', "Continuer\nl'événement"),
    '51': ('REJOUER', 'Continuer le\nTag Battle'),
    '71': ('REJOUER', 'Continuer le\nduel en salle'),
}


def cnt_desc(im, out, titre, desc):
    px = im.load()
    for x0, x1 in ((40, 230), (300, 488)):
        zone = [(x, y) for x in range(x0, x1) for y in range(140, 210)
                if px[x, y][3] > 200 and sum(px[x, y][:3]) > 420]
        cols = sorted((px[x, y] for x, y in zone), key=lambda p: sum(p[:3]))
        coul = cols[len(cols) * 3 // 4][:3] + (255,) if cols else (240, 240, 240, 255)
        # japonais GARDÉ (choix utilisateur : l'effacement sur la photo faisait « buggé »)
        lig = desc.split('\n')
        for k, l in enumerate(lig):
            ya, yb = (143, 174) if k == 0 else (176, 207)          # ligne japonaise recouverte
            xs = [x for x, y in zone if ya <= y < yb]
            cx = (min(xs) + max(xs)) / 2 if xs else (x0 + x1) / 2
            lk = (max(xs) - min(xs) + 6) if xs else None
            _texte_centre(out, l, cx, 158 + k * 31, x1 - x0 - 10, 24, coul, ombre_forte=True, largeur_cible=lk)
    # vignette (blanc sur noir) : titre + phrase
    out.paste((0, 0, 0, 255), (532, 34, 641, 104))
    d = ImageDraw.Draw(out)
    t = 22
    while ImageFont.truetype(POLICE, t).getlength(titre) > 104 and t > 8:
        t -= 1
    d.text((586, 50), titre, font=ImageFont.truetype(POLICE, t), fill=(255, 255, 255, 255), anchor='mm')
    for k, l in enumerate(desc.split('\n')):
        t = 13
        while ImageFont.truetype(POLICE_PETITE, t).getlength(l) > 100 and t > 7:
            t -= 1
        d.text((586, 76 + k * 15), l, font=ImageFont.truetype(POLICE_PETITE, t), fill=(255, 255, 255, 255), anchor='mm')
    return out


# ---------------------------------------------------------------------------
# Panneau d'aide « 方向キーで選択し、STARTボタンで決定します » (création du permis)
# Fond sombre lisse : effacé ligne par ligne par interpolation entre les bords.
# Mots-clés en jaune dégradé (gras italique), reste en blanc, ombre sombre.
EXPLICATION = [[('Flèches', 1), (' pour choisir,', 0)],
               [('START', 1), (' pour valider', 0)]]
POLICE_EXPL = os.path.join(os.path.dirname(POLICE), 'Montserrat-BlackItalic.otf')
POLICE_EXPL2 = os.path.join(os.path.dirname(POLICE), 'Montserrat-ExtraBoldItalic.otf')


def _expl_lignes(out, x0, y0, h_jaune, h_blanc, interligne, glow=False):
    """Pose EXPLICATION à partir de (x0, y0) ; h_* = hauteur des majuscules."""
    from PIL import ImageFilter
    def police(f, h):
        t = int(h * 1.4)
        while ImageFont.truetype(f, t).getbbox('H')[3] - ImageFont.truetype(f, t).getbbox('H')[1] > h:
            t -= 1
        return ImageFont.truetype(f, t)
    fj, fb = police(POLICE_EXPL, h_jaune), police(POLICE_EXPL2, h_blanc)
    W, H = out.size
    texte = Image.new('L', (W, H), 0)          # masque de tout le texte (ombre / halo)
    jaune = Image.new('L', (W, H), 0)
    blanc = Image.new('L', (W, H), 0)
    for k, ligne in enumerate(EXPLICATION):
        x = x0; base = y0 + h_jaune + k * interligne
        for mot, cle in ligne:
            f = fj if cle else fb
            for m in (texte, jaune if cle else blanc):
                ImageDraw.Draw(m).text((x, base), mot, font=f, fill=255, anchor='ls')
            x += f.getlength(mot)
    if glow:                                   # petite copie : texte blanc + halo flou
        halo = texte.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))
        calque = Image.new('RGBA', (W, H), (255, 240, 200, 0)); calque.putalpha(halo.point(lambda v: v * 0.8))
        out.alpha_composite(calque)
        calque = Image.new('RGBA', (W, H), (255, 255, 255, 0)); calque.putalpha(texte)
        out.alpha_composite(calque)
        return
    ombre = texte.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
    calque = Image.new('RGBA', (W, H), (0, 0, 0, 0)); calque.putalpha(ombre)
    out.alpha_composite(calque, (1, 1))
    # dégradé jaune vertical par ligne : clair en haut, orangé en bas
    grad = Image.new('RGBA', (W, H))
    gp = grad.load()
    for y in range(H):
        for k in range(len(EXPLICATION)):
            top = y0 + k * interligne
            if top - 2 <= y <= top + h_jaune + 4:
                t = min(1, max(0, (y - top) / h_jaune))
                c = (255, int(236 - 40 * t), int(70 - 70 * t), 255)
                for x in range(W):
                    gp[x, y] = c
    grad.putalpha(jaune)
    out.alpha_composite(grad)
    calque = Image.new('RGBA', (W, H), (245, 245, 245, 0)); calque.putalpha(blanc)
    out.alpha_composite(calque)



def explication(im):
    out = im.copy()
    px = out.load()
    # zone du texte : bords gauche/droit pris comme référence, interpolation par ligne
    X0, X1, Y0, Y1 = 40, 276, 258, 310
    for y in range(Y0, Y1):
        a, b = px[X0, y], px[X1, y]
        for x in range(X0 + 1, X1):
            t = (x - X0) / (X1 - X0)
            px[x, y] = tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(4))
    _expl_lignes(out, 47, 265, 15, 12, 25)
    # petite copie (halo) en bas à gauche : effacée puis redessinée
    out.paste((0, 0, 0, 0), (12, 462, 150, 502))
    _expl_lignes(out, 22, 470, 7, 6, 13, glow=True)
    return out


# ---------------------------------------------------------------------------
# Choix du sexe de l'avatar (LIC_panel_mychara_a_D8) : 男 / 女 -> HOMME / FEMME.
# Mot étiré pour remplir la case, dégradé cyan (actif) / cuivre (grisé), liseré sombre,
# bord clair et ombre comme les kanji d'origine ; masques (à droite) : blanc cerné de noir.
SEXE_CASES = [((8, 345, 131, 440), 'HOMME', 'cyan'), ((148, 345, 270, 440), 'HOMME', 'cuivre'),
              ((347, 345, 474, 442), 'FEMME', 'cyan'), ((483, 345, 610, 442), 'FEMME', 'cuivre')]
SEXE_MASQUES = [((728, 108, 812, 168), 'HOMME'), ((728, 278, 812, 340), 'FEMME')]
SEXE_COUL = {'cyan': ([(0, (235, 250, 255)), (0.45, (120, 215, 245)), (1, (20, 95, 150))], (205, 240, 252), (10, 35, 55)),
             'cuivre': ([(0, (255, 235, 220)), (0.5, (205, 130, 95)), (1, (95, 35, 25))], (245, 210, 185), (45, 15, 10))}


def _mot_etire(txt, w, h):
    """Masque L du mot remplissant w x h (étirement libre)."""
    f = ImageFont.truetype(POLICE, 120)
    x0, y0, x1, y1 = f.getbbox(txt)
    m = Image.new('L', (x1 - x0 + 4, y1 - y0 + 4), 0)
    ImageDraw.Draw(m).text((2 - x0, 2 - y0), txt, font=f, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def _grad(w, h, pal):
    g = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(1, h - 1)
        for (a, ca), (b, cb) in zip(pal, pal[1:]):
            if a <= t <= b:
                u = (t - a) / (b - a)
                d.line([(0, y), (w, y)], fill=tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3)) + (255,))
                break
    return g


def sexe(im):
    from PIL import ImageFilter
    out = im.copy()
    for (x0, y0, x1, y1), txt, genre in SEXE_CASES:
        pal, clair, sombre = SEXE_COUL[genre]
        out.paste((0, 0, 0, 0), (x0, y0, x1, y1))
        W, H = x1 - x0, y1 - y0
        m = Image.new('L', (W, H), 0)
        m.paste(_mot_etire(txt, W - 16, H - 30), (8, 15))
        liser = m.filter(ImageFilter.MaxFilter(5))
        bord = liser.filter(ImageFilter.MaxFilter(5))
        ombre = bord.filter(ImageFilter.GaussianBlur(3))
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(ombre.point(lambda v: int(v * 0.85)))
        c.alpha_composite(s, (2, 3))
        s = Image.new('RGBA', (W, H), clair + (255,)); s.putalpha(bord); c.alpha_composite(s)
        s = Image.new('RGBA', (W, H), sombre + (255,)); s.putalpha(liser); c.alpha_composite(s)
        g = _grad(W, H, pal); g.putalpha(m); c.alpha_composite(g)
        out.alpha_composite(c, (x0, y0))
    for (x0, y0, x1, y1), txt in SEXE_MASQUES:
        out.paste((0, 0, 0, 255), (x0, y0, x1, y1))
        W, H = x1 - x0, y1 - y0
        m = Image.new('L', (W, H), 0)
        m.paste(_mot_etire(txt, W - 8, H - 18), (4, 9))
        halo = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))
        s = Image.new('RGBA', (W, H), (255, 255, 255, 0)); s.putalpha(halo.point(lambda v: v // 2))
        out.alpha_composite(s, (x0, y0))
        s = Image.new('RGBA', (W, H), (255, 255, 255, 0)); s.putalpha(m)
        out.alpha_composite(s, (x0, y0))
    return out


# ---------------------------------------------------------------------------
# Note de fin d'épreuve ドラテク特訓 (RSLmain010_kodo_result_n_D8) : 超一流 / 一流 / 二流.
# Français posé sur les kanji (gardés), même hauteur de lettres pour les trois, centré sur
# le centre des kanji (mesuré à la main : la détection échoue sur les flammes rouges).
NOTES = [('SUPER PRO', 'NACRE', 235, 85), ('PRO', 'OR', 240, 262), ('AMATEUR', 'ROUGE', 235, 440)]
NOTES_H = 48


def notes(im):
    import tex_titres as T
    out = im.copy()
    for txt, pal, cx, cy in NOTES:
        larg = 420
        T.poser(im, out, txt, cx - larg // 2, cx + larg // 2, cy - NOTES_H, cy + NOTES_H,
                etirement=(0.5, 1.0), effacer=False, contour_force=12, palette=getattr(T, pal),
                ombre=True, hauteur=NOTES_H, base_y=cy + NOTES_H // 2)
    return out


# ---------------------------------------------------------------------------
# Plaque « ドラテク特訓カリキュラム » (RSLmain010_drivetech_n_D8) : intérieur de la plaque
# effacé par interpolation ligne entre ses bords, texte sombre italique. 2 copies
# (normale en haut, lueur en bas, décalée de 80 px).
PLAQUE_TXT = 'ENTRAÎNEMENT TECHNIQUE'


def plaque_drivetech(im):
    out = im.copy()
    px = out.load()
    X0, X1 = 216, 384
    for dy in (0, 80):
        Y0, Y1 = 14 + dy, 31 + dy
        sombre = min((px[x, y] for x in range(X0, X1) for y in range(Y0, Y1)), key=lambda c: sum(c[:3]))
        for y in range(Y0, Y1):
            a, b = px[X0, y], px[X1, y]
            for x in range(X0 + 1, X1):
                t = (x - X0) / (X1 - X0)
                px[x, y] = tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(4))
        f = ImageFont.truetype(POLICE_EXPL2, 14)
        while f.getlength(PLAQUE_TXT) > X1 - X0 - 10:
            f = ImageFont.truetype(POLICE_EXPL2, f.size - 1)
        ImageDraw.Draw(out).text(((X0 + X1) / 2, (Y0 + Y1) / 2 + 1), PLAQUE_TXT, font=f,
                                 fill=sombre[:3] + (255,), anchor='mm')
    return out


# ---------------------------------------------------------------------------
# Écran « JAUGE MY CHARA » (RSLmain070_base_n_D8) : phrase jaune, grande accroche
# calligraphiée (+ copies masque / lueur), bonus et « スロットチャンス!! ».
JAUGE_PHRASE = 'Les duels et les Tag Battles remplissent la jauge My Chara !'
JAUGE_ACCROCHE = 'JAUGE PLEINE = PIÈCES MY CHARA !'


def _ligne_texte(out, txt, cx, cy, h, police, haut, bas, contour, ombre=True, halo=None):
    """Texte centré (cx, cy), hauteur des majuscules h, dégradé vertical haut->bas."""
    from PIL import ImageFilter
    t = int(h * 1.45)
    f = ImageFont.truetype(police, t)
    while f.getbbox('H')[3] - f.getbbox('H')[1] > h:
        t -= 1; f = ImageFont.truetype(police, t)
    W, H = out.size
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).text((cx, cy), txt, font=f, fill=255, anchor='mm')
    bb = m.getbbox()
    if halo:
        hl = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(4))
        c = Image.new('RGBA', (W, H), halo); c.putalpha(hl); out.alpha_composite(c)
        c = Image.new('RGBA', (W, H), (255, 255, 255, 0)); c.putalpha(m); out.alpha_composite(c)
        return
    if ombre:
        sh = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); c.putalpha(sh); out.alpha_composite(c, (2, 2))
    if contour:
        ct = m.filter(ImageFilter.MaxFilter(3))
        c = Image.new('RGBA', (W, H), contour + (255,)); c.putalpha(ct); out.alpha_composite(c)
    g = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(g)
    for y in range(bb[1], bb[3] + 1):
        u = (y - bb[1]) / max(1, bb[3] - bb[1])
        d.line([(0, y), (W, y)], fill=tuple(int(haut[i] + (bas[i] - haut[i]) * u) for i in range(3)) + (255,))
    g.putalpha(m); out.alpha_composite(g)


def jauge(im):
    import tex_titres as T
    px = im.load()
    out = im.copy()
    op = out.load()
    # phrase jaune : traits effacés sur le fond texturé
    effacer_traits(out, px, 150, 860, 168, 200, seuil=40, gras=2)
    # accroche : bande refaite en recopiant une colonne propre (bord du cadre horizontal)
    for y in range(196, 270):
        c = px[96, y]
        for x in range(97, 905):
            op[x, y] = c
    _ligne_texte(out, JAUGE_PHRASE, 505, 184, 16, POLICE_EXPL2, (255, 225, 60), (240, 150, 0), (40, 25, 0))
    _ligne_texte(out, JAUGE_ACCROCHE, 505, 236, 34, POLICE, (255, 255, 255), (170, 185, 195), (15, 15, 20))
    # copie « masque » (blanc sur noir, dans le petit cadre) et copie « lueur »
    for y in range(376, 416):                       # bord bas du petit cadre (colonne propre)
        c = px[50, y]
        for x in range(51, 472):
            op[x, y] = c
    _ligne_texte(out, JAUGE_ACCROCHE, 250, 397, 14, POLICE, (255, 255, 255), (255, 255, 255), None, ombre=False)
    out.paste((0, 0, 0, 0), (30, 425, 480, 468))
    _ligne_texte(out, JAUGE_ACCROCHE, 250, 446, 14, POLICE, (255, 255, 255), (255, 255, 255), None,
                 halo=(255, 255, 255, 0))
    # bonus et « スロットチャンス!! » : fond transparent -> zone vidée, texte au dégradé d'origine
    for (x0, y0, x1, y1), txt in (((520, 282, 995, 328), 'BONUS NEW PARTNER !!'),
                                  ((520, 332, 995, 378), 'BONUS NEW RIVAL !!'),
                                  ((520, 382, 995, 428), 'BONUS TAG 2 DE SUITE !!'),
                                  ((520, 432, 995, 478), 'BONUS DUEL 3 DE SUITE !!'),
                                  ((30, 488, 960, 595), 'CHANCE AU SLOT !!')):
        out.paste((0, 0, 0, 0), (x0, y0, x1, y1))
        T.poser(im, out, txt, x0, x1, y0, y1, effacer=False, ech=(x0, x1))
    return out


# Sous-étiquettes du bouton « GARAGE & BOUTIQUE » (TMLmain010_panel_04, version cyan) :
# 用品 / エアロ / チューニング, posées par-dessus (kanji gardés), couleur d'origine, contour épais.
GARAGE_SOUS = [('ACCESSOIRES', 161, (245, 160, 255)), ('AÉRO', 187, (110, 255, 110)),
               ('TUNING', 209, (245, 240, 90))]


def garage_sous(out, cx=392, h=16):
    d = ImageDraw.Draw(out)
    for txt, cy, coul in GARAGE_SOUS:
        t = int(h * 1.45)
        f = ImageFont.truetype(POLICE, t)
        while f.getbbox('H')[3] - f.getbbox('H')[1] > h or f.getlength(txt) > 160:
            t -= 1; f = ImageFont.truetype(POLICE, t)
        d.text((cx, cy), txt, font=f, fill=coul + (255,), anchor='mm', stroke_width=3, stroke_fill=(20, 10, 25, 255))


# ---------------------------------------------------------------------------
# Atlas de l'atelier de tuning (TUNmain010_select_n_D8) : catégories (2 couleurs),
# boutons « Dコインチャージ » (posé sur les kanji) et « 頭文字D.NET 特典価格 ».
TUN_CATS = ['PUISSANCE', 'SUSPENSIONS', 'CARROSSERIE', 'ÉLECTRICITÉ']
TUN_BOITES = [(429, 869, 573, 903), (417, 920, 584, 953), (429, 969, 572, 1003), (436, 1019, 564, 1054)]


def tun_select(im):
    import tex_titres as T
    out = im.copy()
    for dx in (0, 200):
        for (x0, y0, x1, y1), txt in zip(TUN_BOITES, TUN_CATS):
            X0, X1 = x0 + dx - 6, x1 + dx + 6
            out.paste((0, 0, 0, 0), (X0, y0, X1, y1))
            T.poser(im, out, txt, X0, X1, y0, y1, effacer=False, ech=(x0 + dx, x1 + dx))
    # étiquette « 頭文字D.NET 特典価格 » : case noire à liseré blanc (660-797, 2-21)
    out.paste((0, 0, 0, 255), (663, 5, 795, 19))
    f = ImageFont.truetype(POLICE_EXPL2, 12)
    while f.getlength('PRIX SPÉCIAL D.NET') > 128:
        f = ImageFont.truetype(POLICE_EXPL2, f.size - 1)
    ImageDraw.Draw(out).text((729, 12), 'PRIX SPÉCIAL D.NET', font=f, fill=(240, 240, 240, 255), anchor='mm')
    for (x0, y0, x1, y1), pal in (((10, 265, 195, 390), T.CYAN), ((410, 265, 595, 390), T.OR)):
        kx0, ky0, kx1, ky1 = T.kanji(im, x0, y0, x1, y1)
        T.poser(im, out, 'RECHARGE\nD COIN', x0 + 4, x1 - 4, ky0, ky1, etirement=(0.5, 1.0),
                effacer=False, ech=(x0, x1), contour_force=14, palette=pal, ombre=True)
    return out


# ---------------------------------------------------------------------------
# Écran « mission réussie » (RSLmain030_mission_n_D8) : en-têtes des 8 panneaux de mode,
# mots « ミッション » / « クリア » (version normale + lueur).
MISSION_MODES = [['LÉGENDE DES ROUTES', 'TIME ATTACK', 'DUEL NATIONAL', 'ÉVÉNEMENTS'],
                 ['PROJET KANTO', 'TAG NATIONAL', 'DUEL EN SALLE', 'TAG BATTLE']]


def couleur_cadre(px, x0, y0, x1, y1):
    """Couleur du liseré d'un panneau : moyenne des pixels opaques les plus saturés et clairs."""
    import colorsys
    cand = []
    for y in range(max(0, y0), y1):
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            if a < 200:
                continue
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if l > 0.35:
                cand.append((s * l, (r, g, b)))
    cand.sort(reverse=True)
    top = [c for _, c in cand[:max(1, len(cand) // 20)]]
    return tuple(sum(c[i] for c in top) // len(top) for i in range(3))


def mission(im):
    import tex_titres as T
    px = im.load()
    out = im.copy()
    for r, (ya, yb) in enumerate(((24, 47), (192, 215))):
        for c, txt in enumerate(MISSION_MODES[r]):
            coul = couleur_cadre(px, c * 320 + 5, ya - 20, c * 320 + 315, yb + 20)
            effacer_traits(out, px, c * 320 + 42, c * 320 + 280, ya, yb, seuil=40, gras=2)
            import colorsys
            h, l, sa = colorsys.rgb_to_hls(*(v / 255 for v in coul))
            coul = tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, min(0.62, l), min(1, sa * 1.6 + 0.15)))
            clair = tuple(min(255, int(v + (255 - v) * 0.3)) for v in coul)
            _ligne_texte(out, txt, c * 320 + 160, (ya + yb) / 2, 13, POLICE_EXPL2,
                         clair, coul, None, ombre=True)
    for (x0, y0, x1, y1), txt in (((660, 355, 940, 428), 'MISSION'), ((664, 454, 932, 523), 'MISSION'),
                                  ((984, 350, 1259, 435), 'RÉUSSIE'), ((988, 449, 1252, 529), 'RÉUSSIE')):
        out.paste((0, 0, 0, 0), (x0, y0, x1 + 1, y1 + 1))
        T.poser(im, out, txt, x0, x1, y0, y1, effacer=False, ech=(x0, x1))
    return out


# ---------------------------------------------------------------------------
# Clavier de saisie du nom (LICnewc050_key01/02/03) : prononciation (romaji) écrite en
# petit dans le coin bas-droit de chaque touche ; touches de mode lisibles.
CLAV_X = [102, 152, 202, 252, 302, 372, 422, 472, 522, 572, 642, 692, 742]
CLAV_Y = [(59, 94), (104, 136), (145, 179), (188, 222), (231, 266)]
_KANA = [['a', 'i', 'u', 'e', 'o'], ['ka', 'ki', 'ku', 'ke', 'ko'], ['sa', 'shi', 'su', 'se', 'so'],
         ['ta', 'chi', 'tsu', 'te', 'to'], ['na', 'ni', 'nu', 'ne', 'no'],
         ['ha', 'hi', 'fu', 'he', 'ho'], ['ma', 'mi', 'mu', 'me', 'mo'], ['ya', 'yu', 'yo', 'k→g', 'h→p'],
         ['ra', 'ri', 'ru', 're', 'ro'], ['wa', 'wo', 'n', 'xtsu', 'long'],
         ['xa', 'xi', 'xu', 'xe', 'xo'], ['xya', 'xyu', 'xyo', 'espace', None]]
_MODES = [None, 'hira', 'kata', 'ABC', 'FIN']


def _etiquette_touche(out, txt, x0, y0, y1, w=38):
    f = ImageFont.truetype(os.path.join(os.path.dirname(POLICE), 'Montserrat-ExtraBold.otf'), 11)
    while f.getlength(txt) > w - 2:
        f = ImageFont.truetype(f.path, f.size - 1)
    ImageDraw.Draw(out).text((x0 + w - 2, y1 - 1), txt, font=f, fill=(15, 45, 110, 255), anchor='rd',
                             stroke_width=2, stroke_fill=(255, 255, 255, 235))


def clavier(im, kana=True):
    out = im.copy()
    if kana:
        for c, col in enumerate(_KANA):
            for r, txt in enumerate(col):
                if txt:
                    _etiquette_touche(out, txt, CLAV_X[c], *CLAV_Y[r])
    for r, txt in enumerate(_MODES):
        if txt:
            _etiquette_touche(out, txt, CLAV_X[12], *CLAV_Y[r])
    return out


# ---------------------------------------------------------------------------
# Bandeaux d'avertissement (MODmain020_mode_notice_a_D8, XRSmode070_notice_a_D8) et bulle
# « ボタンでストップ!! » (TMLslot010_cmn_notice_n_D8) : fond interpolé ligne par ligne,
# texte en italique gras dans la couleur d'origine (jaune ou rouge).
JAUNE = ((255, 236, 90), (240, 180, 0))
ROUGE = ((255, 120, 90), (225, 30, 10))
NOTICES = [  # (x début du texte, x cadre droit, y haut), texte, couleur
    ((48, 392, 5), 'Envoi à D.NET à la prochaine connexion', JAUNE),
    ((48, 222, 45), 'Disponible en ligne !', JAUNE),
    ((278, 385, 45), 'Pas commencé', ROUGE),
    ((48, 283, 85), 'Disponible avec un permis !', JAUNE),
    ((48, 222, 125), 'Conditions non remplies', ROUGE),
    ((278, 412, 125), 'Terminé', ROUGE),
    ((48, 162, 165), 'Pas en cours', ROUGE),
]
NOTICE_H = 10


def _vider_lignes(out, x0, x1, y0, y1):
    op = out.load()
    for y in range(y0, y1):
        a, b = op[x0 - 1, y], op[x1 + 1, y]
        for x in range(x0, x1 + 1):
            t = (x - x0 + 1) / (x1 - x0 + 2)
            op[x, y] = tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(4))


def _texte_zone(out, lignes, x0, x1, y0, y1, coul, police=None, hmax=12, contour=(30, 15, 0)):
    """Lignes de texte centrées dans la zone, taille max hmax (majuscules), réduite si besoin."""
    police = police or POLICE_EXPL
    n = len(lignes)
    h = min(hmax, int((y1 - y0) / n * 0.62))
    while h > 6:
        t = int(h * 1.45)
        f = ImageFont.truetype(police, t)
        while f.getbbox('H')[3] - f.getbbox('H')[1] > h:
            t -= 1; f = ImageFont.truetype(police, t)
        if max(f.getlength(l) for l in lignes) <= x1 - x0 - 4:
            break
        h -= 1
    for k, l in enumerate(lignes):
        cy = y0 + (y1 - y0) * (k + 0.5) / n
        _ligne_texte(out, l, (x0 + x1) / 2, cy, h, police, coul[0], coul[1], contour, ombre=False)


def notices(im):
    out = im.copy()
    for (xl, xr, yt), txt, coul in NOTICES:
        _vider_lignes(out, xl, xr - 6, yt + 5, yt + 27)
        _texte_zone(out, [txt], xl, xr - 6, yt + 5, yt + 27, coul, hmax=NOTICE_H)
    return out


def notices_grandes(im):
    """XRSmode070_notice_a_D8 : deux panneaux de 2 lignes."""
    out = im.copy()
    for (y0, y1), lignes in (((19, 62), ['DISPONIBLE', 'EN LIGNE !']),
                             ((99, 138), ['Tag avec un permis', 'Initial D uniquement'])):
        _vider_lignes(out, 20, 184, y0, y1)
        _texte_zone(out, lignes, 20, 184, y0, y1, JAUNE, hmax=11)
    return out


def bulle_stop(im):
    """TMLslot010_cmn_notice_n_D8 : bulle blanche « ボタンでストップ!! »."""
    out = im.copy()
    op = out.load()
    for y in range(19, 42):
        for x in range(34, 198):
            if op[x, y][3] > 128:
                op[x, y] = (255, 255, 255, op[x, y][3])
    _texte_zone(out, ['STOP AVEC LE BOUTON !!'], 36, 196, 19, 42, ((20, 20, 20), (20, 20, 20)),
                hmax=11, contour=None)
    return out


# ---------------------------------------------------------------------------
# Chapitres du mode histoire (KDSmain010_select_ep_01…16_n_D8, Resource) : plaque grise
# (y 26-125), plaque rose (y 176-275), masque blanc sur noir (6-138, 308-370).
# Intérieur vidé ligne par ligne (les bandes horizontales restent), nom de l'équipe en
# Komika Axis blanc cerné de noir ; « 編 » (chapitre) omis.
EPISODES = {1: 'AKINA\nSPEEDSTARS', 2: 'MYOGI\nNIGHTKIDS', 3: 'AKAGI\nREDSUNS', 4: 'EMPEROR',
            5: 'SEVEN STAR\nLEAF', 6: 'ÉCOLE\nTODO', 7: 'ALLIANCE\nSAITAMA', 8: "LES HOMMES\nDE L'EVO",
            9: 'PURPLE\nSHADOW', 10: 'FAUX\nPROJET D', 11: 'TEAM 246', 12: 'RT KATAGIRI\nS-V',
            13: 'TEAM\nSPIRAL', 14: 'SIDEWINDER', 15: 'TOFU\nFUJIWARA', 16: 'RANG\nINFINITY'}


def episode(im, k):
    """Choix de l'utilisateur : kanji et décor gardés, nom posé PAR-DESSUS (contour épais)."""
    from PIL import ImageFilter
    out = im.copy()
    lignes = EPISODES[k].split('\n')
    for y0, y1 in ((26, 125), (176, 275)):
        calque = Image.new('RGBA', out.size, (0, 0, 0, 0))
        _texte_zone(calque, lignes, 30, 248, y0 + 6, y1 - 6, ((255, 255, 255), (190, 195, 205)),
                    police=POLICE, hmax=30, contour=(0, 0, 0))
        a_ = calque.getchannel('A').filter(ImageFilter.MaxFilter(5))
        fond = Image.new('RGBA', out.size, (0, 0, 0, 0)); fond.putalpha(a_)
        out.alpha_composite(fond)
        ombre = Image.new('RGBA', out.size, (0, 0, 0, 0)); ombre.putalpha(a_.filter(ImageFilter.GaussianBlur(3)))
        out.alpha_composite(ombre, (2, 2))
        out.alpha_composite(calque)
    return out


# ---------------------------------------------------------------------------
# Petites étiquettes du HUD de course : réécriture générique.
# item = (boîte approximative (x0, y0, x1, y1), texte, (xa, xb) largeur permise ou None, ancre)
# Le texte d'origine (pixels opaques et clairs) est localisé dans la boîte, sa couleur est
# échantillonnée, la zone est vidée (transparente si le fond l'est, sinon interpolée ligne
# par ligne) et le français est écrit à la même hauteur, ancré à gauche ('l') ou centré ('m').
def reecrire(im, items, police=None, seuil=150):
    from PIL import ImageFilter
    police = police or POLICE_EXPL2
    px = im.load()
    out = im.copy()
    for item in items:
        (x0, y0, x1, y1), txt, larg, ancre = item[:4]
        hfix = item[4] if len(item) > 4 else None
        s_ = item[5] if len(item) > 5 else seuil
        pts = [(x, y) for x in range(x0, x1) for y in range(y0, y1)
               if px[x, y][3] > 120 and max(px[x, y][:3]) > s_]
        if not pts:
            print('  rien trouvé pour', txt); continue
        tx0, ty0 = min(p[0] for p in pts), min(p[1] for p in pts)
        tx1, ty1 = max(p[0] for p in pts), max(p[1] for p in pts)
        vifs = sorted((px[x, y][:3] for x, y in pts), key=lambda c: -max(c))[:max(1, len(pts) // 4)]
        coul = tuple(sum(c[i] for c in vifs) // len(vifs) for i in range(3))
        bord = [px[x, y][3] for x in (x0, x1 - 1) for y in range(y0, y1)]
        transparent = sum(bord) / len(bord) < 100
        X0, X1 = max(0, tx0 - 3), min(im.width - 1, tx1 + 3)
        Y0, Y1 = max(0, ty0 - 2), min(im.height - 1, ty1 + 3)
        if transparent:
            out.paste((0, 0, 0, 0), (X0, Y0, X1 + 1, Y1 + 1))
        else:
            _vider_lignes(out, X0, X1, Y0, Y1)
        xa, xb = larg or (x0, x1)
        h = hfix or max(6, int((ty1 - ty0 + 1) * 0.72))
        t = int(h * 1.45)
        f = ImageFont.truetype(police, t)
        while f.getbbox('H')[3] - f.getbbox('H')[1] > h:
            t -= 1; f = ImageFont.truetype(police, t)
        while f.getlength(txt) > xb - xa and t > 7:
            t -= 1; f = ImageFont.truetype(police, t)
        cy = (ty0 + ty1) / 2
        m = Image.new('L', out.size, 0)
        dm = ImageDraw.Draw(m)
        if ancre == 'l':
            dm.text((max(xa, tx0 - 1), cy), txt, font=f, fill=255, anchor='lm')
        else:
            cx = min(max((tx0 + tx1) / 2, xa + f.getlength(txt) / 2), xb - f.getlength(txt) / 2)
            dm.text((cx, cy), txt, font=f, fill=255, anchor='mm')
        c = Image.new('RGBA', out.size, (0, 0, 0, 0)); c.putalpha(m.filter(ImageFilter.MaxFilter(3)))
        out.alpha_composite(c)
        c = Image.new('RGBA', out.size, coul + (255,)); c.putalpha(m)
        out.alpha_composite(c)
    return out


HUD_ETIQUETTES = {
    'RAChud_time_bg_n_D8': [((60, 6, 150, 30), 'TEMPS RESTANT', (60, 165), 'l'),
                            ((160, 22, 280, 44), 'TEMPS TOTAL', (160, 300), 'l')],
    'RAChud_sectiontime_n_D8': [((60, 70, 158, 92), 'TEMPS SECTION', (52, 160), 'l'),
                                ((158, 70, 240, 92), 'TEMPS TOUR', (160, 258), 'l'),
                                ((0, 253, 68, 274), 'RECORD PERSO', (0, 70), 'm'),
                                ((68, 253, 140, 274), 'RECORD ÉVÉN.', (70, 140), 'm'),
                                ((140, 253, 240, 274), 'SCORE SECTION', (140, 258), 'm'),
                                ((16, 274, 52, 294), 'GÉNÉRAL', (14, 56), 'm'),
                                ((84, 274, 122, 294), 'MODÈLE', (82, 124), 'm'),
                                ((156, 274, 192, 294), 'SALLE', (152, 196), 'm'),
                                ((16, 294, 52, 314), 'PODIUM', (8, 64), 'm'),
                                ((84, 294, 128, 314), 'RANG', (76, 134), 'm'),
                                ((152, 294, 196, 314), 'TOP', (146, 202), 'm'),
                                ((34, 370, 120, 391), 'SCORE VIRAGE', (34, 150), 'l', 8, 70),
                                ((34, 392, 120, 413), 'SCORE TOTAL', (34, 150), 'l', 8, 70)],
    'RAChud_advantage_bg_n_D8': [((80, 4, 176, 22), 'ÉCART RIVAL', (70, 190), 'm'),
                                 ((80, 84, 176, 102), 'ÉCART RIVAL', (70, 190), 'm')],
    'RAChud_advantage_ghost_bg_n_D8': [((76, 4, 174, 32), 'ÉCART FANTÔME', (60, 195), 'm', 9),
                                       ((76, 94, 174, 122), 'ÉCART FANTÔME', (60, 195), 'm', 9, 80)],
    'RSLmain010_dpoint_n_D8': [((56, 74, 290, 106), 'POINTS PILOTE', (58, 330), 'l'),
                               ((55, 220, 200, 254), 'TOTAL GAGNÉ', (55, 300), 'l', None, 120),
                               ((0, 282, 170, 308), 'Points de course', (0, 172), 'l', 11),
                               ((170, 282, 340, 308), 'Bonus drift', (172, 345), 'l', 11),
                               ((0, 310, 172, 338), 'Bonus 2 victoires', (0, 172), 'l', 11),
                               ((172, 310, 345, 338), 'Bonus 3 victoires', (172, 345), 'l', 11)],
    'RAChud_mode_sub_n_D8': [((0, 122, 160, 148), 'DÉFI BUNTA', None, 'l', 9),
                             ((0, 154, 160, 174), 'DUEL', None, 'l'),
                             ((0, 185, 160, 204), 'TIME ATTACK', None, 'l'),
                             ((0, 215, 160, 234), 'DRIFT CONTEST', None, 'l')],
}


def _par_dessus(out, lignes, x0, x1, y0, y1, hmax, police=None, coul=None):
    """Texte posé par-dessus les kanji (choix utilisateur) : blanc→gris (ou dégradé clair→coul),
    contour noir épais + ombre."""
    from PIL import ImageFilter
    calque = Image.new('RGBA', out.size, (0, 0, 0, 0))
    grad = ((255, 255, 255), (190, 195, 205))
    if coul:
        grad = (tuple(min(255, int(v + (255 - v) * 0.55)) for v in coul), coul)
    _texte_zone(calque, lignes, x0, x1, y0, y1, grad,
                police=police or POLICE, hmax=hmax, contour=(0, 0, 0))
    a_ = calque.getchannel('A').filter(ImageFilter.MaxFilter(5))
    fond = Image.new('RGBA', out.size, (0, 0, 0, 0)); fond.putalpha(a_)
    out.alpha_composite(fond)
    ombre = Image.new('RGBA', out.size, (0, 0, 0, 0)); ombre.putalpha(a_.filter(ImageFilter.GaussianBlur(3)))
    out.alpha_composite(ombre, (2, 2))
    out.alpha_composite(calque)


# Bandeaux de mode en course (RAChud_mode_01…07) et 全国 / 店内 (RAChud_mode_06_opt)
HUD_MODES = {1: 'LÉGENDE DES ROUTES', 2: 'TIME ATTACK', 3: 'DUEL NATIONAL', 4: 'ÉVÉNEMENTS',
             5: 'PROJET KANTO', 6: 'TAG BATTLE', 7: 'DUEL EN SALLE'}


def hud_mode(im, k):
    out = im.copy()
    px = im.load()
    xs = [x for x in range(20, im.width) for y in range(44, 92) if px[x, y][3] > 200 and sum(px[x, y][:3]) > 600]
    cx = (min(xs) + max(xs)) / 2 if xs else 192
    demi = min(cx - 5, im.width - 5 - cx, 160)
    # couleur du mode : barre colorée sous les kanji (saturée, comme les en-têtes de mission)
    import colorsys
    sat = []
    for y in range(80, im.height):
        for x in range(0, im.width, 2):
            r, g, b, a = px[x, y]
            hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if a > 150 and ss > 0.6 and 0.15 < ll < 0.7:
                sat.append((r, g, b))
    c = tuple(sum(v[i] for v in sat) // len(sat) for i in range(3)) if sat else (200, 200, 200)
    h, l, sa = colorsys.rgb_to_hls(*(v / 255 for v in c))
    c = tuple(int(v * 255) for v in colorsys.hls_to_rgb(h, min(0.6, max(0.45, l)), min(1, sa * 1.5 + 0.2)))
    _par_dessus(out, [HUD_MODES[k]], int(cx - demi), int(cx + demi), 44, 92, 24, coul=c)
    return out


def hud_mode_opt(im):
    out = im.copy()
    _par_dessus(out, ['NATIONAL'], 4, 118, 8, 44, 20)
    _par_dessus(out, ['EN SALLE'], 4, 118, 67, 105, 20)
    return out
