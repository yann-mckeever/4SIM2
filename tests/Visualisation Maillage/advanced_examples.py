"""
Script d'exemple avancé - Comparaison et analyse de maillages
Montre des utilisations avancées du système de visualisation
"""

import os
import sys
import matplotlib.pyplot as plt
from amdba_reader import Mesh
from mesh_visualizer import MeshVisualizer

def compare_meshes(file1, file2):
    """Compare deux maillages côte à côte"""
    mesh1 = Mesh()
    mesh2 = Mesh()
    
    if not mesh1.read_from_amdba(file1):
        print(f"Erreur lecture {file1}")
        return
    if not mesh2.read_from_amdba(file2):
        print(f"Erreur lecture {file2}")
        return
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    # Maillage 1
    vis1 = MeshVisualizer(mesh1)
    vis1.plot_mesh()
    ax1.set_title(f"Maillage 1: {os.path.basename(file1)}")
    
    # Maillage 2  
    vis2 = MeshVisualizer(mesh2)
    vis2.plot_mesh()
    ax2.set_title(f"Maillage 2: {os.path.basename(file2)}")
    
    plt.tight_layout()
    plt.show()

def analyze_materials(filename):
    """Analyse détaillée des matériaux"""
    mesh = Mesh()
    if not mesh.read_from_amdba(filename):
        return
    
    print(f"=== Analyse des Matériaux - {os.path.basename(filename)} ===")
    
    # Compter par material_id
    material_count = {}
    for element in mesh.elements:
        mat_id = element.material_id
        material_count[mat_id] = material_count.get(mat_id, 0) + 1
    
    print("\nRépartition des éléments par Matériau :")
    for mat_id in sorted(material_count.keys()):
        percentage = (material_count[mat_id] / len(mesh.elements)) * 100
        print(f"  Matériau {mat_id}: {material_count[mat_id]} éléments ({percentage:.1f}%)")
    
    # Visualisation spéciale des matériaux
    visualizer = MeshVisualizer(mesh)
    fig, ax = visualizer.plot_materials_only()
    plt.title(f"Analyse des Matériaux - {os.path.basename(filename)}")
    plt.show()

def analyze_boundaries(filename):
    """Analyse détaillée des bords"""
    mesh = Mesh()
    if not mesh.read_from_amdba(filename):
        return
    
    print(f"=== Analyse des Bords - {os.path.basename(filename)} ===")
    
    # Compter par physical_id
    boundary_count = {}
    for boundary in mesh.boundaries:
        phys_id = boundary.physical_id
        boundary_count[phys_id] = boundary_count.get(phys_id, 0) + 1
    
    print("\nRépartition des bords par Physical ID :")
    for phys_id in sorted(boundary_count.keys()):
        print(f"  Physical ID {phys_id}: {boundary_count[phys_id]} segments")
    
    # Visualisation spéciale des bords
    visualizer = MeshVisualizer(mesh)
    fig, ax = visualizer.plot_boundaries_only()
    plt.title(f"Analyse des Bords - {os.path.basename(filename)}")
    plt.show()

def mesh_quality_check(filename):
    """Vérifications de qualité du maillage"""
    mesh = Mesh()
    if not mesh.read_from_amdba(filename):
        return
    
    print(f"=== Contrôle Qualité - {os.path.basename(filename)} ===")
    
    # Vérifier la connectivité
    node_ids = set(node.id for node in mesh.nodes)
    
    print(f"\nStatistiques générales :")
    print(f"  Noeuds : {len(mesh.nodes)}")
    print(f"  Éléments : {len(mesh.elements)}")
    print(f"  Bords : {len(mesh.boundaries)}")
    print(f"  Sources : {len(mesh.sources)}")
    
    # Vérifier les références de noeuds dans les éléments
    missing_nodes = set()
    for element in mesh.elements:
        for node_id in element.node_ids:
            if node_id not in node_ids:
                missing_nodes.add(node_id)
    
    if missing_nodes:
        print(f"⚠️  Noeuds manquants référencés dans les éléments : {missing_nodes}")
    else:
        print("✅ Toutes les références de noeuds sont valides")
    
    # Vérifier les bords
    boundary_missing = set()
    for boundary in mesh.boundaries:
        for node_id in boundary.node_ids:
            if node_id not in node_ids:
                boundary_missing.add(node_id)
    
    if boundary_missing:
        print(f"⚠️  Noeuds manquants référencés dans les bords : {boundary_missing}")
    else:
        print("✅ Toutes les références des bords sont valides")
    
    # Vérifier les sources
    source_missing = []
    for source in mesh.sources:
        if source.node_id not in node_ids:
            source_missing.append(source.node_id)
    
    if source_missing:
        print(f"⚠️  Noeuds manquants pour les sources : {source_missing}")
    else:
        print("✅ Toutes les sources sont valides")

def save_all_views(filename):
    """Sauvegarde toutes les vues possibles d'un maillage"""
    mesh = Mesh()
    if not mesh.read_from_amdba(filename):
        return
    
    base_name = os.path.splitext(os.path.basename(filename))[0]
    visualizer = MeshVisualizer(mesh)
    
    print(f"Sauvegarde de toutes les vues pour {base_name}...")
    
    # Vue complète
    visualizer.save_plot(f"{base_name}_complete.png", 
                        title=f"Maillage Complet - {base_name}")
    
    # Vue avec IDs des éléments
    visualizer.save_plot(f"{base_name}_element_ids.png", 
                        show_element_ids=True,
                        title=f"Maillage avec IDs des Éléments - {base_name}")
    
    # Vue des bords seulement
    fig, ax = visualizer.plot_boundaries_only()
    plt.title(f"Bords - {base_name}")
    plt.savefig(f"{base_name}_boundaries.png", dpi=300, bbox_inches='tight')
    plt.close(fig)
    
    # Vue des matériaux
    fig, ax = visualizer.plot_materials_only()
    plt.title(f"Matériaux - {base_name}")
    plt.savefig(f"{base_name}_materials.png", dpi=300, bbox_inches='tight')
    plt.close(fig)
    
    print("Fichiers générés :")
    print(f"  {base_name}_complete.png")
    print(f"  {base_name}_element_ids.png")
    print(f"  {base_name}_boundaries.png")
    print(f"  {base_name}_materials.png")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage : python advanced_examples.py <fichier.amdba> [action]")
        print("Actions disponibles :")
        print("  quality   - Contrôle qualité")
        print("  bounds    - Analyse des bords")
        print("  materials - Analyse des matériaux")
        print("  save      - Sauvegarder toutes les vues")
        sys.exit(1)
    
    filename = sys.argv[1]
    action = sys.argv[2] if len(sys.argv) > 2 else "quality"
    
    if not os.path.exists(filename):
        print(f"Fichier non trouvé : {filename}")
        sys.exit(1)
    
    if action == "quality":
        mesh_quality_check(filename)
    elif action == "bounds":
        analyze_boundaries(filename)  
    elif action == "materials":
        analyze_materials(filename)
    elif action == "save":
        save_all_views(filename)
    else:
        print(f"Action inconnue : {action}")
        print("Actions : quality, bounds, materials, save")