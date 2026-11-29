#!/usr/bin/env python3
"""Textes Shift-JIS de l'exécutable (HUD : statut du joueur, libellés…), traduits SUR
PLACE (même offset, dans la place du japonais + les zéros qui suivent, jusqu'à la chaîne
suivante). Le Shift-JIS n'a pas de lettres accentuées : le français est écrit sans
accents (retirés automatiquement).

  exe_sjis.py appliquer <exe à modifier (build/…exe)>

À lancer APRÈS exe_text.py build (qui repart du .orig).
"""
import sys, unicodedata

# offset fichier -> (japonais attendu, français)
TEXTES = {
    # statut du joueur, en haut à gauche de l'écran MODE / menus (phrases de style 走り屋美学)
    0xb693bc: ('勝ち方に美学は必要ないぜ', 'Gagner, pas besoin de style'),
    0xb693d8: ('技術は自分で作るもの！', 'Le talent se construit!'),
    0xb693f0: ('寝ても覚めても峠攻め！', 'Les cols jour et nuit !'),
    0xb69408: ('絶好調！ノリノリだぜ！', 'Au top de ma forme !'),
    0xb69420: ('ここんとこスランプ気味‥', 'Petite baisse de forme...'),
    0xb6943c: ('帰宅前のひとっ走り♪', 'Un run avant de rentrer'),
    0xb69454: ('走り屋仲間勧誘大歓迎！', 'Recrues bienvenues !'),
    0xb6946c: ('走り屋仲間絶賛募集中！', 'Cherche des equipiers !'),
    0xb69484: ('Dミッション協力求む！', 'Aide pour missions D !'),
    0xb6949c: ('店内真剣勝負しようぜ！', 'Un duel en salle ?'),
    0xb694b4: ('全国タッグ楽しもうぜ！', 'Tag national a fond !'),
    0xb694cc: ('関東最速を目指そうぜ！', 'Vers le top du Kanto !'),
    0xb694e4: ('走り屋イベント奮闘中！', 'En plein evenement !'),
    0xb694fc: ('全国の走り屋に挑戦中！', 'Defie tout le pays !'),
    0xb69514: ('タイムアタック特訓中！', 'Time Attack a fond !'),
    0xb6952c: ('公道最速伝説進行中！', 'Legende des routes !'),
    0xb69544: ('走り屋美学未設定', 'Style non defini'),
    0xbf254c: ('走り屋クラス', 'Classe'),
    # défis ドラテク特訓 (bandeau sous « ENTRAÎNEMENT TECHNIQUE ») : objectif puis condition
    0xb9c008: ('ライバルをぶっちぎれ', 'Seme ton rival'),
    0xb9c020: ('ライバルに離されるな', 'Reste colle au rival'),
    0xb9c038: ('ライバルに抜かれるな', 'Ne te fais pas doubler'),
    0xb9c050: ('壁にぶつけるな', 'Evite les murs'),
    0xb9c060: ('コップの水をこぼすな', "Ne renverse pas l'eau"),
    0xb9c078: ('池谷を失神させろ', 'Fais palir Iketani'),
    0xb9c08c: ('ステアリングを切りすぎるな', 'Ne braque pas trop'),
    0xb9c0a8: ('ノーブレーキ走法で行け', 'Roule sans freiner'),
    0xb9c0c0: ('指定されたタイムをクリアしろ', 'Bats le temps impose'),
    0xb9c0e0: ('ライバルに勝利しろ', 'Bats ton rival'),
    0xb9c0f4: ('ミゾ落としを決めろ', 'Fais une rigole'),
    0xb9c108: ('シミュレーション③で行け', 'Applique la simulation 3'),
    0xb9c124: ('インベタのさらにインを決めろ', "Passe a l'interieur max"),
    0xb9c144: ('ショートカットを決めろ', 'Prends un raccourci'),
    0xb9c15c: ('ブラインドアタックを決めろ', 'Fais une attaque aveugle'),
    0xb9c178: ('インホイールリフトを決めろ', 'Leve une roue'),
    0xb9c194: ('なつきを熱中させろ', 'Epate Natsuki'),
    0xb9c1a8: ('美佳を感嘆させろ', 'Emerveille Mika'),
    0xb9c1c8: ('ゴール時%dｍ差をつけ勝つ', "Gagne avec %dm d'avance"),
    0xb9c1e4: ('レース中%dｍ離されず勝つ', 'Gagne a moins de %dm'),
    0xb9c200: ('%d回抜かれずに勝つ', 'Max %d depassements'),
    0xb9c214: ('壁ヒットを%d回に抑える', 'Max %d chocs au mur'),
    0xb9c22c: ('%d割の水を残す', 'Garde %d/10 eau'),
    0xb9c23c: ('%d回失神させる', 'K.O. %d fois'),
    0xb9c24c: ('%d個ゲージを残す', 'Garde %d jauges'),
    0xb9c260: ('ブレーキを%d回に抑える', 'Max %d freinages'),
    0xb9c278: ('%d\'%02d"%03dでゴールする', 'Finis en %d\'%02d"%03d'),
    0xb9c294: ('%d回勝利する', 'Gagne %d fois'),
    0xb9c2a4: ('%d回ミゾ落としする', '%d rigoles'),
    0xb9c2b8: ('%dセクションまで抜かない', "Pas double jusqu'a S%d"),
    0xb9c2d4: ('%d回ジャンプする', 'Saute %d fois'),
    0xb9c2e8: ('%d回ショートカットする', '%d raccourcis'),
    0xb9c300: ('%d回ブラインドアタックする', '%d attaques aveugles'),
    0xb9c31c: ('%d回インホイールリフトする', 'Leve une roue %d fois'),
    0xb9c338: ('%d回熱中させる', 'Epate %d fois'),
    0xb9c348: ('%d回感嘆させる', 'Emerveille %d x'),
    0xb9c358: ('一度も抜かれずに勝つ', 'Gagne sans etre double'),
    # bandeau du joueur en course : nom de la borne
    0xb7d570: ('オフライン店舗', 'Hors ligne'),
    0xb7d580: ('オフライン店舗', 'Hors ligne'),
    0xbf7618: ('オフライン店舗', 'Hors ligne'),
    0xb7d590: ('所在地不明', 'Inconnu'),
    0xb7d59c: ('ダミー店舗', 'Borne test'),
    # boutons « créer / renouveler le permis » : « コイン3枚が / 必要です » (nombre + mot, 2 lignes)
    0xb31c34: ('コイン%d枚が', '%d pieces'),
    0xb31c44: ('必要です', 'requises'),
    0xb3a7a4: ('コイン%u枚が', '%u pieces'),
    0xb3a798: ('必要です', 'requises'),
    0xb3b5a0: ('コイン%u枚が', '%u pieces'),
    0xb3b5b0: ('必要です', 'requises'),
    0xb2efec: ('枚が', 'pieces'),
    0xb2f000: ('必要です', 'requises'),
}


