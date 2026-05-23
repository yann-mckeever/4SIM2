// ============================================================
// PROGRAMME PRINCIPAL - SIMULATION DETECTION DE MINES
// ============================================================
// Usage: detection_mines <fichier.amdba> [options]
//
// Options:
//   --output <dir>     : Répertoire de sortie (défaut: results)
//   --steps <n>        : Nombre de pas de temps (défaut: 10000)
//   --dt <val>         : Pas de temps en secondes (défaut: 4e-7)
//   --stride <n>       : Écrire U_t.csv tous les N pas (défaut: 5)
//   --help             : Afficher cette aide
// ============================================================

#include <iostream>
#include <string>
#include <vector>
#include <fstream>
#include <cstdlib>
#ifdef _WIN32
#  include <direct.h>
#else
#  include <sys/stat.h>
#endif
#include "Vecteur.hpp"
#include "MatriceProfil.hpp"
#include "Maillage.hpp"

// Déclarations des fonctions de simulation (définies dans matrice_element_fini.cpp)
void runExplicitSimulation(const std::string& amdba_path,
                          const std::string& output_dir,
                          int steps,
                          double dt,
                          bool save_animation,
                          int animation_frames,
                          int ut_stride,
                          int source_node_override = -1);

void runStaticSimulation(const std::string& amdba_path,
                          const std::string& output_dir,
                          double force_amp);

// Fonction pour créer un répertoire (compatible macOS/Linux/Windows)
bool createDirectory(const std::string& path) {
#ifdef _WIN32
    return _mkdir(path.c_str()) == 0 || errno == EEXIST;
#else
    return mkdir(path.c_str(), 0755) == 0 || errno == EEXIST;
#endif
}

void printUsage(const char* prog_name) {
    std::cout << "============================================================\n";
    std::cout << "  SIMULATION DETECTION DE MINES - Elements Finis\n";
    std::cout << "============================================================\n\n";
    std::cout << "Usage: " << prog_name << " <fichier.amdba> [options]\n\n";
    std::cout << "Options:\n";
    std::cout << "  --output <dir>     : Répertoire de sortie (défaut: results)\n";
    std::cout << "  --steps <n>        : Nombre de pas de temps (défaut: 1000)\n";
    std::cout << "  --dt <val>         : Pas de temps en secondes (défaut: 1e-5)\n";
    std::cout << "  --animation <n>    : Générer n images pour animation (défaut: 0)\n";
    std::cout << "  --help             : Afficher cette aide\n\n";
    std::cout << "Exemples:\n";
    std::cout << "  " << prog_name << " Maillages/Amdba/Maillage_mines.amdba\n";
    std::cout << "  " << prog_name << " mesh.amdba --steps 2000 --dt 1e-6\n";
    std::cout << "  " << prog_name << " mesh.amdba --output simulation_01\n\n";
}

