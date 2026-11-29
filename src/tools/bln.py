#!/usr/bin/env python3
"""Bulles de dialogue du mode histoire (data/DEMO/<scène>/*.bln).

Format (rétro-ingénierie) :
  +0x08 u32 nombre de bulles, +0x0C u32 offset de la 1re bulle,
  +0x10 u32[n-1] offsets des bulles suivantes.
  Bulle : u32 image_début, u32 image_fin, u32 nb_caractères,
          +0x0C modèle de cadre (ex. "N3x10.DDS" = 3 colonnes × 10, 0x40 octets),
          +0x4C 4 float (position / taille), +0x5C nom de la voix (0x4C octets),
          +0xA8 u32 (1, 2… : inconnu), +0xAC nb × (u32 image, u32 caractère).
  Caractère : bits 0-23 = code Unicode (0x0A = colonne suivante), bits 24-31 =
  réglage (ex. 0x0C / 0x18 sur les points de suspension) ; une valeur hors
  Unicode (0x0040E000) termine certaines bulles de cri.
Après la table d'offsets, l'en-tête contient parfois d'autres valeurs (numéros
d'image…) : il est recopié tel quel, comme les octets de remplissage entre les
bulles et après la dernière (0xCD).
Les images sont comptées à 60 par seconde.

  bln.py dump      <fichier.bln>
  bln.py texte     <fichier.bln> <sortie.bln> <n° bulle> "<texte, | = colonne>"
  bln.py export    <dossier DEMO> <bulles_fr.json>      (conserve les "fr" déjà remplis)
  bln.py appliquer <lot.py> <bulles_fr.json>             (dict B = {"SCENE/fichier.bln#n": "fr"})
  bln.py build     <dossier DEMO> <bulles_fr.json> <sortie>   (sortie = build/DEMO)

Toujours lire les originaux : les .bln.orig sont utilisés s'ils existent.
Format JSON : liste de {"id": "AKK01/AKK01_1B_001_001.bln#2", "modele", "voix", "ja", "fr"}
("fr" vide = garder le japonais ; | = colonne suivante ; accents permis, retirés à la génération).
"""
import struct, sys

def lire(path):
    b = bytearray(open(path, 'rb').read())
    n, first = struct.unpack_from('<II', b, 8)
    if n == 0:
        return b, []
    offs = [first] + list(struct.unpack_from('<%dI' % (n - 1), b, 0x10)) if n > 1 else [first]
    bulles = []
    for o in offs:
        t0, t1, cnt = struct.unpack_from('<III', b, o)
        car = [struct.unpack_from('<II', b, o + 0xAC + 8 * k) for k in range(cnt)]
        bulles.append(dict(o=o, t0=t0, t1=t1, entete=bytes(b[o + 12:o + 0xAC]), car=car,
                           modele=b[o + 12:o + 0x4C].split(b'\0')[0].decode(),
                           voix=b[o + 0x5C:o + 0xA8].split(b'\0')[0].decode()))
    # octets entre la fin d'une bulle et la suivante (parfois du remplissage), et après
    # la dernière (remplissage 0xCD) : recopiés tels quels
    for i, x in enumerate(bulles):
        fin = x['o'] + 0xAC + 8 * len(x['car'])
        suiv = bulles[i + 1]['o'] if i + 1 < len(bulles) else len(b)
        x['reste'] = bytes(b[fin:suiv])
    return b, bulles

# glyphes spéciaux (hors Unicode) et points de suspension japonais « ・・ »
SPECIAUX = {0x0040E000: '{!}', 0x0040E001: '{!?}'}
POINTS = [0x0C0030FB, 0x180030FB]   # ・ réglage 0x0C puis ・ réglage 0x18 : écrit « {…} »
# « … » seul = U+2026 (une case) ; « ... » est converti en « … »

def en_texte(car):
    """Texte lisible : | = colonne, {!} / {!?} = glyphes spéciaux, … = « ・・ » du jeu."""
    s = ''
    codes = [c for t, c in car]
    i = 0
    while i < len(codes):
        c = codes[i]
        if codes[i:i + 2] == POINTS:
            s += '{…}'; i += 2; continue
        u = c & 0xFFFFFF
        if c in SPECIAUX: s += SPECIAUX[c]
        elif u == 10: s += '|'
        elif u < 0x110000 and c >> 24 == 0: s += chr(u)
        else: s += '{%08x}' % c
        i += 1
    return s

