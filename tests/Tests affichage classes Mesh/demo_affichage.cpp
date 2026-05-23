#include "../../Maillage.hpp"
#include <iostream>
#include <map>

/**
 * Démonstration des fonctions d'affichage complet
 * ATTENTION: Ce test affiche BEAUCOUP de données !
 */

void affichagePersonnalise(const Mesh& mesh) {
    std::cout << "=== AFFICHAGE PERSONNALISÉ ===" << std::endl;
    
    // Affichage de quelques noeuds clés
    std::cout << "\nNoeuds aux coins du domaine:" << std::endl;
    std::cout << "Format: ID | X | Y" << std::endl;
    std::cout << std::string(25, '-') << std::endl;
    
    for (const auto& node : mesh.nodes) {
        // Afficher les noeuds aux coins (coordonnées spéciales)
        if ((node.x == 0.0 && node.y == 0.0) ||  // Coin bas-gauche
            (node.x == 3.0 && node.y == 0.0) ||  // Coin bas-droite  
            (node.x == 0.0 && node.y == 2.0) ||  // Coin haut-gauche
            (node.x == 3.0 && node.y == 2.0)) {  // Coin haut-droite
            std::cout << node.id << " | " << node.x << " | " << node.y << std::endl;
        }
    }
    
    // Compter les matériaux
    std::cout << "\nStatistiques par matériau:" << std::endl;
    std::map<int, int> materiau_count;
    for (const auto& elem : mesh.elements) {
        materiau_count[elem.material_id]++;
    }
    
    for (const auto& pair : materiau_count) {
        std::cout << "Matériau " << pair.first << ": " << pair.second << " éléments" << std::endl;
    }
    
    // Compter les types de bords
    std::cout << "\nStatistiques des bords par Physical_ID:" << std::endl;
    std::map<int, int> physid_count;
    for (const auto& bound : mesh.boundaries) {
        physid_count[bound.physical_id]++;
    }
    
    for (const auto& pair : physid_count) {
        std::cout << "Physical_ID " << pair.first << ": " << pair.second << " bords" << std::endl;
    }
}

int main() {
    std::cout << "=== Démonstration d'affichage complet ===" << std::endl;
    
    Mesh mesh;
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    
    char choix;
    std::cout << "\nQuel affichage souhaitez-vous voir ?" << std::endl;
    std::cout << "1. Résumé (r)" << std::endl;
    std::cout << "2. Tous les noeuds (n) - ATTENTION: 824 lignes !" << std::endl;
    std::cout << "3. Tous les éléments (e) - ATTENTION: 1578 lignes !" << std::endl;
    std::cout << "4. Tous les bords (b)" << std::endl;
    std::cout << "5. Toutes les sources (s)" << std::endl;
    std::cout << "6. Affichage personnalisé (p)" << std::endl;
    std::cout << "7. TOUT (a) - ATTENTION: Très long !" << std::endl;
    std::cout << "Votre choix : ";
    std::cin >> choix;
    
    std::cout << std::endl;
    
    switch(choix) {
        case 'r':
            mesh.printSummary();
            break;
        case 'n':
            mesh.printNodes();
            break;
        case 'e':
            mesh.printElements();
            break;
        case 'b':
            mesh.printBoundaries();
            break;
        case 's':
            mesh.printSources();
            break;
        case 'p':
            affichagePersonnalise(mesh);
            break;
        case 'a':
            std::cout << "Affichage complet en cours..." << std::endl;
            mesh.printAll();
            break;
        default:
            std::cout << "Choix invalide, affichage du résumé par défaut:" << std::endl;
            mesh.printSummary();
    }
    
    std::cout << "\n=== Démonstration terminée ===" << std::endl;
    return 0;
}