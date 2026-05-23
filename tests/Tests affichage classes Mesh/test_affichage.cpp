#include "../../Maillage.hpp"
#include <iostream>

/**
 * Test des fonctions d'affichage détaillé
 */

int main() {
    std::cout << "=== Test des fonctions d'affichage ===" << std::endl;
    
    Mesh mesh;
    
    // Test 1: Affichage sur maillage vide
    std::cout << "\n1. Affichage avec maillage vide:" << std::endl;
    mesh.printSummary();
    
    // Test 2: Chargement d'un petit maillage pour test
    std::cout << "\n2. Chargement du fichier AMDBA..." << std::endl;
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    
    // Test 3: Affichage du résumé
    std::cout << "\n3. Résumé du maillage:" << std::endl;
    mesh.printSummary();
    
    // Test 4: Affichage des premiers noeuds seulement (limitons l'affichage)
    std::cout << "\n4. Affichage des 10 premiers noeuds:" << std::endl;
    std::cout << "=== NOEUDS (premiers 10/" << mesh.nodes.size() << ") ===" << std::endl;
    std::cout << "Format: ID | X | Y" << std::endl;
    std::cout << std::string(40, '-') << std::endl;
    
    for (size_t i = 0; i < std::min(size_t(10), mesh.nodes.size()); ++i) {
        const auto& node = mesh.nodes[i];
        std::cout << node.id << " | " << node.x << " | " << node.y << std::endl;
    }
    
    // Test 5: Affichage des premiers éléments
    std::cout << "\n5. Affichage des 5 premiers éléments:" << std::endl;
    std::cout << "=== ÉLÉMENTS (premiers 5/" << mesh.elements.size() << ") ===" << std::endl;
    std::cout << "Format: ID | Noeuds [n1,n2,n3] | Matériau" << std::endl;
    std::cout << std::string(50, '-') << std::endl;
    
    for (size_t i = 0; i < std::min(size_t(5), mesh.elements.size()); ++i) {
        const auto& element = mesh.elements[i];
        std::cout << element.id << " | [";
        for (size_t j = 0; j < element.node_ids.size(); ++j) {
            std::cout << element.node_ids[j];
            if (j < element.node_ids.size() - 1) std::cout << ",";
        }
        std::cout << "] | " << element.material_id << std::endl;
    }
    
    // Test 6: Affichage de tous les bords (ils sont peu nombreux)
    std::cout << "\n6. Affichage des premiers bords:" << std::endl;
    std::cout << "=== BORDS (premiers 10/" << mesh.boundaries.size() << ") ===" << std::endl;
    std::cout << "Format: ID | Noeuds [n1,n2] | Physical_ID" << std::endl;
    std::cout << std::string(45, '-') << std::endl;
    
    for (size_t i = 0; i < std::min(size_t(10), mesh.boundaries.size()); ++i) {
        const auto& boundary = mesh.boundaries[i];
        std::cout << boundary.id << " | [";
        for (size_t j = 0; j < boundary.node_ids.size(); ++j) {
            std::cout << boundary.node_ids[j];
            if (j < boundary.node_ids.size() - 1) std::cout << ",";
        }
        std::cout << "] | " << boundary.physical_id << std::endl;
    }
    
    // Test 7: Affichage de toutes les sources
    std::cout << "\n7. Affichage des sources:" << std::endl;
    mesh.printSources();
    
    // Test 8: Démonstration des fonctions d'affichage complètes
    std::cout << "\n8. Pour afficher toutes les données, utilisez:" << std::endl;
    std::cout << "   - mesh.printNodes()      // Tous les noeuds" << std::endl;
    std::cout << "   - mesh.printElements()   // Tous les éléments" << std::endl;
    std::cout << "   - mesh.printBoundaries() // Tous les bords" << std::endl;
    std::cout << "   - mesh.printSources()    // Toutes les sources" << std::endl;
    std::cout << "   - mesh.printAll()        // Tout ensemble (ATTENTION: très long!)" << std::endl;
    
    std::cout << "\n=== Test d'affichage terminé ===" << std::endl;
    
    return 0;
}