#include "Maillage.hpp"
#include <sstream>

void Mesh::readFromAmdba(const std::string& filename) {
    std::ifstream file(filename);
    if (!file.is_open()) {
        std::cerr << "Erreur : Impossible d'ouvrir le fichier " << filename << std::endl;
        return;
    }

    std::string line;
    std::string section = "";

    while (std::getline(file, line)) {
        if (line.empty()) continue;

        // Détection des sections
        if (line == "NOEUDS") {
            section = "NOEUDS";
            continue;
        } else if (line == "TRIANGLES") {
            section = "TRIANGLES";
            continue;
        } else if (line == "BORDS") {
            section = "BORDS";
            continue;
        } else if (line == "SOURCES") {
            section = "SOURCES";
            continue;
        }

        std::istringstream iss(line);

        if (section == "NOEUDS") {
            // Test si c'est une ligne avec juste un nombre (compteur) ou des données
            std::istringstream test_iss(line);
            int first_value;
            double second_value;
            
            if (test_iss >> first_value >> second_value) {
                // Ligne de données : id x y
                double y;
                if (test_iss >> y) {
                    nodes.emplace_back(first_value, second_value, y);
                }
            } else if (test_iss.clear(), test_iss.str(line), test_iss >> first_value) {
                // Ligne contenant le nombre de noeuds
                nodes.reserve(first_value);
            }
        }
        else if (section == "TRIANGLES") {
            std::istringstream test_iss(line);
            int values[5];
            
            // Test si on peut lire 5 entiers (id + 3 noeuds + material_id)
            if (test_iss >> values[0] >> values[1] >> values[2] >> values[3] >> values[4]) {
                // Ligne de données : id node1 node2 node3 material_id
                std::vector<int> nodes_ids = {values[1], values[2], values[3]};
                elements.emplace_back(values[0], nodes_ids, values[4]);
            } else {
                // Ligne contenant le nombre de triangles
                test_iss.clear();
                test_iss.str(line);
                int count;
                if (test_iss >> count) {
                    elements.reserve(count);
                }
            }
        }
        else if (section == "BORDS") {
            std::istringstream test_iss(line);
            int values[5];
            
            // Test si on peut lire 5 entiers (id + 2 noeuds + physical_id + material_id)
            if (test_iss >> values[0] >> values[1] >> values[2] >> values[3] >> values[4]) {
                // Ligne de données : id node1 node2 physical_id material_id
                std::vector<int> nodes_ids = {values[1], values[2]};
                boundaries.emplace_back(values[0], nodes_ids, values[3], values[4]);
            } else {
                // Test si on peut lire 4 entiers (format ancien sans material_id)
                test_iss.clear();
                test_iss.str(line);
                int values4[4];
                if (test_iss >> values4[0] >> values4[1] >> values4[2] >> values4[3]) {
                    // Format ancien : id node1 node2 physical_id (material_id = 0 par défaut)
                    std::vector<int> nodes_ids = {values4[1], values4[2]};
                    boundaries.emplace_back(values4[0], nodes_ids, values4[3], 0);
                } else {
                    // Ligne contenant le nombre de bords
                    test_iss.clear();
                    test_iss.str(line);
                    int count;
                    if (test_iss >> count) {
                        boundaries.reserve(count);
                    }
                }
            }
        }
        else if (section == "SOURCES") {
            std::istringstream test_iss(line);
            int values[2];
            
            // Test si on peut lire 2 entiers (node_id + physical_id)
            if (test_iss >> values[0] >> values[1]) {
                // Ligne de données : node_id physical_id
                sources.emplace_back(values[0], values[1]);
            } else {
                // Ligne contenant le nombre de sources
                test_iss.clear();
                test_iss.str(line);
                int count;
                if (test_iss >> count) {
                    sources.reserve(count);
                }
            }
        }
    }

    file.close();
    std::cout << "Maillage chargé : " << nodes.size() << " noeuds, " 
              << elements.size() << " triangles, " << boundaries.size() 
              << " bords, " << sources.size() << " sources." << std::endl;
}

void Mesh::clear() {
    nodes.clear();
    elements.clear();
    boundaries.clear();
    sources.clear();
    
    // Optionnel : libérer complètement la mémoire
    nodes.shrink_to_fit();
    elements.shrink_to_fit();
    boundaries.shrink_to_fit();
    sources.shrink_to_fit();
    
    std::cout << "Maillage vidé : toutes les données supprimées." << std::endl;
}

void Mesh::printSummary() const {
    std::cout << "=== Résumé du maillage ===" << std::endl;
    std::cout << "Noeuds       : " << nodes.size() << std::endl;
    std::cout << "Éléments     : " << elements.size() << std::endl;
    std::cout << "Bords        : " << boundaries.size() << std::endl;
    std::cout << "Sources      : " << sources.size() << std::endl;
    
    if (!nodes.empty()) {
        std::cout << "Premier noeud : ID=" << nodes[0].id << ", (" << nodes[0].x << "," << nodes[0].y << ")" << std::endl;
    }
    if (!elements.empty()) {
        std::cout << "Premier élément : ID=" << elements[0].id << ", matériau=" << elements[0].material_id << std::endl;
    }
    if (!boundaries.empty()) {
        std::cout << "Premier bord : ID=" << boundaries[0].id << ", matériau=" << boundaries[0].material_id << ", physique=" << boundaries[0].physical_id << std::endl;
    }
}

