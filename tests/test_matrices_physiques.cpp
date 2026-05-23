#include <iostream>
#include <vector>
#include <cmath>
#include <algorithm>

#include "../Maillage.hpp"
#include "../MatriceProfil.hpp"
#include "../Vecteur.hpp"

typedef std::vector<std::vector<double>> MatriceLoc;

MatriceLoc MatriceElementaireRigidite(const Node& p1, const Node& p2, const Node& p3,
                                      double lambda, double mu);
MatriceLoc MatriceElementaireMasse(const Node& p1, const Node& p2, const Node& p3,
                                   double rho);

static double norm_inf(const Vecteur& v) {
    double m = 0.0;
    for (int i = 0; i < v.getDim(); ++i) {
        m = std::max(m, std::abs(v(i)));
    }
    return m;
}

static double dot(const Vecteur& a, const Vecteur& b) {
    double s = 0.0;
    for (int i = 0; i < a.getDim(); ++i) {
        s += a(i) * b(i);
    }
    return s;
}

static MatriceProfil buildProfileMatrixFromDense(const MatriceLoc& A) {
    const int n = static_cast<int>(A.size());
    std::vector<int> heights(n, 1);

    for (int j = 0; j < n; ++j) {
        int min_i = j;
        for (int i = 0; i <= j; ++i) {
            if (std::abs(A[i][j]) > 1e-15) {
                min_i = i;
                break;
            }
        }
        heights[j] = j - min_i + 1;
    }

    MatriceProfil M(n, heights);
    for (int i = 0; i < n; ++i) {
        for (int j = i; j < n; ++j) {
            if (std::abs(A[i][j]) > 0.0) {
                M.addElement(i, j, A[i][j]);
            }
        }
    }
    return M;
}

int main() {
    const double lambda = 2.0e9;
    const double mu = 1.0e9;
    const double rho = 2000.0;
    const double tol = 1e-8;

    Node p1(1, 0.0, 0.0);
    Node p2(2, 1.0, 0.0);
    Node p3(3, 0.0, 1.0);

    MatriceLoc Ke = MatriceElementaireRigidite(p1, p2, p3, lambda, mu);
    MatriceLoc Me = MatriceElementaireMasse(p1, p2, p3, rho);

    MatriceProfil K = buildProfileMatrixFromDense(Ke);
    MatriceProfil M = buildProfileMatrixFromDense(Me);

    Vecteur u_const(6);
    for (int i = 0; i < 6; ++i) {
        u_const(i) = 1.0;
    }

    Vecteur Ku = K * u_const;
    double ku_inf = norm_inf(Ku);

    Vecteur Mu = M * u_const;
    double uT_K_u = dot(u_const, Ku);
    double uT_M_u = dot(u_const, Mu);

    Vecteur u_zero(6);
    Vecteur M0 = M * u_zero;
    double zero_mass_norm = norm_inf(M0);

    std::cout << "=== Test propriétés physiques K/M (triangle P1) ===\n";
    std::cout << "||K*1||_inf = " << ku_inf << "\n";
    std::cout << "1^T K 1    = " << uT_K_u << "\n";
    std::cout << "1^T M 1    = " << uT_M_u << "\n";
    std::cout << "||M*0||_inf = " << zero_mass_norm << "\n";

    bool ok = true;

    if (ku_inf > tol) {
        std::cerr << "ECHEC: K*1 n'est pas proche de 0." << std::endl;
        ok = false;
    }

    if (std::abs(uT_K_u) > tol) {
        std::cerr << "ECHEC: 1^T K 1 n'est pas proche de 0." << std::endl;
        ok = false;
    }

    if (uT_M_u <= 0.0) {
        std::cerr << "ECHEC: 1^T M 1 doit etre strictement positif." << std::endl;
        ok = false;
    }

    if (zero_mass_norm > tol) {
        std::cerr << "ECHEC: M*0 doit etre nul." << std::endl;
        ok = false;
    }

    if (!ok) {
        std::cerr << "\nResultat: TEST KO" << std::endl;
        return 1;
    }

    std::cout << "\nResultat: TEST OK" << std::endl;
    return 0;
}
