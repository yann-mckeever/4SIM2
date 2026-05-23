#include "Maillage.hpp"
#include "MatriceProfil.hpp"
#include <vector>
#include <cmath>
#include <iostream>
#include <algorithm>
#include <cmath>
#include "Vecteur.hpp"
#include <fstream>
#include <unordered_map>

#include <vector>
#include <algorithm>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

// ============================================================
// Propriétés par matériau  (doit correspondre à dectection_mines.py)
//   1 = TERRE    lambda=2e9   mu=1e9    rho=2500
//   2 = ROCHE    lambda=8e9   mu=3e9    rho=2600
//   3 = MINE     lambda=100e9 mu=80e9   rho=7800  (acier)
// ============================================================
struct MatProps { double lam, mu, rho; };

static MatProps getMatProps(int material_id) {
    switch (material_id) {
        case 2:  return {8.0e9,   3.0e9,  2600.0};
        case 3:  return {100.0e9, 80.0e9, 7800.0};
        default: return {2.0e9,   1.0e9,  2500.0};  // terre
    }
}

//sort 3 trois fichier: U en fonction du temps, disp le champ de déplacement final, 
//et un  fichier disp_###.csv pour l'animation 


std::vector<int> calculerHauteurs(const Mesh& m) {
    // Le nombre de ddl est 2 fois le nombre de noeuds
    int nbNodes = m.nodes.size();
    int nbDdl = 2 * nbNodes;
    
    // 1. Initialisation : chaque ddl pointe vers lui-même au départ
    // ddl_plus_haut[j] stockera l'indice i le plus petit tel que Kij != 0
    std::vector<int> ddl_plus_haut(nbDdl);
    for (int i = 0; i < nbDdl; ++i) {
        ddl_plus_haut[i] = i;
    }

    // 2. Analyse de la connectivité via les éléments (triangles)
    for (const auto& elm : m.elements) {
        // Pour chaque élément, on extrait tous les DDL concernés (6 pour un triangle)
        std::vector<int> local_ddls;
        for (int node_id : elm.node_ids) {
            // Note : On suppose que node_id est l'indice 0-based dans le vecteur m.nodes
            local_ddls.push_back(2 * node_id);     // ddl ux
            local_ddls.push_back(2 * node_id + 1); // ddl uy
        }

        // On regarde toutes les interactions possibles (i, j) dans l'élément
        for (int i : local_ddls) {
            for (int j : local_ddls) {
                // Pour la matrice profil (triangle supérieur), on s'intéresse à i < j
                if (i < j) {
                    if (i < ddl_plus_haut[j]) {
                        ddl_plus_haut[j] = i;
                    }
                }
            }
        }
    }

    for (const auto& bnd : m.boundaries) {
    std::vector<int> local_ddls;
    for (int node_id : bnd.node_ids) {
        local_ddls.push_back(2 * node_id);
        local_ddls.push_back(2 * node_id + 1);
    }
    for (int i : local_ddls) {
        for (int j : local_ddls) {
            if (i < j && i < ddl_plus_haut[j])
                ddl_plus_haut[j] = i;
        }
    }
}

    // 3. Conversion en hauteurs pour le constructeur de MatriceProfil
    std::vector<int> hauteurs(nbDdl);
    for (int j = 0; j < nbDdl; ++j) {
        hauteurs[j] = j - ddl_plus_haut[j] + 1;
    }

    return hauteurs;
}


using namespace std;


enum TypeBord {
    BORD_LATERAL, 
    BORD_FOND 
};

typedef std::vector<std::vector<double>> MatriceLoc;
typedef std::vector<double> VecteurLoc;

void calculGeometrieTriangle(const Node& p1, const Node& p2, const Node& p3, 
                             double& aire, std::vector<double>& dN_dx, std::vector<double>& dN_dy) {
    // Calcul du déterminant de la matrice Jacobienne (2 * Aire)
    double detJ = (p2.x - p1.x) * (p3.y - p1.y) - (p3.x - p1.x) * (p2.y - p1.y);
    aire = 0.5 * std::abs(detJ); 
    double invDet = 1.0 / detJ;

    dN_dx.assign(3, 0.0); 
    dN_dy.assign(3, 0.0);
    
    // Gradients des fonctions de forme P1
    dN_dx[0] = (p2.y - p3.y) * invDet;
    dN_dy[0] = (p3.x - p2.x) * invDet;
    
    dN_dx[1] = (p3.y - p1.y) * invDet;
    dN_dy[1] = (p1.x - p3.x) * invDet;
    
    dN_dx[2] = (p1.y - p2.y) * invDet;
    dN_dy[2] = (p2.x - p1.x) * invDet;
}