void Mesh::printNodes() const {
    std::cout << "=== NOEUDS (" << nodes.size() << ") ===" << std::endl;
    if (nodes.empty()) {
        std::cout << "Aucun noeud à afficher." << std::endl;
        return;
    }
    
    std::cout << "Format: ID | X | Y" << std::endl;
    std::cout << std::string(40, '-') << std::endl;
    
    for (const auto& node : nodes) {
        std::cout << node.id << " | " << node.x << " | " << node.y << std::endl;
    }
}

void Mesh::printElements() const {
    std::cout << "=== ÉLÉMENTS/TRIANGLES (" << elements.size() << ") ===" << std::endl;
    if (elements.empty()) {
        std::cout << "Aucun élément à afficher." << std::endl;
        return;
    }
    
    std::cout << "Format: ID | Noeuds [n1,n2,n3] | Matériau" << std::endl;
    std::cout << std::string(50, '-') << std::endl;
    
    for (const auto& element : elements) {
        std::cout << element.id << " | [";
        for (size_t i = 0; i < element.node_ids.size(); ++i) {
            std::cout << element.node_ids[i];
            if (i < element.node_ids.size() - 1) std::cout << ",";
        }
        std::cout << "] | " << element.material_id << std::endl;
    }
}

void Mesh::printBoundaries() const {
    std::cout << "=== BORDS (" << boundaries.size() << ") ===" << std::endl;
    if (boundaries.empty()) {
        std::cout << "Aucun bord à afficher." << std::endl;
        return;
    }
    
    std::cout << "Format: ID | Noeuds [n1,n2] | Physical_ID | Material_ID" << std::endl;
    std::cout << std::string(55, '-') << std::endl;
    
    for (const auto& boundary : boundaries) {
        std::cout << boundary.id << " | [";
        for (size_t i = 0; i < boundary.node_ids.size(); ++i) {
            std::cout << boundary.node_ids[i];
            if (i < boundary.node_ids.size() - 1) std::cout << ",";
        }
        std::cout << "] | " << boundary.physical_id << " | " << boundary.material_id << std::endl;
    }
}

void Mesh::printSources() const {
    std::cout << "=== SOURCES (" << sources.size() << ") ===" << std::endl;
    if (sources.empty()) {
        std::cout << "Aucune source à afficher." << std::endl;
        return;
    }
    
    std::cout << "Format: Node_ID | Physical_ID" << std::endl;
    std::cout << std::string(30, '-') << std::endl;
    
    for (const auto& source : sources) {
        std::cout << source.node_id << " | " << source.physical_id << std::endl;
    }
}

void Mesh::printAll() const {
    std::cout << "=== AFFICHAGE COMPLET DU MAILLAGE ===" << std::endl;
    std::cout << std::endl;
    
    printSummary();
    std::cout << std::endl;
    
    printNodes();
    std::cout << std::endl;
    
    printElements();
    std::cout << std::endl;
    
    printBoundaries();
    std::cout << std::endl;
    
    printSources();
    std::cout << std::endl;
    
    std::cout << "=== FIN AFFICHAGE COMPLET ===" << std::endl;
}

// Fonctions d'analyse topologique

bool Mesh::isOnBoundary(int node_id) const {
    // Parcours tous les bords pour voir si le nœud appartient à l'un d'eux
    for (const auto& boundary : boundaries) {
        for (int boundary_node : boundary.node_ids) {
            if (boundary_node == node_id) {
                return true;
            }
        }
    }
    return false;
}

std::vector<int> Mesh::getAdjacentNodes(int node_id) const {
    std::vector<int> adjacent_nodes;
    
    // Parcours tous les triangles pour trouver ceux qui contiennent ce nœud
    for (const auto& element : elements) {
        bool contains_node = false;
        for (int elem_node : element.node_ids) {
            if (elem_node == node_id) {
                contains_node = true;
                break;
            }
        }
        
        // Si le triangle contient ce nœud, ajouter les autres nœuds du triangle
        if (contains_node) {
            for (int elem_node : element.node_ids) {
                if (elem_node != node_id) {
                    // Éviter les doublons
                    bool already_added = false;
                    for (int adj_node : adjacent_nodes) {
                        if (adj_node == elem_node) {
                            already_added = true;
                            break;
                        }
                    }
                    if (!already_added) {
                        adjacent_nodes.push_back(elem_node);
                    }
                }
            }
        }
    }
    
    return adjacent_nodes;
}

std::vector<int> Mesh::getBoundaryAdjacentNodes(int node_id) const {
    std::vector<int> boundary_adjacent_nodes;
    
    // Vérifier d'abord si le nœud est sur le bord
    if (!isOnBoundary(node_id)) {
        return boundary_adjacent_nodes; // Retourne un vecteur vide si pas sur le bord
    }
    
    // Parcours tous les bords pour trouver ceux qui contiennent ce nœud
    for (const auto& boundary : boundaries) {
        bool contains_node = false;
        for (int boundary_node : boundary.node_ids) {
            if (boundary_node == node_id) {
                contains_node = true;
                break;
            }
        }
        
        // Si le bord contient ce nœud, ajouter l'autre nœud du bord
        if (contains_node) {
            for (int boundary_node : boundary.node_ids) {
                if (boundary_node != node_id) {
                    // Éviter les doublons (bien que peu probable pour les bords)
                    bool already_added = false;
                    for (int adj_node : boundary_adjacent_nodes) {
                        if (adj_node == boundary_node) {
                            already_added = true;
                            break;
                        }
                    }
                    if (!already_added) {
                        boundary_adjacent_nodes.push_back(boundary_node);
                    }
                }
            }
        }
    }
    
    return boundary_adjacent_nodes;
}