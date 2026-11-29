#!/usr/bin/env python3
"""Traduction des textes UTF-16 de l'exécutable d'Initial D 8.

Les messages (popups système, erreurs, noms d'objets My Chara…) sont des
chaînes UTF-16LE dans .rdata, référencées par des tables de pointeurs dans
.data. On ajoute une section '.frtx' contenant les chaînes françaises et on
réécrit les pointeurs des tables vers elles. Le code n'est pas modifié.

  exe_text.py export <exe> <exe_fr.json>
  exe_text.py build  <exe> <exe_fr.json> <exe_sortie>

<exe> doit être l'exécutable ORIGINAL (le .orig s'il existe).
Format JSON : liste de {"off": offset fichier de la chaîne, "ptrs": [offsets
des pointeurs], "ja": texte, "fr": traduction ("" = garder)}.
"""
import json, os, re, struct, sys

JP = re.compile('[぀-ヿ]')


class PE:
    def __init__(self, data):
        self.d = bytearray(data)
        d = self.d
        self.pe = struct.unpack_from('<I', d, 0x3C)[0]
        self.nsec = struct.unpack_from('<H', d, self.pe + 6)[0]
        self.optsz = struct.unpack_from('<H', d, self.pe + 20)[0]
        self.opt = self.pe + 24
        self.base = struct.unpack_from('<I', d, self.opt + 28)[0]
        self.salign, self.falign = struct.unpack_from('<II', d, self.opt + 32)
        self.secs = []
        for i in range(self.nsec):
            o = self.opt + self.optsz + i * 40
            name = bytes(d[o:o + 8]).rstrip(b'\0').decode()
            vs, va, rs, ro = struct.unpack_from('<IIII', d, o + 8)
            self.secs.append(dict(name=name, vs=vs, va=va, rs=rs, ro=ro, hdr=o))

    def sec(self, name):
        return next(s for s in self.secs if s['name'] == name)

    def off2va(self, off):
        for s in self.secs:
            if s['ro'] <= off < s['ro'] + s['rs']:
                return self.base + s['va'] + off - s['ro']

    def va2off(self, va):
        rva = va - self.base
        for s in self.secs:
            if s['va'] <= rva < s['va'] + max(s['vs'], s['rs']):
                return s['ro'] + rva - s['va']

    def add_section(self, name, payload):
        al = lambda x, a: (x + a - 1) // a * a
        last = self.secs[-1]
        hdr = self.opt + self.optsz + self.nsec * 40
        sizeofheaders = struct.unpack_from('<I', self.d, self.opt + 60)[0]
        assert hdr + 40 <= sizeofheaders and not self.d[hdr:hdr + 40].strip(b'\0'), \
            "pas de place pour un en-tête de section"
        va = al(last['va'] + max(last['vs'], last['rs']), self.salign)
        ro = al(len(self.d), self.falign)
        rs = al(len(payload), self.falign)
        self.d += b'\0' * (ro - len(self.d))
        self.d += payload + b'\0' * (rs - len(payload))
        struct.pack_into('<8sIIIIIIHHI', self.d, hdr, name.encode(), len(payload), va,
                         rs, ro, 0, 0, 0, 0, 0x40000040)   # données initialisées, lecture
        struct.pack_into('<H', self.d, self.pe + 6, self.nsec + 1)
        struct.pack_into('<I', self.d, self.opt + 56, al(va + len(payload), self.salign))  # SizeOfImage
        struct.pack_into('<I', self.d, self.opt + 64, 0)   # CheckSum (non vérifié pour un .exe)
        return self.base + va


def read_u16(d, o):
    e = o
    while e + 1 < len(d) and d[e:e + 2] != b'\0\0':
        e += 2
    try:
        return d[o:e].decode('utf-16-le')
    except UnicodeDecodeError:
        return None


