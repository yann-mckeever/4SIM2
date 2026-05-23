# Visualisation de Maillage - Guide d'utilisation

Ce dossier contient les outils Python pour visualiser les maillages créés avec vos classes C++ définies dans `Maillage.hpp`.

## Fichiers

### 1. `amdba_reader.py`
- **Rôle** : Lecture des fichiers AMDBA
- **Classes** : Équivalents Python des classes C++ (Node, Element, Boundary, Source, Mesh)
- **Fonction principale** : `Mesh.read_from_amdba(filename)`

### 2. `mesh_visualizer.py` 
- **Rôle** : Visualisation graphique avec matplotlib
- **Classe principale** : `MeshVisualizer`
- **Fonctionnalités** :
  - Affichage des triangles (éléments)
  - Affichage des bords colorés par physical_id
  - Affichage des noeuds et sources
  - Sauvegarde des graphiques

### 3. `visualize_mesh.py`
- **Rôle** : Script principal d'utilisation
- **Modes** : Interactif ou ligne de commande
- **Options** : Multiple choix de visualisation

## Installation des dépendances

```bash
pip install matplotlib numpy
```

## Utilisation

### Mode interactif
```bash
cd "tests/Visualisation Maillage"
python visualize_mesh.py
```
Le script cherchera automatiquement les fichiers .amdba dans les dossiers Maillages/ et tests/.

### Mode ligne de commande
```bash
python visualize_mesh.py chemin/vers/fichier.amdba
```

### Utilisation dans un autre script Python
```python
from amdba_reader import Mesh
from mesh_visualizer import MeshVisualizer
import matplotlib.pyplot as plt

# Charger un maillage
mesh = Mesh()
mesh.read_from_amdba("mon_maillage.amdba")

# Créer le visualisateur
visualizer = MeshVisualizer(mesh)

# Afficher
fig, ax = visualizer.plot_mesh()
plt.show()

# Ou sauvegarder
visualizer.save_plot("mon_maillage.png")
```

## Fonctionnalités de visualisation

### Options disponibles :
- **show_nodes** : Afficher les noeuds (points noirs)
- **show_node_ids** : Afficher les IDs des noeuds
- **show_elements** : Afficher les triangles (zones bleues)
- **show_element_ids** : Afficher les IDs des éléments
- **show_boundaries** : Afficher les bords (lignes colorées)
- **show_sources** : Afficher les sources (étoiles rouges)

### Couleurs des bords par défaut :
- Physical ID 10 : Rouge
- Physical ID 20 : Bleu
- Physical ID 30 : Vert
- Physical ID 40 : Orange
- Physical ID 100 : Violet
- Autres : Gris

## Personnalisation

Pour modifier les couleurs, éditez le dictionnaire `colors` dans la classe `MeshVisualizer` :

```python
self.colors = {
    'boundaries': {
        10: 'red',      # Votre couleur pour physical_id 10
        20: 'blue',     # Votre couleur pour physical_id 20
        # ...
    }
}
```

## Compatibilité

- ✅ Compatible avec vos classes C++ Maillage.hpp
- ✅ Lit les fichiers .amdba générés par convert_only.py  
- ✅ Mêmes données que vos tests C++
- ✅ Format identique à readFromAmdba() en C++

## Exemples d'utilisation

1. **Vérification visuelle** : Vérifier que votre maillage C++ est correctement lu
2. **Débuggage** : Voir les bords et leurs physical_id
3. **Présentation** : Génerer des images pour rapports
4. **Validation** : Comparer avec les résultats attendus