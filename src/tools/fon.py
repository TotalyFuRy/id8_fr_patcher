#!/usr/bin/env python3
"""Polices bitmap SEGAGOTHIC.*.FON (bulles du mode histoire, data/FONT/).

Format (rétro-ingénierie) :
  '&#', u16 H*H, u16 H (hauteur : 22 ou 38), puis une table de 8998 entrées de
  4 octets : u16 offset (bits 0-15), u8 offset (bits 16-23), u8 largeur.
  Glyphe à l'offset : u16 taille (= largeur*H) puis largeur*H octets de gris,
  rangés COLONNE par colonne (H pixels par colonne).
  Ordre des glyphes : ASCII 0x20-0x7E (index 0-94), 4 inconnus, katakana demi-
  largeur, puis la grille JIS X 0208 : index = 162 + (ligne-1)*94 + (case-1).

Le codage japonais n'a pas de lettres accentuées : on redessine des lettres
cyrilliques (jamais utilisées par le jeu) en lettres françaises, et bln.py écrit
la lettre cyrillique à la place de la lettre accentuée (table ACCENTS).

  fon.py feuille <fichier.FON> <sortie.png> [premier index] [nombre]
  fon.py accents <fichier.FON.orig> <sortie.FON> [aperçu.png]
"""
import struct, sys
from PIL import Image

# lettre française -> lettre cyrillique qui la remplace dans la police
_MIN = 'éèêëàâäçùûüôöîïœÿ'
_MAJ = 'ÉÈÊËÀÂÄÇÙÛÜÔÖÎÏŒŸ'
ACCENTS = {}
ACCENTS.update({c: chr(0x430 + i) for i, c in enumerate(_MIN)})   # а б в …
ACCENTS.update({c: chr(0x410 + i) for i, c in enumerate(_MAJ)})   # А Б В …
# remplacements simples (caractères absents de la police)
SUBST = {'«': '“', '»': '”', '’': "'", '…': '…', 'æ': 'ae', 'Æ': 'AE'}


def index_de(ch):
    o = ord(ch)
    if 0x20 <= o <= 0x7E:
        return o - 0x20
    b = ch.encode('cp932')
    if len(b) != 2:
        raise ValueError(ch)
    s1, s2 = b
    r = (s1 - 0x81 if s1 < 0xA0 else s1 - 0xC1) * 2 + 1
    if s2 >= 0x9F:
        r += 1; c = s2 - 0x9E
    else:
        c = s2 - 0x3F if s2 < 0x7F else s2 - 0x40
    return 162 + (r - 1) * 94 + (c - 1)


class Fon:
    def __init__(self, path):
        b = open(path, 'rb').read()
        assert b[:2] == b'&#'
        self.aire, self.H = struct.unpack_from('<HH', b, 2)
        first = struct.unpack_from('<I', b, 6)[0] & 0xFFFFFF
        n = (first - 6) // 4
        self.g = []
        for i in range(n):
            lo, hi, w = struct.unpack_from('<HBB', b, 6 + 4 * i)
            off = lo | hi << 16
            taille = struct.unpack_from('<H', b, off)[0]
            assert taille == w * self.H, (i, taille, w)
            self.g.append(b[off + 2:off + 2 + taille])

    def image(self, i):
        d = self.g[i]
        w = len(d) // self.H
        im = Image.new('L', (self.H, w)); im.putdata(list(d))
        return im.transpose(Image.Transpose.TRANSPOSE)

    def poser(self, i, im):
        assert im.height == self.H
        self.g[i] = bytes(im.transpose(Image.Transpose.TRANSPOSE).tobytes())

    def ecrire(self, path):
        n = len(self.g)
        out = bytearray(b'&#' + struct.pack('<HH', self.aire, self.H))
        off = 6 + 4 * n
        for d in self.g:
            w = len(d) // self.H
            assert w < 256 and off < 1 << 24
            out += struct.pack('<HBB', off & 0xFFFF, off >> 16, w)
            off += 2 + len(d)
        for d in self.g:
            out += struct.pack('<H', len(d)) + d
        open(path, 'wb').write(out)


def encre(im, seuil=40):
    """Boîte (x0, y0, x1, y1) des pixels allumés."""
    return im.point(lambda v: 255 if v > seuil else 0).getbbox()


