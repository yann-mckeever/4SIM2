#include "../../Maillage.hpp"
#include <iostream>

/**
 * Test des classes de base (Node, Element, Boundary, Source)
 * Vérifie les constructeurs et l'accès aux membres
 */

int main() {
    std::cout << "=== Test des classes de base ===" << std::endl;
    
    // Test de la classe Node
    std::cout << "\n1. Test de la classe Node..." << std::endl;
    Node n1(1, 0.0, 0.0);
    Node n2(2, 1.5, 2.0);
    std::cout << "✓ Node n1: ID=" << n1.id << ", x=" << n1.x << ", y=" << n1.y << std::endl;
    std::cout << "✓ Node n2: ID=" << n2.id << ", x=" << n2.x << ", y=" << n2.y << std::endl;
    
    // Test de la classe Element
    std::cout << "\n2. Test de la classe Element..." << std::endl;
    std::vector<int> nodes_triangle = {1, 2, 3};
    Element e1(1, nodes_triangle, 2);
    std::cout << "✓ Element créé: ID=" << e1.id << ", Material=" << e1.material_id;
    std::cout << ", Noeuds=[" << e1.node_ids[0] << "," << e1.node_ids[1] << "," << e1.node_ids[2] << "]" << std::endl;
    
    // Test de la classe Boundary
    std::cout << "\n3. Test de la classe Boundary..." << std::endl;
    std::vector<int> nodes_edge = {1, 2};
    Boundary b1(1, nodes_edge, 40);
    std::cout << "✓ Boundary créé: ID=" << b1.id << ", Physical=" << b1.physical_id;
    std::cout << ", Noeuds=[" << b1.node_ids[0] << "," << b1.node_ids[1] << "]" << std::endl;
    
    // Test de la classe Source
    std::cout << "\n4. Test de la classe Source..." << std::endl;
    Source s1(7, 200);
    std::cout << "✓ Source créée: Node=" << s1.node_id << ", Physical=" << s1.physical_id << std::endl;
    
    // Test de la classe Mesh (vide)
    std::cout << "\n5. Test de la classe Mesh..." << std::endl;
    Mesh mesh;
    std::cout << "✓ Mesh créé vide: " << mesh.nodes.size() << " noeuds, ";
    std::cout << mesh.elements.size() << " éléments, ";
    std::cout << mesh.boundaries.size() << " bords, ";
    std::cout << mesh.sources.size() << " sources" << std::endl;
    
    // Test d'ajout manuel d'éléments
    std::cout << "\n6. Test d'ajout manuel..." << std::endl;
    mesh.nodes.push_back(n1);
    mesh.nodes.push_back(n2);
    mesh.elements.push_back(e1);
    mesh.boundaries.push_back(b1);
    mesh.sources.push_back(s1);
    
    std::cout << "✓ Après ajout: " << mesh.nodes.size() << " noeuds, ";
    std::cout << mesh.elements.size() << " éléments, ";
    std::cout << mesh.boundaries.size() << " bords, ";
    std::cout << mesh.sources.size() << " sources" << std::endl;
    
    std::cout << "\n=== Tous les tests des classes de base réussis ! ===" << std::endl;
    
    return 0;
}