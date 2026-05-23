# Tests - Projet SIM202 Détection de Mines

Ce dossier contient tous les tests pour valider les classes et fonctionnalités du projet.

## Structure

- `Makefile` : Compilation et exécution automatisée des tests
- `test_classes_base.cpp` : Test des constructeurs et fonctions de base
- `test_lecture_amdba.cpp` : Test de lecture des fichiers AMDBA
- `test_maillage_complet.cpp` : Test complet avec vérification de cohérence

## Utilisation

### Compiler tous les tests
```bash
make
# ou
make all
```

### Exécuter tous les tests
```bash
make test
```

### Exécuter un test spécifique
```bash
make test-classes    # Tests des classes de base
make test-amdba      # Test lecture AMDBA
make test-complet    # Test complet du maillage
```

### Compilation en mode debug
```bash
make debug
```

### Nettoyage
```bash
make clean          # Tout supprimer
make clean-bin      # Supprimer les exécutables
make clean-obj      # Supprimer les objets
```

### Aide
```bash
make help
```

## Tests disponibles

### 1. test_classes_base
Teste les constructeurs et fonctions de base des classes :
- Node : création, accès aux coordonnées
- Element : création avec liste de noeuds
- Boundary : création avec noeuds et physical_id
- Source : création avec node_id et physical_id
- Mesh : conteneur vide et ajout manuel

### 2. test_lecture_amdba
Teste la lecture d'un fichier AMDBA :
- Ouverture du fichier
- Parsing des sections NOEUDS, TRIANGLES, BORDS, SOURCES
- Validation des données lues
- Affichage des premiers éléments

### 3. test_maillage_complet
Test complet avec vérifications :
- Lecture du fichier AMDBA
- Vérification de cohérence (références de noeuds valides)
- Statistiques sur les matériaux et physical_ids
- Affichage d'échantillons de données

## Fichiers requis

Les tests nécessitent :
- Les fichiers sources du projet principal (`../../Maillage.cpp`, etc.)
- Un fichier AMDBA de test (`../../Maillages/Amdba/Maillage_mines.amdba`)

## Dépendances

- Compilateur C++ compatible C++17
- Make (ou compatible)
- Fichiers sources du projet principal dans le dossier parent