def is_japanese(s):
    b = s.encode('utf-16-le')
    units = [b[i:i + 2] for i in range(0, len(b), 2)]
    odd = sum(1 for u in units if any(x < 0x20 or x > 0x7E for x in u))
    if not units or odd / len(units) < 0.5:
        return False
    if re.search('[㐀-䷿ꀀ-]', s):
        return False
    return bool(JP.search(s)) and all(c in '　\n' or c >= ' ' for c in s)


def scan(pe):
    d = pe.d
    rd, dt = pe.sec('.rdata'), pe.sec('.data')
    refs = {}
    for off in range(dt['ro'], dt['ro'] + dt['rs'], 4):
        v = struct.unpack_from('<I', d, off)[0]
        o = pe.va2off(v) if v > pe.base else None
        if o is None or not (rd['ro'] <= o < rd['ro'] + rd['rs']) or o % 2:
            continue
        refs.setdefault(o, []).append(off)
    out = []
    for o in sorted(refs):
        s = read_u16(d, o)
        if s and len(s) >= 1 and is_japanese(s):
            out.append({'off': o, 'ptrs': refs[o], 'ja': s, 'fr': ''})
    return out


def export(exe, js):
    pe = PE(open(exe, 'rb').read())
    items = scan(pe)
    if os.path.exists(js):
        old = {(x['off'], x['ja']): x.get('fr', '') for x in json.load(open(js, encoding='utf-8'))}
        for x in items:
            x['fr'] = old.get((x['off'], x['ja']), '')
    with open(js, 'w', encoding='utf-8') as o:
        json.dump(items, o, ensure_ascii=False, indent=1)
    print(f"{len(items)} chaînes exportées ({sum(1 for x in items if x['fr'])} traduites) -> {js}")


def _textlike(s):
    b = s.encode('utf-16-le')
    u = [b[i:i + 2] for i in range(0, len(b), 2)]
    return (u and sum(1 for x in u if any(c < 0x20 or c > 0x7E for c in x)) / len(u) >= 0.5
            and not re.search('[\u3400-\u4dff\ua000-\uf8ff]', s)
            and all(c >= ' ' or c == '\u3000' for c in s))


def _is_chinese(s):
    """Chinois certain : idéogrammes, pas de kana, et au moins un caractère
    impossible à écrire en japonais (Shift-JIS)."""
    if not re.search('[\u4e00-\u9fff]', s) or re.search('[\u3040-\u30ff]', s):
        return False
    try:
        s.encode('cp932')
        return False
    except UnicodeEncodeError:
        return True


def _slot_end(d, o, s):
    """Fin de l'emplacement d'une chaîne : ses octets + terminateur, plus au
    plus l'alignement sur 4 octets. On ne déborde JAMAIS sur les zéros qui
    suivent : ils peuvent être une entrée vide d'un tableau voisin."""
    e = o + len(s.encode('utf-16-le')) + 2
    if e % 4 and d[e:e + 2] == b'\0\0':
        e += 2
    return e