MatriceLoc MatriceElementaireRigidite(const Node& p1, const Node& p2, const Node& p3,
                                      double lambda, double mu) {
    double aire;
    std::vector<double> dN_dx, dN_dy;
    calculGeometrieTriangle(p1, p2, p3, aire, dN_dx, dN_dy);

    MatriceLoc Ke(6, std::vector<double>(6, 0.0));

    for (int i = 0; i < 3; ++i) {
        for (int j = 0; j < 3; ++j) {
            // Indices pour u_x et u_y
            int ix = 2*i; int iy = 2*i + 1;
            int jx = 2*j; int jy = 2*j + 1;

            double dxi = dN_dx[i]; double dyi = dN_dy[i];
            double dxj = dN_dx[j]; double dyj = dN_dy[j];

            // Formule de l'élasticité linéaire (Loi de Hooke)
            // Kxx = (lambda + 2mu)*dxi*dxj + mu*dyi*dyj
            //On est en P1 donc gradients constants donc l'intégrale est seulement l'aire*intégrande
            Ke[ix][jx] = aire * ((lambda + 2.0*mu) * dxi * dxj + mu * dyi * dyj);
            // Kyy = (lambda + 2mu)*dyi*dyj + mu*dxi*dxj
            Ke[iy][jy] = aire * ((lambda + 2.0*mu) * dyi * dyj + mu * dxi * dxj);
            // Kxy = lambda*dxi*dyj + mu*dyi*dxj
            Ke[ix][jy] = aire * (lambda * dxi * dyj + mu * dyi * dxj);
            // Kyx = lambda*dyi*dxj + mu*dxi*dyj
            Ke[iy][jx] = aire * (lambda * dyi * dxj + mu * dxi * dyj);
        }
    }
    return Ke;
}


MatriceLoc MatriceElementaireMasse(const Node& p1, const Node& p2, const Node& p3,
                                      double rho) {
    // Recalcul rapide de l'aire pour la masse
    double detJ = (p2.x - p1.x) * (p3.y - p1.y) - (p3.x - p1.x) * (p2.y - p1.y);
    double aire = 0.5 * abs(detJ);

    MatriceLoc M_el(6, vector<double>(6, 0.0));

    // Formule P1 exacte : (rho * Aire / 12) * (2 si i==j, 1 sinon)
    double coeff = (rho * aire) / 12.0;

    for (int a = 0; a < 3; ++a) {
        for (int b = 0; b < 3; ++b) {
            double valeur;
            if (a == b) {
                valeur = 2.0 * coeff;
            } else {
                valeur = 1.0 * coeff;
            }
            
            // DDL X (indices pairs)
            M_el[2*a][2*b] = valeur;
            // DDL Y (indices impairs)
            M_el[2*a+1][2*b+1] = valeur;
        }
    }

    return M_el;
}

// =============================================================================
// 3. MATRICE D'AMORTISSEMENT DE BORD (T_el) - 4x4
// =============================================================================
MatriceLoc MatriceElementaireBord(const Node& p1, const Node& p2,
                                     double rho, double lambda, double mu,
                                     TypeBord type) {
    
    double Vs = sqrt(mu / rho);
    double Vp = sqrt((lambda + 2.0 * mu) / rho);

    // Matrice A diagonale selon le type de bord
    double A_xx, A_yy;

    if (type == BORD_LATERAL) { // Sigma +/-
        A_xx = Vp; A_yy = Vs;
    } else { // Sigma f (Fond)
        A_xx = Vs; A_yy = Vp;
    }

    double L = sqrt(pow(p2.x - p1.x, 2) + pow(p2.y - p1.y, 2));
    
    MatriceLoc T_el(4, vector<double>(4, 0.0));
    double fact = (rho * L) / 6.0;

    for (int i = 0; i < 2; ++i) {
        for (int j = 0; j < 2; ++j) {
            double w = (i == j) ? 2.0 : 1.0;
            
            T_el[2*i][2*j]     = fact * w * A_xx;
            T_el[2*i+1][2*j+1] = fact * w * A_yy;
        }
    }

    return T_el;
}




