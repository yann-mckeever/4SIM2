#include "../../Maillage.hpp"

int main() {
    std::cout << "=== Test de lecture du fichier AMDBA ===" << std::endl;
    
    Mesh mesh;
    
    // Test de lecture du maillage central du projet
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    
    // Vérification des données
    std::cout << "\n=== Vérification des données lues ===" << std::endl;
    std::cout << "Noeuds lus : " << mesh.nodes.size() << std::endl;
    std::cout << "Elements lus : " << mesh.elements.size() << std::endl;
    std::cout << "Boundaries lus : " << mesh.boundaries.size() << std::endl;
    std::cout << "Sources lues : " << mesh.sources.size() << std::endl;
    
    // Test d'accès aux premiers éléments
    if (!mesh.nodes.empty()) {
        std::cout << "\nPremier noeud : ID=" << mesh.nodes[0].id 
                  << ", x=" << mesh.nodes[0].x << ", y=" << mesh.nodes[0].y << std::endl;
    }
    
    if (!mesh.elements.empty()) {
        std::cout << "Premier élément : ID=" << mesh.elements[0].id 
                  << ", Matériau=" << mesh.elements[0].material_id
                  << ", Noeuds=" << mesh.elements[0].node_ids.size() << std::endl;
    }
    
    if (!mesh.boundaries.empty()) {
        std::cout << "Premier bord : ID=" << mesh.boundaries[0].id 
                  << ", Physical=" << mesh.boundaries[0].physical_id
                  << ", Noeuds=" << mesh.boundaries[0].node_ids.size() << std::endl;
    }
    
    if (!mesh.sources.empty()) {
        std::cout << "Première source : Node=" << mesh.sources[0].node_id 
                  << ", Physical=" << mesh.sources[0].physical_id << std::endl;
    }
    
    std::cout << "\n=== Test terminé ===" << std::endl;
    
    return 0;
}