#include "../../Maillage.hpp"
#include <iostream>

/**
 * Test des nouvelles fonctions clear() et printSummary()
 */

int main() {
    std::cout << "=== Test des fonctions de gestion mémoire ===" << std::endl;
    
    Mesh mesh;
    
    // Test 1: État initial
    std::cout << "\n1. État initial du maillage:" << std::endl;
    mesh.printSummary();
    
    // Test 2: Chargement d'un fichier
    std::cout << "\n2. Chargement du fichier AMDBA..." << std::endl;
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    mesh.printSummary();
    
    // Test 3: Nettoyage
    std::cout << "\n3. Nettoyage du maillage..." << std::endl;
    mesh.clear();
    mesh.printSummary();
    
    // Test 4: Rechargement après nettoyage
    std::cout << "\n4. Rechargement après nettoyage..." << std::endl;
    mesh.readFromAmdba("Maillages/Amdba/Maillage_mines.amdba");
    mesh.printSummary();
    
    std::cout << "\n=== Test terminé ===" << std::endl;
    return 0;
}