def build(exe, js, out):
    """Traduction sans changer la structure de l'exe (TeknoParrot refuse un exe
    avec une section ajoutée). Sur place si ça tient, sinon dans l'espace des
    chaînes chinoises inutilisées / des chaînes japonaises déplacées, et
    redirection des pointeurs."""
    pe = PE(open(exe, 'rb').read())
    d = pe.d
    assert '.frtx' not in [s['name'] for s in pe.secs], "exe déjà patché : utiliser l'original"
    rd, dt, tx = pe.sec('.rdata'), pe.sec('.data'), pe.sec('.text')
    code = bytes(d[tx['ro']:tx['ro'] + tx['rs']])
    allitems = json.load(open(js, encoding='utf-8'))
    items = [x for x in allitems if x.get('fr')]
    if not items:
        print('aucune traduction'); return

    def all_refs(o):
        """(pointeurs alignés hors code, référencée par le code ?)"""
        va = struct.pack('<I', pe.off2va(o))
        ptrs, start = [], 0
        while True:
            i = d.find(va, start)
            if i < 0:
                break
            start = i + 1
            if tx['ro'] <= i < tx['ro'] + tx['rs']:
                continue
            if i % 4 == 0:
                ptrs.append(i)
        return ptrs, code.find(va) >= 0

    jp_ptrs = sorted(p for x in allitems for p in x['ptrs'])
    import bisect
    def near_jp(p, dist=0x80):
        i = bisect.bisect_left(jp_ptrs, p - dist)
        return i < len(jp_ptrs) and jp_ptrs[i] <= p + dist

    free = []   # (début, fin)
    # 1) chaînes chinoises sûres (pointées uniquement depuis les tables de messages)
    cn_seen = set()
    for off in range(dt['ro'], dt['ro'] + dt['rs'], 4):
        v = struct.unpack_from('<I', d, off)[0]
        o = pe.va2off(v) if v > pe.base else None
        if o is None or not (rd['ro'] <= o < rd['ro'] + rd['rs']) or o % 2 or o in cn_seen:
            continue
        s = read_u16(d, o)
        if not s or not _textlike(s) or not _is_chinese(s):
            continue
        cn_seen.add(o)
        ptrs, in_code = all_refs(o)
        if in_code or not all(near_jp(p) for p in ptrs):
            continue
        free.append((o, _slot_end(d, o, s)))

    placed_inplace, moved, fixed_fail = 0, [], []
    for x in items:
        o = x['off']
        assert read_u16(d, o) == x['ja'], f"chaîne inattendue à {o:#x}"
        end = _slot_end(d, o, x['ja'])
        fr = x['fr'].encode('utf-16-le') + b'\0\0'
        ptrs, in_code = all_refs(o)
        x['_ptrs'] = ptrs
        if len(fr) <= end - o:
            d[o:end] = fr + b'\0' * (end - o - len(fr))
            placed_inplace += 1
            rest = o + len(fr)
            rest += rest % 4
            if end - rest >= 4:
                free.append((rest, end))
        elif in_code:
            fixed_fail.append(x)
        else:
            d[o:end] = b'\0' * (end - o)
            free.append((o, end))
            moved.append(x)

    # fusion des zones libres contiguës
    free.sort()
    merged = []
    for a, b in free:
        a += a % 2
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        elif b - a >= 4:
            merged.append([a, b])
    total_free = sum(b - a for a, b in merged)
    # placement : les plus longues d'abord, meilleur ajustement
    moved.sort(key=lambda x: -len(x['fr']))
    overflow = []
    for x in moved:
        fr = x['fr'].encode('utf-16-le') + b'\0\0'
        best = None
        for z in merged:
            if z[1] - z[0] >= len(fr) and (best is None or z[1] - z[0] < best[1] - best[0]):
                best = z
        if best is None:
            overflow.append(x); continue
        o = best[0]
        d[o:o + len(fr)] = fr
        best[0] = o + len(fr) + (len(fr) % 4)
        va = pe.off2va(o)
        for p in x['_ptrs']:
            struct.pack_into('<I', d, p, va)
    for x in overflow:   # pas de place : on remet le japonais tel quel
        o = x['off']; ja = x['ja'].encode('utf-16-le') + b'\0\0'
        d[o:o + len(ja)] = ja
    with open(out, 'wb') as f:
        f.write(d)
    used = total_free - sum(b - a for a, b in merged)
    print(f"{len(items)} traductions : {placed_inplace} sur place, {len(moved) - len(overflow)} déplacées "
          f"({used} / {total_free} octets d'espace libre utilisés)")
    for x in fixed_fail:
        print(f"  TROP LONG (chaîne utilisée par le code, max {len(x['ja'])} car.) : {x['ja']!r} -> {x['fr']!r}")
    for x in overflow:
        print(f"  PLUS DE PLACE, gardé en japonais : {x['ja']!r}")


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'export':
        export(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 5 and sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