void assemblerRigiditeGlobale(const Mesh& m, MatriceProfil& K_globale) {
    K_globale.zero();

    for (const auto& elm : m.elements) {
        MatProps p = getMatProps(elm.material_id);
        const Node& n1 = m.nodes[elm.node_ids[0]];
        const Node& n2 = m.nodes[elm.node_ids[1]];
        const Node& n3 = m.nodes[elm.node_ids[2]];

        MatriceLoc Ke = MatriceElementaireRigidite(n1, n2, n3, p.lam, p.mu);

        // 3. Assemblage dans le profil global (triangle supérieur seulement)
        //    IMPORTANT : j_loc >= i_loc — chaque paire visitée UNE SEULE fois,
        //    car addElement stocke en triangle sup. et operator* exploite la symétrie.
        for (int i_loc = 0; i_loc < 3; ++i_loc) {
            for (int j_loc = i_loc; j_loc < 3; ++j_loc) {
                int idI = elm.node_ids[i_loc];
                int idJ = elm.node_ids[j_loc];

                K_globale.addElement(2*idI,   2*idJ,   Ke[2*i_loc][2*j_loc]);     // Kxx
                K_globale.addElement(2*idI+1, 2*idJ+1, Ke[2*i_loc+1][2*j_loc+1]); // Kyy
                K_globale.addElement(2*idI,   2*idJ+1, Ke[2*i_loc][2*j_loc+1]);   // Kxy
                if (i_loc != j_loc) {
                    // Kyx : position profil distincte de Kxy seulement si idI ≠ idJ
                    K_globale.addElement(2*idI+1, 2*idJ, Ke[2*i_loc+1][2*j_loc]); // Kyx
                }
            }
        }
    }
}



void assemblerMasseGlobale(const Mesh& m, MatriceProfil& M_globale) {
    M_globale.zero();

    for (const auto& elm : m.elements) {
        MatProps p = getMatProps(elm.material_id);
        const Node& n1 = m.nodes[elm.node_ids[0]];
        const Node& n2 = m.nodes[elm.node_ids[1]];
        const Node& n3 = m.nodes[elm.node_ids[2]];
        MatriceLoc Me = MatriceElementaireMasse(n1, n2, n3, p.rho);

        // 3. Injection dans la MatriceProfil Globale (triangle supérieur)
        for (int i_loc = 0; i_loc < 3; ++i_loc) {
            for (int j_loc = i_loc; j_loc < 3; ++j_loc) {
                int idI = elm.node_ids[i_loc];
                int idJ = elm.node_ids[j_loc];

                M_globale.addElement(2*idI,   2*idJ,   Me[2*i_loc][2*j_loc]);     // Bloc Masse Ux
                M_globale.addElement(2*idI+1, 2*idJ+1, Me[2*i_loc+1][2*j_loc+1]); // Bloc Masse Uy
            }
        }
    }
}

void assemblerAmortissementGlobal(const Mesh& m, MatriceProfil& T_globale) {
    // 1. Initialisation
    T_globale.zero();

    // 2. Boucle sur les frontières (arêtes de bord)
    //    Seuls les VRAIS bords du domaine reçoivent une CL absorbante :
    //      20, 30 = bords latéraux gauche/droit
    //      40     = fond
    //    On ignore 10 (surface libre) et 100 (interface interne terre/roche)
    for (const auto& bnd : m.boundaries) {
        if (bnd.physical_id != 20 && bnd.physical_id != 30 && bnd.physical_id != 40)
            continue;

        const Node& n1 = m.nodes[bnd.node_ids[0]];
        const Node& n2 = m.nodes[bnd.node_ids[1]];

        // Propriétés matériaux selon la position (roche sous y=1, terre au-dessus)
        double y_avg = 0.5 * (n1.y + n2.y);
        MatProps mp = getMatProps(y_avg < 1.0 ? 2 : 1);

        TypeBord type = (bnd.physical_id == 20 || bnd.physical_id == 30)
                        ? BORD_LATERAL : BORD_FOND;

        MatriceLoc Te = MatriceElementaireBord(n1, n2, mp.rho, mp.lam, mp.mu, type);

        // 4. Injection dans la MatriceProfil Globale
        // On a 2 sommets (indices locaux 0 et 1)
        // Assemblage triangle supérieur : chaque paire visitée une seule fois
        for (int i_loc = 0; i_loc < 2; ++i_loc) {
            for (int j_loc = i_loc; j_loc < 2; ++j_loc) {
                int idI = bnd.node_ids[i_loc];
                int idJ = bnd.node_ids[j_loc];

                int glob_ix = 2 * idI;     int glob_iy = 2 * idI + 1;
                int glob_jx = 2 * idJ;     int glob_jy = 2 * idJ + 1;

                T_globale.addElement(glob_ix, glob_jx, Te[2*i_loc][2*j_loc]);
                T_globale.addElement(glob_iy, glob_jy, Te[2*i_loc+1][2*j_loc+1]);
            }
        }
    }
}


