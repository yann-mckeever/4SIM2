"""
Script d'exemple pour visualiser un maillage AMDBA
Utilise les modules amdba_reader et mesh_visualizer
"""

import os
import sys
import matplotlib.pyplot as plt
from amdba_reader import Mesh
from mesh_visualizer import MeshVisualizer, visualize_amdba_file

def main():
    """Fonction principale d'exemple"""
    print("=== Visualisateur de Maillage AMDBA ===")
    print("Compatible avec les classes C++ de Maillage.hpp\n")
    
    # Recherche des fichiers AMDBA dans le répertoire parent
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    amdba_files = []
    
    # Chercher dans le répertoire principal
    for file in os.listdir(parent_dir):
        if file.endswith('.amdba'):
            amdba_files.append(os.path.join(parent_dir, file))
    
    # Chercher dans le sous-dossier tests
    tests_dir = os.path.join(parent_dir, 'tests')
    if os.path.exists(tests_dir):
        for file in os.listdir(tests_dir):
            if file.endswith('.amdba'):
                amdba_files.append(os.path.join(tests_dir, file))
    
    if not amdba_files:
        print("Aucun fichier .amdba trouvé dans le répertoire parent ou tests/")
        print("Veuillez spécifier le chemin d'un fichier .amdba en argument.")
        return
    
    # Sélection du fichier
    selected_file = ""
    if len(amdba_files) == 1:
        selected_file = amdba_files[0]
        print(f"Fichier trouvé : {os.path.basename(selected_file)}")
    else:
        print("Plusieurs fichiers .amdba trouvés :")
        for i, file in enumerate(amdba_files):
            print(f"  [{i+1}] {os.path.basename(file)}")
        
        while True:
            try:
                choice = int(input(f"\nLequel visualiser ? (1-{len(amdba_files)}) : "))
                if 1 <= choice <= len(amdba_files):
                    selected_file = amdba_files[choice - 1]
                    break
                else:
                    print("Choix invalide.")
            except ValueError:
                print("Veuillez entrer un nombre.")
    
    # Chargement et visualisation
    print(f"\n>>> Chargement du fichier : {os.path.basename(selected_file)}")
    
    mesh = Mesh()
    if not mesh.read_from_amdba(selected_file):
        print("Erreur lors du chargement du fichier.")
        return
    
    # Affichage du résumé
    mesh.print_summary()
    
    # Création du visualisateur
    visualizer = MeshVisualizer(mesh)
    
    # Menu des options de visualisation
    while True:
        print(f"\n=== Options de Visualisation ===")
        print("1. Visualisation complète")
        print("2. Visualisation complète avec IDs des éléments")
        print("3. Visualisation complète avec IDs des noeuds")
        print("4. Visualisation des bords uniquement")
        print("5. Visualisation des matériaux uniquement")
        print("6. Sauvegarder le maillage complet (PNG)")
        print("7. Sauvegarder vue des matériaux (PNG)")
        print("8. Quitter")
        
        try:
            choice = int(input("Votre choix : "))
            
            if choice == 1:
                print("Affichage du maillage complet...")
                fig, ax = visualizer.plot_mesh(title=f"Maillage : {os.path.basename(selected_file)}")
                plt.show()
            
            elif choice == 2:
                print("Affichage avec IDs des éléments...")
                fig, ax = visualizer.plot_mesh(show_element_ids=True, 
                                             title=f"Maillage avec IDs : {os.path.basename(selected_file)}")
                plt.show()
            
            elif choice == 3:
                print("Affichage avec IDs des noeuds...")
                fig, ax = visualizer.plot_mesh(show_node_ids=True, 
                                             title=f"Maillage avec IDs des noeuds : {os.path.basename(selected_file)}")
                plt.show()
            
            elif choice == 4:
                print("Affichage des bords uniquement...")
                fig, ax = visualizer.plot_boundaries_only()
                plt.show()
            
            elif choice == 5:
                print("Affichage des matériaux uniquement...")
                fig, ax = visualizer.plot_materials_only()
                plt.show()
            
            elif choice == 6:
                output_file = f"maillage_{os.path.splitext(os.path.basename(selected_file))[0]}.png"
                print(f"Sauvegarde vers {output_file}...")
                visualizer.save_plot(output_file, title=f"Maillage : {os.path.basename(selected_file)}")
            
            elif choice == 7:
                output_file = f"materiaux_{os.path.splitext(os.path.basename(selected_file))[0]}.png"
                print(f"Sauvegarde des matériaux vers {output_file}...")
                fig, ax = visualizer.plot_materials_only()
                plt.title(f"Matériaux : {os.path.basename(selected_file)}")
                plt.savefig(output_file, dpi=300, bbox_inches='tight')
                plt.close(fig)
                print(f"Graphique sauvegardé : {output_file}")
            
            elif choice == 8:
                print("Au revoir !")
                break
            
            else:
                print("Choix invalide.")
        
        except ValueError:
            print("Veuillez entrer un nombre.")
        except KeyboardInterrupt:
            print("\nInterrompu par l'utilisateur.")
            break
        except Exception as e:
            print(f"Erreur : {e}")

def visualize_file_directly(filename):
    """
    Fonction pour visualiser directement un fichier (utilisable en ligne de commande)
    """
    if not os.path.exists(filename):
        print(f"Erreur : Fichier {filename} non trouvé.")
        return
    
    print(f"Visualisation de : {filename}")
    fig, ax = visualize_amdba_file(filename, title=f"Maillage : {os.path.basename(filename)}")
    if fig:
        plt.show()

if __name__ == "__main__":
    # Vérifier si un fichier est passé en argument
    if len(sys.argv) > 1:
        filename = sys.argv[1]
        visualize_file_directly(filename)
    else:
        main()