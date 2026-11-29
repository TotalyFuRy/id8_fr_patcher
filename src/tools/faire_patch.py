#!/usr/bin/env python3
"""Fabrique le patch distribuable SANS contenu du jeu : uniquement des instructions
« copier depuis l'original du joueur » et les octets nouveaux (textes et images traduits).

  faire_patch.py <dossier du jeu (avec les .orig)> <build/> <sortie.id8patch> [nom de l'exe]

Format (zip) :
  manifest.json  — par fichier : chemin, empreintes SHA-256 original / traduit, tailles,
                   noms des flux d'instructions et de données ;
  oNNNN.xz       — instructions : 'C' (source u32, offset u64, longueur u64) = copier depuis
                   une source ; 'L' (longueur u64) = prendre les octets suivants du flux de données.
                   Source 0 = le fichier original du joueur ; pour les archives .xaf, source k+1 =
                   l'entrée k de l'archive originale, décompressée (écrans modifiés) ;
  dNNNN.xz       — octets nouveaux (texte et images traduits), compressés LZMA.
"""
import hashlib, json, lzma, os, struct, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xaf

K, MIN = 32, 48


class Flux:
    def __init__(self):
        self.ops = bytearray()
        self.lit = bytearray()
        self.n_copie = self.n_lit = 0

    def copie(self, src, off, n):
        if n:
            self.ops += struct.pack('<cIQQ', b'C', src, off, n); self.n_copie += n

    def litteral(self, data):
        if data:
            self.ops += struct.pack('<cQ', b'L', len(data)); self.lit += data; self.n_lit += len(data)


def delta(old, new, src, fx):
    """Instructions reconstruisant new à partir de old (rsync simplifié)."""
    n, m = len(new), len(old)
    pas = 16 if m < (32 << 20) else 32
    idx = {}
    for o in range(0, m - K + 1, pas):
        idx.setdefault(old[o:o + K], o)
    p = lit = 0
    exp = 0                                   # décalage attendu (dernière copie)
    while p <= n - K:
        cle = new[p:p + K]
        o = exp if 0 <= exp <= m - K and old[exp:exp + K] == cle else idx.get(cle)
        if o is None:
            p += 1; exp += 1; continue
        b = 0
        while p - b > lit and o - b > 0 and new[p - b - 1] == old[o - b - 1]:
            b += 1
        q, r = p + K, o + K
        while q + 4096 <= n and r + 4096 <= m and new[q:q + 4096] == old[r:r + 4096]:
            q += 4096; r += 4096
        while q < n and r < m and new[q] == old[r]:
            q += 1; r += 1
        if q - (p - b) < MIN:
            p += 1; exp += 1; continue
        fx.litteral(bytes(new[lit:p - b]))
        fx.copie(src, o - b, q - (p - b))
        p = lit = q; exp = r
    fx.litteral(bytes(new[lit:]))


def entrees(data):
    """Table d'entrées d'une archive .xaf en mémoire."""
    count = struct.unpack_from('<I', data, 0x0C)[0]
    return [xaf.Entry(i, data[0x100 + i * xaf.ENTRY:0x100 + (i + 1) * xaf.ENTRY]) for i in range(count)]


def delta_archive(orig_path, a, b, fx):
    eo, en = entrees(a), entrees(b)
    assert len(eo) == len(en)
    L = len(a)
    tab = 0x100 + len(en) * xaf.ENTRY
    assert b[tab:L] == a[tab:L], 'zone de données modifiée : format inattendu'
    delta(a[:tab], b[:tab], 0, fx)
    fx.copie(0, tab, L - tab)
    ajout = sorted((e for e in en if e.is_file and e.sector * 0x800 >= L), key=lambda e: e.sector)
    fo = open(orig_path, 'rb')
    pos = L
    for e in ajout:
        s = e.sector * 0x800
        assert not e.compressed
        fx.litteral(bytes(b[pos:s]))                     # bourrage d'alignement (zéros)
        src = xaf.extract(fo, eo[e.idx]) if eo[e.idx].is_file else b''
        delta(src, b[s:s + e.size], e.idx + 1, fx)
        pos = s + e.size
    fx.litteral(bytes(b[pos:]))


def cibles(build, exe='InitialD8_GLW_RE_SBZZ_redumped_.exe'):
    t = [(exe, exe),
         ('data/ACROBATA.xaf', 'ACROBATA.xaf'),
         ('data/ACROBATA_PATCH.xaf', 'ACROBATA_PATCH.xaf'),
         ('data/DEMO/balloon.efo', 'DEMO_EFO/balloon.efo')]
    for f in sorted(os.listdir(os.path.join(build, 'DEMO'))):
        if f.endswith('.bln'):
            t.append(('data/DEMO/%s/%s' % (f.split('_')[0], f), 'DEMO/' + f))
    for f in sorted(os.listdir(os.path.join(build, 'CAR_INFO'))):
        t.append(('data/CAR/info_csv/' + f, 'CAR_INFO/' + f))
    for f in sorted(os.listdir(os.path.join(build, 'GAME'))):
        t.append(('data/GAME/' + f, 'GAME/' + f))
    return t


def main(jeu, build, sortie, exe='InitialD8_GLW_RE_SBZZ_redumped_.exe'):
    man = {'version': 2, 'fichiers': []}
    tot_lit = tot_cop = 0
    with zipfile.ZipFile(sortie, 'w', zipfile.ZIP_STORED) as z:
        for k, (rel, src) in enumerate(cibles(build, exe)):
            orig = os.path.join(jeu, rel + '.orig')
            if not os.path.exists(orig):
                orig = os.path.join(jeu, rel)
            a = open(orig, 'rb').read()
            b = open(os.path.join(build, src), 'rb').read()
            if a == b:
                continue
            fx = Flux()
            if rel.endswith('.xaf'):
                delta_archive(orig, a, b, fx)
            else:
                delta(a, b, 0, fx)
            z.writestr('o%04d.xz' % k, lzma.compress(bytes(fx.ops)))
            z.writestr('d%04d.xz' % k, lzma.compress(bytes(fx.lit), preset=6))
            man['fichiers'].append({
                'chemin': rel, 'exe': rel.endswith('.exe'), 'archive': rel.endswith('.xaf'),
                'ops': 'o%04d.xz' % k, 'donnees': 'd%04d.xz' % k,
                'sha_orig': hashlib.sha256(a).hexdigest(), 'taille_orig': len(a),
                'sha_fr': hashlib.sha256(b).hexdigest(), 'taille_fr': len(b)})
            tot_lit += fx.n_lit; tot_cop += fx.n_copie
            if not rel.endswith(('.bln', '.txt')):
                print(f'{rel} : {fx.n_copie // 1024} Ko copiés de l\'original, {fx.n_lit // 1024} Ko nouveaux', flush=True)
        z.writestr('manifest.json', json.dumps(man, ensure_ascii=False, indent=0))
    print(f'{len(man["fichiers"])} fichiers ; {tot_cop // 2**20} Mo repris chez le joueur, '
          f'{tot_lit // 2**20} Mo nouveaux -> {sortie} ({os.path.getsize(sortie) // 2**20} Mo)')


if __name__ == '__main__':
    main(*sys.argv[1:5])