def en_codes(texte):
    """Inverse de en_texte (après retrait des accents) -> liste de codes."""
    import re
    texte = encoder(texte).replace('...', '…')
    out = []
    for m in re.finditer(r'\{!\?\}|\{!\}|\{…\}|\{[0-9a-f]{8}\}|.', texte, re.S):
        t = m.group(0)
        if t == '{!}': out.append(0x0040E000)
        elif t == '{!?}': out.append(0x0040E001)
        elif len(t) == 10: out.append(int(t[1:-1], 16))
        elif t == '{…}': out += POINTS
        elif t == '|': out.append(10)
        else: out.append(ord(t))
    return out

def ecrire(path, b, bulles):
    if not bulles:
        open(path, 'wb').write(b); return
    # en-tête recopié tel quel jusqu'à la 1re bulle (il contient parfois d'autres
    # valeurs après la table d'offsets, ex. des numéros d'image) ; seuls les offsets changent
    out = bytearray(b[:bulles[0]['o']])
    offs = []
    for x in bulles:
        offs.append(len(out))
        out += struct.pack('<III', x['t0'], x['t1'], len(x['car'])) + x['entete']
        for t, c in x['car']:
            out += struct.pack('<II', t, c)
        out += x['reste']
    struct.pack_into('<I', out, 0x0C, offs[0])
    for i, o in enumerate(offs[1:]):
        struct.pack_into('<I', out, 0x10 + 4 * i, o)
    open(path, 'wb').write(out)

def encoder(texte):
    """La police des bulles (Fontworks FiT, data/FONT/FiT_FONT) n'a pas de lettres
    accentuées latines : on les remplace par la lettre sans accent. Seul ë a un
    équivalent visuel exact dans la police : le cyrillique ё (Ё pour Ë)."""
    import unicodedata
    texte = texte.replace('ë', 'ё').replace('Ë', 'Ё')
    for a, b in {'«': '“', '»': '”', '’': "'", 'œ': 'oe', 'Œ': 'OE', 'æ': 'ae', 'Æ': 'AE'}.items():
        texte = texte.replace(a, b)
    # seulement les lettres latines accentuées (ne pas toucher aux kana : ド -> ト !)
    return ''.join(unicodedata.normalize('NFD', c)[0] if '\u00c0' <= c <= '\u024f' else c for c in texte)

def gabarit(ja):
    """Place disponible, d'après la mise en page japonaise d'origine :
    (nombre de colonnes, cases de la plus longue colonne). La taille réelle de la
    bulle est fixée par les floats de l'en-tête, pas par le nom du modèle."""
    cols = _colonnes(en_codes(ja))
    return len(cols), max(len(c) for c in cols)

def _colonnes(codes):
    while codes and codes[-1] == 10:
        codes = codes[:-1]
    cols = [[]]
    for c in codes:
        if c == 10: cols.append([])
        else: cols[-1].append(c)
    return cols

def verifier(ja, fr, marge=0):
    """Problèmes de place de la traduction fr par rapport à l'original ja."""
    nc, nl = gabarit(ja)
    cols = _colonnes(en_codes(fr))
    pb = []
    if len(cols) > nc:
        pb.append(f'{len(cols)} colonnes pour {nc}')
    for c in cols:
        if len(c) > nl + marge:
            pb.append(f'colonne de {len(c)} cases pour {nl}')
    return pb

def capacite(modele):
    """'N2x13.DDS' -> (2, 13) ; None pour les onomatopées dessinées (EX_*)."""
    import re
    m = re.match(r'[A-Z]+(\d+)x(\d+)', modele)
    return (int(m.group(1)), int(m.group(2))) if m else None

