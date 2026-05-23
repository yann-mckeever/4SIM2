#ifndef MATRICEPROFIL_HPP
#define MATRICEPROFIL_HPP

#include "Vecteur.hpp"
#include <vector>

class MatriceProfil {
public:
    int dim;                      // Taille de la matrice (nb de lignes/colonnes)
    std::vector<double> data;     // Stockage des valeurs du profil vecteur ligne qui stockes les valeurs selectionné par méthode stockées profils
    std::vector<int> index;       // Indices des éléments diagonaux dans 'data'

    // Le constructeur prend la dimension et un tableau de hauteurs de colonnes
    MatriceProfil(int d, const std::vector<int>& hauteurs);

    // Accesseurs de base
    int getDim() const { return dim; }
    
    // Pour l'assemblage : ajoute une valeur à la position (i,j)
    // On suppose i <= j (partie supérieure)
    //L'élément A_ij (avec i<=j) se trouve à l'indice : index[j] - (j - i).
    void addElement(int i, int j, double val);

    // Produit Matrice-Vecteur : Y = A * X
    Vecteur operator*(const Vecteur& X) const;

    void zero();
};

#endif