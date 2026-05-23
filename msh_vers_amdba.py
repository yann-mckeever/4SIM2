#crée une fonction python qui convertie les fichier .msh en .amdba
#cela a pour but de nous aidé dans la nomenclature des points triangles …
import sys
import os
import glob

# ==========================================
# FONCTION DE CONVERSION (MSH -> AMDBA)
# ==========================================
def convert_msh_to_amdba(input_filename, output_filename=None):
    # Si pas de nom de sortie spécifié, on change l'extension .msh en .amdba
    if output_filename is None:
        base_name = os.path.splitext(input_filename)[0]
        output_filename = base_name + ".amdba"
    
    print(f"\n>>> Traitement du fichier : '{input_filename}'")
    print(f">>> Création du fichier   : '{output_filename}'")
    
    try:
        with open(input_filename, 'r') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"ERREUR : Impossible de lire le fichier {input_filename} ({e})")
        return

    nodes = []
    triangles = []
    edges = []
    sources = []

    section = None

    # Analyse ligne par ligne
    for line in lines:
        clean = line.strip()
        
        # --- Détection des sections ---
        if clean == '$Nodes': section = 'nodes'; continue
        if clean == '$EndNodes': section = None; continue
        if clean == '$Elements': section = 'elements'; continue
        if clean == '$EndElements': section = None; continue

        # --- Lecture NOEUDS ---
        if section == 'nodes':
            parts = clean.split()
            # On ignore la ligne qui contient juste le nombre total
            if len(parts) > 1: 
                # Format: ID x y z -> On garde ID x y
                nodes.append(f"{parts[0]} {parts[1]} {parts[2]}")

        # --- Lecture ELEMENTS ---
        elif section == 'elements':
            parts = clean.split()
            # On ignore la ligne qui contient juste le nombre total
            if len(parts) > 1: 
                try:
                    # Format Gmsh 2.2 :
                    # ID Type NbTags TagPhy ... Noeuds...
                    elm_id = parts[0]
                    elm_type = int(parts[1]) 
                    num_tags = int(parts[2])
                    phys_tag = parts[3] # Le tag physique est le 1er tag
                    
                    # Les noeuds commencent après les tags
                    node_start = 3 + num_tags
                    n_list = parts[node_start:]
                    
                    # --- CAS 1 : POINT (Source) - Type 15 ---
                    # Note: Parfois Type 15, parfois Type 1 pour un point (vérifier nb noeuds)
                    if (elm_type == 15 or len(n_list) == 1) and len(n_list) >= 1:
                         # On évite de dupliquer si c'est une fausse détection
                         if elm_type == 15: 
                             sources.append(f"{n_list[0]} {phys_tag}")

                    # --- CAS 2 : LIGNE (Bord) - Type 1 ---
                    elif elm_type == 1 and len(n_list) >= 2:
                        edges.append(f"{elm_id} {n_list[0]} {n_list[1]} {phys_tag}")

                    # --- CAS 3 : TRIANGLE (Surface) - Type 2 ---
                    elif elm_type == 2 and len(n_list) >= 3:
                        triangles.append(f"{elm_id} {n_list[0]} {n_list[1]} {n_list[2]} {phys_tag}")
                except:
                    continue

    # --- Ecriture ---
    with open(output_filename, 'w') as out:
        # 1. Noeuds
        out.write("NOEUDS\n")
        out.write(f"{len(nodes)}\n")
        for n in nodes: out.write(n + "\n")
        
        # 2. Triangles
        out.write("TRIANGLES\n")
        out.write(f"{len(triangles)}\n")
        for t in triangles: out.write(t + "\n")
        
        # 3. Bords
        out.write("BORDS\n")
        out.write(f"{len(edges)}\n")
        for e in edges: out.write(e + "\n")
            
        # 4. Sources
        out.write("SOURCES\n")
        out.write(f"{len(sources)}\n")
        for s in sources: out.write(s + "\n")

    print(f">>> SUCCÈS ! Fichier .amdba généré.")
    print(f"    Détails : {len(nodes)} Noeuds | {len(triangles)} Triangles | {len(edges)} Bords | {len(sources)} Sources")

# ==========================================
# MENU DE SELECTION
# ==========================================
if __name__ == "__main__":
    # Vérifier si des arguments sont fournis
    if len(sys.argv) > 1:
        # Mode ligne de commande
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        
        if not os.path.exists(input_file):
            print(f"ERREUR : Fichier '{input_file}' non trouvé.")
            sys.exit(1)
        
        if not input_file.endswith('.msh'):
            print(f"ERREUR : Le fichier '{input_file}' n'est pas un fichier .msh")
            sys.exit(1)
            
        print(f"Mode ligne de commande : {input_file} -> {output_file if output_file else 'auto'}")
        convert_msh_to_amdba(input_file, output_file)
        sys.exit(0)
    
    # Mode interactif (comportement original)
    print("Mode interactif - Recherche automatique de fichiers .msh")
    
    # 1. On cherche UNIQUEMENT les fichiers .msh existants
    msh_files = glob.glob("*.msh")
    
    if not msh_files:
        print("ERREUR : Aucun fichier .msh trouvé dans ce dossier.")
        sys.exit()

    selected_file = ""

    # 2. Si un seul fichier, on le prend directement
    if len(msh_files) == 1:
        selected_file = msh_files[0]
        print(f"Fichier trouvé : {selected_file}")
    
    # 3. Sinon, on demande lequel convertir
    else:
        print("\nPlusieurs fichiers .msh trouvés :")
        for i, f in enumerate(msh_files):
            print(f"  [{i+1}] {f}")
        
        while True:
            choice = input(f"\nLequel convertir ? (1-{len(msh_files)}) : ")
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(msh_files):
                    selected_file = msh_files[idx]
                    break
            print("Choix invalide.")

    # 4. On lance la conversion
    convert_msh_to_amdba(selected_file)