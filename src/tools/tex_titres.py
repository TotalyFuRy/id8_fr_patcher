#!/usr/bin/env python3
"""Titres d'écran (*_headline*) : le japonais est effacé et remplacé par le français en
Komika Axis, rempli avec le même dégradé (couleur et opacité ligne par ligne) que les
lettres d'origine, avec leur contour noir s'il existe (choix de l'utilisateur). La plupart
des textures contiennent le titre deux fois (normal puis reflet atténué) : chaque bande
détectée reçoit la traduction avec le dégradé de sa propre bande.

  tex_titres.py <dossier tex_fr> [aperçu.png]
Écrit tex_fr/<NOM>.png pour chaque titre de TITRES (extraits de extracted/).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tex_extraire
from PIL import Image, ImageDraw, ImageFont

POLICE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'KOMIKAX_.ttf')

# nom de texture -> texte (une chaîne = même texte sur chaque bande ; une liste = un
# texte par bande, de haut en bas ; une liste de listes = plusieurs mots par bande)
TITRES = {
    'CINmain010_headline_a_D8': 'RECHARGE D COIN',
    'CNT_headline_a_D8': 'CONTINUE',
    'CNTmain020_T_headline_a_D8': 'FANTÔME',
    'CRS_headline_a_D8': 'PARCOURS',
    'CRSmain010_subheadline_a_D8': [['MOMENT', 'MÉTÉO'], ['ROUTE', 'COL']],
    'GARmain010_headline_n_D8': 'GARAGE',
    'GARnewc010_headline_n_D8': 'NOUVELLE VOITURE',
    'GARpart10_headline_n_D8': 'CHOIX DE LA BOUTIQUE',
    'GOVestc010_headline_a_D8': "STICKERS D'ÉVÉNEMENT",
    'GOVmile010_headline_n_D8': 'KILOMÉTRAGE',
    'GOVpass010_headline_a_D8': 'MOT DE PASSE PROVISOIRE',
    'GOVscsh010_headline_n_D8': "CAPTURE D'ÉCRAN",
    'GOVstmp010_headline_n_D8': 'TAMPONS',
    'KAI010_update_info_headline_m': ['MISE À JOUR DU PERMIS', 'RENOUVELLEMENT ET MISE À JOUR DU PERMIS',
                                       'APPUYEZ SUR START.'],
    'LICeven020_headline_n_D8': "RÉSULTATS FINAUX DE L'ÉVÉNEMENT",
    'LICeven070_headline_n_D8': "LOTS DE L'ÉVÉNEMENT",
    'LICnewc_040_headline_a_D8': 'CHOIX DU MY CHARA',
    'LICnewc_050_headline_a_D8': 'SAISIE DU NOM',
    'LICnewc_060_headline_a_D8': 'INSCRIT !',   # texture étroite (280 px)
    'LICrene010_headline_a_D8': 'RENOUVELLEMENT DU PERMIS',
    'LICstar030_headline_a_D8': 'PERMIS INITIAL D',
    'LICupdt010_headline_a_D8': 'TRANSFERT DU PERMIS',
    'LICupdt050_headline_a_D8': 'BONUS DE TRANSFERT',
    'MOD_headline_a_D8': 'MODE',
    'PRTmain010_aero_headline_n_D8': 'BOUTIQUE AÉRO',
    'PRTmain010_parts_headline_n_D8': 'BOUTIQUE ACCESSOIRES',
    'RSLmain010_headline_n_D8': 'RÉSULTATS',
    'RSLmain020_headline_n_D8': 'RÉCOMPENSES',
    'RSLmain021_headline_XZ_n_D8': 'NIVEAU TAG',
    'RSLmain021_headline_n_D8': 'CLASSE',
    'RSLmain040_headline_n_D8': 'CHOIX DU TITRE',
    'RSLmain070_headline_n_D8': 'JAUGE MY CHARA',
    'TMLadvt010_headline_a_D8': 'INITIAL D FACTORY',
    'TMLcnfg010_headline_a_D8': 'CONFIGURATION',
    'TMLcstm010_headline_a_D8': 'MY SLOT',
    'TMLdnet010_headline_a_D8': "ACHAT D'ACCÈS",
    'TMLmain010_headline_a_D8': 'MENU FACTORY',
    'TMLplad010_headline_a_D8': 'DONNÉES DE JEU',
    'TMLslot010_headline_000_n_D8': 'TITRES',
    'TMLslot010_headline_mych_n_D8': 'MY CHARA',
    'TMLslot010_headline_myfm_n_D8': 'MY FRAME',
    'TUNmain010_headline_n_D8': ['TUNING', 'TUNING', 'AMÉLIORATION', 'AMÉLIORATION'],
    'XRKmain010_headline_a_D8': "CHOIX DE L'ÉTAPE",
    'XRSmain030_headline_n_D8': 'CHOIX DE LA ROUTE',
    'XRSmain070_headline_n_D8': 'MODE',
    'XRZmain070_headline_n_D8': 'RÉPARTITION DU BOOST',
    'ZENmain010_headline_n_D8': 'POSE DE BARRICADES',
    # accroches de l'écran de choix d'histoire (le titre anglais TeamSide… reste : '' = garder)
    'KDSmain010_headline_01_n_D8': ["DEVIENS MEMBRE D'UNE ÉQUIPE ET DOMINE LES ROUTES !!", '', ''],
    'KDSmain010_headline_02_n_D8': ['OUVRE-TOI LA VOIE SUR LES ROUTES DE TES RIVAUX !!', '', ''],
    'KDSmain010_headline_03_n_D8': ['LES ÉTAPES CHANGENT CHAQUE LUNDI !!', '', ''],
    'KDSmain010_headline_04_n_D8': ['LE MAÎTRE DES ROUTES EST LÀ : DÉFIE LA LÉGENDE !!', '', ''],
    # défis affichés pendant la course (ドラテク特訓) : ミゾ落とし, インベタのイン, …
    'RAChud_mode_Ksub_text_n_D8': ['RIGOLE !!', 'INTÉRIEUR MAX !!', 'RACCOURCI !!', 'ATTAQUE AVEUGLE !!',
                                   'ROUE LEVÉE !!', 'MUR !?', 'FREIN !?'],
    # menus
    'DIA_cmn_access_add_n_D8': ['CONNEXION…', 'VEUILLEZ PATIENTER'],
    'MODmain020_mode_a_D8': ['LÉGENDE DES ROUTES', 'TIME ATTACK', 'DUEL NATIONAL', 'ÉVÉNEMENTS'],
    'MODmain020_mode_caption_a_D8': ["AVEC LES NOUVEAUX RIVAUX D'INITIAL D,\nFORGE TA PROPRE THÉORIE DE LA VITESSE !",
                                     'BATS LES RECORDS DU MONDE !',
                                     'DUEL EN LIGNE CONTRE LES PILOTES DU MONDE ENTIER !'],
}

# Texte imprimé sur une image : le français est posé PAR-DESSUS, dans une zone fixe
# (x0, y0, x1, y1), avec le dégradé d'origine de la zone et un contour noir épais qui
# masque le japonais. 'masque' : vignette blanche sur fond noir -> zone repeinte en noir,
# texte blanc.
CYAN = [(0.0, (255, 255, 255)), (0.45, (225, 246, 255)), (0.55, (110, 205, 240)), (1.0, (40, 130, 200))]
CUIVRE = [(0.0, (255, 244, 236)), (0.55, (240, 186, 150)), (1.0, (190, 118, 86))]
OR = [(0.0, (255, 252, 220)), (0.5, (250, 225, 110)), (1.0, (200, 140, 30))]
ROUGE = [(0.0, (255, 220, 160)), (0.5, (255, 120, 40)), (1.0, (190, 30, 10))]
NACRE = [(0.0, (255, 255, 255)), (0.5, (225, 240, 235)), (1.0, (190, 170, 215))]


def _hde(txt):
    return [((175, 18, 470, 84), txt, 'image')]

def _mod(txt, court):
    return [((8, 35, 245, 112), txt, 'cuivre'), ((262, 35, 505, 112), txt, 'cyan'),
            ((522, 16, 642, 60), court, 'masque')]

def _tml(txt, court, y0=20, y1=140):
    # boutons du menu Factory (TMLmain010_panel_*) : cuivre / cyan / masque
    return [((8, y0, 245, y1), txt, 'cuivre'), ((262, y0, 505, y1), txt, 'cyan'),
            ((522, 12, 642, 72), court, 'masque_tml')]

def _cnt(titre):
    return [((8, 50, 248, 124), titre, 'cuivre'), ((268, 50, 505, 124), titre, 'cyan')]


SURCOUCHES = {
    **{f'CNT_panel_{k}_a_D8': None for k in ('01', '02', '11', '12', '13', '21', '22', '31', '41', '51', '71')},
    'HDEcmn000_mode_01_n_D8': _hde('LÉGENDE DES ROUTES'),
    'HDEcmn000_mode_02_n_D8': _hde('TIME ATTACK'),
    'HDEcmn000_mode_03_n_D8': _hde('DUEL NATIONAL'),
    'HDEcmn000_mode_04_n_D8': _hde('ÉVÉNEMENTS'),
    'HDEcmn000_mode_05_n_D8': _hde('PROJET KANTO'),
    'HDEcmn000_mode_06_n_D8': _hde('TAG'),
    'HDEcmn000_mode_07_n_D8': _hde('DUEL EN SALLE'),
    'HDEcmn000_mode_TML_n_D8': [((140, 8, 470, 84), 'INITIAL D FACTORY', 'image')],
    'TMLmain010_panel_01_a_D8': _tml('MENU\nFACTORY', 'MENU\nFACTORY'),
    'TMLmain010_panel_02_a_D8': _tml('PERMIS\nPROVISOIRE', 'PERMIS\nPROVISOIRE'),
    'TMLmain010_panel_04_a_D8': _tml('GARAGE\n& BOUTIQUE', 'GARAGE\n& BOUTIQUE', 20, 135),
    'TMLmain010_panel_05_a_D8': _tml('RECHARGE\nD COIN', 'RECHARGE\nD COIN', 80, 210),
    'TMLmain010_panel_06_a_D8': _tml('MY SLOT', 'MY SLOT'),
    'TMLmain010_panel_07_a_D8': _tml('DONNÉES\nDE JEU', 'DONNÉES\nDE JEU'),
    'TMLmain010_panel_08_a_D8': _tml('CONFIG', 'CONFIG'),
    'TMLmain010_panel_09_a_D8': _tml('ACCÈS\nD.NET', 'ACCÈS\nD.NET', 20, 145),
    'TMLmain010_panel_10_a_D8': _tml('VERS LES\nMODES', 'VERS LES\nMODES'),
    'MODmain010_panel_a_D8': [
        ((25, 38, 362, 128), 'EN SOLO', 'cyan'), ((440, 38, 760, 128), 'EN ÉQUIPE', 'cyan'),
        ((840, 38, 1150, 128), 'EN DUEL', 'cyan'),
        ((25, 438, 362, 528), 'EN SOLO', 'cuivre'), ((440, 438, 760, 528), 'EN ÉQUIPE', 'cuivre'),
        ((840, 438, 1150, 528), 'EN DUEL', 'cuivre'),
        ((12, 812, 205, 862), 'EN SOLO', 'masque'), ((420, 812, 580, 862), 'EN ÉQUIPE', 'masque'),
        ((820, 812, 980, 862), 'EN DUEL', 'masque')],
    'MODmain020_panel_01_a_D8': _mod('LÉGENDE DES ROUTES', 'LÉGENDE'),
    'LIC_panel_01_a_D8': _mod('CRÉER', 'CRÉER'),                     # Resource/LIC : 発行する
    'LIC_panel_02_a_D8': _mod('PASSER', 'PASSER'),                   # 発行しない
    'MODmain020_panel_02_a_D8': _mod('TIME ATTACK', 'TIME ATT.'),     # Resource/MOD/*.efo
    'MODmain020_panel_03_a_D8': _mod('DUEL NATIONAL', 'DUEL NAT.'),
    'MODmain020_panel_04_a_D8': _mod('ÉVÉNEMENTS', 'ÉVÉNEMENT'),
    'MODmain020_panel_05_a_D8': _mod('DUEL NATIONAL', 'DUEL NAT.'),
    'MODmain020_panel_06_a_D8': _mod('ÉVÉNEMENTS', 'ÉVÉNEMENT'),
    'MODmain020_panel_07_a_D8': _mod('ÉVÉNEMENTS', 'ÉVÉNEMENT'),
}


# Atlas où textes et décors partagent les mêmes lignes : on n'efface qu'une ZONE.
# 'degrade' : zone vidée puis texte avec le dégradé d'origine de la zone ;
# 'bulle' : texte sombre sur bulle blanche, effacé trait par trait, réécrit en noir.
ZONES = {
    'LICnewc020_advertising_license_a_D8': [
        ((80, 3, 792, 86), 'AVEC UN PERMIS, ENCORE PLUS DE JEU !', 'degrade'),
        ((585, 95, 816, 170), 'PERMIS INITIAL D\nBONUS DE CRÉATION !', 'degrade'),
        ((585, 180, 706, 223), 'PERMIS INITIAL D\nBONUS !', 'degrade'),
        ((585, 229, 823, 256), 'TICKET CONTINUE OFFERT !', 'degrade'),
        ((420, 468, 735, 582), 'SAUVEGARDE\nTA VOITURE ET\nTON AVATAR !', 'bulle'),
    ],
}


def zones(nom, items):
    import tex_etiquettes
    im = tex_extraire.image(nom)
    out = im.copy()
    px = im.load()
    for (x0, y0, x1, y1), txt, genre in items:
        if genre == 'degrade':
            out.paste((0, 0, 0, 0), (x0, y0, x1, y1))
            poser(im, out, txt, x0, x1, y0, y1, effacer=False, ech=(x0, x1))
        else:
            # intérieur de bulle blanc uni : les pixels opaques de la zone sont repeints en blanc
            op = out.load()
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    if op[xx, yy][3] > 128:
                        op[xx, yy] = (255, 255, 255, op[xx, yy][3])
            lig = txt.split('\n')
            hh = (y1 - y0) / len(lig)
            d = ImageDraw.Draw(out)
            t = int(hh * 0.62)
            while t > 8 and max(ImageFont.truetype(POLICE, t).getlength(l) for l in lig) > (x1 - x0) * 0.9:
                t -= 1
            f = ImageFont.truetype(POLICE, t)
            for k, l in enumerate(lig):
                d.text(((x0 + x1) / 2, y0 + hh * (k + 0.5)), l, font=f, fill=(15, 15, 15, 255), anchor='mm')
    return im, out


TAILLE_SUR = 0.58   # hauteur des lettres posées sur une image / hauteur des kanji (choix utilisateur)


def kanji(im, x0, y0, x1, y1):
    """Boîte des kanji dans la zone : pixels opaques et clairs (lettres d'origine)."""
    px = im.load()
    xs, ys = [], []
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            if a > 200 and r + g + b > 520:
                xs.append(x); ys.append(y)
    if len(xs) < 20:
        return x0, y0, x1, y1
    xs.sort(); ys.sort()
    k = len(xs) // 50                             # on ignore les 2 % extrêmes (reflets isolés)
    k2 = len(ys) // 400                           # en bas : le vrai point le plus bas
    return xs[k], ys[k], xs[-1 - k], ys[-1 - k2]


def surcouche(nom, items):
    import tex_etiquettes
    if items is None and nom.startswith('CNT_panel_'):
        items = _cnt(tex_etiquettes.CNT[nom[10:12]][0])
    im = tex_extraire.image(nom)
    out = im.copy()
    for (x0, y0, x1, y1), txt, genre in items:
        if genre in ('masque', 'masque_tml'):
            if genre == 'masque_tml':                 # octogone propre pris sur le masque d'EXIT
                out.paste(tex_extraire.image('TMLmain010_panel_03_a_D8').crop((x0, y0, x1, y1)), (x0, y0))
            else:
                out.paste((0, 0, 0, 255), (x0, y0, x1, y1))
            d = ImageDraw.Draw(out)
            t = int((y1 - y0) * 0.7)
            while t > 8 and ImageFont.truetype(POLICE, t).getlength(txt) > (x1 - x0) - 4:
                t -= 1
            d.text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=ImageFont.truetype(POLICE, t),
                   fill=(255, 255, 255, 255), anchor='mm')
        else:
            pal = {'cyan': CYAN, 'cuivre': CUIVRE, 'or': OR, 'rouge': ROUGE, 'nacre': NACRE}.get(genre)
            # centré sur les kanji (pixels clairs et opaques de la zone), police réduite
            kx0, ky0, kx1, ky1 = kanji(im, x0, y0, x1, y1)
            cx, cy = (kx0 + kx1) / 2, (ky0 + ky1) / 2
            hk = (ky1 - ky0) / 2
            wk = max(kx1 - kx0, x1 - x0) / 2
            poser(im, out, txt, int(cx - wk), int(cx + wk), int(cy - hk), int(cy + hk),
                  etirement=(0.5, 1.0), effacer=False, ech=(x0, x1), contour_force=14,
                  palette=pal, ombre=True, hauteur=int((ky1 - ky0) * TAILLE_SUR),
                  base_y=ky1)                         # bas des lettres = point le plus bas des kanji
    return im, out


