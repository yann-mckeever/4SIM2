#include "../../Maillage.hpp"
#include <iostream>
#include <fstream>
#include <set>

/**
 * Test complet du système de maillage
 * - Lecture d'un fichier AMDBA
 * - Vérification de la cohérence des données
 * - Tests de performance basiques
 */

void printSummary(const Mesh& mesh) {
    std::cout << "Résumé du maillage:" << std::endl;
    std::cout << "  - Noeuds: " << mesh.nodes.size() << std::endl;
    std::cout << "  - Éléments: " << mesh.elements.size() << std::endl;
    std::cout << "  - Bords: " << mesh.boundaries.size() << std::endl;
    std::cout << "  - Sources: " << mesh.sources.size() << std::endl;
}

bool checkMeshConsistency(const Mesh& mesh) {
    std::cout << "\nVérification de la cohérence du maillage..." << std::endl;
    
    // Vérifier que tous les éléments référencent des noeuds existants
    int max_node_id = 0;
    for (const auto& node : mesh.nodes) {
        if (node.id > max_node_id) max_node_id = node.id;
    }
    
    for (const auto& element : mesh.elements) {
        for (int node_id : element.node_ids) {
            if (node_id > max_node_id) {
                std::cout << "❌ Élément " << element.id << " référence un noeud inexistant: " << node_id << std::endl;
                return false;
            }
        }
    }
    
    // Vérifier que tous les bords référencent des noeuds existants
    for (const auto& boundary : mesh.boundaries) {
        for (int node_id : boundary.node_ids) {
            if (node_id > max_node_id) {
                std::cout << "❌ Bord " << boundary.id << " référence un noeud inexistant: " << node_id << std::endl;
                return false;
            }
        }
    }
    
    // Vérifier que toutes les sources référencent des noeuds existants
    for (const auto& source : mesh.sources) {
        if (source.node_id > max_node_id) {
            std::cout << "❌ Source référence un noeud inexistant: " << source.node_id << std::endl;
            return false;
        }
    }
    
    std::cout << "✓ Cohérence du maillage vérifiée" << std::endl;
    return true;
}

void showSampleData(const Mesh& mesh) {
    std::cout << "\nÉchantillon des données:" << std::endl;
    
    // Afficher quelques noeuds
    std::cout << "Premiers noeuds:" << std::endl;
    for (size_t i = 0; i < std::min(size_t(3), mesh.nodes.size()); ++i) {
        const auto& node = mesh.nodes[i];
        std::cout << "  Node " << node.id << ": (" << node.x << ", " << node.y << ")" << std::endl;
    }
    
    // Afficher quelques éléments
    std::cout << "Premiers éléments:" << std::endl;
    for (size_t i = 0; i < std::min(size_t(3), mesh.elements.size()); ++i) {
        const auto& elem = mesh.elements[i];
        std::cout << "  Element " << elem.id << ": noeuds=[";
        for (size_t j = 0; j < elem.node_ids.size(); ++j) {
            std::cout << elem.node_ids[j];
            if (j < elem.node_ids.size()-1) std::cout << ",";
        }
        std::cout << "], matériau=" << elem.material_id << std::endl;
    }
    
    // Afficher quelques bords
    if (!mesh.boundaries.empty()) {
        std::cout << "Premiers bords:" << std::endl;
        for (size_t i = 0; i < std::min(size_t(3), mesh.boundaries.size()); ++i) {
            const auto& bound = mesh.boundaries[i];
            std::cout << "  Boundary " << bound.id << ": noeuds=[";
            for (size_t j = 0; j < bound.node_ids.size(); ++j) {
                std::cout << bound.node_ids[j];
                if (j < bound.node_ids.size()-1) std::cout << ",";
            }
            std::cout << "], physical=" << bound.physical_id << std::endl;
        }
    }
    
    // Afficher toutes les sources
    if (!mesh.sources.empty()) {
        std::cout << "Sources:" << std::endl;
        for (const auto& source : mesh.sources) {
            std::cout << "  Source: node=" << source.node_id << ", physical=" << source.physical_id << std::endl;
        }
    }
}

int main() {
    std::cout << "=== Test complet du système de maillage ===" << std::endl;
    
    Mesh mesh;
    const char* mesh_path = "Maillages/Amdba/Maillage_mines.amdba";
    
    // Test 1: Lecture du fichier AMDBA
    std::cout << "\n1. Test de lecture du fichier AMDBA..." << std::endl;
    
    // Vérifier si le fichier existe
    std::ifstream file(mesh_path);
    if (!file.is_open()) {
        std::cout << "❌ Fichier " << mesh_path << " non trouvé" << std::endl;
        return 1;
    }
    file.close();
    mesh.readFromAmdba(mesh_path);
    
    // Test 2: Vérification des données chargées
    std::cout << "\n2. Vérification des données chargées..." << std::endl;
    printSummary(mesh);
    
    if (mesh.nodes.empty()) {
        std::cout << "❌ Aucun noeud chargé" << std::endl;
        return 1;
    }
    
    std::cout << "✓ Données chargées avec succès" << std::endl;
    
    // Test 3: Vérification de la cohérence
    if (!checkMeshConsistency(mesh)) {
        return 1;
    }
    
    // Test 4: Affichage d'échantillons
    showSampleData(mesh);
    
    // Test 5: Statistiques
    std::cout << "\nStatistiques du maillage:" << std::endl;
    
    // Compter les matériaux différents
    std::set<int> materials;
    for (const auto& elem : mesh.elements) {
        materials.insert(elem.material_id);
    }
    std::cout << "  - Matériaux différents: " << materials.size() << std::endl;
    
    // Compter les physical_id différents
    std::set<int> physical_ids;
    for (const auto& bound : mesh.boundaries) {
        physical_ids.insert(bound.physical_id);
    }
    for (const auto& source : mesh.sources) {
        physical_ids.insert(source.physical_id);
    }
    std::cout << "  - Physical IDs différents: " << physical_ids.size() << std::endl;
    
    std::cout << "\n=== Test complet terminé avec succès ! ===" << std::endl;
    
    return 0;
}