"""
Module de lecture des fichiers AMDBA pour la visualisation
Compatible avec les classes C++ définies dans Maillage.hpp
"""

class Node:
    """Classe Node équivalente à celle de C++"""
    def __init__(self, id, x, y):
        self.id = id
        self.x = x
        self.y = y
    
    def __repr__(self):
        return f"Node({self.id}, {self.x}, {self.y})"

class Element:
    """Classe Element équivalente à celle de C++"""
    def __init__(self, id, node_ids, material_id):
        self.id = id
        self.node_ids = node_ids  # Liste des IDs des noeuds
        self.material_id = material_id
    
    def __repr__(self):
        return f"Element({self.id}, {self.node_ids}, {self.material_id})"

class Boundary:
    """Classe Boundary équivalente à celle de C++"""
    def __init__(self, id, node_ids, physical_id, material_id=0):
        self.id = id
        self.node_ids = node_ids  # Liste des IDs des noeuds
        self.physical_id = physical_id
        self.material_id = material_id  # Nouvel attribut
    
    def __repr__(self):
        return f"Boundary({self.id}, {self.node_ids}, {self.physical_id}, {self.material_id})"

class Source:
    """Classe Source équivalente à celle de C++"""
    def __init__(self, node_id, physical_id):
        self.node_id = node_id
        self.physical_id = physical_id
    
    def __repr__(self):
        return f"Source({self.node_id}, {self.physical_id})"

class Mesh:
    """Classe Mesh équivalente à celle de C++ pour la visualisation Python"""
    def __init__(self):
        self.nodes = []
        self.elements = []
        self.boundaries = []
        self.sources = []
    
    def read_from_amdba(self, filename):
        """
        Lecture d'un fichier AMDBA - équivalent de readFromAmdba() en C++
        """
        try:
            with open(filename, 'r') as file:
                lines = file.readlines()
        except FileNotFoundError:
            print(f"Erreur : Impossible d'ouvrir le fichier {filename}")
            return False
        except Exception as e:
            print(f"Erreur lors de la lecture : {e}")
            return False
        
        section = ""
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Détection des sections
            if line == "NOEUDS":
                section = "NOEUDS"
                continue
            elif line == "TRIANGLES":
                section = "TRIANGLES"
                continue
            elif line == "BORDS":
                section = "BORDS"
                continue
            elif line == "SOURCES":
                section = "SOURCES"
                continue
            
            # Traitement des données
            parts = line.split()
            
            if section == "NOEUDS":
                if len(parts) == 3:
                    try:
                        id = int(parts[0])
                        x = float(parts[1])
                        y = float(parts[2])
                        self.nodes.append(Node(id, x, y))
                    except ValueError:
                        continue
                elif len(parts) == 1:
                    # Ligne contenant le nombre de noeuds
                    try:
                        num_nodes = int(parts[0])
                        print(f"Lecture prévue de {num_nodes} noeuds")
                    except ValueError:
                        continue
            
            elif section == "TRIANGLES":
                if len(parts) == 5:
                    try:
                        id = int(parts[0])
                        node1 = int(parts[1])
                        node2 = int(parts[2])
                        node3 = int(parts[3])
                        material_id = int(parts[4])
                        self.elements.append(Element(id, [node1, node2, node3], material_id))
                    except ValueError:
                        continue
                elif len(parts) == 1:
                    try:
                        num_triangles = int(parts[0])
                        print(f"Lecture prévue de {num_triangles} triangles")
                    except ValueError:
                        continue
            
            elif section == "BORDS":
                if len(parts) == 5:  # Nouveau format: id node1 node2 physical_id material_id
                    try:
                        id = int(parts[0])
                        node1 = int(parts[1])
                        node2 = int(parts[2])
                        physical_id = int(parts[3])
                        material_id = int(parts[4])
                        self.boundaries.append(Boundary(id, [node1, node2], physical_id, material_id))
                    except ValueError:
                        continue
                elif len(parts) == 4:  # Format ancien: id node1 node2 physical_id
                    try:
                        id = int(parts[0])
                        node1 = int(parts[1])
                        node2 = int(parts[2])
                        physical_id = int(parts[3])
                        self.boundaries.append(Boundary(id, [node1, node2], physical_id, 0))  # material_id = 0 par défaut
                    except ValueError:
                        continue
                elif len(parts) == 1:
                    try:
                        num_boundaries = int(parts[0])
                        print(f"Lecture prévue de {num_boundaries} bords")
                    except ValueError:
                        continue
            
            elif section == "SOURCES":
                if len(parts) == 2:
                    try:
                        node_id = int(parts[0])
                        physical_id = int(parts[1])
                        self.sources.append(Source(node_id, physical_id))
                    except ValueError:
                        continue
                elif len(parts) == 1:
                    try:
                        num_sources = int(parts[0])
                        print(f"Lecture prévue de {num_sources} sources")
                    except ValueError:
                        continue
        
        print(f"Maillage chargé : {len(self.nodes)} noeuds, {len(self.elements)} triangles, "
              f"{len(self.boundaries)} bords, {len(self.sources)} sources.")
        return True
    
    def get_node_coordinates(self):
        """Retourne un dictionnaire {id: (x, y)} pour tous les noeuds"""
        return {node.id: (node.x, node.y) for node in self.nodes}
    
    def print_summary(self):
        """Affichage résumé - équivalent de printSummary() en C++"""
        print("=== Résumé du maillage ===")
        print(f"Noeuds       : {len(self.nodes)}")
        print(f"Éléments     : {len(self.elements)}")
        print(f"Bords        : {len(self.boundaries)}")
        print(f"Sources      : {len(self.sources)}")
        
        if self.nodes:
            first_node = self.nodes[0]
            print(f"Premier noeud : ID={first_node.id}, ({first_node.x},{first_node.y})")
        if self.elements:
            first_element = self.elements[0]
            print(f"Premier élément : ID={first_element.id}, matériau={first_element.material_id}")