def bandes(im, seuil=40, ecart=6, min_h=10):
    """Bandes horizontales de texte : (y0, y1, x0, x1). Les petites lignes collées
    (furigana) sont fusionnées avec la ligne principale."""
    a = im.getchannel('A').point(lambda v: 255 if v > seuil else 0)
    w, h = im.size
    px = a.load()
    rows = [any(px[x, y] for x in range(0, w, 2)) for y in range(h)]
    res, deb = [], None
    for y, r in enumerate(rows + [False]):
        if r and deb is None:
            deb = y
        if not r and deb is not None:
            res.append([deb, y]); deb = None
    fus = []
    for b in res:
        if fus and b[0] - fus[-1][1] <= ecart:
            fus[-1][1] = b[1]
        else:
            fus.append(b)
    fus = [b for b in fus if b[1] - b[0] >= min_h]
    out = []
    for y0, y1 in fus:
        bb = a.crop((0, y0, w, y1)).getbbox()
        out.append((y0, y1, bb[0], bb[2]))
    return out


def segments(im, y0, y1, x0, x1, n):
    """Découpe une bande en n mots (séparés par les plus grands vides horizontaux)."""
    a = im.getchannel('A').load()
    vide = [all(a[x, y] <= 40 for y in range(y0, y1, 2)) for x in range(x0, x1)]
    trous, deb = [], None
    for i, v in enumerate(vide + [False]):
        if v and deb is None:
            deb = i
        if not v and deb is not None:
            trous.append((i - deb, x0 + deb, x0 + i)); deb = None
    coupes = sorted(sorted(trous, reverse=True)[:n - 1], key=lambda t: t[1])
    bornes, x = [], x0
    for _, a0, a1 in coupes:
        bornes.append((x, a0)); x = a1
    bornes.append((x, x1))
    return bornes


