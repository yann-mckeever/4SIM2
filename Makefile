# ============================================================
# Makefile - Projet SIM202 Détection de Mines  (macOS / Linux)
# ============================================================

CXX      = g++
CXXFLAGS = -Wall -Wextra -std=c++17 -g -O2
LDFLAGS  =

OBJDIR    = obj
BINDIR    = bin
RESULTSDIR = results

ifeq ($(OS),Windows_NT)
PYTHON    ?= python
EXEEXT    = .exe
MKDIR_P   = if not exist "$(1)" mkdir "$(1)"
RM_RF     = if exist "$(1)" rmdir /s /q "$(1)"
else
PYTHON    ?= python3
EXEEXT    =
MKDIR_P   = mkdir -p "$(1)"
RM_RF     = rm -rf "$(1)"
endif

# ------------------------------
# Paramètres pipeline (override possible)
# Exemples:
#   make pipeline MESH=Maillages/Msh/cas_simple.msh
#   make simulate MESH=Maillages/Msh/maillage_mines.msh STEPS=4000 DT=5e-7
# ------------------------------
MESH         ?= Maillages/Msh/maillage_mines.msh
AMDBA        ?= Maillages/Amdba/$(basename $(notdir $(MESH))).amdba
OUTDIR       ?= $(RESULTSDIR)
STEPS        ?= 2000
DT           ?= 1e-6
STRIDE       ?= 5
ANIMATION    ?= 0
SCAN_STEPS   ?= 3000
SCAN_STRIDE  ?= 10
GIF_FRAMES   ?= 80
GIF_FPS      ?= 12
TEST_VISU_AMDBA ?= Maillages/Amdba/Maillage_mines.amdba
TEST_VISU_MSH   ?=

SOURCES    = Vecteur.cpp MatriceProfil.cpp Maillage.cpp matrice_element_fini.cpp main.cpp
OBJECTS    = $(patsubst %.cpp, $(OBJDIR)/%.o, $(SOURCES))
EXECUTABLE = $(BINDIR)/detection_mines$(EXEEXT)

TEST_BINDIR = tests/bin
TEST_OBJDIR = tests/obj
TEST_MESH_DIR = tests/Tests\ affichage\ classes\ Mesh
TEST_VISU_DIR = tests/Visualisation\ Maillage

TEST_BINARIES = \
	$(TEST_BINDIR)/test_matrices_physiques$(EXEEXT) \
	$(TEST_BINDIR)/test_lecture_amdba$(EXEEXT) \
	$(TEST_BINDIR)/test_maillage_complet$(EXEEXT) \
	$(TEST_BINDIR)/test_classes_base$(EXEEXT) \
	$(TEST_BINDIR)/test_gestion_memoire$(EXEEXT) \
	$(TEST_BINDIR)/test_affichage_simple$(EXEEXT) \
	$(TEST_BINDIR)/test_affichage$(EXEEXT)

# ============================================================
# RÈGLES PRINCIPALES
# ============================================================

all: $(EXECUTABLE)

# Création des répertoires (syntaxe POSIX)
directories:
	@$(call MKDIR_P,$(OBJDIR))
	@$(call MKDIR_P,$(BINDIR))
	@$(call MKDIR_P,$(RESULTSDIR))

test-directories:
	@$(call MKDIR_P,$(TEST_BINDIR))
	@$(call MKDIR_P,$(TEST_OBJDIR))

# Compilation des fichiers objets
$(OBJDIR)/%.o: %.cpp | directories
	@echo "[CC] $<"
	@$(CXX) $(CXXFLAGS) -c $< -o $@

# Liaison de l'exécutable
$(EXECUTABLE): $(OBJECTS)
	@echo "========================================"
	@echo "  CRÉATION EXÉCUTABLE"
	@echo "========================================"
	@$(CXX) $(CXXFLAGS) -o $@ $^ $(LDFLAGS)
	@echo "✓ Compilation réussie : $@"
	@echo "========================================"

# ============================================================
# EXÉCUTION
# ============================================================

run: $(EXECUTABLE)
	$(EXECUTABLE) Maillages/Amdba/Maillage_mines.amdba

run-long: $(EXECUTABLE)
	$(EXECUTABLE) Maillages/Amdba/Maillage_mines.amdba --steps 2000 --dt 1e-6

