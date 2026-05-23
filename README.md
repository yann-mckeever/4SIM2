# Détection de Mines par Ondes Élastiques — SIM202

Projet de simulation numérique par éléments finis P1 pour détecter des mines enterrées via la propagation d’ondes élastiques.

Le flux de travail pris en charge par le `Makefile` est :

1. conversion d’un maillage `.msh` en `.amdba`
2. simulation C++ (assemblage + propagation) vers fichiers `.csv`
3. post-traitement Python à partir des `.csv`



## Arborescence

```text
sim2_detection_mines/
├── Makefile
├── main.cpp
├── matrice_element_fini.cpp
├── MatriceProfil.cpp
├── MatriceProfil.hpp
├── Maillage.cpp
├── Maillage.hpp
├── Vecteur.cpp
├── Vecteur.hpp
├── msh_vers_amdba.py
├── dectection_mines.py
├── Maillages/
│   ├── Amdba/
│   │   └── Maillage_mines.amdba
│   ├── Geo/
│   └── Msh/
│       ├── cas_simple.msh
│       ├── 1mines_1milieu.msh
│       └── maillage_mines.msh
├── results/
│   ├── sans_mine/
│   ├── 1mine/
│   └── 2mines/
├── tests/
│   ├── test_matrices_physiques.cpp
│   ├── test_matrices_physiques
│   ├── Tests affichage classes Mesh/
│   └── Visualisation Maillage/
├── Rapport/
└── bin/, obj/, .venv/ (générés/local)
```

---

## Commandes Makefile

### 1) Compiler

```bash
make
```

Compile l’exécutable C++ : `bin/detection_mines` (ou `bin/detection_mines.exe` sous Windows).

### 2) Convertir un maillage `.msh` vers `.amdba`

```bash
make convert MESH=Maillages/Msh/cas_simple.msh
```

Par défaut, le fichier converti est écrit dans :

`Maillages/Amdba/<nom_du_msh>.amdba`

Vous pouvez forcer le chemin de sortie :

```bash
make convert MESH=Maillages/Msh/cas_simple.msh AMDBA=Maillages/Amdba/mon_maillage.amdba
```

### 3) Lancer la simulation C++ (depuis le maillage choisi)

```bash
make simulate MESH=Maillages/Msh/cas_simple.msh
```

Cette cible enchaîne automatiquement :

- compilation (`make all`)
- conversion (`make convert`)
- simulation C++

Paramètres utiles :

```bash
make simulate \
  MESH=Maillages/Msh/maillage_mines.msh \
  OUTDIR=results/2mines \
  STEPS=4000 DT=5e-7 STRIDE=5 ANIMATION=0
```

### Argument `ANIMATION`

`ANIMATION` est un **entier** représentant le nombre d’images à exporter via `--animation <n>`.

- `ANIMATION=0` : pas d’export animation
- `ANIMATION=60` : exporte `disp_000.csv` à `disp_059.csv`
- `ANIMATION=100` : exporte 100 frames

Exemple :

```bash
make simulate MESH=Maillages/Msh/cas_simple.msh OUTDIR=results/cas_simple ANIMATION=80
```


Sorties C++ attendues dans `OUTDIR` :

- `U_t.csv`
- `disp.csv`
- `disp_###.csv` (si `ANIMATION>0`)

### 4) Post-traitement Python (depuis les CSV)

#### Visualisation standard

```bash
make visualize MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines
```

#### Animation GIF (propagation en norme u = `unorm`)

```bash
make gif MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines
```

Paramètres GIF personnalisables :

```bash
make gif \
  MESH=Maillages/Msh/maillage_mines.msh \
  OUTDIR=results/2mines \
  GIF_FRAMES=100 GIF_FPS=15
```

#### Scan sismique

```bash
make scan \
  MESH=Maillages/Msh/maillage_mines.msh \
  OUTDIR=results/2mines \
  DT=1e-6 SCAN_STEPS=3000 SCAN_STRIDE=10
```

### 5) Tests centralisés depuis le Makefile principal

Tous les tests se lancent depuis la racine du projet (plus de `Makefile` dans les sous-dossiers de `tests/`).

```bash
make test-cpp      # compile + exécute tous les tests C++
make test-python   # exécute les tests Python de visualisation
make test-all      # exécute tous les tests
```