# --- géométrie des bulles -------------------------------------------------------
# En-tête de bulle (x['entete'] commence à +0x0C) : +0x00 nom du modèle de cadre,
# +0x40 4 float : f0 = x gauche de la bulle, f1 = y haut de la bulle,
# f2 = x du bord droit du texte (1re colonne) depuis f0, f3 = y du haut du texte depuis f1.
# +0x9C u32 : 1 = bulle à droite de l'écran, 2 = à gauche.
# Taille des cadres (textures de DEMO/balloon.efo) et place constatée dans les
# textes japonais d'origine (colonnes max, cases max).
CADRES = {
    'N1x5': (132, 192, 1, 5),   'N1x8': (160, 256, 2, 9),   'N1x11': (200, 348, 3, 12),
    'N2x7': (172, 256, 2, 8),   'N2x10': (220, 396, 3, 14), 'N2x13': (256, 440, 4, 15),
    'N3x10': (264, 376, 4, 13), 'N3x13': (308, 456, 4, 15), 'N4x13': (340, 472, 5, 15),
    'X1x5': (180, 256, 2, 6),   'X1x8': (268, 352, 3, 11),  'X1x11': (296, 444, 4, 13),
    'X2x7': (316, 436, 3, 12),  'X2x12': (352, 512, 4, 14), 'X3x10': (352, 512, 4, 14),
    'X3x13': (388, 560, 5, 16),
    'M1x8': (260, 372, 1, 9),   'M2x12': (336, 476, 3, 12), 'M3x10': (316, 460, 4, 13),
    'M3x13': (360, 512, 4, 14),
    'K1x8': (168, 256, 2, 9),   'K2x13': (264, 444, 4, 13), 'K3x13': (320, 460, 4, 14),
    'MM1x8': (212, 328, 2, 11), 'MM3x10': (276, 384, 3, 12), 'MM3x13': (320, 468, 4, 14),
}
LARG_COL = 40     # écart entre colonnes (mesuré en jeu)
HAUT_CASE = 23    # hauteur d'une case
ECRAN = (1360, 768)

def max_colonnes(m):
    """Colonnes qui tiennent vraiment dans l'ovale (≈ 55 % de la largeur de texture ; 4 colonnes débordent d'un N2x13, testé)."""
    return max(1, min(CADRES[m][2], int(0.55 * CADRES[m][0] / LARG_COL + 0.2)))

def max_cases(m):
    """Cases par colonne qui tiennent vraiment (l'ovale se rétrécit en bas) :
    mesuré en jeu, 15 tient à peine dans un N2x13, 14 déborde d'un N2x10."""
    return max(1, min(CADRES[m][3], int((CADRES[m][1] - 120) / 22.5)))

def famille(m):
    import re
    return re.match(r'[A-Z]+', m).group(0)

def geom(x):
    return list(struct.unpack_from('<4f', x['entete'], 0x40))

def poser_geom(x, modele, f):
    e = bytearray(x['entete'])
    e[0:0x40] = (modele + '.DDS').encode().ljust(0x40, b'\0')
    struct.pack_into('<4f', e, 0x40, *f)
    x['entete'] = bytes(e)
    x['modele'] = modele + '.DDS'

def ajuster_cadre(x, ja, fr):
    """Place le texte français : si besoin, passe au plus petit cadre de la même famille
    qui le contient, puis recentre le texte (f2, f3) selon son nombre de colonnes.
    Renvoie (ancien modèle, nouveau modèle) si le cadre change, sinon None."""
    nc_ja, nl_ja = gabarit(ja)
    cols = _colonnes(en_codes(fr))
    nc, nl = len(cols), max(len(c) for c in cols)
    m0 = x['modele'][:-4]
    f0, f1, f2, f3 = geom(x)
    if m0 not in CADRES:
        return None
    # le texte japonais commence parfois très haut (f3 petit) : il gagne alors ~2 cases
    marge = 2 if f3 < 45 else 0
    if nc <= min(nc_ja, max_colonnes(m0)) and nl <= min(nl_ja, max_cases(m0) + marge):
        # même cadre : on recentre seulement si le français a moins de colonnes
        f2 -= LARG_COL * (nc_ja - nc) / 2
        poser_geom(x, m0, (f0, f1, f2, f3))
        return None
    fam = famille(m0)
    w0, h0 = CADRES[m0][:2]
    cand = [(CADRES[m][0] * CADRES[m][1], m) for m in CADRES
            if famille(m) == fam and max_colonnes(m) >= nc and max_cases(m) >= nl
            and CADRES[m][0] * CADRES[m][1] >= w0 * h0]
    if not cand:
        cand = [(-max_cases(m), m) for m in CADRES if famille(m) == fam]   # le plus haut
    m = min(cand)[1]
    w, h = CADRES[m][:2]
    cote = struct.unpack_from('<I', x['entete'], 0x9C)[0]
    if cote == 1:              # bulle à droite : on garde son bord droit
        f0 -= (w - w0)
    f0 = max(0, min(ECRAN[0] - w, f0))
    f1 = max(0, min(ECRAN[1] - h, f1))
    f2 = w / 2 + LARG_COL * nc / 2 - LARG_COL / 2
    f3 = max(60, (h * 0.85 - HAUT_CASE * nl) / 2 + 25)   # centré, sans toucher le haut de l'ovale
    poser_geom(x, m, (f0, f1, f2, f3))
    return (m0, m) if m != m0 else None

