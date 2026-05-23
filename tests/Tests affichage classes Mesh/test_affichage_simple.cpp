#include "../../Maillage.hpp"
#include <iostream>

/**
 * Test simple des fonctions d'affichage sans interaction
 */

int main() {
    std::cout << "=== Test simple des fonctions d'affichage ===" << std::endl;
    
    Mesh mesh;
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    
    std::cout << "\n1. Résumé:" << std::endl;
    mesh.printSummary();
    
    std::cout << "\n2. Toutes les sources:" << std::endl;
    mesh.printSources();
    
    std::cout << "\n3. Les 5 premiers bords:" << std::endl;
    std::cout << "=== BORDS (5 premiers) ===" << std::endl;
    std::cout << "Format: ID | Noeuds [n1,n2] | Physical_ID" << std::endl;
    std::cout << std::string(45, '-') << std::endl;
    
    for (size_t i = 0; i < std::min(size_t(5), mesh.boundaries.size()); ++i) {
        const auto& boundary = mesh.boundaries[i];
        std::cout << boundary.id << " | [";
        for (size_t j = 0; j < boundary.node_ids.size(); ++j) {
            std::cout << boundary.node_ids[j];
            if (j < boundary.node_ids.size() - 1) std::cout << ",";
        }
        std::cout << "] | " << boundary.physical_id << std::endl;
    }
    
    std::cout << "\n=== Fonctions disponibles ===" << std::endl;
    std::cout << "Pour afficher toutes les données (ATTENTION: très long!):" << std::endl;
    std::cout << "- mesh.printNodes()      // Affiche tous les " << mesh.nodes.size() << " noeuds" << std::endl;
    std::cout << "- mesh.printElements()   // Affiche tous les " << mesh.elements.size() << " éléments" << std::endl;
    std::cout << "- mesh.printBoundaries() // Affiche tous les " << mesh.boundaries.size() << " bords" << std::endl;
    std::cout << "- mesh.printSources()    // Affiche toutes les " << mesh.sources.size() << " sources" << std::endl;
    std::cout << "- mesh.printAll()        // Affiche TOUT en une fois" << std::endl;
    
    std::cout << "\n=== Test terminé ===" << std::endl;
    return 0;
}