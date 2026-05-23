#ifndef VECTEUR_HPP
#define VECTEUR_HPP

#include <vector>
#include <iostream>
#include <string>

class Vecteur {
public:
    int dim;
    std::vector<double> data; 
    Vecteur(int d = 0);
    
    // Pas besoin de destructeur ni de constructeur par recopie explicite c'esr std::vector qui gère ça
    //On créé juste un constructeur pour un vecteur de taille d pour gérer la dimension comme on veut

    // Accesseurs
    int getDim() const { return dim; }
    double& operator()(int i);
    double operator()(int i) const;

    // Opérateurs de calcul
    Vecteur& operator+=(const Vecteur& V);
    Vecteur& operator-=(const Vecteur& V);
    Vecteur& operator*=(double a);

    // Amis pour les opérations binaires
    friend Vecteur operator+(Vecteur V1, const Vecteur& V2);
    friend Vecteur operator-(Vecteur V1, const Vecteur& V2);
    friend Vecteur operator*(double a, Vecteur V1);
    friend Vecteur operator*(Vecteur V1, double a);

    void zero();
    void afficher() const;
};

#endif