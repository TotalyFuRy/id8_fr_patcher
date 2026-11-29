# Initial D Arcade Stage 8 Infinity — traduction française

Patch de traduction française (non officiel) de la version japonaise d'**Initial D Arcade Stage 8 Infinity** (SBZZ), telle qu'on la lance avec TeknoParrot.

Le patch **ne contient aucune donnée du jeu**. Il ne contient que :
- des instructions pour reconstruire les fichiers à partir de **vos** fichiers d'origine ;
- les éléments nouveaux : textes traduits, images retouchées, bulles de dialogue redessinées.

Il faut donc posséder le jeu.

## Téléchargement (dernière version)

| Système | Lien direct |
|---|---|
| **Windows** | [id8_fr_patcher.exe](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr_patcher.exe) |
| **Linux** | [id8_fr_patcher-linux](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr_patcher-linux) |
| Python (tous systèmes) | [id8_fr_patcher.py](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr_patcher.py) + [id8_fr.id8patch](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr.id8patch) |

Ces liens pointent toujours vers la dernière version. Version actuelle : **v0.9**. Les anciennes versions et les notes de version sont sur la [page des Releases](https://github.com/TotalyFuRy/id8_fr_patcher/releases).

## Installation

### Le plus simple : l'exécutable (Windows ou Linux)

1. Téléchargez (liens directs ci-dessus) :
   - `id8_fr_patcher.exe` (Windows), ou
   - `id8_fr_patcher-linux` (Linux).

   Le patch est intégré : rien d'autre à installer.
2. Copiez-le dans le dossier du jeu, celui qui contient `data\` et l'exécutable du jeu.
3. Lancez-le :
   - sous Windows, double-clic ;
   - sous Linux, `chmod +x id8_fr_patcher-linux && ./id8_fr_patcher-linux`.
4. Une fenêtre s'ouvre :
   - le dossier du jeu est pré-rempli si le patcher est posé dedans, sinon choisissez-le avec **Parcourir…** ;
   - cliquez sur **Installer la traduction** ; la barre de progression et le journal indiquent chaque fichier traduit ;
   - **Vérifier** affiche l'état de chaque fichier, sans rien modifier ;
   - **Restaurer le japonais** remet les fichiers d'origine.

Sous Linux sans affichage graphique, ou avec des arguments, le patcher fonctionne en ligne de commande.

Windows peut afficher un avertissement SmartScreen (« Windows a protégé votre ordinateur »), car l'exécutable n'est pas signé. Cliquez sur *Informations complémentaires* puis *Exécuter quand même*. Si vous préférez, utilisez la version Python ci-dessous : son code est lisible.

Vous pouvez aussi le lancer d'ailleurs, en indiquant le dossier du jeu :

```
id8_fr_patcher.exe "C:\chemin\vers\Initial D 8"
```

### Avec Python

1. Installez [Python 3](https://www.python.org/downloads/) (3.8 ou plus récent). Aucune autre dépendance.
2. Téléchargez [id8_fr_patcher.py](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr_patcher.py) et [id8_fr.id8patch](https://github.com/TotalyFuRy/id8_fr_patcher/releases/latest/download/id8_fr.id8patch), et placez-les dans le même dossier.
3. Lancez :

   ```
   python id8_fr_patcher.py "C:\chemin\vers\Initial D 8"
   ```

### En ligne de commande

Avec la version Python, ou l'exécutable Linux :

| Commande | Effet |
|---|---|
| `… "<dossier>" --verifier` | affiche l'état de chaque fichier, sans rien modifier |
| `… "<dossier>" --restaurer` | remet les fichiers japonais d'origine |

**Sécurité :**
- Chaque fichier modifié est d'abord sauvegardé en `<fichier>.orig`, et cette sauvegarde n'est jamais écrasée.
- Le patch ne s'applique qu'aux fichiers d'origine reconnus (empreinte SHA-256). Un fichier d'une autre version est laissé tel quel et signalé.
- L'exécutable est reconnu par son contenu, quel que soit son nom. Tous les `InitialD8_GLW_RE_SBZZ*.exe` du dossier (`InitialD8_GLW_RE_SBZZ.exe`, `…_dumped_.exe`, `…_redumped_.exe`) qui correspondent à l'une des deux versions connues sont traduits.

**Fichiers modifiés :**
- l'exécutable (ou les exécutables) ;
- `data/ACROBATA.xaf`, `data/ACROBATA_PATCH.xaf` ;
- `data/DEMO/balloon.efo` et les bulles `data/DEMO/*/SCENE_*.bln` ;
- `data/CAR/info_csv/utf8_jp_*_car_tuning_info.txt` ;
- `data/GAME/utf8_MISSION_DATA.ini`.

## Ce qui est traduit

### Interface et menus
- Tous les textes d'interface des écrans (≈ 490 textes uniques) : menus, popups, messages, permis, inscription, événements, classements, Factory, garage, résultats…
- **Titres d'écran** (47) redessinés dans le style d'origine : MODE, PARCOURS, GARAGE, RÉSULTATS, CHOIX DU TITRE, JAUGE MY CHARA, etc.
- **Écran MODE** :
  - gros boutons (EN SOLO, EN ÉQUIPE, EN DUEL…) et boutons de mode (Légende des routes, Time Attack, Duel national, Événements…) ;
  - étiquettes, en-têtes, statut du joueur ;
  - aides de commandes (Choix, Valider, Retour…) et grille de maîtrise des cols.
- **Menu Initial D Factory** : MENU FACTORY, PERMIS PROVISOIRE, GARAGE & BOUTIQUE, RECHARGE D COIN, MY SLOT, DONNÉES DE JEU, CONFIG, ACCÈS D.NET, VERS LES MODES.
- **Écran d'attente** : boutons CLASSEMENT / FACTORY.
- **Fin d'étape** : boutons FIN, MODES, DUEL SUIVANT, ÉTAPES, REVANCHE, RÉESSAYER, EXPÉDITION, REJOUER et leurs descriptions.
- **Bandeaux d'avertissement** : « Disponible en ligne ! », « Terminé », « Conditions non remplies »…

### Permis et avatar
- Création du permis : publicité, boutons CRÉER / PASSER, panneau d'aide (« Flèches pour choisir, START pour valider »).
- Choix de l'avatar (HOMME / FEMME).
- **Clavier de saisie du nom** : prononciation (romaji) sur chaque touche de kana, et touches de mode lisibles (hira / kata / ABC / FIN). La page « ABC » permet d'écrire en lettres latines.
- Cartes des pilotes du choix de voiture (noms en romaji, « Sa voiture »).

### Mode histoire (Légende des routes)
- **Toutes les bulles de dialogue** des scènes (488), redessinées en police style manga (Komika).
- Noms des 16 chapitres (AKINA SPEEDSTARS, MYOGI NIGHTKIDS, EMPEROR, TEAM SPIRAL, TOFU FUJIWARA…), posés sur la calligraphie d'origine.
- **Commentaires des rivaux après la course** : 258 commentaires, victoire et défaite.
- Entraînement technique (ドラテク) : objectifs et conditions, notes SUPER PRO / PRO / AMATEUR, défis affichés en course (RIGOLE !!, RACCOURCI !!…).

### En course
- Bandeau de présentation : col, sens, météo, moment.
- Bandeaux de mode, dans la couleur de chaque mode.
- Temps restant, temps total, temps section / tour, écart avec le rival / le fantôme, scores, records.
- Bandeau du joueur : préfecture, borne.
- Tableau des points pilote.
- Répliques des adversaires en duel (424 répliques).

### Profil du joueur
- **Titres de pilote** (1 031) et messages d'obtention.
- Phrases de style (« Cherche des équipiers ! »…).
- Écran « mission réussie » et missions Projet D.

### Garage
- Atelier de tuning : catégories (PUISSANCE, SUSPENSIONS, CARROSSERIE, ÉLECTRICITÉ), noms et descriptions des 64 préparations pour toutes les voitures.

## Limites connues

- **Pas d'accents dans certains textes** : les textes stockés dans l'exécutable en Shift-JIS (titres, répliques, commentaires, statut…) n'ont pas de lettres accentuées. Ils sont écrits sans accents.
- **Pas encore traduit** :
  - noms des pièces et kits aéro de la boutique, couleurs de carrosserie ;
  - noms des rivaux (`RIVAL_DATA.ini`) et noms d'événements ;
  - certains objets My Chara ;
  - monologues ;
  - quelques textures isolées (nom du col sur le compteur…).
- **La démo d'attraction** (attract mode) est volontairement laissée en japonais.
- Sur PC, le jeu cale sa vitesse sur la fréquence de l'écran : jouez en **60 Hz**, sinon tout va trop vite.

## Dépannage

**Les menus sont en français, mais les messages système, les titres ou les répliques restent en japonais.**
C'est l'exécutable du jeu qui n'est pas traduit, en général parce que TeknoParrot lance la **sauvegarde** `….exe.orig`, qui est l'exécutable japonais d'origine. Dans TeknoParrot, vérifiez le chemin du jeu (*Game Settings* → *Game Executable*) : il doit pointer vers `InitialD8_GLW_RE_SBZZ…exe`, sans `.orig` à la fin. Lancez ensuite **Vérifier** dans le patcher : l'exécutable doit apparaître comme « traduit ».

**Un fichier est signalé « version inconnue ».**
Il ne correspond pas à la version japonaise SBZZ attendue : autre version du jeu, ou fichier déjà modifié par un autre patch. Il est laissé tel quel.

**Le jeu va beaucoup trop vite.**
Le jeu cale sa vitesse sur la fréquence de l'écran : passez l'écran en 60 Hz.

## Signaler un problème

Ouvrez une [*issue*](https://github.com/TotalyFuRy/id8_fr_patcher/issues) avec une capture d'écran du texte non traduit ou mal placé.

## Proposer une correction de traduction

Une faute, une tournure maladroite, un texte qui dépasse ? Vous pouvez proposer la correction directement, sans savoir programmer.

### 1. Trouver le texte

Toutes les traductions sont dans `src/`. Le plus simple est de chercher le texte français actuel, tel qu'il apparaît en jeu :
- sur GitHub, avec la recherche du dépôt (touche `/` puis `repo:TotalyFuRy/id8_fr_patcher "texte"`) ;
- ou en local : `git grep -n "Défi du Kanto"`.

Les textes des fichiers de l'exécutable n'ont pas d'accents (voir les règles plus bas). Cherchez donc sans accents si besoin, par exemple « Defi du Kanto ».

### 2. Modifier le bon fichier

| Ce que vous voyez en jeu | Fichier | Format |
|---|---|---|
| Textes des menus et écrans | `src/ui_fr.json` | `"ja"` original, `"fr"` traduction (`""` = garder l'original) |
| Messages et popups système | `src/exe_fr.json` | `"ja"` / `"fr"` |
| Bulles du mode histoire | `src/bulles_fr.json` | `\|` = retour à la ligne ; garder les marques `{!}`, `{…}` |
| Titres de pilote | `src/titres_fr.tsv` | `numéro<TAB>texte` (le japonais est dans `titres_sjis.json`) |
| Répliques en duel | `src/appels_fr.tsv` | `id<TAB>ligne 1<TAB>ligne 2` |
| Commentaires des rivaux après la course | `src/commentaires_fr.tsv` | `numéro<TAB>ligne 1<TAB>ligne 2…` |
| Statut, défis, préfectures… | `src/tools/exe_sjis.py` (`TEXTES`, `PREFECTURES`) | `offset: ('japonais', 'français')` |
| Préparations du garage | `src/csv_fr.json` | `"japonais": "français"` ; `$n` = retour à la ligne |
| Missions | `src/ini_fr.json` | `textes` et `regles` |
| Textes dessinés dans les images | `src/tools/tex_titres.py`, `src/tools/tex_etiquettes.py` | chaînes en clair dans le code (`TITRES`, `SURCOUCHES`, `EPISODES`, `HUD_MODES`…) |

**Règles à respecter :**
- **Place limitée.** Le texte doit tenir dans la place du japonais, surtout pour les fichiers de l'exécutable (titres, répliques, commentaires, `exe_sjis.py`). Un texte trop long n'est pas appliqué : le japonais reste. Le script de génération le signale.
- **Pas d'accents dans les textes de l'exécutable.** Titres, répliques, commentaires et `exe_sjis.py` sont en Shift-JIS, qui n'a pas de lettres accentuées. Les accents y sont retirés automatiquement. Partout ailleurs, les accents s'affichent.
- **Codes à conserver.** Gardez `%s`, `%d`, `$n` et `{…}` dans le même ordre.
- **Même nombre de lignes.** Dans les `.tsv`, gardez le même nombre de lignes, séparées par des tabulations, que la version actuelle.
- **Pas de virgule ni de point-virgule** dans `csv_fr.json` : ce sont des séparateurs pour le jeu.
- **Glossaire.** Cols en romaji (Akina, Usui, Myogi, Lac Akina…). Noms de modes et de services gardés : Time Attack, Tag Battle, My Chara, D Coin, Initial D.NET… Le ton est arcade : vouvoiement pour les messages du système, tutoiement entre pilotes.

### 3. Tester (facultatif, il faut le jeu)

```
python src/generer.py "<dossier du jeu>"
python id8_fr_patcher.py "<copie du dossier du jeu>" --patch src/id8_fr.id8patch
```

Le premier script reconstruit le patch avec vos modifications. Le second l'applique ; préférez une copie du jeu. Pour les textes dessinés dans les images, il faut aussi les polices (voir « Sources et outils »).

### 4. Proposer la modification (pull request)

**Directement sur GitHub** (le plus simple, pour un ou deux textes) :
1. Ouvrez le fichier sur GitHub, puis cliquez sur le crayon (*Edit this file*). GitHub crée automatiquement votre copie (*fork*).
2. Faites la correction.
3. Cliquez sur *Commit changes…*, puis *Propose changes*.
4. Cliquez sur *Create pull request*.

**En local :**
```
gh repo fork TotalyFuRy/id8_fr_patcher --clone
cd id8_fr_patcher
git switch -c correction-titres
# … modifications …
git commit -am "Titres : correction de « Defi du Kanto »"
git push -u origin correction-titres
gh pr create --fill
```

Dans la description de la pull request, indiquez l'écran concerné. Si possible, joignez une capture avant / après. Une modification par sujet facilite la relecture.

## Sources et outils

Le dossier `src/` contient le code des outils de traduction : lecture et écriture des formats du jeu, textures, exécutable, bulles, fabrication du patch. Il ne contient aucune donnée du jeu.

Pour travailler dessus, ré-extrayez les écrans depuis **votre** copie du jeu (Python 3 et Pillow : `pip install pillow`) :

```
python src/extraire.py "<dossier du jeu>"          # écrans d'interface -> src/extracted/
python src/extraire.py "<dossier du jeu>" --png    # + toutes les textures en PNG -> src/textures/
```

- L'extraction lit les archives d'origine : les sauvegardes `.orig` si le jeu est déjà patché.
- Elle vérifie qu'il s'agit bien de la version SBZZ.
- Les dossiers extraits sont exclus du dépôt (`.gitignore`) et ne doivent pas être publiés.

### Régénérer la traduction et le patch

Les fichiers de traduction sont dans `src/` :

| Fichier | Contenu |
|---|---|
| `ui_fr.json` | textes des écrans |
| `exe_fr.json` | textes UTF-16 de l'exécutable |
| `titres_*` | titres de pilote |
| `appels_*` | répliques de duel |
| `commentaires_*` | commentaires des rivaux |
| `bulles_fr.json` | bulles du mode histoire |
| `csv_fr.json` | tuning |
| `ini_fr.json` | missions |

Les textures traduites sont décrites dans `tools/tex_titres.py` et `tools/tex_etiquettes.py`.

Après une modification :

```
python src/generer.py "<dossier du jeu>"
```

Ce script :
1. extrait les archives si besoin ;
2. redessine les textures (`src/tex_fr/`) ;
3. reconstruit les archives, l'exécutable, les bulles, les fichiers des voitures et les missions (`src/build/`) ;
4. fabrique `src/id8_fr.id8patch`.

Il ne fait que **lire** le dossier du jeu. Pour l'essayer, appliquez ensuite le patch avec `id8_fr_patcher.py`.

### Outils

Exemples d'outils (à lancer depuis `src/`) :

| Outil | Rôle |
|---|---|
| `tools/tex_extraire.py liste <motif>` | chercher une texture par son nom (taille, format, écrans où elle apparaît) |
| `tools/tex_extraire.py png <nom> <sortie.png>` | exporter une texture |
| `tools/xaf.py <archive.xaf> files` | lister le contenu d'une archive |
| `tools/faire_patch.py <jeu> <build> <sortie.id8patch>` | fabriquer le patch (différences seulement, sans contenu du jeu) |

Polices utilisées pour les textures (non fournies) : Komika dans `src/fonts/`, Montserrat dans `src/fonts/` ou installée sur le système.
- [Komika Axis et Komika Text](https://www.dafont.com/komika-axis.font) ;
- [Montserrat](https://fonts.google.com/specimen/Montserrat).

## Publier une version (mainteneurs)

1. Régénérez le patch : `python src/generer.py "<dossier du jeu>"` (produit `src/id8_fr.id8patch`).
2. Mettez à jour la liste « Ce qui est traduit » ci-dessus et la version en haut de ce fichier, puis poussez.
3. Créez la Release **en y joignant `id8_fr.id8patch` avant de la publier**. Ne la marquez pas comme pré-version : les liens « dernière version » du README ignorent les pré-versions. Par exemple, avec `gh` :

   ```
   gh release create v1.0 src/id8_fr.id8patch id8_fr_patcher.py --title "Traduction FR v1.0" --notes "…"
   ```

À la publication, le workflow `.github/workflows/executables.yml` construit `id8_fr_patcher.exe` (Windows) et `id8_fr_patcher-linux` (Ubuntu 22.04, compatible avec la plupart des distributions), patch intégré. Il teste ensuite chaque exécutable et les ajoute à la Release.

Si la Release a été publiée sans le patch, le workflow échoue (« no assets to download »). Joignez alors le fichier, puis relancez :

```
gh release upload v1.0 src/id8_fr.id8patch
gh workflow run executables.yml -f tag=v1.0
```

ou, dans l'onglet *Actions* : *Exécutables* → *Run workflow*, avec le tag.

---

Traduction non officielle réalisée par des fans, sans lien avec SEGA. Initial D © Shuichi Shigeno / Kodansha. Initial D Arcade Stage © SEGA.
