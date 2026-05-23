// =============================================================================
// test_matrices.cpp  —  Tests unitaires des matrices éléments finis
// Compiler : g++ -std=c++17 -o test_matrices test_matrices.cpp
//            matrice_element_fini.cpp Maillage.cpp MatriceProfil.cpp Vecteur.cpp
// Lancer   : ./test_matrices
// =============================================================================

#include <iostream>
#include <cmath>
#include <cassert>
#include <vector>
#include "Maillage.hpp"
#include "MatriceProfil.hpp"
#include "Vecteur.hpp"
#include "matrice_element_fini.hpp"

// Petite macro pour afficher PASS/FAIL
#define CHECK(condition, message)                               \
    do {                                                        \
        if (condition) {                                        \
            std::cout << "  [PASS] " << message << "\n";       \
        } else {                                                \
            std::cout << "  [FAIL] " << message << "\n";       \
            all_pass = false;                                   \
        }                                                       \
    } while(0)

// Produit matrice locale × vecteur (6 composantes)
static std::vector<double> mulLoc6(const MatriceLoc& A, const std::vector<double>& x) {
    std::vector<double> y(6, 0.0);
    for (int i = 0; i < 6; i++)
        for (int j = 0; j < 6; j++)
            y[i] += A[i][j] * x[j];
    return y;
}

// Norme L2 d'un vecteur std
static double norme(const std::vector<double>& v) {
    double s = 0;
    for (double x : v) s += x*x;
    return std::sqrt(s);
}

// =============================================================================
// TEST 1 — Matrice de masse élémentaire sur triangle de référence
// Triangle : (0,0), (1,0), (0,1)  →  Aire = 0.5
// Avec rho = 1 :  M_e = (1*0.5/12) * [[2,1,1],[1,2,1],[1,1,2]] par composante
// Propriétés à vérifier :
//   - Somme de chaque ligne = rho*Aire/3 = 1/6
//   - Trace = rho*Aire/2 = 0.25   (pour les 3 ddl ux, idem pour uy)
//   - Symétrie
// =============================================================================
bool test_masse_elementaire() {
    std::cout << "\n--- TEST 1 : Masse elementaire ---\n";
    bool all_pass = true;

    Node p1(0, 0.0, 0.0);
    Node p2(1, 1.0, 0.0);
    Node p3(2, 0.0, 1.0);
    double rho = 1.0;

    MatriceLoc Me = MatriceElementaireMasse(p1, p2, p3, rho);

    // Vérification symétrie
    bool symetrique = true;
    for (int i = 0; i < 6; i++)
        for (int j = 0; j < 6; j++)
            if (std::abs(Me[i][j] - Me[j][i]) > 1e-14) symetrique = false;
    CHECK(symetrique, "Me est symetrique");

    // Somme de la ligne 0 (ddl ux du nœud 0) = rho*Aire/3 = 1/6
    double somme_ligne0 = 0;
    for (int j = 0; j < 6; j++) somme_ligne0 += Me[0][j];
    CHECK(std::abs(somme_ligne0 - 1.0/6.0) < 1e-14,
          "Somme ligne 0 = rho*Aire/3 = 1/6");

    // Coefficient diagonal (nœud 0, ux) = 2*rho*Aire/12 = rho*Aire/6
    CHECK(std::abs(Me[0][0] - rho*0.5/6.0) < 1e-14,
          "Coefficient diagonal Me[0][0] = rho*Aire/6");

    // Coefficient hors-diagonal (nœud 0→1, même composante) = rho*Aire/12
    CHECK(std::abs(Me[0][2] - rho*0.5/12.0) < 1e-14,
          "Coefficient hors-diag Me[0][2] = rho*Aire/12");

    // Termes croisés ux/uy doivent être nuls
    CHECK(std::abs(Me[0][1]) < 1e-14, "Terme croise ux/uy = 0");

    return all_pass;
}