Vecteur condenser_masse(const MatriceProfil& M, int dim) {
    Vecteur D(dim);
    // Pour chaque colonne j, on parcourt le profil stocké
    for (int j = 0; j < dim; ++j) {
        int h_j = (j == 0) ? M.index[0]+1 : M.index[j]-M.index[j-1];
        for (int k = 0; k < h_j; ++k) {
            int i = j - k;
            double val = M.data[M.index[j] - k];
            D(j) += val;      // contribution colonne j
            if (i != j) D(i) += val;  // symétrie
        }
    }
    return D;
}

static bool remapMeshIndices(Mesh& mesh) {
    std::unordered_map<int, int> id_to_index;
    id_to_index.reserve(mesh.nodes.size());

    for (size_t i = 0; i < mesh.nodes.size(); ++i) {
        id_to_index[mesh.nodes[i].id] = static_cast<int>(i);
    }

    for (auto& elem : mesh.elements) {
        for (auto& node_id : elem.node_ids) {
            auto it = id_to_index.find(node_id);
            if (it == id_to_index.end()) {
                std::cerr << "Erreur: noeud ID " << node_id << " introuvable dans TRIANGLES." << std::endl;
                return false;
            }
            node_id = it->second;
        }
    }

    for (auto& boundary : mesh.boundaries) {
        for (auto& node_id : boundary.node_ids) {
            auto it = id_to_index.find(node_id);
            if (it == id_to_index.end()) {
                std::cerr << "Erreur: noeud ID " << node_id << " introuvable dans BORDS." << std::endl;
                return false;
            }
            node_id = it->second;
        }
    }

    for (auto& source : mesh.sources) {
        auto it = id_to_index.find(source.node_id);
        if (it == id_to_index.end()) {
            std::cerr << "Erreur: noeud source ID " << source.node_id << " introuvable." << std::endl;
            return false;
        }
        source.node_id = it->second;
    }

    return true;
}

static void writeDispCsv(const Mesh& mesh, const Vecteur& U, const std::string& path) {
    std::ofstream out(path);
    if (!out.is_open()) {
        std::cerr << "Erreur: impossible d'ouvrir " << path << " en ecriture." << std::endl;
        return;
    }

    out << "id,ux,uy\n";
    for (size_t i = 0; i < mesh.nodes.size(); ++i) {
        out << mesh.nodes[i].id << "," << U(2 * static_cast<int>(i)) << "," << U(2 * static_cast<int>(i) + 1) << "\n";
    }
}

static void writeDispCsvNumbered(const Mesh& mesh, const Vecteur& U, const std::string& output_dir, int frame) {
    char filename[256];
    std::snprintf(filename, sizeof(filename), "%s/disp_%03d.csv", output_dir.c_str(), frame);
    writeDispCsv(mesh, U, filename);
}

