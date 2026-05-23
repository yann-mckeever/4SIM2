#ifndef MAILLAGE_HPP
#define MAILLAGE_HPP
#include <vector>
#include <string>
#include <fstream>
#include <iostream>

struct Point {
    double x;
    double y;
    Point() : x(0.0), y(0.0) {}
    Point(double abs, double ord) : x(abs), y(ord) {}
};



class Node {
    public:
        int id;
        double x,y;
        Node(int identifiant, double abs, double ord) : id(identifiant), x(abs), y(ord) {}
};

class Element {
    public:
        int id;
        std::vector<int> node_ids; 
        int material_id;
        Element(int identifiant, const std::vector<int>& nodes, int mat_id)
            : id(identifiant), node_ids(nodes), material_id(mat_id) {}
};

class Boundary{
    public:
        int id;
        std::vector<int> node_ids;
        int physical_id;
        int material_id;  // Nouvel attribut similaire à Element
        Boundary(int identifiant, const std::vector<int>& nodes, int phys_id, int mat_id = 0)
            : id(identifiant), node_ids(nodes), physical_id(phys_id), material_id(mat_id) {}
};


class Source {
    public:
        int node_id;
        int physical_id;
        Source(int n_id, int phys_id) : node_id(n_id), physical_id(phys_id) {}
};

class Mesh{
    public:
        std::vector<Node> nodes;
        std::vector<Element> elements;
        std::vector<Boundary> boundaries;
        std::vector<Source> sources;

        void readFromAmdba(const std::string& filename);
        void clear();                    // Nouvelle fonction pour vider toutes les données
        void printSummary() const;       // Nouvelle fonction pour afficher un résumé
        
        // Fonctions d'affichage détaillé
        void printNodes() const;         // Afficher tous les noeuds
        void printElements() const;      // Afficher tous les éléments
        void printBoundaries() const;    // Afficher tous les bords
        void printSources() const;       // Afficher toutes les sources
        void printAll() const;           // Afficher toutes les données
        
        // Fonctions d'analyse topologique
        bool isOnBoundary(int node_id) const;                    // Vérifie si un nœud est sur le bord
        std::vector<int> getAdjacentNodes(int node_id) const;     // Retourne tous les nœuds adjacents
        std::vector<int> getBoundaryAdjacentNodes(int node_id) const; // Retourne les nœuds adjacents sur le bord
    
};



#endif