def nouveau_texte(x, texte, gauche_droite=True):
    """Remplace le texte d'une bulle (| = colonne suivante, {!} {!?} glyphes spéciaux).
    gauche_droite : le jeu range les colonnes de droite à gauche (japonais) ; on les
    écrit dans l'ordre inverse pour que la 1re phrase soit à gauche. Le moteur révèle
    les caractères dans l'ordre du fichier : tout le texte s'affiche donc d'un coup,
    à l'instant où le 1er caractère japonais apparaissait (testé en jeu)."""
    car = x['car']
    debut = car[0][0]
    cols = _colonnes(en_codes(texte))
    if gauche_droite:
        cols.reverse()
    codes = [c for col in cols for c in col + [10]][:-1]
    if car[-1][1] == 10:
        codes.append(10)
    x['car'] = [(debut, c) for c in codes]

def _original(dossier, rel):
    import os
    p = os.path.join(dossier, rel)
    return p + '.orig' if os.path.exists(p + '.orig') else p

def export(dossier, js):
    import glob, json, os
    anciens = {}
    if os.path.exists(js):
        anciens = {x['id']: x['fr'] for x in json.load(open(js, encoding='utf-8'))}
    out = []
    for p in sorted(glob.glob(os.path.join(dossier, '*', '*.bln'))):
        rel = os.path.relpath(p, dossier)
        b, bulles = lire(_original(dossier, rel))
        for i, x in enumerate(bulles):
            if not capacite(x['modele']):
                continue   # onomatopée dessinée (EX_*) ou sans modèle
            ident = f'{rel}#{i}'
            out.append(dict(id=ident, modele=x['modele'], voix=x['voix'],
                            ja=en_texte(x['car']), fr=anciens.get(ident, '')))
    json.dump(out, open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(out)} bulles exportées, {sum(1 for x in out if x["fr"])} traduites')

def appliquer(lot, js):
    import json, runpy
    B = runpy.run_path(lot)['B']
    E = json.load(open(js, encoding='utf-8'))
    idx = {x['id']: x for x in E}
    inconnus = [k for k in B if k not in idx]
    for k, v in B.items():
        if k in idx:
            idx[k]['fr'] = v
    json.dump(E, open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(B) - len(inconnus)} bulles appliquées ; identifiants inconnus : {inconnus}')

def build(dossier, js, sortie):
    import json, os, collections
    E = json.load(open(js, encoding='utf-8'))
    par = collections.defaultdict(dict)
    for x in E:
        if x['fr']:
            f, n = x['id'].rsplit('#', 1)
            par[f][int(n)] = x
    os.makedirs(sortie, exist_ok=True)
    pbs = 0
    for f, tr in sorted(par.items()):
        b, bulles = lire(_original(dossier, f))
        for n, x in tr.items():
            chg = ajuster_cadre(bulles[n], x['ja'], x['fr'])
            if chg:
                print(f'  {x["id"]} : cadre {chg[0]} -> {chg[1]}')
                cap = (max_colonnes(chg[1]), max_cases(chg[1]))
                cols = _colonnes(en_codes(x['fr']))
                if len(cols) > cap[0] or max(map(len, cols)) > cap[1]:
                    print(f'    TROP LONG même pour {chg[1]} ({cap[0]} col. x {cap[1]})'); pbs += 1
            nouveau_texte(bulles[n], x['fr'])
        ecrire(os.path.join(sortie, os.path.basename(f)), b, bulles)
    print(f'{len(par)} fichiers générés dans {sortie}, {sum(len(t) for t in par.values())} bulles, {pbs} problèmes de place')

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'export':
        export(sys.argv[2], sys.argv[3]); sys.exit()
    if cmd == 'appliquer':
        appliquer(sys.argv[2], sys.argv[3]); sys.exit()
    if cmd == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4]); sys.exit()
    b, bulles = lire(sys.argv[2])
    if cmd == 'dump':
        for i, x in enumerate(bulles):
            print(i, x['t0'], x['t1'], x['modele'], x['voix'], en_texte(x['car']))
    elif cmd == 'texte':
        i = int(sys.argv[4])
        nouveau_texte(bulles[i], sys.argv[5])
        ecrire(sys.argv[3], b, bulles)