// =============================================================================
// TEST 2 — Matrice de rigidité élémentaire : modes rigides dans le noyau
// K_e * u_rigide = 0  pour :
//   - Translation x : u = [1,0, 1,0, 1,0]
//   - Translation y : u = [0,1, 0,1, 0,1]
//   - Rotation (approximation linéaire) : u_i = [-y_i, x_i]
// =============================================================================
bool test_rigidite_modes_rigides() {
    std::cout << "\n--- TEST 2 : Rigidite — modes rigides dans le noyau ---\n";
    bool all_pass = true;

    Node p1(0, 0.0, 0.0);
    Node p2(1, 2.0, 0.5);   // triangle quelconque
    Node p3(2, 0.3, 1.8);
    double lambda = 8.0e9, mu = 6.0e9;

    MatriceLoc Ke = MatriceElementaireRigidite(p1, p2, p3, lambda, mu);

    // Translation x
    std::vector<double> u_tx = {1,0, 1,0, 1,0};
    auto Ku_tx = mulLoc6(Ke, u_tx);
    CHECK(norme(Ku_tx) / (mu * 1.0) < 1e-8, "K_e * translation_x ≈ 0");

    // Translation y
    std::vector<double> u_ty = {0,1, 0,1, 0,1};
    auto Ku_ty = mulLoc6(Ke, u_ty);
    CHECK(norme(Ku_ty) / (mu * 1.0) < 1e-8, "K_e * translation_y ≈ 0");

    // Rotation : u_i = (-y_i, x_i)
    std::vector<double> u_rot = {
        -p1.y, p1.x,
        -p2.y, p2.x,
        -p3.y, p3.x
    };
    auto Ku_rot = mulLoc6(Ke, u_rot);
    CHECK(norme(Ku_rot) / (mu * 1.0) < 1e-6, "K_e * rotation ≈ 0");

    // Symétrie (seuil relatif car les valeurs sont de l'ordre de µ*Aire ~ 1e9)
    bool symetrique = true;
    double max_val = 0.0;
    for (int i = 0; i < 6; i++)
        for (int j = 0; j < 6; j++)
            max_val = std::max(max_val, std::abs(Ke[i][j]));
    double tol = 1e-10 * max_val;
    for (int i = 0; i < 6; i++)
        for (int j = 0; j < 6; j++)
            if (std::abs(Ke[i][j] - Ke[j][i]) > tol) symetrique = false;
    CHECK(symetrique, "Ke est symetrique");

    return all_pass;
}

// =============================================================================
// TEST 3 — Assemblage : symétrie et masse totale sur un carré
// Carré [0,1]² découpé en 2 triangles, matériau uniforme (id=1, terre)
// Masse totale condensée attendue = 2 * rho_terre * aire_totale = 2 * 1800 * 1
// =============================================================================
bool test_assemblage_carre() {
    std::cout << "\n--- TEST 3 : Assemblage sur carre 1x1 ---\n";
    bool all_pass = true;

    Mesh m;
    m.nodes.emplace_back(0, 0.0, 0.0);
    m.nodes.emplace_back(1, 1.0, 0.0);
    m.nodes.emplace_back(2, 1.0, 1.0);
    m.nodes.emplace_back(3, 0.0, 1.0);
    m.elements.emplace_back(0, std::vector<int>{0,1,2}, 1); // terre
    m.elements.emplace_back(1, std::vector<int>{0,2,3}, 1);

    int dim = 8;
    auto h = calculerHauteurs(m);
    MatriceProfil K(dim, h), Mmat(dim, h);
    assemblerRigiditeGlobale(m, K);
    assemblerMasseGlobale(m, Mmat);

    // --- Masse totale ---
    Vecteur D = condenser_masse(Mmat, dim);
    double masse = 0;
    for (int i = 0; i < dim; i++) masse += D(i);
    double rho_t = 2500.0;
    double masse_attendue = 2.0 * rho_t * 1.0; // 2 composantes * rho * aire
    CHECK(std::abs(masse - masse_attendue) / masse_attendue < 1e-10,
          "Masse totale condensee = 2*rho*aire = " + std::to_string(masse_attendue)
          + " (obtenu " + std::to_string(masse) + ")");

    // --- K * translation_x = 0 ---
    Vecteur u_tx(dim);
    for (int i = 0; i < 4; i++) u_tx(2*i) = 1.0; // ux=1, uy=0
    Vecteur Ku = K * u_tx;
    // Norme relative : ||K*u|| / ||K||_F doit être ~0 (mode rigide)
    // On estime ||K||_F par le max de K*e_i
    Vecteur e0(dim); e0(0) = 1.0;
    Vecteur Ke0 = K * e0;
    double normK = 0; for (int i = 0; i < dim; i++) normK += Ke0(i)*Ke0(i);
    normK = std::sqrt(normK);
    double nKu = 0;
    for (int i = 0; i < dim; i++) nKu += Ku(i)*Ku(i);
    double err_rel = (normK > 0) ? std::sqrt(nKu) / normK : std::sqrt(nKu);
    CHECK(err_rel < 1e-8, "K * translation_x ≈ 0 (erreur relative = " + std::to_string(err_rel) + ")");

    // --- Symétrie de K : <v,Ku> = <u,Kv> ---
    Vecteur u(dim), v(dim);
    for (int i = 0; i < dim; i++) { u(i) = i+1.0; v(i) = dim-i; }
    Vecteur Ku2 = K*u, Kv = K*v;
    double vKu = 0, uKv = 0;
    for (int i = 0; i < dim; i++) { vKu += v(i)*Ku2(i); uKv += u(i)*Kv(i); }
    CHECK(std::abs(vKu - uKv) / (std::abs(vKu)+1e-30) < 1e-10,
          "<v,Ku> = <u,Kv>  (symetrie de K)");

    return all_pass;
}

