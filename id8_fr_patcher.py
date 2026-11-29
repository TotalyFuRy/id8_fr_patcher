#!/usr/bin/env python3
"""Patch de traduction française d'Initial D Arcade Stage 8 Infinity (version japonaise SBZZ).

Exécutable Windows / Linux (patch intégré) : lancé sans argument (double-clic), il ouvre une
fenêtre (choix du dossier, Installer / Vérifier / Restaurer). Avec des arguments, il fonctionne
en ligne de commande comme le script.

Utilisation en script (Python 3.8 ou plus récent, aucune dépendance) :

  python id8_fr_patcher.py "C:\\chemin\\vers\\Initial D 8"              installe la traduction
  python id8_fr_patcher.py "C:\\chemin\\vers\\Initial D 8" --restaurer  remet le japonais
  python id8_fr_patcher.py "C:\\chemin\\vers\\Initial D 8" --verifier   indique l'état

Le fichier id8_fr.id8patch doit être à côté de ce script (ou indiqué avec --patch).
Chaque fichier modifié est d'abord sauvegardé en <fichier>.orig (jamais écrasé ensuite).
Le patch ne s'applique qu'aux fichiers d'origine reconnus (empreinte SHA-256) : un fichier
inconnu est laissé tel quel et signalé.
"""
import argparse, hashlib, json, lzma, os, shutil, struct, sys, zipfile