Les tests lisent les maillages dans `Maillages/Amdba/`.

### 6) Pipelines complets

#### Pipeline visualisation

```bash
make pipeline MESH=Maillages/Msh/cas_simple.msh OUTDIR=results/sans_mine
```

Enchaîne : `convert -> simulate -> visualize`

#### Pipeline scan

```bash
make pipeline-scan MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines
```

Enchaîne : `convert -> simulate -> scan`

#### Pipeline GIF

```bash
make pipeline-gif MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines
```

Enchaîne : `convert -> simulate -> gif`

---

## Cibles historiques (toujours disponibles)

Ces cibles utilisent directement le maillage AMDBA par défaut `Maillages/Amdba/Maillage_mines.amdba` :

```bash
make run
make run-long
make run-anim
```

---

## Nettoyage

```bash
make clean      # supprime obj/ et bin/
make clean-all  # supprime aussi results/
```

---

## Résumé rapide (cas typiques)

```bash
# 2 mines (pipeline complet avec scan)
make pipeline-scan MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines

# cas simple sans mine
make pipeline MESH=Maillages/Msh/cas_simple.msh OUTDIR=results/sans_mine

# GIF de propagation (norme u)
make pipeline-gif MESH=Maillages/Msh/maillage_mines.msh OUTDIR=results/2mines
```

Pour afficher toutes les commandes disponibles :

```bash
make help
```

---

## Commandes de tests de visualisation des maillages

Depuis la racine du projet :

```bash
# Test Python de visualisation (lecture .amdba + génération image test)
make test-python

# Test Python avec un .amdba précis
make test-python TEST_VISU_AMDBA=Maillages/Amdba/Maillage_mines.amdba

# Test Python en partant d'un .msh (conversion puis visualisation)
make test-python-msh TEST_VISU_MSH=Maillages/Msh/cas_simple.msh TEST_VISU_AMDBA=Maillages/Amdba/cas_simple_test.amdba

# Tous les tests (C++ + visualisation Python)
make test-all

# Test direct du script de visualisation
python "tests/Visualisation Maillage/test_visualization.py"
```

Ces tests utilisent les maillages présents dans `Maillages/Amdba/`.

---

## Explication des classes C++ et des scripts Python

### Classes C++ principales

- `Vecteur` (`Vecteur.hpp/.cpp`)
  - Représente un vecteur numérique de taille variable.
  - Utilisé pour les inconnues globales (déplacements, forces, etc.).
  - Fournit les opérations algébriques de base (accès, additions, produits, norme selon les usages).

- `MatriceProfil` (`MatriceProfil.hpp/.cpp`)
  - Représente une matrice creuse symétrique au format **profil/skyline**.
  - Permet de stocker efficacement les matrices éléments finis globales (rigidité, masse, amortissement).
  - Sert aux assemblages et produits matrice-vecteur dans la simulation.

- `Maillage` (`Maillage.hpp/.cpp`)
  - Gère les données du maillage : nœuds, triangles, bords, sources.
  - Lit le format AMDBA (`readFromAmdba`) et expose les structures nécessaires aux calculs EF.
  - Utilisé par les tests et par la simulation dynamique/statique.

### Fichiers Python (résumé)

- `msh_vers_amdba.py`
  - Convertit les maillages Gmsh `.msh` vers le format `.amdba` utilisé par le code C++.

- `dectection_mines.py`
  - Script principal de post-traitement.
  - Lit les CSV de simulation (`U_t.csv`, `disp.csv`), produit les visualisations, lance le scan sismique et génère les sorties d’analyse.

- `tests/Visualisation Maillage/amdba_reader.py`
  - Lecteur Python du format AMDBA pour les outils de visualisation.

- `tests/Visualisation Maillage/mesh_visualizer.py`
  - Fonctions de tracé du maillage (nœuds, éléments, bords, matériaux).

- `tests/Visualisation Maillage/visualize_mesh.py`
  - Point d’entrée simple pour afficher un maillage depuis la ligne de commande.

- `tests/Visualisation Maillage/test_visualization.py`
  - Test automatisé de la chaîne de visualisation (lecture AMDBA + génération d’une image test).
