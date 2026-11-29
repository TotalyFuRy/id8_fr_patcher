#!/usr/bin/env python3
"""Conteneur de textures DEMO/balloon.efo (YABX, sérialisation « yabukita »).

Format (rétro-ingénierie, relecture/réécriture identique vérifiée) :
  'YABX' u32 1, u32 taille (fichier - 0x10), u32 hash du schéma, puis le schéma des
  classes (_sSceneDatabase = 3, _sTextureImage = 4, _sTexture = 5) jusqu'au flux :
  u16 nombre d'objets, puis par objet [u16 classe][u32 taille][données].
  Identifiants implicites : 0x2711 + rang dans le flux (0x2711 = la base).
  Base (classe 3) : contient deux tableaux [u32 taille][u32 n][n x u16 id] :
  les textures (ids impairs) puis les images (ids pairs).
  Image (4) : blob DDS, u8 maxMipmap, blob fileName, u32 flag, u32 sepSize,
  u32 sepOffset, blob name, blob fullName.
  Texture (5) : u8, u16 hauteur, u16 largeur, 11 x u8 (format, filtres…), f32,
  blob fileName, blob plugName, blob normalMap…, 2 x 2 f32 (uv), 3 x u8,
  u16 id de l'image, blob mipmapFileName, blob userParameter, blob name, blob fullName.
  blob = u32 n + n octets ; chaîne = blob contenant u16 longueur (NUL compris) + texte + NUL.
  Fin du fichier : zéros jusqu'à un multiple de 32.
"""
import struct

ID0 = 0x2711


def _blob(b, p):
    n = struct.unpack_from('<I', b, p)[0]
    return bytes(b[p + 4:p + 4 + n]), p + 4 + n


def _pblob(x):
    return struct.pack('<I', len(x)) + x


def _chaine(s):
    t = s.encode('ascii') + b'\0'
    return _pblob(struct.pack('<H', len(t)) + t)


def _lire_chaine(x):
    n = struct.unpack_from('<H', x, 0)[0]
    return x[2:2 + n - 1].decode('ascii')


class Efo:
    def __init__(self, path):
        b = open(path, 'rb').read()
        assert b[:4] == b'YABX'
        p = self._debut_flux(b)
        n = struct.unpack_from('<H', b, p)[0]
        self.entete = b[:p]
        self.objets = []
        o = p + 2
        for _ in range(n):
            c, sz = struct.unpack_from('<HI', b, o)
            self.objets.append([c, bytearray(b[o + 6:o + 6 + sz])])
            o += 6 + sz
        assert not any(b[o:]), 'données inattendues après le flux'

    @staticmethod
    def _debut_flux(b):
        """Le flux commence par u16 n puis l'objet de classe 3 (la base) ; on cherche
        la position où le parcours des n objets aboutit à la fin des données."""
        fin = 0x10 + struct.unpack_from('<I', b, 8)[0]
        p = 0x20
        while (p := b.find(b'\x03\x00', p)) >= 0:
            q = p - 2
            n = struct.unpack_from('<H', b, q)[0]
            o = q + 2
            try:
                for _ in range(n):
                    c, sz = struct.unpack_from('<HI', b, o)
                    if c not in (3, 4, 5): raise ValueError
                    o += 6 + sz
                if o <= fin and not any(b[o:fin]):
                    return q
            except (ValueError, struct.error):
                pass
            p += 1
        raise ValueError('flux d\'objets introuvable')

    # --- base : tableaux d'ids ---
    def _tableaux(self):
        d = self.objets[0][1]
        res = []
        i = 0
        while i < len(d) - 8:
            sz, n = struct.unpack_from('<II', d, i)
            if n and sz == 4 + 2 * n and i + 4 + sz <= len(d):
                ids = struct.unpack_from('<%dH' % n, d, i + 8)
                if all(ids[k + 1] - ids[k] == 2 for k in range(n - 1)):
                    res.append((i, n))
                    i += 4 + sz
                    continue
            i += 1
        assert len(res) == 2, res
        return res

    def textures(self):
        """{nom: (rang texture, rang image)}"""
        out = {}
        for k, (c, d) in enumerate(self.objets):
            if c == 5:
                p = 20
                _, p = _blob(d, p)
                for _ in range(2):
                    _, p = _blob(d, p)
                p += 16 + 3
                img = struct.unpack_from('<H', d, p)[0] - ID0
                p += 2
                for _ in range(2):
                    _, p = _blob(d, p)
                nom, p = _blob(d, p)
                out[_lire_chaine(nom)] = (k, img)
        return out

    def dds(self, nom):
        k, img = self.textures()[nom]
        x, _ = _blob(self.objets[img][1], 0)
        return x

    def remplacer_dds(self, nom, dds):
        k, img = self.textures()[nom]
        d = self.objets[img][1]
        _, p = _blob(d, 0)
        self.objets[img][1] = bytearray(_pblob(dds) + d[p:])

    def ajouter(self, modele, nom, dds, largeur, hauteur):
        """Ajoute une texture « nom » (DDS DXT5) en copiant les réglages de « modele »."""
        k, img = self.textures()[modele]
        # image
        d = self.objets[img][1]
        _, p = _blob(d, 0)
        maxmip = d[p:p + 1]; p += 1
        _, p = _blob(d, p)
        regl = d[p:p + 12]; p += 12
        fn = nom[:-4] + '.dds'
        img_d = _pblob(dds) + maxmip + _chaine(fn) + regl + _chaine(nom) + _chaine(nom)
        # texture
        t = self.objets[k][1]
        tete = bytearray(t[:20])
        struct.pack_into('<HH', tete, 1, hauteur, largeur)
        p = 20
        _, p = _blob(t, p)
        deb = p
        for _ in range(2):
            _, p = _blob(t, p)
        p += 16 + 3
        milieu = t[deb:p]
        p += 2
        q = p
        for _ in range(2):
            _, q = _blob(t, q)
        fin = t[p:q]
        id_img = ID0 + len(self.objets)
        tex_d = bytes(tete) + _chaine(fn) + milieu + struct.pack('<H', id_img) + fin \
            + _chaine(nom) + _chaine(nom)
        self.objets.append([4, bytearray(img_d)])
        self.objets.append([5, bytearray(tex_d)])
        # tableaux de la base
        d0 = self.objets[0][1]
        (pt, nt), (pi, ni) = self._tableaux()
        assert pt < pi
        nouv = bytearray()
        nouv += d0[:pt] + struct.pack('<II', 4 + 2 * (nt + 1), nt + 1) \
            + d0[pt + 8:pt + 8 + 2 * nt] + struct.pack('<H', id_img + 1)
        nouv += d0[pt + 8 + 2 * nt:pi] + struct.pack('<II', 4 + 2 * (ni + 1), ni + 1) \
            + d0[pi + 8:pi + 8 + 2 * ni] + struct.pack('<H', id_img)
        nouv += d0[pi + 8 + 2 * ni:]
        self.objets[0][1] = nouv

    def ecrire(self, path):
        out = bytearray(self.entete)
        out += struct.pack('<H', len(self.objets))
        for c, d in self.objets:
            out += struct.pack('<HI', c, len(d)) + d
        out += bytes(-len(out) % 32)
        struct.pack_into('<I', out, 8, len(out) - 0x10)
        open(path, 'wb').write(out)


if __name__ == '__main__':
    import sys
    e = Efo(sys.argv[1])
    for nom, (k, img) in e.textures().items():
        print(nom, k, img, len(e.dds(nom)))
