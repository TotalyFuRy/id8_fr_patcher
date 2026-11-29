#!/usr/bin/env python3
"""Génère les bulles du mode histoire « dessinées » : pour chaque bulle traduite de
bulles_fr.json, une texture (cadre d'origine + texte français horizontal) ajoutée à
DEMO/balloon.efo, et la bulle .bln qui pointe dessus (texte du moteur vidé).

  bulles_dessin.py build <dossier DEMO> <bulles_fr.json> <sortie>   (sortie = build)
      -> <sortie>/DEMO/*.bln  et  <sortie>/DEMO_EFO/balloon.efo
  bulles_dessin.py apercu <dossier DEMO> <bulles_fr.json> <id> <sortie.png>

Le texte : | = simple espace (plus de colonnes), {!} -> !, {!?} -> !?, {…} -> …
Accents permis. Bulles de gauche (u32 +0x9C = 2) : le jeu retourne la texture en
miroir, le texte y est donc écrit retourné (validé en jeu). Le cadre d'origine est gardé si le texte y tient en taille normale,
sinon on prend le plus petit cadre plus grand de la même famille (N, X, M, K, MM).
"""
import io, json, os, re, struct, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bln, efo, bulle_img
from PIL import ImageDraw, ImageFont

POLICE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'KOMIKAX_.ttf')
# Komika Axis (Apostrophic Labs, gratuite, voir fonts/) : lettrage BD, texte en MAJUSCULES
MAJUSCULES = True
TAILLE = 24          # taille de police normale (px)
TAILLE_MIN = 17      # minimum avant de passer à un cadre plus grand


NBSP = '\u202f'      # espace fine insécable (typographie française)
REMPLACE = {'①': 'n°1', '②': 'n°2', '③': 'n°3', '④': 'n°4', '⑤': 'n°5', '～': '~', '〜': '~'}


def texte_affiche(fr):
    t = fr.replace('{!?}', ' !?').replace('{!}', ' !').replace('{…}', '…').replace('...', '…')
    for a, b in REMPLACE.items():
        t = t.replace(a, b)
    t = t.replace('|', ' ')
    t = re.sub(r'\s+', ' ', t).strip()
    if MAJUSCULES:
        t = t.upper()
    # espace insécable avant ! ? : ; et après « / avant »
    t = re.sub(r' ?([!?:;»]+)', lambda m: NBSP + m.group(1), t)
    t = re.sub(r'« ?', '«' + NBSP, t)
    t = re.sub(r'(\S)' + NBSP + r'([!?]+)', r'\1' + NBSP + r'\2', t)
    return t.replace(NBSP + NBSP, NBSP)