void runExplicitSimulation(const std::string& amdba_path,
                           const std::string& output_dir,
                           int steps,
                           double dt,
                           bool save_animation,
                           int animation_frames,
                           int ut_stride,
                           int source_node_override) {
    Mesh mesh;
    mesh.readFromAmdba(amdba_path);
    if (mesh.nodes.empty() || mesh.elements.empty()) {
        std::cerr << "Erreur: maillage vide ou non charge: " << amdba_path << std::endl;
        return;
    }

    if (!remapMeshIndices(mesh)) {
        std::cerr << "Erreur: echec remap des indices de noeuds" << std::endl;
        return;
    }

    if (steps <= 0 || dt <= 0.0) {
        std::cerr << "Erreur: steps et dt doivent etre strictement positifs" << std::endl;
        return;
    }

    int dim = static_cast<int>(mesh.nodes.size()) * 2;
    std::vector<int> heights = calculerHauteurs(mesh);

    MatriceProfil K(dim, heights);
    MatriceProfil M(dim, heights);
    MatriceProfil T(dim, heights);

    // Les propriétés sont maintenant lues par élément dans les assembleurs
    assemblerRigiditeGlobale(mesh, K);
    assemblerMasseGlobale(mesh, M);
    assemblerAmortissementGlobal(mesh, T);

    Vecteur D = condenser_masse(M, dim);
    for (int i = 0; i < dim; ++i) {
        if (D(i) <= 0.0) {
            D(i) = 1.0;
        }
    }

    // Condensation de T : on travaille avec T diagonal (row-sum lumping)
    // pour le schéma centré en vitesse (inconditionnellement stable en amortissement)
    Vecteur T_lump = condenser_masse(T, dim);

    // --- Diagnostic : D_min ---
    {
        double D_min = D(0);
        for (int i = 1; i < dim; ++i)
            if (D(i) < D_min) D_min = D(i);
        std::cout << "  D_min = " << D_min << std::endl;
    }

    // --- CFL : borne de Gershgorin sur omega_max = sqrt(max eig D^{-1}K) ---
    //     Garantie conservative : omega² ≤ max_i  (sum_j |K(i,j)|) / D(i)
    {
        // 1. Calculer la somme absolue par ligne de K via le stockage profil
        std::vector<double> row_abs(dim, 0.0);
        for (int j = 0; j < dim; ++j) {
            // Diagonale
            row_abs[j] += std::abs(K.data[K.index[j]]);
            int h_j = (j == 0) ? K.index[0] + 1 : K.index[j] - K.index[j - 1];
            // Éléments extra-diagonaux dans la colonne j
            for (int k = 1; k < h_j; ++k) {
                int i_row = j - k;
                double val = std::abs(K.data[K.index[j] - k]);
                row_abs[i_row] += val;   // ligne i_row, colonne j
                row_abs[j]     += val;   // ligne j,     colonne i_row (symétrie)
            }
        }
        // 2. Borne de Gershgorin : omega²_max ≤ max_i row_abs(i)/D(i)
        double omega2_gersh = 0.0;
        int worst_dof = 0;
        for (int i = 0; i < dim; ++i) {
            double w = row_abs[i] / D(i);
            if (w > omega2_gersh) { omega2_gersh = w; worst_dof = i; }
        }
        double omega_max = std::sqrt(omega2_gersh);
        double dt_max_cfl = 2.0 / omega_max;
        std::cout << "  omega_max (Gershgorin) = " << omega_max
                  << "  dt_max = " << dt_max_cfl << " s"
                  << "  (worst DOF " << worst_dof << ")" << std::endl;
        // Ajustement automatique avec marge de sécurité 20%
        if (dt > 0.8 * dt_max_cfl) {
            dt = 0.5 * dt_max_cfl;   // marge très large car Gershgorin surestime
            std::cout << "  ** dt ajuste automatiquement a " << dt << " s **" << std::endl;
        }
    }

    Vecteur U_prev(dim); // U_0
    Vecteur U_curr(dim); // U_1
    Vecteur U_next(dim);
    Vecteur F(dim);

    int source_node = 0;
    if (source_node_override >= 0) {
        // Cherche l'indice du nœud dont l'ID original == source_node_override
        bool found = false;
        for (size_t i = 0; i < mesh.nodes.size(); ++i) {
            if (mesh.nodes[i].id == source_node_override) {
                source_node = static_cast<int>(i);
                found = true;
                break;
            }
        }
        if (!found) {
            std::cerr << "Avertissement: noeud source " << source_node_override
                      << " non trouve, utilisation du noeud SOURCES du maillage." << std::endl;
            if (!mesh.sources.empty()) source_node = mesh.sources[0].node_id;
        }
    } else if (!mesh.sources.empty()) {
        source_node = mesh.sources[0].node_id;
    }
    int dof_source = std::min(dim - 1, 2 * source_node + 1);

    // Paramètres source – Ricker wavelet-like (sinus modulé par Gaussienne)
    // f0  = fréquence porteuse  →  λ_terre ≈ Vp_terre / f0 ≈ 1265/1000 ≈ 1.27 m
    // t0  = centre de l'enveloppe Gaussienne (doit être > 3τ pour partir de ~0)
    // tau = demi-largeur ⇒ impulsion finit à ~t0 + 3τ = 1.1 ms
    // écho attendu (mine à ~0.56 m) : Δt ≈ 2*0.56/1265 ≈ 0.89 ms → arrive vers 1.4 ms
    double f0  = 1000.0;   // 1 kHz
    double t0  = 5.0e-4;   // centre à 0.5 ms
    double tau = 2.0e-4;   // largeur Gauss ± 0.2 ms (fin impulsion ~1.1 ms)
    double amp = 1.0e3;

    // Aucun encastrement Dirichlet : les bords absorbants (matrice T) gèrent
    // les sorties aux bords latéraux et au fond. La surface est libre.

    int frames = (save_animation && animation_frames > 0) ? animation_frames : 0;
    int frame_interval = (frames > 0) ? std::max(1, steps / frames) : 0;
    int frame_count = 0;

    std::ofstream u_time_file;
    u_time_file.open(output_dir + "/U_t.csv");
    if (!u_time_file.is_open()) {
        std::cerr << "Erreur: impossible d'ouvrir " << output_dir << "/U_t.csv en ecriture." << std::endl;
        return;
    }
    u_time_file << "step,time,node_id,ux,uy\n";

    for (size_t i = 0; i < mesh.nodes.size(); ++i) {
        u_time_file << 0 << "," << 0.0 << "," << mesh.nodes[i].id << ","
                    << U_prev(2 * static_cast<int>(i)) << "," << U_prev(2 * static_cast<int>(i) + 1) << "\n";
    }
    if (steps > 1) {
        for (size_t i = 0; i < mesh.nodes.size(); ++i) {
            u_time_file << 1 << "," << dt << "," << mesh.nodes[i].id << ","
                        << U_curr(2 * static_cast<int>(i)) << "," << U_curr(2 * static_cast<int>(i) + 1) << "\n";
        }
    }

    for (int k = 1; k < steps; ++k) {
        double t = k * dt;

        F.zero();
        double pulse = std::sin(2.0 * M_PI * f0 * t) * std::exp(-((t - t0) * (t - t0)) / (tau * tau));
        F(dof_source) = amp * pulse;

        Vecteur KU = K * U_curr;

        // Schéma saute-mouton centré avec amortissement diagonal
        //   (D/dt² + T_L/(2dt)) U^{n+1} = F - K*U^n
        //          + D/dt² (2U^n - U^{n-1}) + T_L/(2dt) U^{n-1}
        for (int i = 0; i < dim; ++i) {
            double a = D(i) / (dt * dt);
            double b = T_lump(i) / (2.0 * dt);
            double rhs = F(i) - KU(i)
                       + a * (2.0 * U_curr(i) - U_prev(i))
                       + b * U_prev(i);
            U_next(i) = rhs / (a + b);
        }

        if ((k + 1) % ut_stride == 0 || k == steps - 1) {
            for (size_t n = 0; n < mesh.nodes.size(); ++n) {
                u_time_file << (k + 1) << "," << (t + dt) << "," << mesh.nodes[n].id << ","
                            << U_next(2 * static_cast<int>(n)) << "," << U_next(2 * static_cast<int>(n) + 1) << "\n";
            }
        }

        if (frames > 0 && ((k % frame_interval) == 0 || k == steps - 1)) {
            writeDispCsvNumbered(mesh, U_next, output_dir, frame_count);
            frame_count++;
        }

        U_prev = U_curr;
        U_curr = U_next;
    }

    u_time_file.close();
    writeDispCsv(mesh, U_curr, output_dir + "/disp.csv");

    std::cout << "  Export temporel: " << output_dir << "/U_t.csv" << std::endl;
    if (frames > 0) {
        std::cout << "  Export animation: " << frame_count << " fichiers disp_###.csv" << std::endl;
    }
}