// =============================================================================
// TEST 4 — Matrice d'amortissement de bord : définie positive
// Sur une arête de longueur 1 (bord fond), avec matériau terre :
//   T_e doit être semi-définie positive → <u, T_e*u> >= 0
// =============================================================================
bool test_amortissement_bord() {
    std::cout << "\n--- TEST 4 : Amortissement de bord ---\n";
    bool all_pass = true;

    Node p1(0, 0.0, 0.0);
    Node p2(1, 1.0, 0.0); // arête horizontale de longueur 1
    double rho = 1800.0, lambda = 0.6e9, mu = 0.3e9;

    MatriceLoc Te_fond    = MatriceElementaireBord(p1, p2, rho, lambda, mu, BORD_FOND);
    MatriceLoc Te_lateral = MatriceElementaireBord(p1, p2, rho, lambda, mu, BORD_LATERAL);

    // Semi-définie positive : <u, Te*u> >= 0
    std::vector<double> u_test = {1.0, 0.5, -0.3, 0.8};
    auto produit = [](const MatriceLoc& A, const std::vector<double>& x) {
        std::vector<double> y(4, 0.0);
        for (int i = 0; i < 4; i++)
            for (int j = 0; j < 4; j++)
                y[i] += A[i][j] * x[j];
        return y;
    };
    auto dot4 = [](const std::vector<double>& a, const std::vector<double>& b) {
        double s = 0; for (int i = 0; i < 4; i++) s += a[i]*b[i]; return s;
    };

    auto Tu_fond    = produit(Te_fond,    u_test);
    auto Tu_lateral = produit(Te_lateral, u_test);

    CHECK(dot4(u_test, Tu_fond)    >= 0, "<u, Te_fond*u> >= 0");
    CHECK(dot4(u_test, Tu_lateral) >= 0, "<u, Te_lateral*u> >= 0");

    // Longueur = 1, vérification du coefficient diagonal
    // T[0][0] = rho*L/6 * 2 * A_xx
    double Vp = std::sqrt((lambda + 2.0*mu) / rho);
    double Vs = std::sqrt(mu / rho);
    double T00_fond_attendu = rho * 1.0 / 6.0 * 2.0 * Vs; // fond : A_xx = Vs
    CHECK(std::abs(Te_fond[0][0] - T00_fond_attendu) / T00_fond_attendu < 1e-10,
          "Te_fond[0][0] = rho*L/3 * Vs");

    double T00_lat_attendu = rho * 1.0 / 6.0 * 2.0 * Vp; // latéral : A_xx = Vp
    CHECK(std::abs(Te_lateral[0][0] - T00_lat_attendu) / T00_lat_attendu < 1e-10,
          "Te_lateral[0][0] = rho*L/3 * Vp");

    return all_pass;
}

// =============================================================================
// MAIN
// =============================================================================
int main() {
    std::cout << "============================================\n";
    std::cout << "  TESTS UNITAIRES — MATRICES ELEMENTS FINIS\n";
    std::cout << "============================================\n";

    bool t1 = test_masse_elementaire();
    bool t2 = test_rigidite_modes_rigides();
    bool t3 = test_assemblage_carre();
    bool t4 = test_amortissement_bord();

    std::cout << "\n============================================\n";
    std::cout << "  RESUME\n";
    std::cout << "============================================\n";
    std::cout << "  Test 1 (masse elementaire)   : " << (t1 ? "PASS" : "FAIL") << "\n";
    std::cout << "  Test 2 (rigidite modes rig.) : " << (t2 ? "PASS" : "FAIL") << "\n";
    std::cout << "  Test 3 (assemblage carre)    : " << (t3 ? "PASS" : "FAIL") << "\n";
    std::cout << "  Test 4 (amortissement bord)  : " << (t4 ? "PASS" : "FAIL") << "\n";
    std::cout << "============================================\n";

    return (t1 && t2 && t3 && t4) ? 0 : 1;
}