import json, os, re
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def titres():
    """Titres de pilote (称号) + messages d'accomplissement : titres_sjis.json (offset,
    japonais) + titres_fr.tsv (index<TAB>français). Les codes %s/%d gardent leur ordre."""
    E = json.load(open(os.path.join(RACINE, 'titres_sjis.json'), encoding='utf-8'))
    out = {}
    for ligne in open(os.path.join(RACINE, 'titres_fr.tsv'), encoding='utf-8'):
        if not ligne.strip():
            continue
        i, fr = ligne.rstrip('\n').split('\t')
        e = E[int(i)]
        code = lambda t: re.findall(r'%[a-z]', t)
        assert code(e['ja']) == code(fr), f'titre {i} : codes {code(e["ja"])} ≠ {code(fr)}'
        out[int(e['off'], 16) if isinstance(e['off'], str) else e['off']] = (e['ja'], fr)
    return out


def appels():
    """Répliques de duel (BattleAppeal, 1 ou 2 lignes par réplique) : appels_sjis.json
    (id, lignes[off, ja, place]) + appels_fr.tsv (id<TAB>ligne1[<TAB>ligne2])."""
    E = {e['id']: e for e in json.load(open(os.path.join(RACINE, 'appels_sjis.json'), encoding='utf-8'))}
    out = {}
    for ligne in open(os.path.join(RACINE, 'appels_fr.tsv'), encoding='utf-8'):
        if not ligne.strip():
            continue
        id_, *fr = ligne.rstrip('\n').split('\t')
        lig = E[id_]['lignes']
        assert len(fr) == len(lig), f'{id_} : {len(fr)} lignes pour {len(lig)}'
        for l, f in zip(lig, fr):
            out[l['off']] = (l['ja'], f)
    return out


