"""
Module de visualisation des maillages
Utilise matplotlib pour afficher les données AMDBA lues par amdba_reader
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import LineCollection
import numpy as np
from amdba_reader import Mesh

class MeshVisualizer:
    """Classe pour visualiser un maillage 2D"""
    
    def __init__(self, mesh):
        self.mesh = mesh
        self.node_coords = mesh.get_node_coordinates()
        
        # Configuration des couleurs
        self.colors = {
            'nodes': 'black',
            'elements': {
                1: 'lightblue',     # Matériau 1 : bleu clair
                2: 'lightgreen',    # Matériau 2 : vert clair
                3: 'lightcoral',    # Matériau 3 : corail
                4: 'lightyellow',   # Matériau 4 : jaune clair
                5: 'lightpink',     # Matériau 5 : rose clair
                6: 'lightcyan',     # Matériau 6 : cyan clair
                7: 'lightgray',     # Matériau 7 : gris clair
                8: 'wheat',         # Matériau 8 : blé
                9: 'plum',          # Matériau 9 : prune
                10: 'khaki',        # Matériau 10 : kaki
                'default': 'lightsteelblue'
            },
            'boundaries': {
                10: 'red',      # Exemple : bord rouge pour physical_id 10
                20: 'blue',     # Exemple : bord bleu pour physical_id 20
                30: 'green',    # Exemple : bord vert pour physical_id 30
                40: 'orange',   # Exemple : bord orange pour physical_id 40
                100: 'purple',  # Exemple : bord violet pour physical_id 100
                'default': 'gray'
            },
            'sources': 'red',
            'element_edges': 'black'
        }
    
    def plot_mesh(self, show_nodes=True, show_node_ids=False, show_elements=True, 
                  show_boundaries=True, show_sources=True, show_element_ids=False,
                  figsize=(12, 8), title="Visualisation du Maillage"):
        """
        Affiche le maillage complet
        """
        fig, ax = plt.subplots(figsize=figsize)
        
        # 1. Affichage des éléments (triangles)
        if show_elements and self.mesh.elements:
            self._plot_elements(ax, show_element_ids)
        
        # 2. Affichage des bords
        if show_boundaries and self.mesh.boundaries:
            self._plot_boundaries(ax)
        
        # 3. Affichage des noeuds
        if show_nodes and self.mesh.nodes:
            self._plot_nodes(ax, show_node_ids)
        
        # 4. Affichage des sources
        if show_sources and self.mesh.sources:
            self._plot_sources(ax)
        
        # Configuration des axes
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_title(title)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        
        # Légende
        self._add_legend(ax, show_boundaries, show_sources)
        
        plt.tight_layout()
        return fig, ax
    
    def _plot_elements(self, ax, show_ids=False):
        """Affiche les éléments triangulaires avec couleurs par material_id"""
        triangles_by_material = {}  # Grouper par material_id
        
        for element in self.mesh.elements:
            if len(element.node_ids) >= 3:
                # Récupération des coordonnées des 3 noeuds
                coords = []
                valid = True
                for node_id in element.node_ids[:3]:  # Prendre les 3 premiers noeuds
                    if node_id in self.node_coords:
                        coords.append(self.node_coords[node_id])
                    else:
                        valid = False
                        break
                
                if valid and len(coords) == 3:
                    material_id = element.material_id
                    if material_id not in triangles_by_material:
                        triangles_by_material[material_id] = []
                    triangles_by_material[material_id].append((coords, element.id))
        
        # Affichage par groupe de material_id
        for material_id, triangle_list in triangles_by_material.items():
            color = self.colors['elements'].get(material_id, self.colors['elements']['default'])
            
            for i, (triangle, element_id) in enumerate(triangle_list):
                poly = plt.Polygon(triangle, alpha=0.3, 
                                 facecolor=color, 
                                 edgecolor=self.colors['element_edges'], 
                                 linewidth=0.5,
                                 label=f'Matériau {material_id}' if i == 0 else "")
                ax.add_patch(poly)
                
                # Affichage des IDs des éléments si demandé
                if show_ids:
                    # Calcul du centre du triangle
                    center_x = sum(coord[0] for coord in triangle) / 3
                    center_y = sum(coord[1] for coord in triangle) / 3
                    ax.text(center_x, center_y, str(element_id), 
                          ha='center', va='center', fontsize=8, 
                          bbox=dict(boxstyle="round,pad=0.1", facecolor="white", alpha=0.7))
    
    def _plot_boundaries(self, ax):
        """Affiche les bords avec des couleurs selon physical_id"""
        boundary_lines = {}  # Grouper par physical_id
        
        for boundary in self.mesh.boundaries:
            if len(boundary.node_ids) >= 2:
                # Récupération des coordonnées des 2 noeuds
                coords = []
                for node_id in boundary.node_ids[:2]:
                    if node_id in self.node_coords:
                        coords.append(self.node_coords[node_id])
                
                if len(coords) == 2:
                    phys_id = boundary.physical_id
                    if phys_id not in boundary_lines:
                        boundary_lines[phys_id] = []
                    boundary_lines[phys_id].append(coords)
        
        # Affichage par groupe de physical_id
        for phys_id, lines in boundary_lines.items():
            color = self.colors['boundaries'].get(phys_id, self.colors['boundaries']['default'])
            
            for line in lines:
                ax.plot([line[0][0], line[1][0]], [line[0][1], line[1][1]], 
                       color=color, linewidth=2, label=f'Bord {phys_id}' if lines.index(line) == 0 else "")
    
    def _plot_nodes(self, ax, show_ids=False):
        """Affiche les noeuds"""
        x_coords = [node.x for node in self.mesh.nodes]
        y_coords = [node.y for node in self.mesh.nodes]
        
        ax.scatter(x_coords, y_coords, c=self.colors['nodes'], s=20, alpha=0.6, zorder=5)
        
        # Affichage des IDs des noeuds si demandé
        if show_ids:
            for node in self.mesh.nodes:
                ax.annotate(str(node.id), (node.x, node.y), 
                           xytext=(5, 5), textcoords='offset points',
                           fontsize=6, alpha=0.7)
    
    def _plot_sources(self, ax):
        """Affiche les sources"""
        for source in self.mesh.sources:
            if source.node_id in self.node_coords:
                x, y = self.node_coords[source.node_id]
                ax.scatter(x, y, c=self.colors['sources'], s=100, 
                          marker='*', edgecolor='black', linewidth=1, 
                          zorder=10, label=f'Source {source.physical_id}')
                
                # Ajouter un cercle autour de la source
                circle = plt.Circle((x, y), 0.05, fill=False, edgecolor=self.colors['sources'], linewidth=2)
                ax.add_patch(circle)
    
    def _add_legend(self, ax, show_boundaries, show_sources):
        """Ajoute une légende"""
        handles, labels = ax.get_legend_handles_labels()
        
        # Éviter les doublons dans la légende
        unique_labels = []
        unique_handles = []
        for handle, label in zip(handles, labels):
            if label not in unique_labels:
                unique_labels.append(label)
                unique_handles.append(handle)
        
        if unique_handles:
            ax.legend(unique_handles, unique_labels, loc='upper right', bbox_to_anchor=(1.15, 1))
    
    def plot_boundaries_only(self, figsize=(10, 8)):
        """Affiche uniquement les bords avec leurs physical_id"""
        fig, ax = plt.subplots(figsize=figsize)
        
        self._plot_boundaries(ax)
        self._plot_nodes(ax, show_ids=False)
        self._plot_sources(ax)
        
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_title('Visualisation des Bords et Conditions aux Limites')
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        
        # Légende spéciale pour les bords
        boundary_ids = set(boundary.physical_id for boundary in self.mesh.boundaries)
        legend_elements = []
        for phys_id in sorted(boundary_ids):
            color = self.colors['boundaries'].get(phys_id, self.colors['boundaries']['default'])
            legend_elements.append(plt.Line2D([0], [0], color=color, linewidth=2, label=f'Physical ID {phys_id}'))
        
        if legend_elements:
            ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.15, 1))
        
        plt.tight_layout()
        return fig, ax
    
    def plot_materials_only(self, figsize=(10, 8)):
        """Affiche uniquement les éléments avec leurs material_id"""
        fig, ax = plt.subplots(figsize=figsize)
        
        self._plot_elements(ax, show_ids=False)
        
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_title('Visualisation des Matériaux')
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        
        # Légende spéciale pour les matériaux
        material_ids = set(element.material_id for element in self.mesh.elements)
        legend_elements = []
        for mat_id in sorted(material_ids):
            color = self.colors['elements'].get(mat_id, self.colors['elements']['default'])
            legend_elements.append(patches.Patch(facecolor=color, edgecolor=self.colors['element_edges'], 
                                                label=f'Matériau {mat_id}'))
        
        if legend_elements:
            ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.15, 1))
        
        plt.tight_layout()
        return fig, ax
    
    def save_plot(self, filename, dpi=300, **kwargs):
        """Sauvegarde le graphique"""
        fig, ax = self.plot_mesh(**kwargs)
        plt.savefig(filename, dpi=dpi, bbox_inches='tight')
        plt.close(fig)
        print(f"Graphique sauvegardé : {filename}")

def visualize_amdba_file(filename, **kwargs):
    """
    Fonction utilitaire pour visualiser directement un fichier AMDBA
    """
    mesh = Mesh()
    if mesh.read_from_amdba(filename):
        visualizer = MeshVisualizer(mesh)
        return visualizer.plot_mesh(**kwargs)
    else:
        print(f"Impossible de charger le fichier {filename}")
        return None, None