class Atelier:
    def __init__(self, efo_path):
        bulle_img.POLICE = POLICE
        self.e = efo.Efo(efo_path)
        self.base = {}       # modèle -> (image RGBA, intérieur)

    def cadre(self, m, miroir=False):
        """(image du cadre telle qu'affichée, intérieur). Bulles de gauche : le jeu
        retourne la texture en miroir, la mise en page se fait sur l'image retournée."""
        if (m, miroir) not in self.base:
            from PIL import Image
            im = Image.open(io.BytesIO(self.e.dds(m + '.DDS'))).convert('RGBA')
            if miroir:
                im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            self.base[(m, miroir)] = (im, bulle_img.interieur(im))
        return self.base[(m, miroir)]

    def choisir(self, m0, texte, miroir=False):
        """(modèle, police, lignes) : cadre d'origine si le texte y tient en TAILLE,
        sinon plus grand de la même famille ; en dernier recours, police réduite."""
        fam = bln.famille(m0)
        w0, h0 = bln.CADRES[m0][:2]
        cands = sorted((bln.CADRES[m][0] * bln.CADRES[m][1], m) for m in bln.CADRES
                       if bln.famille(m) == fam and bln.CADRES[m][0] * bln.CADRES[m][1] >= w0 * h0)
        cands = [m for _, m in cands]
        for tmax, tmin in ((TAILLE, TAILLE), (TAILLE - 1, TAILLE_MIN)):
            for m in cands:
                im, lignes = self.cadre(m, miroir)
                try:
                    f, res = bulle_img.mise_en_page(texte, lignes, tmax, tmin)
                    return m, f, res
                except ValueError:
                    pass
        raise ValueError(f'texte trop long même pour {cands[-1]} : {texte!r}')

    def dessiner(self, m, f, res, miroir=False):
        """Texture à écrire : cadre d'origine + texte (retourné pour les bulles de
        gauche, que le jeu affiche en miroir)."""
        from PIL import Image
        cadre = self.cadre(m, False)[0]
        calque = Image.new('RGBA', cadre.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(calque)
        for ligne, xc, y in res:
            d.text((xc, y), ligne.replace(NBSP, ' '), font=f, fill=(20, 20, 20, 255), anchor='ma')
        if miroir:
            calque = calque.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        im = cadre.copy()
        im.alpha_composite(calque)
        return im


def nom_texture(ident):
    f, n = ident.rsplit('#', 1)
    base = os.path.basename(f)[:-4].replace('_1B_', '_')
    return f'FR_{base}_{n}.DDS'


def build(dossier, js, sortie):
    E = json.load(open(js, encoding='utf-8'))
    par = collections.defaultdict(dict)
    for x in E:
        if x['fr']:
            f, n = x['id'].rsplit('#', 1)
            par[f][int(n)] = x
    src_efo = os.path.join(dossier, 'balloon.efo')
    if os.path.exists(src_efo + '.orig'):
        src_efo += '.orig'
    at = Atelier(src_efo)
    os.makedirs(os.path.join(sortie, 'DEMO'), exist_ok=True)
    os.makedirs(os.path.join(sortie, 'DEMO_EFO'), exist_ok=True)
    stats = collections.Counter()
    for f, tr in sorted(par.items()):
        b, bulles = bln.lire(bln._original(dossier, f))
        for n, x in tr.items():
            bu = bulles[n]
            m0 = bu['modele'][:-4]
            texte = texte_affiche(x['fr'])
            cote = struct.unpack_from('<I', bu['entete'], 0x9C)[0]
            miroir = cote == 2          # bulle à gauche : affichée en miroir par le jeu
            m, police, res = at.choisir(m0, texte, miroir)
            stats['police %d' % police.size] += 1
            if m != m0:
                stats[f'{m0} -> {m}'] += 1
            im = at.dessiner(m, police, res, miroir)
            nom = nom_texture(x['id'])
            w, h = bln.CADRES[m][:2]
            at.e.ajouter(m + '.DDS', nom, bulle_img.encoder(im), w, h)
            # bulle : pointe sur la texture, texte du moteur vidé
            f0, f1, f2, f3 = bln.geom(bu)
            w0 = bln.CADRES[m0][0]
            if cote == 1:
                f0 -= (w - w0)
            f0 = max(0, min(bln.ECRAN[0] - w, f0))
            f1 = max(0, min(bln.ECRAN[1] - h, f1))
            bln.poser_geom(bu, nom[:-4], (f0, f1, f2, f3))
            bu['car'] = [(bu['car'][0][0], 0x3000)]
        bln.ecrire(os.path.join(sortie, 'DEMO', os.path.basename(f)), b, bulles)
    at.e.ecrire(os.path.join(sortie, 'DEMO_EFO', 'balloon.efo'))
    print(f'{sum(len(t) for t in par.values())} bulles dessinées, {len(par)} fichiers .bln, '
          f'balloon.efo : {len(at.e.textures())} textures')
    for k, v in sorted(stats.items()):
        print(f'  {k} : {v}')


def apercu(dossier, js, ident, png):
    from PIL import Image
    x = next(x for x in json.load(open(js, encoding='utf-8')) if x['id'] == ident)
    f, n = ident.rsplit('#', 1)
    _, bulles = bln.lire(bln._original(dossier, f))
    src = os.path.join(dossier, 'balloon.efo')
    at = Atelier(src + '.orig' if os.path.exists(src + '.orig') else src)
    m, police, res = at.choisir(bulles[int(n)]['modele'][:-4], texte_affiche(x['fr']))
    im = at.dessiner(m, police, res)
    fond = Image.new('RGBA', im.size, (90, 110, 130, 255))
    fond.alpha_composite(im)
    fond.save(png)
    print(m, police.size)


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(*sys.argv[2:5])
    elif sys.argv[1] == 'apercu':
        apercu(*sys.argv[2:6])
