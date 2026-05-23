#include "MatriceProfil.hpp"
#include <cassert>

MatriceProfil::MatriceProfil(int d, const std::vector<int>& hauteurs) : dim(d) {
    index.resize(dim);
    int position_courante = 0;

    for (int j = 0; j < dim; ++j) {
        // hauteurs[j] est le nombre d'éléments stockés dans la colonne j
        // La hauteur de la colonne j inclut la diagonale
        position_courante += hauteurs[j];
        index[j] = position_courante - 1; // L'index pointe sur la diagonale
    }

    // On alloue le vecteur data avec la taille totale calculée
    data.resize(position_courante, 0.0);
}

void MatriceProfil::zero() {
    std::fill(data.begin(), data.end(), 0.0);
}

// i = ligne, j = colonne. On stocke le triangle supérieur (i <= j)
void MatriceProfil::addElement(int i, int j, double val_ajoutee) {
    if (i > j) std::swap(i, j); // Force la symétrie si l'utilisateur se trompe
    int h_j; //h_j = nombre d’éléments stockés dans la colonne j
    if (j == 0) {
        h_j = index[0] + 1;
    } else {
        h_j = index[j] - index[j-1];
    }
    int debut_colonne_j = index[j] - h_j + 1;
    // L'élément A(i,j) est à la position : diagonale_j - (j - i)
    int pos = index[j] - (j - i);

    // Vérification que l'élément est bien dans le profil alloué
    if (pos >= debut_colonne_j) {
        data[pos] += val_ajoutee;
    }
    else {
    // En mode debug uniquement
    std::cout << "[MatriceProfil] WARN: élément ("
              << i << "," << j << ") hors profil donc ignoré!\n";
            }
}

Vecteur MatriceProfil::operator*(const Vecteur& X) const {
    assert(dim == X.getDim());
    Vecteur Y(dim);

    for (int j = 0; j < dim; ++j) {
        // 1. Contribution de la diagonale
        Y(j) += data[index[j]] * X(j);

        // 2. Contribution des éléments strictement au-dessus de la diagonale
        int h_j; //h_j = nombre d’éléments stockés dans la colonne j
        if (j == 0) {
            h_j = index[0] + 1;
        } else {
            h_j = index[j] - index[j-1];
        }
        
        for (int k = 1; k < h_j; ++k) {
            int i = j - k; // Indice de ligne
            double val_Aij = data[index[j] - k];
            
            Y(i) += val_Aij * X(j); // Partie normale
            Y(j) += val_Aij * X(i); // Partie symétrique
        }
    }
    return Y;
}