int main(int argc, char* argv[]) {
    // Paramètres par défaut
    std::string amdba_file = "";
    std::string output_dir = "results";
    int steps = 10000;
    double dt = 4.0e-7;  // CFL inradius: dt_max = 0.5*r_in/Vp_acier = 4.5e-7 s
    int animation_frames = 0;
    bool save_animation = false;
    bool run_static = false;
    int ut_stride = 5;
    int source_node_override = -1;  // -1 = utilise le SOURCES du maillage

    // Parse des arguments
    if (argc < 2) {
        printUsage(argv[0]);
        return 1;
    }

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];

        if (arg == "--help" || arg == "-h") {
            printUsage(argv[0]);
            return 0;
        }
        else if (arg == "--output" && i + 1 < argc) {
            output_dir = argv[++i];
        }
        else if (arg == "--steps" && i + 1 < argc) {
            steps = std::atoi(argv[++i]);
        }
        else if (arg == "--dt" && i + 1 < argc) {
            dt = std::atof(argv[++i]);
        }
        else if (arg == "--animation" && i + 1 < argc) {
            animation_frames = std::atoi(argv[++i]);
            save_animation = (animation_frames > 0);
        }
        else if (arg == "--stride" && i + 1 < argc) {
            ut_stride = std::atoi(argv[++i]);
        }
        else if (arg == "--source-node" && i + 1 < argc) {
            source_node_override = std::atoi(argv[++i]);
        }
        else if (arg == "--static") {
            run_static = true;
        }
        else if (amdba_file.empty() && arg[0] != '-') {
            amdba_file = arg;
        }
        else {
            std::cerr << "Argument inconnu ou manquant: " << arg << std::endl;
            printUsage(argv[0]);
            return 1;
        }
    }

    // Vérification du fichier d'entrée
    if (amdba_file.empty()) {
        std::cerr << "Erreur: Aucun fichier .amdba spécifié\n" << std::endl;
        printUsage(argv[0]);
        return 1;
    }

    std::ifstream test_file(amdba_file);
    if (!test_file.is_open()) {
        std::cerr << "Erreur: Impossible d'ouvrir le fichier: " << amdba_file << std::endl;
        return 1;
    }
    test_file.close();

    // Validation des paramètres
    if (steps <= 0) {
        std::cerr << "Erreur: Le nombre de pas doit être > 0" << std::endl;
        return 1;
    }
    if (dt <= 0.0) {
        std::cerr << "Erreur: Le pas de temps doit être > 0" << std::endl;
        return 1;
    }

    // Création du répertoire de sortie
    if (!createDirectory(output_dir)) {
        std::cerr << "Erreur: Impossible de créer le répertoire: " << output_dir << std::endl;
        return 1;
    }

    // Affichage des paramètres
    std::cout << "\n============================================================\n";
    std::cout << "  LANCEMENT DE LA SIMULATION\n";
    std::cout << "============================================================\n";
    std::cout << "Fichier maillage     : " << amdba_file << "\n";
    std::cout << "Répertoire sortie    : " << output_dir << "\n";
    std::cout << "Nombre de pas temps  : " << steps << "\n";
    std::cout << "Pas de temps (dt)    : " << dt << " s\n";
    std::cout << "Temps total simulé   : " << steps * dt << " s\n";
    std::cout << "Stride U_t.csv       : 1 ligne / " << ut_stride << " pas\n";
    if (source_node_override >= 0) {
        std::cout << "Noeud source         : " << source_node_override << " (override)\n";
    }
    if (run_static) {
        std::cout << "Mode statique        : OUI\n";
    }
    if (save_animation) {
        std::cout << "Animation            : " << animation_frames << " images\n";
    }
    std::cout << "============================================================\n\n";

    // Lancement de la simulation
    std::cout << "Démarrage de la simulation...\n" << std::endl;

    try {
        if (run_static) {
            std::cout << "Lancement simulation statique...\n" << std::endl;
            runStaticSimulation(amdba_file, output_dir, 1.0e3);
        }

        std::cout << "Lancement simulation dynamique...\n" << std::endl;
        runExplicitSimulation(amdba_file, output_dir, steps, dt, save_animation, animation_frames, ut_stride, source_node_override);

        std::cout << "\n============================================================\n";
        std::cout << "  SIMULATION TERMINÉE AVEC SUCCÈS\n";
        std::cout << "============================================================\n";
        std::cout << "\nFichiers générés dans: " << output_dir << "/\n";
        std::cout << "  - U_t.csv           : Déplacements temporels\n";
        std::cout << "  - disp.csv          : Déplacement final (dynamique)\n";
        if (run_static)
            std::cout << "  - disp_static.csv   : Déplacement statique\n";
        if (save_animation) {
            std::cout << "  - disp_###.csv      : Déplacements pour animation\n";
        }
        std::cout << "\nVisualisation Python:\n";
        std::cout << "  python dectection_mines.py --mesh <fichier.amdba> --ut " << output_dir << "/U_t.csv\n";
        std::cout << "\n";

        return 0;
    }
    catch (const std::exception& e) {
        std::cerr << "\n\nERREUR LORS DE LA SIMULATION:\n";
        std::cerr << e.what() << std::endl;
        return 1;
    }
}