def profil(im, y0, y1, x0=0, x1=None):
    """Dégradé des lettres d'origine, ligne par ligne : (r, g, b, a) médians des pixels de
    remplissage (hors noir), ou None. Rend aussi : contour noir présent, fraction de pixels
    noirs (lettres sombres), couleur claire médiane (halo des lettres sombres)."""
    x1 = im.width if x1 is None else x1
    px = im.load()
    prof, noirs, total, clairs = [], 0, 0, []
    for y in range(y0, y1):
        rem = []
        for x in range(x0, x1):
            r, g, b_, a = px[x, y]
            if a > 20:
                total += 1
                if a > 150 and r + g + b_ < 60:
                    noirs += 1
                elif r + g + b_ >= 60:
                    rem.append((r, g, b_, a))
        clairs += rem[::7]
        if len(rem) >= 3:
            rem.sort(key=lambda p: p[0] + p[1] + p[2])
            m = rem[len(rem) // 2]
            al = sorted(p[3] for p in rem)[len(rem) // 2]
            prof.append((m[0], m[1], m[2], al))
        else:
            prof.append(None)
    frac = noirs / max(1, total)
    clairs.sort(key=lambda p: p[0] + p[1] + p[2])
    claire = clairs[len(clairs) * 3 // 4][:3] if clairs else (255, 255, 255)
    return prof, frac > 0.08, frac, claire


STYLE = 'lisse'  # 'brut' (profil d'origine), 'lisse' (retenu), 'chrome', 'uni'
PENTE = 0.18     # inclinaison façon italique, comme le katakana d'origine


def lisser(prof, l0, l1, n=48):
    """Profil d'origine lissé et rééchantillonné sur n points (0..1)."""
    pts = [(i, p) for i, p in enumerate(prof) if p]
    out = []
    for k in range(n):
        y = l0 + (l1 - l0) * k / (n - 1)
        poids = [(max(0.0, 1 - abs(i - y) / 4.0), p) for i, p in pts]
        tot = sum(pw for pw, _ in poids) or 1
        out.append(tuple(int(sum(pw * p[j] for pw, p in poids) / tot) for j in range(4)))
    return out


def _mix(a, b, t):
    return tuple(int(a[j] + (b[j] - a[j]) * t) for j in range(len(a)))


def couleur(style, t, brut, lisse):
    """Couleur d'une ligne de lettre (t = 0 en haut, 1 en bas)."""
    al = lisse[int(t * (len(lisse) - 1))][3]
    if style == 'brut':
        return brut
    if style == 'lisse':
        return lisse[int(t * (len(lisse) - 1))]
    if style == 'chrome':      # chrome type : blanc -> gris clair, horizon sombre, bleu-gris -> blanc
        cles = [(0.0, (255, 255, 255)), (0.42, (205, 218, 222)), (0.50, (70, 82, 88)),
                (0.56, (120, 138, 146)), (1.0, (236, 244, 246))]
    else:                      # 'uni' : blanc vers gris perle, doux
        cles = [(0.0, (255, 255, 255)), (1.0, (196, 206, 212))]
    for (t0, c0), (t1, c1) in zip(cles, cles[1:]):
        if t <= t1:
            return _mix(c0, c1, (t - t0) / max(1e-6, t1 - t0)) + (al,)
    return cles[-1][1] + (al,)


def poser(im, out, txt, x0, x1, y0, y1, etirement=(0.55, 1.8), reflet=False,
          effacer=True, ech=None, contour_force=None, palette=None, espacer=False, ombre=False,
          hauteur=None, base_y=None):
    """Écrit le texte (mis à la largeur x0..x1) dans la bande y0..y1.
    effacer : la bande est d'abord vidée (texte seul sur fond transparent) ; sinon le
    texte est posé par-dessus (texte imprimé sur une image).
    ech : zone (x0, x1) où échantillonner le dégradé d'origine (défaut : toute la largeur).
    contour_force : épaisseur relative du contour noir (ex. 8 -> t//8) pour masquer le japonais.
    Styles : lettres claires + dégradé (+ liseré noir) ; reflet = halo blanc autour de
    lettres creuses ; lettres sombres + halo coloré (si l'original est surtout noir).
    « \n » dans txt : plusieurs lignes réparties dans la bande."""
    if '\n' in txt:
        lig = txt.split('\n')
        hh = (y1 - y0) / len(lig)
        if effacer:
            out.paste((0, 0, 0, 0), (0, y0, out.width, y1))
        for k, l in enumerate(lig):
            poser(im, out, l, x0, x1, int(y0 + k * hh), int(y0 + (k + 1) * hh), etirement,
                  reflet, False, ech or (x0, x1), contour_force, palette, espacer, ombre)
        return
    ex0, ex1 = ech or (0, im.width)
    prof, contour, frac, claire = profil(im, y0, y1, ex0, ex1)
    lignes = [i for i, p in enumerate(prof) if p]
    if not lignes:
        prof = [(240, 240, 240, 255)] * (y1 - y0); lignes = list(range(y1 - y0))
    sombre = frac > 0.35 and not reflet and effacer and not palette   # lettres noires + halo coloré
    hb = y1 - y0
    t = max(8, int(hb * 0.80))
    sw = max(1, t // 16) if contour else 0      # liseré fin comme l'original
    if contour_force:
        sw = max(2, t // contour_force)
    if reflet or sombre:
        sw = max(1, t // 14)                         # épaisseur du halo
    f = ImageFont.truetype(POLICE, t)
    nat = f.getlength(txt)
    ecart = 0
    if espacer and len(txt) > 1:                    # écarter les lettres jusqu'à la largeur voulue
        manque = (x1 - x0) - nat * 1.05
        ecart = max(0, min(manque / (len(txt) - 1), t * 0.45))
    lw, lh = int(nat + ecart * (len(txt) - 1)) + 4 * sw + 8, t + 4 * sw + 8
    def masque(stroke):
        m = Image.new('L', (lw, lh), 0)
        d = ImageDraw.Draw(m)
        if not ecart:
            d.text((lw / 2, lh / 2), txt, font=f, fill=255, anchor='mm',
                   stroke_width=stroke, stroke_fill=255)
            return m
        x = 2 * sw + 4
        for c in txt:
            d.text((x, lh / 2), c, font=f, fill=255, anchor='lm', stroke_width=stroke, stroke_fill=255)
            x += f.getlength(c) + ecart
        return m
    plein, rempl = masque(sw), masque(0)
    if PENTE:
        dec = int(lh * PENTE) + 2
        def pencher(m):
            g = Image.new('L', (m.width + dec, m.height), 0)
            g.paste(m, (dec // 2, 0))
            return g.transform(g.size, Image.AFFINE, (1, PENTE, -PENTE * g.height / 2, 0, 1, 0),
                               resample=Image.BICUBIC)
        plein, rempl = pencher(plein), pencher(rempl)
    bb = plein.getbbox()
    if hauteur:                                     # ligne de base : on ne recadre pas en hauteur
        bb = (bb[0], 0, bb[2], plein.height)
    plein, rempl = plein.crop(bb), rempl.crop(bb)
    cible = (x1 - x0) + 6
    r = cible / plein.width
    rmin, rmax = etirement
    if hauteur:                                     # hauteur des MAJUSCULES (sans accent) = hauteur
        hb_ = f.getbbox('H', anchor='mm')
        cap = hb_[3] - hb_[1]
        base = lh / 2 + hb_[3]                      # ligne de base dans le masque
        k = hauteur / max(1, cap)
        if plein.width * k > cible:
            k = cible / plein.width
        taille = (max(1, int(plein.width * k)), max(1, int(plein.height * k)))
        plein, rempl = plein.resize(taille, Image.LANCZOS), rempl.resize(taille, Image.LANCZOS)
        r = rmin = rmax = 1.0; cible = taille[0]
        base_k = base * taille[1] / lh if lh else 0
    if espacer:
        rmax = min(rmax, 1.08)                      # presque pas d'étirement : on a écarté
    if r < rmin:
        taille = (cible, max(8, int(plein.height * r / rmin)))
    else:
        taille = (int(plein.width * min(r, rmax)), plein.height)
    if not hauteur and taille[1] > hb + 2 * sw:    # ne pas déborder de la bande
        taille = (taille[0], hb + 2 * sw)
    plein, rempl = plein.resize(taille, Image.LANCZOS), rempl.resize(taille, Image.LANCZOS)
    w, h = taille
    from PIL import ImageFilter, ImageChops
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x = int(min(max(cx - w / 2, 0), out.width - w))
    y = int(min(max(cy - h / 2, 0), out.height - h))
    if hauteur:                                     # ligne de base : sur le bas des kanji (base_y) sinon centrée
        y = int((base_y if base_y is not None else cy + hauteur / 2) - base_k)
    if reflet or sombre:
        m = 8                                         # marge : le halo ne doit pas être coupé
        pp = Image.new('L', (w + 2 * m, h + 2 * m), 0); pp.paste(plein, (m, m))
        rr = Image.new('L', (w + 2 * m, h + 2 * m), 0); rr.paste(rempl, (m, m))
        if reflet:
            halo = pp.filter(ImageFilter.GaussianBlur(1.6))
            halo = ImageChops.multiply(halo.point(lambda v: min(255, int(v * 0.9))),
                                       ImageChops.invert(rr))
            calque = Image.new('RGBA', pp.size, (232, 236, 238, 255))
            calque.putalpha(halo)
        else:                                         # lettres sombres, halo de la couleur d'origine
            halo = pp.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.5))
            calque = Image.new('RGBA', pp.size, claire + (255,))
            calque.putalpha(halo.point(lambda v: min(255, int(v * 1.1))))
            noir = Image.new('RGBA', pp.size, (16, 14, 20, 255))
            noir.putalpha(rr)
            calque.alpha_composite(noir)
        if effacer:
            out.paste((0, 0, 0, 0), (0, y0, out.width, y1))
        out.alpha_composite(calque, (x - m, y - m))
        return
    # dégradé : la hauteur des lettres françaises est calée sur celle des lettres d'origine
    rb = rempl.getbbox() or (0, 0, w, h)
    l0, l1 = lignes[0], lignes[-1]
    lisse = lisser(prof, l0, l1)
    grad = Image.new('RGBA', (w, h))
    gp = grad.load()
    for yy in range(h):
        tt = min(1, max(0, (yy - rb[1]) / max(1, rb[3] - rb[1] - 1)))
        i = int(round(l0 + tt * (l1 - l0)))
        k = 0
        while prof[i] is None and k < hb:          # ligne vide : la plus proche remplie
            k += 1
            for j in (i - k, i + k):
                if 0 <= j < len(prof) and prof[j]:
                    i = j; break
        c = couleur(STYLE, tt, prof[i], lisse)
        if palette:
            for (a0, c0), (a1, c1) in zip(palette, palette[1:]):
                if tt <= a1:
                    c = _mix(c0, c1, (tt - a0) / max(1e-6, a1 - a0)) + (255,); break
        if not effacer:
            c = c[:3] + (255,)                      # par-dessus une image : opaque
        for xx in range(w):
            gp[xx, yy] = c
    calque = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if contour or contour_force:
        noir = Image.new('RGBA', (w, h), (0, 0, 0, 255))
        calque.paste(noir, (0, 0), plein)
    ga = grad.getchannel('A')
    grad.putalpha(ImageChops.multiply(ga, rempl))
    calque.alpha_composite(grad)
    if effacer:
        out.paste((0, 0, 0, 0), (0, y0, out.width, y1))
    if ombre:                                       # ombre floue : noie le japonais autour des lettres
        m = 14
        pp = Image.new('L', (w + 2 * m, h + 2 * m), 0); pp.paste(plein, (m, m))
        sombre_ = pp.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5))
        o = Image.new('RGBA', pp.size, (8, 8, 14, 255))
        o.putalpha(sombre_.point(lambda v: min(255, int(v * 1.25))))
        out.alpha_composite(o, (x - m, y - m))
    out.alpha_composite(calque, (x, y))


SEUIL = {f'KDSmain010_headline_0{i}_n_D8': 120 for i in range(1, 5)}   # accroche collée au titre
ECART = {'KAI010_update_info_headline_m': 0,   # lignes très serrées
         **{f'KDSmain010_headline_0{i}_n_D8': 0 for i in range(1, 5)},
         'CNTmain020_T_headline_a_D8': 0, 'TMLdnet010_headline_a_D8': 0}   # titre et reflet collés


def _halo(im, y0, y1):
    """Vrai si la bande n'est qu'un halo blanc semi-transparent (reflet d'origine)."""
    px = im.load()
    n = forts = 0
    for y in range(y0, y1, 2):
        for x in range(0, im.width, 2):
            a = px[x, y][3]
            if a > 0:
                n += 1
                forts += a > 230
    return n > 0 and forts < 0.15 * n


class _Zone:
    """Pour plusieurs mots sur une même ligne : n'efface que la portion du mot."""
    def __init__(self, out, a0, a1):
        self.out, self.a0, self.a1 = out, a0, a1
        self.width, self.height = out.width, out.height
    def paste(self, couleur, boite):
        pass   # la ligne entière est déjà effacée
    def alpha_composite(self, im, pos):
        self.out.alpha_composite(im, pos)


def traduire(nom, txt):
    im = tex_extraire.image(nom)
    out = im.copy()
    bs = bandes(im, seuil=SEUIL.get(nom, 40), ecart=ECART.get(nom, 6))
    if isinstance(txt, str):
        txt = [txt] * len(bs)
    for i, (b, t) in enumerate(zip(bs, txt)):
        y0, y1, x0, x1 = b
        if isinstance(t, list):
            segs = segments(im, y0, y1, x0, x1, len(t))
            out.paste((0, 0, 0, 0), (0, y0, out.width, y1))
            for (a0, a1), mot in zip(segs, t):
                poser(im.crop((a0, 0, a1, im.height)).resize((a1 - a0, im.height)) if False else im,
                      _Zone(out, a0, a1), mot, a0, a1, y0, y1)
        elif t:
            # reflet : 2e bande d'un titre répété -> halo blanc, lettres creuses (comme l'original)
            reflet = i > 0 and t == txt[0] and not profil(im, y0, y1)[1] and _halo(im, y0, y1)
            poser(im, out, t, x0, x1, y0, y1, reflet=reflet)
    return im, out, bs


if __name__ == '__main__':
    dossier = sys.argv[1]
    os.makedirs(dossier, exist_ok=True)
    apercus = []
    import tex_etiquettes
    taches = [(n, t, False) for n, t in TITRES.items()] + [(n, t, True) for n, t in SURCOUCHES.items()] \
        + [(n, t, 'zones') for n, t in ZONES.items()]
    for nom, txt, sur in taches:
        try:
            if sur == 'zones':
                im, out = zones(nom, txt); bs = []
            elif sur:
                im, out = surcouche(nom, txt); bs = []
                if nom.startswith('CNT_panel_'):             # fin d'étape : phrase + vignette
                    titre, desc = tex_etiquettes.CNT[nom[10:12]]
                    tex_etiquettes.cnt_desc(im, out, titre, desc)
                if nom == 'TMLmain010_panel_04_a_D8':       # 用品 / エアロ / チューニング
                    import tex_etiquettes
                    tex_etiquettes.garage_sous(out)
                if nom == 'MODmain010_panel_a_D8':          # petites étiquettes de mode
                    import tex_etiquettes
                    tex_etiquettes.appliquer(im, out)
            else:
                im, out, bs = traduire(nom, txt)
        except KeyError:
            print('introuvable :', nom); continue
        out.save(os.path.join(dossier, nom + '.png'))
        if not sur and isinstance(txt, list) and len(txt) != len(bs):
            print(f'{nom} : {len(bs)} bandes pour {len(txt)} textes')
        apercus.append(out)
    # aides de commandes (選択 / 決定 …)
    import tex_etiquettes
    tex_etiquettes.inst(tex_extraire.image('CMN_inst_n_D8')).save(os.path.join(dossier, 'CMN_inst_n_D8.png'))
    tex_etiquettes.grille(tex_extraire.image('HDEprov010_base_n_D8')).save(os.path.join(dossier, 'HDEprov010_base_n_D8.png'))
    tex_etiquettes.classe(tex_extraire.image('HDEcmn000_data_base_n_D8')).save(os.path.join(dossier, 'HDEcmn000_data_base_n_D8.png'))
    tex_etiquettes.adv_inst(tex_extraire.image('ADVcmn_inst_n_D8')).save(os.path.join(dossier, 'ADVcmn_inst_n_D8.png'))
    tex_etiquettes.explication(tex_extraire.image('LICnewc040_explanation_a_D8')).save(os.path.join(dossier, 'LICnewc040_explanation_a_D8.png'))
    tex_etiquettes.sexe(tex_extraire.image('LIC_panel_mychara_a_D8')).save(os.path.join(dossier, 'LIC_panel_mychara_a_D8.png'))
    tex_etiquettes.jauge(tex_extraire.image('RSLmain070_base_n_D8')).save(os.path.join(dossier, 'RSLmain070_base_n_D8.png'))
    tex_etiquettes.tun_select(tex_extraire.image('TUNmain010_select_n_D8')).save(os.path.join(dossier, 'TUNmain010_select_n_D8.png'))
    tex_etiquettes.mission(tex_extraire.image('RSLmain030_mission_n_D8')).save(os.path.join(dossier, 'RSLmain030_mission_n_D8.png'))
    for n, it in tex_etiquettes.HUD_ETIQUETTES.items():          # petites étiquettes du HUD de course
        tex_etiquettes.reecrire(tex_extraire.image(n), it).save(os.path.join(dossier, n + '.png'))
    for k in tex_etiquettes.HUD_MODES:                             # bandeaux de mode (kanji gardés)
        n = 'RAChud_mode_%02d_n_D8' % k
        tex_etiquettes.hud_mode(tex_extraire.image(n), k).save(os.path.join(dossier, n + '.png'))
    tex_etiquettes.hud_mode_opt(tex_extraire.image('RAChud_mode_06_opt_n_D8')).save(os.path.join(dossier, 'RAChud_mode_06_opt_n_D8.png'))
    for k in tex_etiquettes.EPISODES:                           # chapitres du mode histoire (Resource/)
        n = 'KDSmain010_select_ep_%02d_n_D8' % k
        tex_etiquettes.episode(tex_extraire.image(n), k).save(os.path.join(dossier, n + '.png'))
    for n, f in (('MODmain020_mode_notice_a_D8', tex_etiquettes.notices), ('XRSmode070_notice_a_D8', tex_etiquettes.notices_grandes),
                 ('TMLslot010_cmn_notice_n_D8', tex_etiquettes.bulle_stop)):
        f(tex_extraire.image(n)).save(os.path.join(dossier, n + '.png'))
    for n, kana in (('LICnewc050_key01_a_D8', True), ('LICnewc050_key02_a_D8', True), ('LICnewc050_key03_a_D8', False)):
        tex_etiquettes.clavier(tex_extraire.image(n), kana).save(os.path.join(dossier, n + '.png'))
    tex_etiquettes.notes(tex_extraire.image('RSLmain010_kodo_result_n_D8')).save(os.path.join(dossier, 'RSLmain010_kodo_result_n_D8.png'))
    tex_etiquettes.plaque_drivetech(tex_extraire.image('RSLmain010_drivetech_n_D8')).save(os.path.join(dossier, 'RSLmain010_drivetech_n_D8.png'))
    for i, nom_pilote in tex_etiquettes.NOMS_CARTES.items():     # cartes de pilote (Resource/)
        n = 'GARnewc010_bg_chara_%02d_n_D8' % i
        tex_etiquettes.carte(tex_extraire.image(n), nom_pilote).save(os.path.join(dossier, n + '.png'))
    if len(sys.argv) > 2:
        W, H, c = 330, 120, 5
        sh = Image.new('RGBA', (c * W, ((len(apercus) + c - 1) // c) * H), (40, 60, 90, 255))
        for k, im in enumerate(apercus):
            im = im.copy(); im.thumbnail((W - 6, H - 6))
            sh.alpha_composite(im, ((k % c) * W + 3, (k // c) * H + 3))
        sh.save(sys.argv[2])
    print(len(apercus), 'titres générés')