run-anim: $(EXECUTABLE)
	$(EXECUTABLE) Maillages/Amdba/Maillage_mines.amdba --animation 100

# ============================================================
# PIPELINE msh -> amdba -> simulation C++ -> post-traitement Python
# ============================================================

convert:
	$(if $(wildcard $(MESH)),,$(error Erreur: maillage msh introuvable: $(MESH)))
	@$(call MKDIR_P,$(dir $(AMDBA)))
	@echo "[CONVERT] $(MESH) -> $(AMDBA)"
	@$(PYTHON) msh_vers_amdba.py "$(MESH)" "$(AMDBA)"

simulate: all convert | directories
	@$(call MKDIR_P,$(OUTDIR))
	@echo "[SIMULATE] mesh=$(AMDBA), out=$(OUTDIR), steps=$(STEPS), dt=$(DT), stride=$(STRIDE)"
	@$(EXECUTABLE) "$(AMDBA)" --output "$(OUTDIR)" --steps $(STEPS) --dt $(DT) --stride $(STRIDE) --animation $(ANIMATION)

visualize: simulate
	@echo "[PYTHON] Visualisation depuis CSV (U_t.csv, disp.csv)"
	@$(PYTHON) dectection_mines.py --mesh "$(AMDBA)" --ut "$(OUTDIR)/U_t.csv" --disp "$(OUTDIR)/disp.csv" --out "$(OUTDIR)"

gif: simulate
	@echo "[PYTHON] GIF propagation onde (norme u = unorm)"
	@$(PYTHON) dectection_mines.py --mesh "$(AMDBA)" --ut "$(OUTDIR)/U_t.csv" --disp "$(OUTDIR)/disp.csv" --out "$(OUTDIR)" --snap-comp unorm --anim --anim-frames $(GIF_FRAMES) --anim-fps $(GIF_FPS)

scan: simulate
	@echo "[PYTHON] Scan de surface"
	@$(PYTHON) dectection_mines.py --scan --mesh "$(AMDBA)" --ut "$(OUTDIR)/U_t.csv" --out "$(OUTDIR)" --dt $(DT) --scan-steps $(SCAN_STEPS) --scan-stride $(SCAN_STRIDE)

pipeline: visualize

pipeline-gif: gif

pipeline-scan: scan

# ============================================================
# TESTS CENTRALISÉS (plus de makefile dans les sous-dossiers)
# ============================================================

tests-build: test-directories $(TEST_BINARIES)

$(TEST_BINDIR)/test_matrices_physiques$(EXEEXT): tests/test_matrices_physiques.cpp Maillage.cpp MatriceProfil.cpp Vecteur.cpp matrice_element_fini.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ $^

$(TEST_BINDIR)/test_lecture_amdba$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_lecture_amdba.cpp" Maillage.cpp

$(TEST_BINDIR)/test_maillage_complet$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_maillage_complet.cpp" Maillage.cpp

$(TEST_BINDIR)/test_classes_base$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_classes_base.cpp" Maillage.cpp

$(TEST_BINDIR)/test_gestion_memoire$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_gestion_memoire.cpp" Maillage.cpp

$(TEST_BINDIR)/test_affichage_simple$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_affichage_simple.cpp" Maillage.cpp

$(TEST_BINDIR)/test_affichage$(EXEEXT): Maillage.cpp
	@echo "[TEST-CC] $@"
	@$(CXX) $(CXXFLAGS) -I. -o $@ "tests/Tests affichage classes Mesh/test_affichage.cpp" Maillage.cpp

test-cpp: tests-build
	@echo "=== Exécution des tests C++ ==="
	@$(TEST_BINDIR)/test_matrices_physiques$(EXEEXT)
	@$(TEST_BINDIR)/test_lecture_amdba$(EXEEXT)
	@$(TEST_BINDIR)/test_classes_base$(EXEEXT)
	@$(TEST_BINDIR)/test_maillage_complet$(EXEEXT)
	@$(TEST_BINDIR)/test_gestion_memoire$(EXEEXT)
	@$(TEST_BINDIR)/test_affichage_simple$(EXEEXT)
	@$(TEST_BINDIR)/test_affichage$(EXEEXT)

