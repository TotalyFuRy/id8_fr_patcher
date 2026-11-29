#!/usr/bin/env python3
"""Lecture / réécriture des tables de texte (RuhunaTextTable) des fichiers .abr
d'Initial D Arcade Stage 8 (moteur Acrobata / Yabukita).

Structure ABRS :
  0x00 'ABRS'  u32 size  u32 hdr_size  u32 0
  0x10 u32 magic(0x7773e19e)  u32 nblocks  u32 pof0_off  [nblocks x (u32 off, u32 0xFFFFFFFF)] u32 0
  ... blocs 'YABX' ...  'POF0' ... 'EOFC' ...
Bloc YABX :  'YABX' u32 1  u32 size(sans les 0x10 d'en-tête)  u32 hash  <schéma> <données>
Données d'une RuhunaTextTable (juste après le schéma) :
  u32 obj_size (octets restants jusqu'à la fin du bloc)
  u32 vecText_size ; u32 count ; count x (u32 idx, u16 len, bytes[len] avec NUL final)
  u32 vecDefaultData_size ; payload
  u32 strName_size ; u16 len ; nom NUL
"""
import struct

SCHEMA_END = b'_strName\x00\x01\x00\x00\x00\x00\x00\x00\x01\x00\x02\x00'


class TextTable:
    def __init__(self, block, name, texts, pre, post):
        self.block = block      # index du bloc YABX dans le fichier
        self.name = name        # nom de la table (dernier membre)
        self.texts = texts      # liste [(idx, str | None)] ; None = vide sans NUL
        self._pre = pre         # octets du bloc avant obj_size (en-tête + schéma)
        self._post = post       # octets après vecText (vecDefaultData + strName)

    def serialize_block(self):
        body = bytearray(struct.pack('<I', len(self.texts)))
        for idx, s in self.texts:
            b = b'' if s is None else s.encode('utf-8') + b'\0'
            if len(b) > 0xFFFF:
                raise ValueError('texte trop long')
            body += struct.pack('<IH', idx, len(b)) + b
        vec = struct.pack('<I', len(body)) + body
        obj = vec + self._post
        blk = bytearray(self._pre) + struct.pack('<I', len(obj)) + obj
        # taille YABX (hors en-tête 0x10), bloc paddé à 32
        while len(blk) % 32:
            blk += b'\0'
        struct.pack_into('<I', blk, 8, len(blk) - 0x10)
        return bytes(blk)


class ABR:
    def __init__(self, data):
        self.data = data
        assert data[:4] == b'ABRS', 'pas un fichier ABRS'
        self.hdr_size = struct.unpack_from('<I', data, 0x08)[0]
        n, self.pof0 = struct.unpack_from('<II', data, 0x14)
        self.offsets = [struct.unpack_from('<I', data, 0x1C + 8 * i)[0] for i in range(n)]
        self.blocks = []
        for i, off in enumerate(self.offsets):
            assert data[off:off + 4] == b'YABX', f'bloc {i} invalide'
            end = self.offsets[i + 1] if i + 1 < n else self.pof0
            self.blocks.append(data[off:end])
        self.tail = data[self.pof0:]          # POF0 + EOFC inchangés
        self.tables = {}
        for i, b in enumerate(self.blocks):
            if b'RuhunaTextTable' in b:
                self.tables[i] = self._parse_table(i, b)

    @staticmethod
    def _parse_table(i, b):
        p = b.find(SCHEMA_END)
        if p < 0:
            raise ValueError(f'bloc {i}: schéma RuhunaTextTable inattendu')
        p += len(SCHEMA_END)
        pre = b[:p]
        obj_size = struct.unpack_from('<I', b, p)[0]; p += 4
        obj_end = p + obj_size
        vec_size, count = struct.unpack_from('<II', b, p)
        q = p + 8
        texts = []
        for _ in range(count):
            idx, ln = struct.unpack_from('<IH', b, q); q += 6
            raw = b[q:q + ln]; q += ln
            if ln == 0:
                texts.append((idx, None))      # vide, sans NUL
                continue
            assert raw.endswith(b'\0'), f'bloc {i}: chaîne non terminée'
            texts.append((idx, raw[:-1].decode('utf-8')))
        assert q == p + 4 + vec_size, f'bloc {i}: taille vecText incohérente'
        post = b[q:obj_end]
        # nom de la table : dernier membre (u32 size, u16 len, chaîne)
        name = ''
        try:
            dsz = struct.unpack_from('<I', post, 0)[0]
            r = 4 + dsz
            ssz, ln = struct.unpack_from('<IH', post, r)
            name = post[r + 6:r + 6 + ln - 1].decode('utf-8', 'replace')
        except struct.error:
            pass
        t = TextTable(i, name, texts, pre, post)
        # vérification aller-retour
        rebuilt = t.serialize_block()
        assert rebuilt == b[:len(rebuilt)] and not b[len(rebuilt):].strip(b'\0'), \
            f'bloc {i}: la re-sérialisation ne redonne pas l\'original'
        return t

    def build(self):
        blocks = [self.tables[i].serialize_block() if i in self.tables else b
                  for i, b in enumerate(self.blocks)]
        hdr = bytearray(self.data[:self.hdr_size])
        off = self.hdr_size
        out = bytearray()
        for i, b in enumerate(blocks):
            struct.pack_into('<I', hdr, 0x1C + 8 * i, off)
            out += b
            off += len(b)
        size_delta = self.pof0 - struct.unpack_from('<I', self.data, 0x04)[0]
        struct.pack_into('<I', hdr, 0x18, off)                 # offset POF0
        struct.pack_into('<I', hdr, 0x04, off - size_delta)    # taille ABRS
        return bytes(hdr) + bytes(out) + self.tail