def recouper(lignes, places, nom=''):
    """Garde le découpage s'il tient ; sinon répartit les mots sur les lignes (chaque ligne
    remplie jusqu'à sa place, ponctuation collée au mot précédent) ; en dernier recours
    resserre la ponctuation (« ... » -> « .. », pas d'espace avant ! ?)."""
    import re as _re
    L = lambda t: len(sans_accents(t).encode('cp932'))
    if all(L(t) <= p for t, p in zip(lignes, places)):
        return lignes

    def repartir(lignes_src):
        # mots + marque « fin de ligne d'origine » ; ponctuation collée au mot précédent
        mots, fin = [], []
        for t in lignes_src:
            if mots and t[:1].isupper() and not _re.search(r'[.!?,:]$', mots[-1]):
                mots[-1] += '.'                 # deux phrases risquent d'être collées
            for m in t.split():
                if mots and _re.fullmatch(r'[!?.:]+', m):
                    mots[-1] += ' ' + m
                else:
                    mots.append(m); fin.append(False)
            if fin:
                fin[-1] = True
        n, k = len(mots), len(places)
        def cout_coupe(j):                  # coupe après le mot j-1
            if fin[j - 1]:
                return 0
            return 2 if _re.search(r'[.!?,:]$', mots[j - 1]) else 4
        from functools import lru_cache
        @lru_cache(None)
        def best(i, l):                     # placer mots[i:] sur les lignes l.. ; (coût, coupes)
            if l == k - 1:
                t = ' '.join(mots[i:])
                if L(t) > places[l]:
                    return (1e9, ())
                return (sum(3 for x in range(i, n - 1) if fin[x]) + (5 if i >= n else 0), ())
            res = (1e9, ())
            for j in range(i, n + 1):
                t = ' '.join(mots[i:j])
                if L(t) > places[l]:
                    break
                c = sum(3 for x in range(i, j - 1) if fin[x])
                c += (cout_coupe(j) if 0 < j < n else 0) + (5 if j == i else 0)
                r = best(j, l + 1)
                if c + r[0] < res[0]:
                    res = (c + r[0], (j,) + r[1])
            return res
        c, coupes = best(0, 0)
        if c >= 1e9:
            return None
        bornes = (0,) + coupes + (n,)
        return [' '.join(mots[bornes[x]:bornes[x + 1]]) for x in range(k)]

    res = repartir(lignes)
    if res is None:
        res = repartir([_re.sub(r' ([!?]+)', r'\1', t.replace('...', '..')) for t in lignes])
    if res is None:
        print(f'  commentaire {nom} : ne tient pas')
        return lignes
    return res


def commentaires():
    """Commentaires des rivaux après la course (258 blocs `XXX00_1W/1L0010` de 1-4 lignes) :
    commentaires_sjis.json (liste ; id, lignes[off, ja, place]) + commentaires_fr.tsv
    (index<TAB>ligne1<TAB>ligne2…, même nombre de lignes ; index car certains id sont en double)."""
    E = json.load(open(os.path.join(RACINE, 'commentaires_sjis.json'), encoding='utf-8'))
    out = {}
    for ligne in open(os.path.join(RACINE, 'commentaires_fr.tsv'), encoding='utf-8'):
        if not ligne.strip():
            continue
        i, *fr = ligne.rstrip('\n').split('\t')
        lig = E[int(i)]['lignes']
        assert len(fr) == len(lig), f'commentaire {i} : {len(fr)} lignes pour {len(lig)}'
        fr = recouper(fr, [l['place'] for l in lig], i)
        for l, f in zip(lig, fr):
            out[l['off']] = (l['ja'], f)
    return out


