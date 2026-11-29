#!/usr/bin/env python3
"""Lecteur d'archives .xaf (Initial D Arcade Stage 7/8)."""
import struct, sys

ENTRY = 0xB0

class Entry:
    def __init__(self, idx, raw):
        self.idx = idx
        self.name = raw[:0x80].split(b'\0')[0].decode('cp932', 'replace')
        (self.flags, self.parent, self.next, self.child, self.u4,
         self.size, self.csize, self.u7, self.sector) = struct.unpack('<9I', raw[0x80:0xA4])
    @property
    def is_file(self): return self.flags & 0xFF == 1
    @property
    def compressed(self): return (self.flags >> 8) & 0xFF == 1

def read(path):
    f = open(path, 'rb')
    hdr = f.read(0x100)
    count = struct.unpack('<I', hdr[0x0C:0x10])[0]
    f.seek(0x100)
    tbl = f.read(count * ENTRY)
    ents = [Entry(i, tbl[i*ENTRY:(i+1)*ENTRY]) for i in range(count)]
    return f, ents

def path_of(ents, e):
    parts = []
    while True:
        parts.append(e.name)
        if e.parent in (0xFFFFFFFF,) or e.idx == 0: break
        e = ents[e.parent]
    return '/'.join(reversed(parts))

if __name__ == '__main__':
    f, ents = read(sys.argv[1])
    mode = sys.argv[2] if len(sys.argv) > 2 else 'dirs'
    for e in ents:
        if mode == 'dirs' and not e.is_file:
            nfiles = sum(1 for x in ents if x.parent == e.idx and x.is_file)
            print(f'{path_of(ents, e)}/  ({nfiles} fichiers)')
        elif mode == 'files' and e.is_file:
            print(f'{e.size:>10} {e.csize:>10} {path_of(ents, e)}')

def lzw_decode(data, out_size=None):
    """LZW 'Yabukita' : codes MSB-first 9..12 bits, reset à 4096 entrées, pas de code clear."""
    out = bytearray()
    pos = 0; buf = 0; nbits = 0
    width = 9
    dic = [bytes([i]) for i in range(256)]
    prev = None
    n = len(data)
    while True:
        while nbits < width:
            if pos >= n:
                return bytes(out[:out_size] if out_size else out)
            buf = (buf << 8) | data[pos]; pos += 1; nbits += 8
        nbits -= width
        code = (buf >> nbits) & ((1 << width) - 1)
        buf &= (1 << nbits) - 1
        if code < len(dic):
            s = dic[code]
        else:
            s = prev + prev[:1]
        out += s
        if prev is not None and len(dic) < 4096:
            dic.append(prev + s[:1])
        prev = s
        if len(dic) == (1 << width) - 1:
            if width < 12:
                width += 1
            else:
                dic = [bytes([i]) for i in range(256)]
                width = 9
                prev = None

def extract(f, e):
    f.seek(e.sector * 0x800)
    raw = f.read(e.csize)
    comp = (e.flags >> 8) & 0xFF
    if raw[:2] == b'YS':
        return lzw_decode(raw[4:], e.size)
    return raw

def extract_all(xaf_path, outdir):
    import os
    f, ents = read(xaf_path)
    n = 0
    for e in ents:
        if not e.is_file: continue
        p = os.path.join(outdir, path_of(ents, e))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as o: o.write(extract(f, e))
        n += 1
    return n

def patch(src_path, dst_path, replacements):
    """Copie src -> dst en remplaçant des fichiers.
    replacements : {chemin_dans_archive: bytes}. Les nouveaux contenus sont
    ajoutés non compressés en fin d'archive ; l'index est mis à jour."""
    import shutil, os
    f, ents = read(src_path)
    by_path = {path_of(ents, e): e for e in ents if e.is_file}
    missing = set(replacements) - set(by_path)
    if missing:
        raise KeyError(f'absents de l\'archive : {sorted(missing)[:5]}')
    f.close()
    shutil.copyfile(src_path, dst_path)
    with open(dst_path, 'r+b') as o:
        hdr = bytearray(o.read(0x100))
        ssz = struct.unpack_from('<I', hdr, 0x08)[0]
        o.seek(0, 2)
        end = o.tell()
        assert end % ssz == 0
        for p, data in sorted(replacements.items()):
            e = by_path[p]
            sector = o.tell() // ssz
            o.write(data)
            pad = (-len(data)) % ssz
            o.write(b'\0' * pad)
            base = 0x100 + e.idx * ENTRY + 0x80
            o.seek(base)
            o.write(struct.pack('<I', 0x0001))                     # fichier, non compressé
            o.seek(base + 0x14)
            o.write(struct.pack('<II', len(data), len(data)))      # size, csize
            o.seek(base + 0x20)
            o.write(struct.pack('<I', sector))
            o.seek(0, 2)
        total = o.tell() // ssz
        hsec = struct.unpack_from('<Q', hdr, 0x20)[0]
        struct.pack_into('<QQ', hdr, 0x18, total, hsec)
        struct.pack_into('<Q', hdr, 0x28, total - hsec)
        o.seek(0); o.write(hdr)