// ============================================================
// SOLVEUR GRADIENT CONJUGUÉ (K sym. déf. pos. avec CL Dirichlet)
// ============================================================
static Vecteur conjugateGradient(const MatriceProfil& K, const Vecteur& b,
                                  const std::vector<bool>& fixed, int maxIter, double tol) {
    int n = K.dim;
    Vecteur x(n);        // solution initiale x = 0
    Vecteur r = b;       // r = b - K*x = b
    // Applique Dirichlet sur r
    for (int i = 0; i < n; ++i) if (fixed[i]) r(i) = 0.0;

    Vecteur p = r;
    double rr = 0.0;
    for (int i = 0; i < n; ++i) rr += r(i) * r(i);

    for (int iter = 0; iter < maxIter; ++iter) {
        if (rr < tol * tol) break;
        Vecteur Kp = K * p;
        for (int i = 0; i < n; ++i) if (fixed[i]) Kp(i) = p(i); // CL Dirichlet dans Kp
        double pKp = 0.0;
        for (int i = 0; i < n; ++i) pKp += p(i) * Kp(i);
        if (std::abs(pKp) < 1e-300) break;
        double alpha = rr / pKp;
        double rr_new = 0.0;
        for (int i = 0; i < n; ++i) {
            x(i) += alpha * p(i);
            r(i) -= alpha * Kp(i);
            if (fixed[i]) r(i) = 0.0;
            rr_new += r(i) * r(i);
        }
        double beta = rr_new / rr;
        for (int i = 0; i < n; ++i) p(i) = r(i) + beta * p(i);
        rr = rr_new;
        if (iter % 200 == 0)
            std::cout << "  CG iter " << iter << "  ||r|| = " << std::sqrt(rr) << std::endl;
    }
    return x;
}