def sha(chemin):
    h = hashlib.sha256()
    with open(chemin, 'rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def trouver_exes(jeu, f):
    """Tous les exécutables du jeu (InitialD8_GLW_RE_SBZZ*.exe, quel que soit le suffixe :
    _redumped_, _dumped_, aucun…) dont l'empreinte correspond à cette version : celle du
    fichier, de sa sauvegarde .orig, ou du résultat traduit."""
    noms = []
    for nom in sorted(os.listdir(jeu)):
        if not (nom.lower().startswith('initiald8_glw_re_sbzz') and nom.lower().endswith('.exe')):
            continue
        p = os.path.join(jeu, nom)
        if os.path.getsize(p) not in (f['taille_orig'], f['taille_fr']):
            continue
        if os.path.exists(p + '.orig') and os.path.getsize(p + '.orig') == f['taille_orig'] \
                and sha(p + '.orig') == f['sha_orig']:
            noms.append(nom)
        elif sha(p) in (f['sha_orig'], f['sha_fr']):
            noms.append(nom)
    return noms


def etat(p, f):
    if not os.path.exists(p):
        return 'absent'
    s = sha(p)
    if s == f['sha_fr']:
        return 'traduit'
    if s == f['sha_orig']:
        return 'original'
    if os.path.exists(p + '.orig') and sha(p + '.orig') == f['sha_orig']:
        return 'autre (original sauvegardé)'
    return 'inconnu'


# --- archives .xaf : lecture de la table et décompression des écrans d'origine -------------
ENTREE = 0xB0


def lzw_decode(data, taille=None):
    """LZW des archives .xaf : codes MSB d'abord, 9 à 12 bits, remise à zéro à 4096 entrées."""
    out = bytearray()
    pos = buf = nbits = 0
    largeur = 9
    dic = [bytes([i]) for i in range(256)]
    prec = None
    n = len(data)
    while True:
        while nbits < largeur:
            if pos >= n:
                return bytes(out[:taille] if taille else out)
            buf = (buf << 8) | data[pos]; pos += 1; nbits += 8
        nbits -= largeur
        code = (buf >> nbits) & ((1 << largeur) - 1)
        buf &= (1 << nbits) - 1
        s = dic[code] if code < len(dic) else prec + prec[:1]
        out += s
        if prec is not None and len(dic) < 4096:
            dic.append(prec + s[:1])
        prec = s
        if len(dic) == (1 << largeur) - 1:
            if largeur < 12:
                largeur += 1
            else:
                dic = [bytes([i]) for i in range(256)]
                largeur = 9
                prec = None


class Sources:
    """Source 0 = fichier original du joueur ; source k+1 (archives) = entrée k décompressée."""
    def __init__(self, chemin, archive):
        self.f = open(chemin, 'rb')
        self.table = None
        self.cache = (None, None)
        if archive:
            self.f.seek(0x0C)
            n = struct.unpack('<I', self.f.read(4))[0]
            self.f.seek(0x100)
            t = self.f.read(n * ENTREE)
            self.table = [struct.unpack_from('<IIII', t, i * ENTREE + 0x94) for i in range(n)]  # size, csize, u7, sector

    def lire(self, src, off, n):
        if src == 0:
            self.f.seek(off)
            return self.f.read(n)
        if self.cache[0] != src:
            taille, ctaille, _, secteur = self.table[src - 1]
            self.f.seek(secteur * 0x800)
            brut = self.f.read(ctaille)
            self.cache = (src, lzw_decode(brut[4:], taille) if brut[:2] == b'YS' else brut)
        return self.cache[1][off:off + n]

    def fermer(self):
        self.f.close()


def appliquer(z, p, f):
    src = p + '.orig' if os.path.exists(p + '.orig') else p
    if sha(src) != f['sha_orig']:
        return False
    if not os.path.exists(p + '.orig'):
        shutil.copy2(p, p + '.orig')
    ops = lzma.decompress(z.read(f['ops']))
    lit = lzma.LZMAFile(z.open(f['donnees']))
    sources = Sources(p + '.orig', f.get('archive'))
    tmp = p + '.tmp_fr'
    with open(tmp, 'wb') as out:
        i = 0
        while i < len(ops):
            if ops[i:i + 1] == b'C':
                s, off, n = struct.unpack_from('<IQQ', ops, i + 1); i += 21
                while n:                                   # copie par morceaux (gros fichiers)
                    k = min(n, 1 << 24)
                    out.write(sources.lire(s, off, k)); off += k; n -= k
            else:
                n = struct.unpack_from('<Q', ops, i + 1)[0]; i += 9
                out.write(lit.read(n))
    sources.fermer()
    if sha(tmp) != f['sha_fr']:
        os.remove(tmp)
        raise RuntimeError('résultat inattendu pour ' + p)
    os.replace(tmp, p)
    return True


def patch_par_defaut():
    """Patch intégré à l'exécutable (PyInstaller), sinon à côté du script / de l'exécutable."""
    for d in (getattr(sys, '_MEIPASS', None), os.path.dirname(os.path.abspath(sys.argv[0])),
              os.path.dirname(os.path.abspath(__file__))):
        if d and os.path.exists(os.path.join(d, 'id8_fr.id8patch')):
            return os.path.join(d, 'id8_fr.id8patch')
    return 'id8_fr.id8patch'


def dossier_par_defaut(demander=True):
    """Le dossier de l'exécutable (ou le dossier courant) s'il contient le jeu, sinon on le demande."""
    for d in (os.path.dirname(os.path.abspath(sys.argv[0])), os.getcwd()):
        if os.path.isdir(os.path.join(d, 'data')):
            return d
    if not demander:
        return ''
    return input('Dossier du jeu (celui qui contient data\\ et l\'exécutable) : ').strip().strip('"')


def executer(jeu, patch, mode='installer', log=print, progres=None):
    """mode : 'installer', 'verifier' ou 'restaurer'. log(texte) ; progres(fait, total).
    Renvoie (traduits, déjà à jour, ignorés, exécutables trouvés)."""
    if not os.path.isdir(os.path.join(jeu, 'data')):
        raise ValueError(f'« {jeu} » ne semble pas être le dossier du jeu (pas de sous-dossier data).')
    z = zipfile.ZipFile(patch)
    man = json.loads(z.read('manifest.json'))
    n_ok = n_deja = n_ko = exe_vus = 0
    taches = []
    for f in man['fichiers']:
        if f['exe']:
            # l'exécutable existe sous plusieurs noms et en deux dumps : chaque
            # InitialD8_GLW_RE_SBZZ*.exe reconnu est traduit ; une variante absente n'est pas une erreur
            for nom in trouver_exes(jeu, f):
                taches.append((nom, f)); exe_vus += 1
        else:
            taches.append((f['chemin'], f))
    for k, (rel, f) in enumerate(taches):
        if progres:
            progres(k, len(taches))
        p = os.path.join(jeu, *rel.split('/'))
        if mode == 'restaurer':
            if os.path.exists(p + '.orig'):
                shutil.copy2(p + '.orig', p)
                log(f'Restauré : {rel}')
            continue
        e = etat(p, f)
        if mode == 'verifier':
            log(f'{rel} : {e}')
            n_deja += e == 'traduit'
            continue
        if e == 'traduit':
            n_deja += 1
            continue
        if e == 'absent':
            log(f'  ? {rel} : absent'); n_ko += 1
            continue
        if appliquer(z, p, f):
            n_ok += 1
            log(f'Traduit : {rel}')
        else:
            n_ko += 1
            log(f'  ? {rel} : version inconnue, laissé tel quel')
    if progres:
        progres(len(taches), len(taches))
    if not exe_vus:
        log('  ? exécutable du jeu (version SBZZ attendue) introuvable : les messages système, '
            'titres et répliques resteront en japonais')
    if mode == 'installer':
        log(f'\n{n_ok} fichiers traduits, {n_deja} déjà à jour, {n_ko} ignorés.')
        if n_ko:
            log('Les fichiers ignorés ne correspondent pas à la version japonaise SBZZ attendue.')
    elif mode == 'verifier':
        log(f'\n{n_deja} / {len(taches)} fichiers traduits.')
    else:
        log('\nFichiers japonais d\'origine remis en place.')
    return n_ok, n_deja, n_ko, exe_vus


def main():
    ap = argparse.ArgumentParser(description="Traduction française d'Initial D 8 Infinity")
    ap.add_argument('jeu', nargs='?', help='dossier du jeu (celui qui contient data/ et l\'exécutable)')
    ap.add_argument('--patch', default=patch_par_defaut())
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--restaurer', action='store_true', help='remettre les fichiers japonais d\'origine')
    g.add_argument('--verifier', action='store_true', help='afficher l\'état sans rien modifier')
    a = ap.parse_args()
    a.jeu = a.jeu or dossier_par_defaut()
    print(f'Dossier du jeu : {a.jeu}')
    try:
        executer(a.jeu, a.patch, 'restaurer' if a.restaurer else 'verifier' if a.verifier else 'installer')
    except ValueError as e:
        sys.exit(str(e))