# Table des préfectures / régions / pays (bandeau du joueur en course : « Gunma »)
PREFECTURES_ZONE = (0xbf0060, 0xbf0610)
PREFECTURES = {
    '北関東': 'N-Kanto', '南関東': 'S-Kanto', '北陸・甲信越': 'Hokuriku-Koshin', '東海': 'Tokai', '近畿': 'Kinki',
    '中国・四国': 'Chu-Shikoku', '九州・沖縄': 'Kyushu', '北海道・東北': 'Hokkaido-Tohoku',
    '中国': 'Chine', '香港': 'H.Kong', '韓国': 'Coree', '台湾': 'Taiwan', 'タイ': 'Thail.', 'その他': 'Autre',
    'アメリカ': 'USA', '＊＊＊': '***',
    '北海道': 'Hokkai.', '青森県': 'Aomori', '岩手県': 'Iwate', '宮城県': 'Miyagi', '福島県': 'Fukush.',
    '山形県': 'Yamaga.', '秋田県': 'Akita', '茨城県': 'Ibaraki', '栃木県': 'Tochigi', '群馬県': 'Gunma',
    '千葉県': 'Chiba', '埼玉県': 'Saitama', '東京都': 'Tokyo', '神奈川県': 'Kanagawa', '山梨県': 'Yamana.',
    '新潟県': 'Niigata', '長野県': 'Nagano', '富山県': 'Toyama', '石川県': 'Ishika.', '愛知県': 'Aichi',
    '静岡県': 'Shizuo.', '岐阜県': 'Gifu', '三重県': 'Mie', '福井県': 'Fukui', '大阪府': 'Osaka', '京都府': 'Kyoto',
    '奈良県': 'Nara', '滋賀県': 'Shiga', '和歌山県': 'Wakayama', '兵庫県': 'Hyogo', '広島県': 'Hirosh.',
    '鳥取県': 'Tottori', '島根県': 'Shimane', '岡山県': 'Okayama', '山口県': 'Yamagu.', '徳島県': 'Tokush.',
    '香川県': 'Kagawa', '愛媛県': 'Ehime', '高知県': 'Kochi', '福岡県': 'Fukuoka', '佐賀県': 'Saga',
    '長崎県': 'Nagasa.', '熊本県': 'Kumamo.', '大分県': 'Oita', '宮崎県': 'Miyaza.', '鹿児島県': 'Kagoshima',
    '沖縄県': 'Okinawa',
}


def prefectures(exe_bytes):
    import re as _re
    a, z = PREFECTURES_ZONE
    out = {}
    for m in _re.finditer(rb'[^\x00]+', exe_bytes[a:z]):
        try:
            t = m.group().decode('cp932')
        except UnicodeDecodeError:
            continue
        if t in PREFECTURES:
            out[a + m.start()] = (t, PREFECTURES[t])
    return out


def sans_accents(t):
    t = t.replace('œ', 'oe').replace('Œ', 'Oe')
    return ''.join(unicodedata.normalize('NFD', c)[0] if 'À' <= c <= 'ɏ' else c for c in t)


def appliquer(exe):
    b = bytearray(open(exe, 'rb').read())
    tous = {**TEXTES, **titres(), **appels(), **commentaires(), **prefectures(bytes(b))}
    for off, (ja, fr) in tous.items():
        ja_b = ja.encode('cp932')
        assert b[off:off + len(ja_b)] == ja_b, f'{hex(off)} : japonais inattendu'
        fin = off + len(ja_b)
        while b[fin] == 0 and fin < len(b) - 1:
            fin += 1
        place = fin - off - 1                      # garder au moins un NUL
        fr_b = sans_accents(fr).encode('cp932')
        if len(fr_b) > place:
            print(f'  {hex(off)} TROP LONG ({len(fr_b)} > {place}) : {fr!r} — gardé en japonais')
            continue
        b[off:fin] = fr_b + bytes(fin - off - len(fr_b))
    open(exe, 'wb').write(b)
    print(f'{len(tous)} textes Shift-JIS appliqués dans {exe}')


if __name__ == '__main__':
    if sys.argv[1] == 'appliquer':
        appliquer(sys.argv[2])
