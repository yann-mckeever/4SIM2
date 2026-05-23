"""
Script de test pour vérifier que la visualisation fonctionne
Compatible avec les données de vos classes C++ Maillage.hpp
"""

import os
import sys
import argparse
import matplotlib
# Utiliser un backend non-interactif pour les tests
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Ajouter le répertoire courant au path pour les imports
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from amdba_reader import Mesh
from mesh_visualizer import MeshVisualizer

def test_visualization(amdba_path=None):
    """Test de base pour vérifier que tout fonctionne"""
    print("=== Test de Visualisation ===")
    
    # Rechercher des fichiers AMDBA de test
    repo_root = os.path.abspath(os.path.join(current_dir, "..", ".."))

    if amdba_path:
        test_file = os.path.abspath(amdba_path)
        if not os.path.isfile(test_file):
            print(f"❌ Fichier .amdba introuvable : {test_file}")
            return False
    else:
        test_files = []

        # Priorité: maillages du projet
        maillages_amdba = os.path.join(repo_root, "Maillages", "Amdba")
        if os.path.isdir(maillages_amdba):
            for file in sorted(os.listdir(maillages_amdba)):
                if file.endswith('.amdba'):
                    test_files.append(os.path.join(maillages_amdba, file))
                    break

        # Fallback: fichiers .amdba à la racine du repo
        if not test_files:
            for file in sorted(os.listdir(repo_root)):
                if file.endswith('.amdba'):
                    test_files.append(os.path.join(repo_root, file))
                    break

        if not test_files:
            print("❌ Aucun fichier .amdba trouvé pour le test")
            print("Vous pouvez créer un fichier de test avec convert_only.py")
            return False

        test_file = test_files[0]
    print(f"📁 Fichier de test : {os.path.basename(test_file)}")
    
    try:
        # Test de lecture
        print("1. Test de lecture du fichier AMDBA...")
        mesh = Mesh()
        if not mesh.read_from_amdba(test_file):
            print("❌ Erreur lors de la lecture")
            return False
        print("✅ Lecture réussie")
        
        # Vérifier que des données ont été lues
        print(f"   - Noeuds: {len(mesh.nodes)}")
        print(f"   - Éléments: {len(mesh.elements)}")
        print(f"   - Bords: {len(mesh.boundaries)}")
        print(f"   - Sources: {len(mesh.sources)}")
        
        if not mesh.nodes:
            print("❌ Aucun noeud trouvé dans le fichier")
            return False
        
        # Test de visualisation
        print("\n2. Test de création du visualisateur...")
        visualizer = MeshVisualizer(mesh)
        print("✅ Visualisateur créé")
        
        # Test de génération du graphique
        print("\n3. Test de génération du graphique...")
        fig, ax = visualizer.plot_mesh(title="Test de Visualisation")
        
        # Sauvegarder le test
        output_file = os.path.join(current_dir, "test_visualization.png")
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close(fig)
        
        print(f"✅ Graphique généré et sauvegardé : {output_file}")
        
        # Test des fonctions d'affichage
        print("\n4. Test des fonctions d'affichage...")
        mesh.print_summary()
        
        print("\n🎉 Tous les tests sont passés avec succès !")
        print(f"\nVous pouvez maintenant utiliser :")
        print(f"  python visualize_mesh.py")
        print(f"  ou")
        print(f"  python visualize_mesh.py {test_file}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur durant le test : {e}")
        import traceback
        traceback.print_exc()
        return False

def check_dependencies():
    """Vérifier que les dépendances sont installées"""
    print("=== Vérification des Dépendances ===")
    
    try:
        import matplotlib
        print(f"✅ matplotlib {matplotlib.__version__}")
    except ImportError:
        print("❌ matplotlib non installé. Installez avec : pip install matplotlib")
        return False
    
    try:
        import numpy
        print(f"✅ numpy {numpy.__version__}")
    except ImportError:
        print("❌ numpy non installé. Installez avec : pip install numpy")
        return False
    
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test de visualisation de maillage AMDBA")
    parser.add_argument("--amdba", default=None,
                        help="chemin vers un fichier .amdba à tester")
    args = parser.parse_args()

    print("🔍 Test du Système de Visualisation")
    print("Compatible avec les classes C++ de Maillage.hpp\n")
    
    if not check_dependencies():
        print("\n❌ Dépendances manquantes. Veuillez les installer avant de continuer.")
        sys.exit(1)
    
    print()
    success = test_visualization(args.amdba)
    
    if success:
        print(f"\n✅ Le système de visualisation est prêt à l'emploi !")
    else:
        print(f"\n❌ Des problèmes ont été détectés.")
        sys.exit(1)