# --- interface graphique (double-clic, sans argument) ---------------------------------------

def interface():
    import queue, threading, tkinter as tk
    from tkinter import ttk, filedialog, scrolledtext

    fen = tk.Tk()
    fen.title("Initial D 8 Infinity — traduction française")
    fen.geometry('720x520')
    fen.minsize(560, 400)
    q = queue.Queue()

    cadre = ttk.Frame(fen, padding=12)
    cadre.pack(fill='both', expand=True)
    ttk.Label(cadre, text="Traduction française d'Initial D Arcade Stage 8 Infinity",
              font=('TkDefaultFont', 13, 'bold')).pack(anchor='w')
    ttk.Label(cadre, text="Version japonaise SBZZ. Les fichiers d'origine sont sauvegardés en .orig "
                          "et peuvent être remis à tout moment.", wraplength=680).pack(anchor='w', pady=(2, 10))

    ligne = ttk.Frame(cadre); ligne.pack(fill='x')
    ttk.Label(ligne, text='Dossier du jeu :').pack(side='left')
    dossier = tk.StringVar(value=dossier_par_defaut(demander=False))
    ttk.Entry(ligne, textvariable=dossier).pack(side='left', fill='x', expand=True, padx=6)

    def parcourir():
        d = filedialog.askdirectory(title='Dossier du jeu (celui qui contient data)', initialdir=dossier.get() or None)
        if d:
            dossier.set(d)
    ttk.Button(ligne, text='Parcourir…', command=parcourir).pack(side='left')

    boutons = ttk.Frame(cadre); boutons.pack(fill='x', pady=10)
    barre = ttk.Progressbar(cadre, mode='determinate'); barre.pack(fill='x')
    journal = scrolledtext.ScrolledText(cadre, height=16, state='disabled', wrap='word')
    journal.pack(fill='both', expand=True, pady=(8, 0))

    def ecrire(texte):
        journal.configure(state='normal'); journal.insert('end', texte + '\n'); journal.see('end')
        journal.configure(state='disabled')

    actions = []

    def lancer(mode):
        jeu = dossier.get().strip().strip('"')
        journal.configure(state='normal'); journal.delete('1.0', 'end'); journal.configure(state='disabled')
        for b in actions:
            b.configure(state='disabled')
        barre['value'] = 0

        def travail():
            try:
                executer(jeu, patch_par_defaut(), mode, log=lambda t: q.put(('log', t)),
                         progres=lambda a, b: q.put(('prog', (a, b))))
            except Exception as e:                       # message clair plutôt qu'une trace
                q.put(('log', f'Erreur : {e}'))
            q.put(('fin', None))
        threading.Thread(target=travail, daemon=True).start()

    for texte, mode in (('Installer la traduction', 'installer'), ('Vérifier', 'verifier'),
                        ('Restaurer le japonais', 'restaurer')):
        b = ttk.Button(boutons, text=texte, command=lambda m=mode: lancer(m))
        b.pack(side='left', padx=(0, 8))
        actions.append(b)

    def relever():
        try:
            while True:
                genre, val = q.get_nowait()
                if genre == 'log':
                    ecrire(val)
                elif genre == 'prog':
                    barre['maximum'] = max(1, val[1]); barre['value'] = val[0]
                else:
                    for b in actions:
                        b.configure(state='normal')
        except queue.Empty:
            pass
        fen.after(100, relever)
    relever()
    if not dossier.get():
        ecrire('Choisissez le dossier du jeu (celui qui contient data et InitialD8_GLW_RE_SBZZ…exe).')
    fen.mainloop()


def interface_possible():
    if os.name != 'nt' and not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        return False
    try:
        import tkinter  # noqa: F401
        return True
    except ImportError:
        return False


if __name__ == '__main__':
    if len(sys.argv) == 1 and interface_possible():
        interface()
    else:
        try:
            main()
        finally:
            # exécutable console lancé par double-clic sous Windows : garder la fenêtre ouverte
            if getattr(sys, 'frozen', False) and os.name == 'nt' and len(sys.argv) == 1 \
                    and sys.stdin and sys.stdin.isatty():
                try:
                    input('\nAppuyez sur Entrée pour fermer.')
                except EOFError:
                    pass