// ============================================================
// SIMULATION STATIQUE  –  résout K * U = F_statique
// F_statique = charge unité verticale (Uy) au noeud source
// CL Dirichlet : noeuds à y = y_min encastrés
// ============================================================
void runStaticSimulation(const std::string& amdba_path,
                          const std::string& output_dir,
                          double force_amp) {
    Mesh mesh;
    mesh.readFromAmdba(amdba_path);
    if (mesh.nodes.empty() || mesh.elements.empty()) {
        std::cerr << "Erreur: maillage vide : " << amdba_path << std::endl;
        return;
    }
    if (!remapMeshIndices(mesh)) return;

    int dim = static_cast<int>(mesh.nodes.size()) * 2;
    std::vector<int> heights = calculerHauteurs(mesh);
    MatriceProfil K(dim, heights);
    assemblerRigiditeGlobale(mesh, K);

    // Second membre : force verticale (Uy) au noeud source
    Vecteur F(dim);
    int source_node = mesh.sources.empty() ? 0 : mesh.sources[0].node_id;
    int dof_src = std::min(dim - 1, 2 * source_node + 1);
    F(dof_src) = force_amp;

    // Conditions de Dirichlet : encastrement au fond (y_min)
    double y_min = mesh.nodes[0].y;
    for (const auto& nd : mesh.nodes) if (nd.y < y_min) y_min = nd.y;
    const double eps = 1e-10 * (std::abs(y_min) + 1.0);

    std::vector<bool> fixed(dim, false);
    for (size_t i = 0; i < mesh.nodes.size(); ++i) {
        if (std::abs(mesh.nodes[i].y - y_min) < eps) {
            fixed[2*i]   = true;
            fixed[2*i+1] = true;
            F(2*i)   = 0.0;
            F(2*i+1) = 0.0;
        }
    }
    // Diagonale modifiée pour Dirichlet dans le produit K*p du CG
    // (géré directement dans conjugateGradient)

    std::cout << "  Solveur GC (dim=" << dim << ") ..." << std::flush;
    Vecteur U = conjugateGradient(K, F, fixed, 5 * dim, 1e-9);
    std::cout << " OK" << std::endl;

    writeDispCsv(mesh, U, output_dir + "/disp_static.csv");
    std::cout << "  Export statique  : " << output_dir << "/disp_static.csv" << std::endl;
}

void runExplicitSimulation(const std::string& amdba_path,
                           const std::string& output_dir,
                           int steps,
                           double dt) {
    runExplicitSimulation(amdba_path, output_dir, steps, dt, false, 0, 1, -1);
}
