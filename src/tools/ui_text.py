#!/usr/bin/env python3
"""Traduction des textes d'interface (RuhunaTextTable) d'Initial D 8.

  ui_text.py export <dossier_data_du_jeu> <fichier.json>
      Extrait tous les textes uniques des archives ACROBATA*.xaf.
      Si le JSON existe déjà, les traductions présentes sont conservées.

  ui_text.py build <dossier_data_du_jeu> <fichier.json> <dossier_sortie>
      Génère ACROBATA.xaf / ACROBATA_PATCH.xaf traduits dans <dossier_sortie>.
      Les archives originales ne sont jamais modifiées.
      Textures : toute image tex_fr/<NOM>.png (NOM = nom de la texture DDS, sans
      .dds) remplace cette texture dans tous les écrans qui la contiennent
      (recompressée au format d'origine DXT1/DXT5 ou réécrite en 32 bits non compressé
      selon les masques du DDS ; mise à l'échelle si l'écran l'a dans une autre taille).

Format du JSON : liste d'objets
  {"ja": texte original, "fr": traduction ("" = garder l'original),
   "ou": ["ARCHIVE:chemin.abr#bloc:index", ...]}
Codes de mise en forme à conserver tels quels : $c[RRGGBBAA]…$c (couleur), %s, %d…
"""
import io, json, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xaf, abr

ARCHIVES = ['ACROBATA.xaf', 'ACROBATA_PATCH.xaf']


def source(data_dir, arc):
    """Archive d'origine : la sauvegarde .orig si elle existe (le dossier du jeu
    peut contenir une version déjà traduite)."""
    p = os.path.join(data_dir, arc)
    return p + '.orig' if os.path.exists(p + '.orig') else p


def iter_tables(data_dir):
    """Rend (archive, chemin, ABR) pour chaque .abr contenant du texte."""
    for arc in ARCHIVES:
        f, ents = xaf.read(source(data_dir, arc))
        for e in ents:
            if not e.is_file or not e.name.endswith('.abr'):
                continue
            data = xaf.extract(f, e)
            if b'RuhunaTextTable' not in data:
                continue
            yield arc, xaf.path_of(ents, e), abr.ABR(data)


def export(data_dir, out_json):
    old = {}
    if os.path.exists(out_json):
        for it in json.load(open(out_json, encoding='utf-8')):
            old[it['ja']] = it.get('fr', '')
    items = {}
    for arc, path, a in iter_tables(data_dir):
        short = path.split('/', 1)[1]
        for bi, t in a.tables.items():
            for idx, s in t.texts:
                if not s or not s.strip():
                    continue
                it = items.setdefault(s, {'ja': s, 'fr': old.get(s, ''), 'ou': []})
                it['ou'].append(f'{arc[:-4]}:{short}#{bi}:{idx}')
    lst = list(items.values())   # ordre d'apparition = regroupé par écran
    with open(out_json, 'w', encoding='utf-8') as o:
        json.dump(lst, o, ensure_ascii=False, indent=1)
    done = sum(1 for x in lst if x['fr'])
    print(f'{len(lst)} textes uniques exportés ({done} déjà traduits) -> {out_json}')


TEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex_fr')
DDS = b'DDS \x7c\x00\x00\x00'


def textures_fr():
    if not os.path.isdir(TEX_DIR):
        return {}
    return {f[:-4]: os.path.join(TEX_DIR, f) for f in os.listdir(TEX_DIR) if f.endswith('.png')}


def remplacer_textures(data, tex):
    """Remplace dans un .abr les textures DDS dont le nom (qui suit les données)
    figure dans tex. Rend (nouvelles données, noms remplacés)."""
    from PIL import Image
    b = bytearray(data)
    faits = []
    pos, i = [], 0
    while (i := b.find(DDS, i)) >= 0:
        pos.append(i); i += 4
    noms = [(m.start(), m.group(1).decode()) for m in re.finditer(rb'([A-Za-z0-9_]+)\.dds', b)]
    for p in pos:
        nom = next((n for o, n in noms if o > p), None)
        if nom not in tex:
            continue
        h, w = struct.unpack_from('<II', b, p + 12)
        fcc = bytes(b[p + 84:p + 88])
        im = Image.open(tex[nom]).convert('RGBA')
        if im.size != (w, h):                       # même nom, autre taille selon l'écran
            im = im.resize((w, h), Image.LANCZOS)
        bloc = {b'DXT1': 8, b'DXT5': 16}.get(fcc)
        if bloc:
            buf = io.BytesIO()
            im.save(buf, 'DDS', pixel_format=fcc.decode())
            neuf = buf.getvalue()[128:]
            taille = ((w + 3) // 4) * ((h + 3) // 4) * bloc
        else:
            # non compressé 32 bits : on suit les masques de couleur du DDS
            bits, rm, gm, bm, am = struct.unpack_from('<5I', b, p + 88)
            if bits != 32:
                print(f'  {nom} : format {fcc!r}/{bits} bits non géré, ignoré'); continue
            def dec(m):
                return (m & -m).bit_length() - 1 if m else None
            ordre = [(dec(rm), 0), (dec(gm), 1), (dec(bm), 2), (dec(am), 3)]
            raw = bytearray(w * h * 4)
            px = im.tobytes()
            for d, src in ordre:
                if d is None:
                    continue
                o = d // 8
                raw[o::4] = px[src::4]
            neuf = bytes(raw)
            taille = w * h * 4
        assert len(neuf) == taille, (nom, len(neuf), taille)
        b[p + 128:p + 128 + taille] = neuf
        faits.append(nom)
    return bytes(b), faits


def build(data_dir, tr_json, out_dir):
    tr = {it['ja']: it['fr'] for it in json.load(open(tr_json, encoding='utf-8')) if it.get('fr')}
    os.makedirs(out_dir, exist_ok=True)
    per_arc = {a: {} for a in ARCHIVES}
    n_txt = 0
    for arc, path, a in iter_tables(data_dir):
        changed = False
        for t in a.tables.values():
            new = []
            for idx, s in t.texts:
                if s and s in tr:
                    new.append((idx, tr[s])); changed = True; n_txt += 1
                else:
                    new.append((idx, s))
            t.texts = new
        if changed:
            per_arc[arc][path] = a.build()
    tex = textures_fr()
    if tex:
        n_tex = 0
        for arc in ARCHIVES:
            f, ents = xaf.read(source(data_dir, arc))
            for e in ents:
                # écrans .abr et ressources .efo (Resource/ : textures chargées à la demande)
                if not e.is_file or not (e.name.endswith('.abr') or e.name.endswith('.efo')):
                    continue
                path = xaf.path_of(ents, e)
                data = per_arc[arc].get(path) or xaf.extract(f, e)
                if not any(n.encode() + b'.dds' in data for n in tex):
                    continue
                neuf, faits = remplacer_textures(data, tex)
                if faits:
                    per_arc[arc][path] = neuf; n_tex += len(faits)
        print(f'{n_tex} textures remplacées ({len(tex)} images dans tex_fr/)')
    for arc, rep in per_arc.items():
        dst = os.path.join(out_dir, arc)
        if rep:
            xaf.patch(source(data_dir, arc), dst, rep)
            print(f'{arc}: {len(rep)} écrans modifiés -> {dst}')
        elif os.path.exists(dst):
            os.remove(dst)
    print(f'{n_txt} occurrences de texte remplacées')


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'export':
        export(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 5 and sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