def composer(f, base, accent):
    """Lettre de base + accent (glyphe de la police) posé au-dessus, ou cédille dessous."""
    H = f.H
    im = f.image(index_de(base)).copy()
    bx = encre(im)
    if accent == 'cedille':
        v = f.image(index_de(','))
        vb = encre(v)
        cr = v.crop(vb)
        x = (bx[0] + bx[2]) // 2 - cr.width // 2
        y = min(H - cr.height, bx[3] - max(1, H // 22))
        im.paste(Image.composite(cr, im.crop((x, y, x + cr.width, y + cr.height)), cr), (x, y))
        return im
    a = f.image(index_de(accent))
    ab = encre(a)
    cr = a.crop(ab)
    if cr.width + 2 > bx[2] - bx[0] and cr.width + 2 > im.width - 2:
        # lettre étroite (i, I) : on élargit la case pour que l'accent ne soit pas rogné
        nw = cr.width + 4
        dx = (nw - im.width) // 2
        grand = Image.new('L', (nw, H), 0)
        grand.paste(im, (dx, 0))
        im = grand
        bx = (bx[0] + dx, bx[1], bx[2] + dx, bx[3])
    ecart = max(1, H // 11)
    y = bx[1] - ecart - cr.height
    if y < 0:   # majuscule : pas de place au-dessus, on tasse la lettre vers le bas
        manque = -y
        lettre = im.crop((0, bx[1], im.width, bx[3]))
        nh = max(1, lettre.height - manque)
        lettre = lettre.resize((im.width, nh), Image.LANCZOS)
        im = Image.new('L', im.size, 0)
        im.paste(lettre, (0, bx[3] - nh))
        bx = (bx[0], bx[3] - nh, bx[2], bx[3])
        y = 0
    x = (bx[0] + bx[2]) // 2 - cr.width // 2
    x = max(0, min(im.width - cr.width, x))
    zone = im.crop((x, y, x + cr.width, y + cr.height))
    im.paste(Image.composite(cr, zone, cr), (x, y))
    return im


def ligature(f, a, b):
    ia, ib = f.image(index_de(a)), f.image(index_de(b))
    ba, bb = encre(ia), encre(ib)
    chev = max(1, f.H // 11)
    w = ba[2] + (ib.width - bb[0]) - chev
    im = Image.new('L', (w, f.H), 0)
    im.paste(ia.crop((0, 0, ba[2], f.H)), (0, 0))
    pb = ib.crop((bb[0], 0, ib.width, f.H))
    x = ba[2] - chev
    zone = im.crop((x, 0, x + pb.width, f.H))
    im.paste(Image.composite(pb, zone, pb), (x, 0))
    return im


ACC = {'é': ('e', '´'), 'è': ('e', '｀'), 'ê': ('e', '＾'), 'ë': ('e', '¨'),
       'à': ('a', '｀'), 'â': ('a', '＾'), 'ä': ('a', '¨'), 'ç': ('c', 'cedille'),
       'ù': ('u', '｀'), 'û': ('u', '＾'), 'ü': ('u', '¨'), 'ô': ('o', '＾'),
       'ö': ('o', '¨'), 'î': ('ı', '＾'), 'ï': ('ı', '¨'), 'ÿ': ('y', '¨')}


def accents(src, dst, apercu=None):
    f = Fon(src)
    faits = []
    for fr, cyr in ACCENTS.items():
        lo = fr.lower()
        if lo in ('œ',):
            im = ligature(f, 'o', 'e') if fr == lo else ligature(f, 'O', 'E')
        else:
            base, acc = ACC[lo]
            if fr != lo:
                base = base.upper() if base != 'ı' else 'I'
            elif base == 'ı':   # i sans point : on efface le point du i
                im0 = f.image(index_de('i')).copy()
                bx = encre(im0)
                # le point = première bande allumée au-dessus du fût
                rows = [any(im0.getpixel((x, y)) > 40 for x in range(im0.width)) for y in range(f.H)]
                y = bx[1]
                while y < f.H and rows[y]: y += 1
                im0.paste(0, (0, 0, im0.width, y))
                f.poser(index_de(cyr), im0)   # temporaire, sert de base
                base = cyr
            im = composer(f, base, acc)
        f.poser(index_de(cyr), im)
        faits.append((fr, im))
    f.ecrire(dst)
    if apercu:
        H = f.H; W = sum(im.width + 4 for _, im in faits)
        sh = Image.new('L', (W, H), 40); x = 0
        for _, im in faits:
            sh.paste(im, (x, 0)); x += im.width + 4
        sh.resize((W * 3, H * 3), Image.NEAREST).save(apercu)
    return faits


if __name__ == '__main__':
    if sys.argv[1] == 'feuille':
        f = Fon(sys.argv[2])
        a = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        n = int(sys.argv[5]) if len(sys.argv) > 5 else 96
        H = f.H; cols = 32
        sh = Image.new('L', (cols * (H + 4), ((n + cols - 1) // cols) * (H + 4)), 40)
        for k in range(n):
            sh.paste(f.image(a + k), ((k % cols) * (H + 4), (k // cols) * (H + 4)))
        sh.resize((sh.width * 2, sh.height * 2)).save(sys.argv[3])
    elif sys.argv[1] == 'accents':
        accents(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
