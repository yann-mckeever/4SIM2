#include "Vecteur.hpp"
#include <cassert>

Vecteur::Vecteur(int d) : dim(d), data(d, 0.0) {}

// On obtient la valeur i du vecteur qu'on peut appeler avec v(i)
double& Vecteur::operator()(int i) {
    assert(i >= 0 && i < dim);
    return data[i];
}

// Idem mais on ne peut pas modifier : lecture seule
double Vecteur::operator()(int i) const {
    assert(i >= 0 && i < dim);
    return data[i];
}

void Vecteur::zero() {
    for(int i=0;i<dim;i++){
        data[i]=0;
    };
}

// Opérateurs d'assignation à privilégier dès que possible car trois fois moins de temps (on écrira U+=V au lieu de U=U+V)
Vecteur& Vecteur::operator+=(const Vecteur& V) {
    assert(dim == V.dim);
    for (int i = 0; i < dim; ++i) data[i] += V.data[i];
    return *this;
}

Vecteur& Vecteur::operator-=(const Vecteur& V) {
    assert(dim == V.dim);
    for (int i = 0; i < dim; ++i) data[i] -= V.data[i];
    return *this;
}

Vecteur& Vecteur::operator*=(double a) {
    for (int i = 0; i < dim; ++i) data[i] *= a;
    return *this;
}

// Opérateurs binaires
Vecteur operator+(Vecteur V1, const Vecteur& V2) {
    V1 += V2;
    return V1;
}

Vecteur operator-(Vecteur V1, const Vecteur& V2) {
    V1 -= V2;
    return V1;
}

Vecteur operator*(double a, Vecteur V1) {
    V1 *= a;
    return V1;
}

Vecteur operator*(Vecteur V1, double a) {
    return a * V1;
}

void Vecteur::afficher() const {
    std::cout << "[ ";
    for (double val : data) std::cout << val << " ";
    std::cout << "]\n";
}