test-python:
	@echo "=== Exécution des tests Python ==="
	@$(PYTHON) "tests/Visualisation Maillage/test_visualization.py" --amdba "$(TEST_VISU_AMDBA)"

test-python-msh:
	$(if $(strip $(TEST_VISU_MSH)),,$(error Erreur: renseigner TEST_VISU_MSH=...))
	@echo "=== Exécution des tests Python (msh -> amdba) ==="
	@$(call MKDIR_P,$(dir $(TEST_VISU_AMDBA)))
	@echo "[CONVERT-TEST] $(TEST_VISU_MSH) -> $(TEST_VISU_AMDBA)"
	@$(PYTHON) msh_vers_amdba.py "$(TEST_VISU_MSH)" "$(TEST_VISU_AMDBA)"
	@$(PYTHON) "tests/Visualisation Maillage/test_visualization.py" --amdba "$(TEST_VISU_AMDBA)"

test-all: test-cpp test-python

test: test-all

# ============================================================
# NETTOYAGE
# ============================================================

clean:
	@echo "Nettoyage..."
	@$(call RM_RF,$(OBJDIR))
	@$(call RM_RF,$(BINDIR))
	@echo "✓ Nettoyage terminé"

clean-all: clean
	@$(call RM_RF,$(RESULTSDIR))
	@$(call RM_RF,$(TEST_BINDIR))
	@$(call RM_RF,$(TEST_OBJDIR))
	@$(call RM_RF,tests/Tests affichage classes Mesh/bin)
	@$(call RM_RF,tests/Tests affichage classes Mesh/obj)
	@$(call RM_RF,tests/Visualisation Maillage/__pycache__)
	@$(PYTHON) -c "import glob, os; [os.remove(p) for p in glob.glob(r'tests/Visualisation Maillage/*.png') if os.path.isfile(p)]"
	@echo "✓ Résultats supprimés"

# ============================================================
# AIDE
# ============================================================

help:
	@echo "========================================"
	@echo "  MAKEFILE SIM202 - AIDE"
	@echo "========================================"
	@echo "Compilation :"
	@echo "  make              Compile le programme"
	@echo "Conversion :"
	@echo "  make convert MESH=Maillages/Msh/cas_simple.msh"
	@echo "Simulation C++ :"
	@echo "  make simulate MESH=Maillages/Msh/maillage_mines.msh"
	@echo "Post-traitement Python :"
	@echo "  make visualize MESH=Maillages/Msh/maillage_mines.msh"
	@echo "  make gif MESH=Maillages/Msh/maillage_mines.msh"
	@echo "  make scan MESH=Maillages/Msh/maillage_mines.msh"
	@echo "Tests :"
	@echo "  make test-cpp      Compile + exécute tous les tests C++"
	@echo "  make test-python   Exécute les tests Python (amdba configurable)"
	@echo "  make test-python-msh TEST_VISU_MSH=Maillages/Msh/cas_simple.msh"
	@echo "  make test-all      Exécute tous les tests"
	@echo "Pipelines complets :"
	@echo "  make pipeline MESH=Maillages/Msh/maillage_mines.msh"
	@echo "  make pipeline-gif MESH=Maillages/Msh/maillage_mines.msh"
	@echo "  make pipeline-scan MESH=Maillages/Msh/maillage_mines.msh"
	@echo "Exécution :"
	@echo "  make run          Simulation standard"
	@echo "  make run-long     2000 pas de temps"
	@echo "  make run-anim     Avec animation (100 images)"
	@echo "Paramètres utiles (override):"
	@echo "  AMDBA=... OUTDIR=... STEPS=... DT=... STRIDE=..."
	@echo "  TEST_VISU_AMDBA=... TEST_VISU_MSH=..."
	@echo "  GIF_FRAMES=... GIF_FPS=..."
	@echo "  PYTHON=python3 (ou python selon environnement)"
	@echo "Nettoyage :"
	@echo "  make clean        Supprime obj/ et bin/"
	@echo "  make clean-all    Supprime aussi results/ et artefacts de tests"
	@echo "========================================"

.PHONY: all directories test-directories run run-long run-anim convert simulate visualize gif scan pipeline pipeline-gif pipeline-scan tests-build test-cpp test-python test-python-msh test-all test clean clean-all help
