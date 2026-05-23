
import argparse
import csv
import os
import sys
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from scipy import sparse
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

# ── Propriétés matériaux (doit correspondre au code matrice element fini) ───────────────
LAMBDA_DEFAULT = 2e9      # Pa
MU_DEFAULT     = 1e9      # Pa
RHO_DEFAULT    = 2500.0   # kg/m³

# Propriétés par tag matériau
MAT_PROPS = {
    1: {"lam": 2e9,   "mu": 1e9,   "rho": 2500.0},   # TERRE
    2: {"lam": 8e9,   "mu": 3e9,   "rho": 2600.0},   # ROCHE
    3: {"lam": 100e9, "mu": 80e9,  "rho": 7800.0},   # MINE (acier)
}

# Tags de bords absorbants
BORD_LATERAL_IDS = {20, 30}   # BORD_DROIT, BORD_GAUCHE
BORD_FOND_IDS    = {40}        # FOND
BORD_SURFACE_IDS = {10}        # SURFACE_GAMMA (surface libre)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Chargement des données
# ─────────────────────────────────────────────────────────────────────────────

def _safe_f64(s):
    """
    Convertit une chaîne en np.float64.
    Les valeurs trop grandes pour float64 deviennent NaN (pas d'OverflowError).
    """
    try:
        v = np.float64(s)
        return v if np.isfinite(v) else np.float64('nan')
    except (ValueError, OverflowError):
        return np.float64('nan')

# Alias conservé pour compatibilité
_safe_float = _safe_f64


def load_ut(path):
    """Charge U_t.csv -> dict {node_id: {time, ux, uy, unorm}}."""
    by_node = defaultdict(lambda: {"time": [], "ux": [], "uy": []})
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        required = {"step", "time", "node_id", "ux", "uy"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("U_t.csv doit contenir : step, time, node_id, ux, uy")
        for row in reader:
            nid = int(row["node_id"])
            by_node[nid]["time"].append(_safe_f64(row["time"]))
            by_node[nid]["ux"].append(_safe_f64(row["ux"]))
            by_node[nid]["uy"].append(_safe_f64(row["uy"]))

    signals = {}
    n_overflow = 0
    for nid, d in by_node.items():
        order = np.argsort(d["time"])
        t  = np.array(d["time"], dtype=np.float64)[order]
        ux = np.array(d["ux"],   dtype=np.float64)[order]
        uy = np.array(d["uy"],   dtype=np.float64)[order]
        n_overflow += int(np.sum(~np.isfinite(ux)) + np.sum(~np.isfinite(uy)))
        # Remplace NaN/inf par 0 pour la visualisation
        ux = np.where(np.isfinite(ux), ux, 0.0)
        uy = np.where(np.isfinite(uy), uy, 0.0)
        signals[nid] = {
            "time":  t,
            "ux":    ux,
            "uy":    uy,
            "unorm": np.sqrt(ux**2 + uy**2),
        }
    if n_overflow > 0:
        print(f"      ATTENTION : {n_overflow} valeurs overflow remplacées par 0 "
              f"→ simulation instable (réduire --dt ou --steps)")
    return signals


def read_amdba(path):
    """Lit un fichier .amdba et retourne (node_coords, triangles, boundaries, source_nodes)."""
    node_coords  = {}
    triangles    = []
    boundaries   = []
    source_nodes = []

    with open(path) as f:
        lines = f.readlines()

    j = 0
    while j < len(lines):
        token = lines[j].strip()

        if token == "NOEUDS":
            j += 1
            count = int(lines[j].strip())
            j += 1
            for _ in range(count):
                parts = lines[j].strip().split()
                node_coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
                j += 1

        elif token == "TRIANGLES":
            j += 1
            count = int(lines[j].strip())
            j += 1
            for _ in range(count):
                parts = lines[j].strip().split()
                triangles.append((int(parts[0]),
                                   int(parts[1]), int(parts[2]), int(parts[3]),
                                   int(parts[4])))
                j += 1

        elif token == "BORDS":
            j += 1
            count = int(lines[j].strip())
            j += 1
            for _ in range(count):
                parts = lines[j].strip().split()
                # format : id  node1  node2  physical_id
                boundaries.append((int(parts[0]),
                                   int(parts[1]), int(parts[2]),
                                   int(parts[3])))
                j += 1

        elif token == "SOURCES":
            j += 1
            count = int(lines[j].strip())
            j += 1
            for _ in range(count):
                parts = lines[j].strip().split()
                source_nodes.append(int(parts[0]))
                j += 1
        else:
            j += 1

    return node_coords, triangles, boundaries, source_nodes


# ─────────────────────────────────────────────────────────────────────────────
# 2. Utilitaires maillage
# ─────────────────────────────────────────────────────────────────────────────

def mine_centroid(node_coords, triangles):
    """Retourne le centroïde des éléments de type mine (material_id == 3)."""
    xs, ys = [], []
    for tri in triangles:
        tid, n1, n2, n3, mat_id = tri
        if mat_id == 3:
            for n in [n1, n2, n3]:
                if n in node_coords:
                    xs.append(node_coords[n][0])
                    ys.append(node_coords[n][1])
    if not xs:
        return None
    return (float(np.mean(xs)), float(np.mean(ys)))


def surface_node_ids(node_coords, signals):
    """Retourne les IDs de nœuds de surface (y maximal) présents dans signals."""
    if not node_coords:
        return list(signals.keys())[:20]
    y_max = max(v[1] for v in node_coords.values())
    eps   = 1e-10 * abs(y_max) + 1e-12
    surf  = [nid for nid, (x, y) in node_coords.items()
             if abs(y - y_max) < eps and nid in signals]
    return surf if surf else list(signals.keys())[:20]


# ─────────────────────────────────────────────────────────────────────────────
# 3. Lancement de la simulation C++ (bin/detection_mines)
# ─────────────────────────────────────────────────────────────────────────────

def run_cpp_simulation(amdba_path, out_dir, steps, dt,
                       make_first=True, run_static=False):
    """
    Compile (si nécessaire) puis lance le binaire C++ bin/detection_mines.
    Retourne le chemin vers U_t.csv produit dans out_dir.
    """
    import subprocess
    import shutil

    root = os.path.dirname(os.path.abspath(__file__))
    _exe = ".exe" if sys.platform == "win32" else ""
    binary = os.path.join(root, "bin", "detection_mines" + _exe)

    # ── Compilation si le binaire est absent ou si make_first=True ───────────
    if make_first or not os.path.isfile(binary):
        print("  Compilation du programme C++ (make) ...", flush=True)
        ret = subprocess.run(["make", "-C", root], capture_output=False)
        if ret.returncode != 0:
            raise RuntimeError("Échec de la compilation (make). "
                               "Vérifiez les erreurs ci-dessus.")

    if not os.path.isfile(binary):
        raise FileNotFoundError(f"Binaire introuvable après compilation : {binary}")

    # ── Construction de la commande ───────────────────────────────────────────
    os.makedirs(out_dir, exist_ok=True)
    cmd = [binary, amdba_path,
           "--output", out_dir,
           "--steps",  str(steps),
           "--dt",     str(dt)]
    if run_static:
        cmd += ["--static"]

    print(f"  Lancement : {' '.join(cmd)}", flush=True)
    ret = subprocess.run(cmd)
    if ret.returncode != 0:
        raise RuntimeError(f"La simulation C++ a échoué (code {ret.returncode}).")

    ut_path = os.path.join(out_dir, "U_t.csv")
    if not os.path.isfile(ut_path):
        raise FileNotFoundError(f"U_t.csv introuvable après simulation : {ut_path}")

    print(f"  Simulation terminée  →  {ut_path}", flush=True)
    return ut_path


# ─────────────────────────────────────────────────────────────────────────────
# 5. Détection de l'écho
# ─────────────────────────────────────────────────────────────────────────────

def detect_echo(time, unorm, seuil=0.05, skip_ratio=0.3):
    """
    Cherche le pic d'émission puis le pic écho dans le signal du nœud source.
    Retourne (t_emit, t_echo) — t_echo est le temps du pic secondaire le plus fort.
    """
    from scipy.signal import find_peaks

    # Pic principal = émission
    idx_emit = int(np.argmax(unorm))
    t_emit   = float(time[idx_emit])

    # Zone de recherche de l'écho (après la fin de l'impulsion directe)
    # On utilise les paramètres connus : pulse finit à ~t0 + 3τ ≈ 1.1 ms
    # On saute au moins skip_ratio du signal OU t_emit + 0.3 ms
    skip_idx = max(1, int(skip_ratio * len(time)))
    start    = idx_emit + skip_idx

    if start >= len(time) - 2:
        return t_emit, None

    threshold = seuil * float(unorm[idx_emit])
    sub       = np.array(unorm[start:], dtype=float)

    # Cherche les PIC locaux (pas juste le premier dépassement de seuil)
    peaks, props = find_peaks(sub, height=threshold, distance=5)

    if len(peaks) == 0:
        return t_emit, None

    # Prend le pic le plus haut (écho principal)
    best = peaks[np.argmax(props["peak_heights"])]
    t_echo = float(time[start + best])
    return t_emit, t_echo


# ─────────────────────────────────────────────────────────────────────────────
# 6. Calcul de la distance
# ─────────────────────────────────────────────────────────────────────────────

def distance_depuis_echo(t_emit, t_echo, vp):
    """distance = Vp * Δt / 2  (aller-retour)."""
    return vp * (t_echo - t_emit) / 2.0


# ─────────────────────────────────────────────────────────────────────────────
# 7. Visualisations
# ─────────────────────────────────────────────────────────────────────────────

def plot_detection(time, unorm, t_emit, t_echo, dist_calc, dist_geo, vp, out_path):
    """Figure principale : signal source + marqueurs émission / écho."""
    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(time * 1e3, unorm, color="steelblue", lw=1.2, label="$|u|$ nœud source")
    ax.axvline(t_emit * 1e3, color="green", ls="--", lw=1.5,
               label=f"émission  t = {t_emit*1e3:.4f} ms")

    if t_echo is not None:
        ax.axvline(t_echo * 1e3, color="red", ls="--", lw=1.5,
                   label=f"écho       t = {t_echo*1e3:.4f} ms")
        ax.axvspan(t_emit * 1e3, t_echo * 1e3, alpha=0.10, color="orange",
                   label=f"Δt = {(t_echo - t_emit)*1e3:.4f} ms")
        titre = (f"Détection mine — distance calculée : {dist_calc:.3f} m  "
                 f"|  distance réelle : {dist_geo:.3f} m  "
                 f"|  Vp = {vp:.0f} m/s")
    else:
        titre = ("Pas d'écho visible dans la simulation actuelle\n"
                 f"(durée = {time[-1]*1e3:.3f} ms, "
                 f"écho attendu ≈ {2*dist_geo/vp*1e3:.3f} ms)")

    ax.set_xlabel("temps (ms)")
    ax.set_ylabel("$|u|$ (m)")
    ax.set_title(titre)
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"  figure détection   -> {out_path}")


def load_disp(path):
    """Charge disp.csv -> dict {node_id: {ux, uy, unorm}}."""
    data = {}
    n_overflow = 0
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            nid = int(row["id"])
            ux  = _safe_f64(row["ux"])
            uy  = _safe_f64(row["uy"])
            if not (np.isfinite(ux) and np.isfinite(uy)):
                n_overflow += 1
                ux = np.float64(0.0)
                uy = np.float64(0.0)
            # arithmétique numpy : overflow → inf, pas OverflowError
            unorm = float(np.sqrt(np.float64(ux)**2 + np.float64(uy)**2))
            data[nid] = {"ux": float(ux), "uy": float(uy), "unorm": unorm}
    if n_overflow > 0:
        print(f"      ATTENTION : {n_overflow} nœuds overflow dans disp.csv remplacés par 0 "
              f"→ simulation instable (réduire --dt)")
    return data


def plot_displacement_field(node_coords, triangles, disp, component,
                            src_pos, mine_pos, out_path, title=None):
    """
    Visualise le champ de déplacement (ux, uy ou |u|) sur le maillage triangulaire.

    Parameters
    ----------
    component : 'ux' | 'uy' | 'unorm'
    """
    from matplotlib.tri import Triangulation
    from matplotlib.colors import CenteredNorm

    node_ids = sorted(node_coords.keys())
    id_to_k  = {nid: k for k, nid in enumerate(node_ids)}
    xs = np.array([node_coords[nid][0] for nid in node_ids])
    ys = np.array([node_coords[nid][1] for nid in node_ids])

    values = np.zeros(len(node_ids))
    for k, nid in enumerate(node_ids):
        if nid in disp:
            v = disp[nid][component]
            values[k] = v if np.isfinite(v) else 0.0

    # Écrêtage au percentile 99 pour ne pas écraser la colormap sur les pics
    vmax = np.percentile(np.abs(values[np.isfinite(values)]), 99) or 1.0
    values = np.clip(values, -vmax, vmax)

    tri_idx = []
    mat_ids = []
    for tri in triangles:
        tid, n1, n2, n3, mat_id = tri
        if n1 in id_to_k and n2 in id_to_k and n3 in id_to_k:
            tri_idx.append([id_to_k[n1], id_to_k[n2], id_to_k[n3]])
            mat_ids.append(mat_id)
    tri_idx = np.array(tri_idx)

    triang = Triangulation(xs, ys, tri_idx)

    # Normalisation centrée sur 0 pour ux/uy, min-max pour unorm
    if component == "unorm":
        norm = None
        cmap = "hot_r"
    else:
        norm = CenteredNorm()
        cmap = "RdBu_r"

    fig, ax = plt.subplots(figsize=(10, 6))
    tcf = ax.tripcolor(triang, values, shading="gouraud", cmap=cmap, norm=norm)
    ax.triplot(triang, color="gray", lw=0.2, alpha=0.4)
    plt.colorbar(tcf, ax=ax, label=component + " (m)")

    # Marqueurs source et mine
    if src_pos:
        ax.plot(*src_pos, "g^", ms=8, label=f"source {src_pos}")
    if mine_pos:
        ax.plot(*mine_pos, "rs", ms=8, label=f"mine {tuple(round(v,3) for v in mine_pos)}")

    # Coloration des triangles mine en contour
    mine_tris = [k for k, mat in enumerate(mat_ids) if mat == 3]
    if mine_tris:
        ax.triplot(Triangulation(xs, ys, tri_idx[mine_tris]),
                   color="yellow", lw=1.2, alpha=0.8)

    label = {"ux": "$u_x$", "uy": "$u_y$", "unorm": "$|u|$"}[component]
    ax.set_title(title or f"Champ de déplacement – {label} (état final)")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_aspect("equal")
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"  figure champ {component:<6} -> {out_path}")


def _detect_interface(node_ids, node_coords, tri_idx, mat_ids):
    """
    Détecte l'interface roche / terre en trouvant la frontière
    entre matériaux 1 (terre) et 2 (roche).
    Fallback : milieu du domaine en y si un seul matériau.
    """
    mat_set = set(m for m in mat_ids if m != 3)  # exclure mines

    if len(mat_set) >= 2:
        # Chercher les nœuds partagés entre triangles mat=1 et mat=2
        nodes_mat1 = set()
        nodes_mat2 = set()
        for k, m in enumerate(mat_ids):
            tri = tri_idx[k]
            nids = [node_ids[tri[0]], node_ids[tri[1]], node_ids[tri[2]]]
            if m == 1:
                nodes_mat1.update(nids)
            elif m == 2:
                nodes_mat2.update(nids)
        shared = nodes_mat1 & nodes_mat2
        if shared:
            y_vals = [node_coords[nid][1] for nid in shared]
            return float(np.median(y_vals))

    # Fallback : milieu du domaine en y
    all_y = [node_coords[nid][1] for nid in node_ids]
    y_min, y_max = min(all_y), max(all_y)
    return float((y_min + y_max) / 2.0)


def make_snapshot_grid(node_coords, triangles, ut_path, signals,
                       src_node=None, t_emit=None, t_echo=None,
                       component="unorm", n_snapshots=9, out_path=None):
    """
    Grille de snapshots : n_snapshots images de la propagation de l'onde
    disposées en grille (3 colonnes), avec en dessous le signal au nœud source.
    Sauvegarde en PNG haute résolution.
    """
    import csv as _csv
    from collections import defaultdict
    from matplotlib.tri import Triangulation
    from matplotlib.colors import LogNorm

    if not os.path.isfile(ut_path):
        print(f"  U_t.csv introuvable : {ut_path}")
        return

    out_dir = os.path.dirname(os.path.abspath(ut_path))
    out_path = out_path or os.path.join(out_dir, f"propagation_{component}.png")

    # ── Lecture de U_t.csv ────────────────────────────────────────────────────
    print(f"  Lecture {ut_path} …", flush=True)
    step_data  = defaultdict(dict)
    step_times = {}
    with open(ut_path, newline="") as f:
        reader = _csv.DictReader(f)
        for row in reader:
            step = int(row["step"])
            nid  = int(row["node_id"])
            ux   = _safe_f64(row["ux"])
            uy   = _safe_f64(row["uy"])
            step_data[step][nid] = (float(ux) if np.isfinite(ux) else 0.0,
                                    float(uy) if np.isfinite(uy) else 0.0)
            if step not in step_times:
                step_times[step] = float(_safe_f64(row["time"]))

    all_steps   = sorted(step_data.keys())
    total_steps = len(all_steps)
    if total_steps == 0:
        print("  U_t.csv vide.")
        return

    # Échantillonnage uniforme sur toute la durée
    n_sel = min(n_snapshots, total_steps)
    indices       = np.linspace(0, total_steps - 1, n_sel, dtype=int)
    sampled_steps = [all_steps[i] for i in indices]
    print(f"  {total_steps} pas disponibles → {n_sel} snapshots", flush=True)

    # ── Triangulation ─────────────────────────────────────────────────────────
    node_ids = sorted(node_coords.keys())
    id_to_k  = {nid: k for k, nid in enumerate(node_ids)}
    xs = np.array([node_coords[nid][0] for nid in node_ids])
    ys = np.array([node_coords[nid][1] for nid in node_ids])
    tri_idx = []; mat_ids = []
    for tri in triangles:
        tid, n1, n2, n3, mat_id = tri
        if n1 in id_to_k and n2 in id_to_k and n3 in id_to_k:
            tri_idx.append([id_to_k[n1], id_to_k[n2], id_to_k[n3]])
            mat_ids.append(mat_id)
    tri_idx = np.array(tri_idx)
    triang  = Triangulation(xs, ys, tri_idx)
    mine_idx = [k for k, m in enumerate(mat_ids) if m == 3]
    mine_subtri = Triangulation(xs, ys, tri_idx[mine_idx]) if mine_idx else None

    # ── Interface roche / terre ────────────────────────────────────────────
    y_interface = _detect_interface(node_ids, node_coords, tri_idx, mat_ids)

    # ── Valeurs pour chaque snapshot ─────────────────────────────────────────
    all_vals = np.zeros((n_sel, len(node_ids)), dtype=np.float64)
    for i, st in enumerate(sampled_steps):
        sd = step_data[st]
        if component == "unorm":
            row = np.array([np.hypot(sd.get(nid, (0., 0.))[0], sd.get(nid, (0., 0.))[1])
                            for nid in node_ids], dtype=np.float64)
        elif component == "ux":
            row = np.array([sd.get(nid, (0., 0.))[0] for nid in node_ids], dtype=np.float64)
        else:
            row = np.array([sd.get(nid, (0., 0.))[1] for nid in node_ids], dtype=np.float64)
        all_vals[i] = np.where(np.isfinite(row), row, 0.0)

    finite_all = all_vals[np.isfinite(all_vals)]
    vmax = np.percentile(np.abs(finite_all), 99) if finite_all.size else 1.0
    if vmax == 0: vmax = 1.0
    vmin_f = 0.0 if component == "unorm" else -vmax
    np.clip(all_vals, vmin_f, vmax, out=all_vals)

    cmap = "hot_r" if component == "unorm" else "RdBu_r"
    label = {"ux": "$u_x$ (m)", "uy": "$u_y$ (m)", "unorm": "$|u|$ (m)"}[component]

    # ── Signal source ─────────────────────────────────────────────────────────
    has_signal = src_node is not None and signals and src_node in signals
    if has_signal:
        sig = signals[src_node]
        t_s = sig["time"]
        u_s = np.where(np.isfinite(sig["unorm"]), sig["unorm"], 0.0)

    # ── Mise en page ──────────────────────────────────────────────────────────
    ncols = 3
    nrows_grid = (n_sel + ncols - 1) // ncols
    # Hauteur : nrows_grid lignes de snapshots + 1 ligne signal si dispo
    fig_h = nrows_grid * 3.2 + (2.8 if has_signal else 0)
    fig_w = ncols * 3.8

    if has_signal:
        fig = plt.figure(figsize=(fig_w, fig_h))
        gs  = fig.add_gridspec(nrows_grid + 1, ncols,
                               height_ratios=[3.2] * nrows_grid + [2.8],
                               hspace=0.45, wspace=0.05)
    else:
        fig = plt.figure(figsize=(fig_w, fig_h))
        gs  = fig.add_gridspec(nrows_grid, ncols, hspace=0.45, wspace=0.05)

    # Titre général
    if t_echo is not None:
        delta_ms = (t_echo - (t_emit or 0.0)) * 1e3
        suptitle = f"Propagation de l'onde élastique — MINE DÉTECTÉE  Δt = {delta_ms:.3f} ms"
        suptitle_color = "crimson"
    else:
        suptitle = "Propagation de l'onde élastique"
        suptitle_color = "black"
    fig.suptitle(suptitle, fontsize=13, fontweight="bold",
                 color=suptitle_color, y=1.01)

    # ── Snapshots ─────────────────────────────────────────────────────────────
    im_ref = None
    for i in range(n_sel):
        r, c = divmod(i, ncols)
        ax = fig.add_subplot(gs[r, c])
        ti = step_times.get(sampled_steps[i], 0.0)

        tcf = ax.tripcolor(triang, all_vals[i], shading="gouraud",
                           cmap=cmap, vmin=vmin_f, vmax=vmax)
        if mine_subtri:
            ax.triplot(mine_subtri, color="cyan", lw=0.9, alpha=0.85)
        if y_interface is not None:
            ax.axhline(y_interface, color="black", ls="--", lw=1.2, alpha=0.8)
        if src_node is not None and src_node in node_coords:
            sx, sy = node_coords[src_node]
            ax.plot(sx, sy, "g^", ms=5, zorder=5)

        ax.set_title(f"t = {ti*1e3:.3f} ms", fontsize=8, pad=3)
        ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        if im_ref is None:
            im_ref = tcf

    # Cellules vides si n_sel < nrows_grid*ncols
    for i in range(n_sel, nrows_grid * ncols):
        r, c = divmod(i, ncols)
        fig.add_subplot(gs[r, c]).axis("off")

    # Colorbar commune sur le côté
    cbar_ax = fig.add_axes([0.92, 0.35 if has_signal else 0.1,
                            0.015, 0.55 if has_signal else 0.8])
    fig.colorbar(im_ref, cax=cbar_ax, label=label)

    # ── Panneau signal ────────────────────────────────────────────────────────
    if has_signal:
        ax_sig = fig.add_subplot(gs[nrows_grid, :])
        ax_sig.plot(t_s * 1e3, u_s, color="steelblue", lw=1.2, label="$|u|$ nœud source")
        ax_sig.fill_between(t_s * 1e3, u_s, alpha=0.15, color="steelblue")

        if t_emit is not None:
            ax_sig.axvline(t_emit * 1e3, color="forestgreen", ls="--", lw=1.5,
                           label=f"émission  {t_emit*1e3:.3f} ms")
        if t_echo is not None:
            ax_sig.axvline(t_echo * 1e3, color="crimson", ls="--", lw=1.5,
                           label=f"écho  {t_echo*1e3:.3f} ms")
            ax_sig.axvspan((t_emit or 0) * 1e3, t_echo * 1e3,
                           alpha=0.12, color="orange", label="fenêtre Δt")

        # Marqueurs verticaux pour chaque snapshot
        for st in sampled_steps:
            ti = step_times.get(st, 0.0)
            ax_sig.axvline(ti * 1e3, color="gray", lw=0.5, alpha=0.4)

        ax_sig.set_xlabel("temps (ms)", fontsize=9)
        ax_sig.set_ylabel("$|u|$ (m)", fontsize=9)
        ax_sig.set_title("Signal au nœud source", fontsize=9)
        ax_sig.legend(fontsize=8, loc="upper right")
        ax_sig.grid(True, alpha=0.25)
        ax_sig.margins(x=0.01)

    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    print(f"  grille snapshots   -> {out_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 4a-bis. Animation GIF de la propagation de l'onde
# ─────────────────────────────────────────────────────────────────────────────

def make_animation(node_coords, triangles, ut_path, signals,
                   src_node=None, component="unorm", n_frames=60,
                   fps=12, out_path=None):
    """
    Crée une animation GIF de la propagation de l'onde sur le maillage.
    Chaque frame = un pas de temps sélectionné uniformément.
    Un panneau signal est affiché en bas avec un curseur temporel mobile.
    """
    import csv as _csv
    from collections import defaultdict
    from matplotlib.tri import Triangulation
    from matplotlib.animation import FuncAnimation, PillowWriter

    if not os.path.isfile(ut_path):
        print(f"  U_t.csv introuvable : {ut_path}")
        return

    out_dir_p = os.path.dirname(os.path.abspath(ut_path))
    out_path = out_path or os.path.join(out_dir_p, f"animation_{component}.gif")

    # ── Lecture de U_t.csv ────────────────────────────────────────────────────
    print(f"  Lecture {ut_path} pour animation …", flush=True)
    step_data  = defaultdict(dict)
    step_times = {}
    with open(ut_path, newline="") as f:
        reader = _csv.DictReader(f)
        for row in reader:
            step = int(row["step"])
            nid  = int(row["node_id"])
            ux   = _safe_f64(row["ux"])
            uy   = _safe_f64(row["uy"])
            step_data[step][nid] = (float(ux) if np.isfinite(ux) else 0.0,
                                    float(uy) if np.isfinite(uy) else 0.0)
            if step not in step_times:
                step_times[step] = float(_safe_f64(row["time"]))

    all_steps   = sorted(step_data.keys())
    total_steps = len(all_steps)
    if total_steps == 0:
        print("  U_t.csv vide.")
        return

    n_sel = min(n_frames, total_steps)
    indices       = np.linspace(0, total_steps - 1, n_sel, dtype=int)
    sampled_steps = [all_steps[i] for i in indices]
    print(f"  {total_steps} pas → {n_sel} frames, fps={fps}", flush=True)

    # ── Triangulation ─────────────────────────────────────────────────────────
    node_ids = sorted(node_coords.keys())
    id_to_k  = {nid: k for k, nid in enumerate(node_ids)}
    xs = np.array([node_coords[nid][0] for nid in node_ids])
    ys = np.array([node_coords[nid][1] for nid in node_ids])
    tri_idx = []; mat_ids = []
    for tri in triangles:
        tid, n1, n2, n3, mat_id = tri
        if n1 in id_to_k and n2 in id_to_k and n3 in id_to_k:
            tri_idx.append([id_to_k[n1], id_to_k[n2], id_to_k[n3]])
            mat_ids.append(mat_id)
    tri_idx = np.array(tri_idx)
    triang  = Triangulation(xs, ys, tri_idx)
    mine_idx = [k for k, m in enumerate(mat_ids) if m == 3]
    mine_subtri = Triangulation(xs, ys, tri_idx[mine_idx]) if mine_idx else None

    # ── Interface roche / terre ────────────────────────────────────────────
    y_interface = _detect_interface(node_ids, node_coords, tri_idx, mat_ids)

    # ── Pré-calculer tous les champs pour connaître vmax global ──────────────
    all_vals = np.zeros((n_sel, len(node_ids)), dtype=np.float64)
    for i, st in enumerate(sampled_steps):
        sd = step_data[st]
        if component == "unorm":
            row = np.array([np.hypot(sd.get(nid, (0., 0.))[0], sd.get(nid, (0., 0.))[1])
                            for nid in node_ids], dtype=np.float64)
        elif component == "ux":
            row = np.array([sd.get(nid, (0., 0.))[0] for nid in node_ids], dtype=np.float64)
        else:
            row = np.array([sd.get(nid, (0., 0.))[1] for nid in node_ids], dtype=np.float64)
        all_vals[i] = np.where(np.isfinite(row), row, 0.0)

    finite_all = all_vals[np.isfinite(all_vals)]
    vmax = np.percentile(np.abs(finite_all), 99) if finite_all.size else 1.0
    if vmax == 0: vmax = 1.0
    vmin_f = 0.0 if component == "unorm" else -vmax
    np.clip(all_vals, vmin_f, vmax, out=all_vals)

    cmap = "hot_r" if component == "unorm" else "RdBu_r"
    label = {"ux": "$u_x$ (m)", "uy": "$u_y$ (m)", "unorm": "$|u|$ (m)"}[component]

    # ── Signal source ─────────────────────────────────────────────────────────
    has_signal = src_node is not None and signals and src_node in signals
    if has_signal:
        sig = signals[src_node]
        t_s = np.array(sig["time"])
        u_s = np.where(np.isfinite(sig["unorm"]), sig["unorm"], 0.0)

    # ── Figure ────────────────────────────────────────────────────────────────
    if has_signal:
        fig = plt.figure(figsize=(8, 8))
        gs = fig.add_gridspec(2, 1, height_ratios=[3, 1.2], hspace=0.25)
        ax_map = fig.add_subplot(gs[0])
        ax_sig = fig.add_subplot(gs[1])
    else:
        fig, ax_map = plt.subplots(figsize=(8, 6))
        ax_sig = None

    # Premier frame
    tcf = ax_map.tripcolor(triang, all_vals[0], shading="gouraud",
                           cmap=cmap, vmin=vmin_f, vmax=vmax)
    if mine_subtri:
        ax_map.triplot(mine_subtri, color="cyan", lw=1.0, alpha=0.9)
    if y_interface is not None:
        ax_map.axhline(y_interface, color="black", ls="--", lw=1.2, alpha=0.8,
                       label=f"interface y={y_interface:.1f} m")
    if src_node is not None and src_node in node_coords:
        sx, sy = node_coords[src_node]
        ax_map.plot(sx, sy, "g^", ms=8, zorder=5)
    ax_map.set_aspect("equal")
    ax_map.set_xlabel("x (m)")
    ax_map.set_ylabel("y (m)")
    title_txt = ax_map.set_title(f"t = 0.000 ms", fontsize=11, fontweight="bold")
    fig.colorbar(tcf, ax=ax_map, label=label, shrink=0.75)

    # Signal
    cursor_line = None
    if ax_sig is not None:
        ax_sig.plot(t_s * 1e3, u_s, color="steelblue", lw=1.2)
        ax_sig.fill_between(t_s * 1e3, u_s, alpha=0.15, color="steelblue")
        ax_sig.set_xlabel("temps (ms)", fontsize=9)
        ax_sig.set_ylabel("$|u|$ (m)", fontsize=9)
        ax_sig.set_title("Signal au nœud source", fontsize=9)
        ax_sig.grid(True, alpha=0.25)
        ax_sig.margins(x=0.01)
        cursor_line = ax_sig.axvline(0, color="red", lw=1.5, ls="-")

    def update(frame_i):
        st = sampled_steps[frame_i]
        ti = step_times.get(st, 0.0)
        # Mise à jour champ
        tcf.set_array(all_vals[frame_i])
        title_txt.set_text(f"t = {ti*1e3:.3f} ms")
        if cursor_line is not None:
            cursor_line.set_xdata([ti * 1e3, ti * 1e3])
        return [tcf, title_txt] + ([cursor_line] if cursor_line else [])

    anim = FuncAnimation(fig, update, frames=n_sel, interval=1000 // fps, blit=False)

    print(f"  Écriture GIF ({n_sel} frames) …", flush=True)
    anim.save(out_path, writer=PillowWriter(fps=fps))
    plt.close()
    print(f"  animation GIF      -> {out_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 4b. Mode SCAN : balayage source de gauche à droite
# ─────────────────────────────────────────────────────────────────────────────

def scan_surface(amdba_path, node_coords, triangles, out_dir,
                 steps=3000, dt=4e-7, stride=5, vp=1265.0, seuil=0.02):
    """
    Balayage sismique : déplace la source sur tous les nœuds de surface (y_max),
    de gauche à droite. Pour chaque position, lance le C++ avec --source-node,
    détecte l'écho et calcule la profondeur estimée.

    Produit :
      - scan_bscan.png     : B-scan (diagramme espace-temps)
      - scan_profile.png   : profil de détection (énergie réfléchie + profondeur)
      - scan_results.csv   : données brutes du scan
    """
    import subprocess

    root = os.path.dirname(os.path.abspath(__file__))
    _exe = ".exe" if sys.platform == "win32" else ""
    binary = os.path.join(root, "bin", "detection_mines" + _exe)

    if not os.path.isfile(binary):
        raise FileNotFoundError(f"Binaire introuvable : {binary}. Lancez 'make'.")

    # ── Nœuds de surface (y maximal) ─────────────────────────────────────────
    y_max = max(v[1] for v in node_coords.values())
    eps   = 1e-10 * abs(y_max) + 1e-12
    surf_nodes = [(nid, node_coords[nid][0])
                  for nid, (x, y) in node_coords.items()
                  if abs(y - y_max) < eps]
    surf_nodes.sort(key=lambda t: t[1])  # tri gauche → droite
    print(f"  {len(surf_nodes)} nœuds de surface trouvés (y = {y_max:.3f} m)")

    # ── Centroïdes des mines (vérité terrain) ────────────────────────────────
    mine_centroids = []
    mine_pts = {}
    for tri in triangles:
        tid, n1, n2, n3, mat_id = tri
        if mat_id == 3:
            if mat_id not in mine_pts:
                mine_pts[mat_id] = []
            for n in [n1, n2, n3]:
                if n in node_coords:
                    mine_pts[mat_id].append(node_coords[n])

    all_mine_xy = [pt for pts in mine_pts.values() for pt in pts]
    if all_mine_xy:
        xs = sorted(set(round(p[0], 2) for p in all_mine_xy))
        clusters, cur = [], [xs[0]]
        for xv in xs[1:]:
            if xv - cur[-1] > 0.3:
                clusters.append(cur)
                cur = [xv]
            else:
                cur.append(xv)
        clusters.append(cur)
        for cl in clusters:
            pts = [p for p in all_mine_xy if round(p[0], 2) in cl]
            cx = np.mean([p[0] for p in pts])
            cy = np.mean([p[1] for p in pts])
            mine_centroids.append((cx, cy))
        print(f"  {len(mine_centroids)} mine(s) dans le maillage : "
              f"{[(round(c[0],3), round(c[1],3)) for c in mine_centroids]}")

    # ── Boucle de balayage ────────────────────────────────────────────────────
    scan_dir = os.path.join(out_dir, "scan_tmp")
    os.makedirs(scan_dir, exist_ok=True)

    # Paramètres connus de la source (doivent correspondre au C++)
    t0_pulse = 5.0e-4   # centre de l'enveloppe Gaussienne
    tau_pulse = 2.0e-4   # demi-largeur
    t_pulse_end = t0_pulse + 3.5 * tau_pulse  # ~1.2 ms — après ça, plus d'émission

    results = []        # (x_source, t_emit, t_echo, depth, reflected_energy)
    all_signals = []    # (x_source, time_array, unorm_array )
    n_total = len(surf_nodes)

    for idx, (nid, x_src) in enumerate(surf_nodes):
        print(f"  [{idx+1:3d}/{n_total}]  source nœud {nid:4d}  x={x_src:.3f} m", end="", flush=True)

        cmd = [binary, amdba_path,
               "--output", scan_dir,
               "--steps",  str(steps),
               "--dt",     str(dt),
               "--stride", str(stride),
               "--source-node", str(nid)]
        ret = subprocess.run(cmd, capture_output=True)
        if ret.returncode != 0:
            print("  FAIL")
            results.append((x_src, np.nan, np.nan, np.nan, np.nan))
            continue

        ut_path = os.path.join(scan_dir, "U_t.csv")
        try:
            sigs = load_ut(ut_path)
        except Exception:
            print("  FAIL lecture")
            results.append((x_src, np.nan, np.nan, np.nan, np.nan))
            continue

        src_sig_key = nid if nid in sigs else min(sigs.keys(), key=lambda k: abs(k - nid))
        sig = sigs[src_sig_key]
        t_arr  = np.array(sig["time"])
        u_arr  = np.array(sig["unorm"])

        # Stocker le signal complet pour le B-scan
        all_signals.append((x_src, t_arr.copy(), u_arr.copy()))

        # Énergie réfléchie : max(|u|) dans la fenêtre t > t_pulse_end
        mask_echo = t_arr > t_pulse_end
        if mask_echo.any():
            reflected_energy = float(np.max(u_arr[mask_echo]))
        else:
            reflected_energy = 0.0

        # Détection d'écho avec peak-finding
        t_emit, t_echo = detect_echo(t_arr, u_arr, seuil=seuil)

        if t_echo is not None and t_echo > t0_pulse:
            depth = vp * (t_echo - t0_pulse) / 2.0  # temps depuis centre pulse → profondeur
            print(f"  écho={t_echo*1e3:.2f}ms  prof={depth:.2f}m  E_ref={reflected_energy:.2e}")
        else:
            depth = np.nan
            print(f"  E_ref={reflected_energy:.2e}")

        results.append((x_src, t_emit, t_echo, depth, reflected_energy))

    # ── Sauvegarde CSV ────────────────────────────────────────────────────────
    csv_path = os.path.join(out_dir, "scan_results.csv")
    with open(csv_path, "w", newline="") as f:
        import csv as _csv
        w = _csv.writer(f)
        w.writerow(["x_source", "t_emit_ms", "t_echo_ms", "depth_m", "reflected_energy"])
        for x, te, tc, d, re in results:
            w.writerow([x,
                        te * 1e3 if np.isfinite(te) else "",
                        tc * 1e3 if np.isfinite(tc) else "",
                        d if np.isfinite(d) else "",
                        re if np.isfinite(re) else ""])
    print(f"\n  scan_results.csv   -> {csv_path}")

    # ── FIGURE 1 : B-scan (diagramme espace-temps) ──────────────────────────
    if all_signals:
        # Construire la matrice B-scan
        # Normaliser tous les signaux à la même grille temporelle
        t_ref = all_signals[0][1]  # temps de référence
        n_t = len(t_ref)
        n_x = len(all_signals)
        bscan = np.zeros((n_t, n_x))
        xs_arr = np.array([s[0] for s in all_signals])

        for j, (xsrc, t_j, u_j) in enumerate(all_signals):
            if len(u_j) == n_t:
                bscan[:, j] = u_j
            else:
                bscan[:min(len(u_j), n_t), j] = u_j[:min(len(u_j), n_t)]

        # Convertir temps en profondeur apparente : d = vp * t / 2
        t_ms = t_ref * 1e3

        fig, ax = plt.subplots(figsize=(12, 7))
        vmax = np.percentile(bscan[bscan > 0], 97) if (bscan > 0).any() else 1
        im = ax.pcolormesh(xs_arr, t_ms, bscan, cmap="hot_r",
                           vmin=0, vmax=vmax, shading="nearest")
        # Ligne de fin d'impulsion
        ax.axhline(t_pulse_end * 1e3, color="cyan", ls="--", lw=1.5,
                   label=f"fin impulsion ({t_pulse_end*1e3:.1f} ms)")
        # Positions des mines
        for i, (cx, cy) in enumerate(mine_centroids):
            ax.axvline(cx, color="lime", ls="--", lw=2,
                       label=f"mine {i+1} (x={cx:.2f})")
        ax.set_xlabel("Position source x (m)", fontsize=11)
        ax.set_ylabel("Temps (ms)", fontsize=11)
        ax.set_title("B-scan : signal au nœud source vs position", fontsize=13, fontweight="bold")
        ax.legend(fontsize=8, loc="lower right")
        fig.colorbar(im, ax=ax, label="|u| (m)", shrink=0.7)
        plt.tight_layout()
        bscan_path = os.path.join(out_dir, "scan_bscan.png")
        plt.savefig(bscan_path, dpi=180, bbox_inches="tight")
        plt.close()
        print(f"  B-scan             -> {bscan_path}")

    # ── FIGURE 2 : profil énergie réfléchie + profondeur ─────────────────────
    xs_all   = [r[0] for r in results]
    depths   = [r[3] for r in results]
    energies = [r[4] for r in results]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True,
                                    gridspec_kw={"height_ratios": [1.5, 1.5]})
    fig.suptitle("Balayage sismique — profil de détection", fontsize=13, fontweight="bold")

    # Panel 1: Énergie réfléchie
    ax1.bar(xs_all, energies,
            width=max(0.05, (max(xs_all) - min(xs_all)) / len(xs_all) * 0.8),
            color="steelblue", alpha=0.85, edgecolor="navy", linewidth=0.5)
    for i, (cx, cy) in enumerate(mine_centroids):
        ax1.axvline(cx, color="red", lw=2, ls="--",
                    label=f"mine {i+1} x={cx:.2f} m")
    ax1.set_ylabel("Énergie réfléchie max|u|", fontsize=10)
    ax1.set_title("Amplitude maximale après fin de l'impulsion", fontsize=10)
    ax1.legend(fontsize=8)
    ax1.grid(True, alpha=0.3)

    # Panel 2: Profondeur estimée
    valid = [(x, d) for x, d in zip(xs_all, depths) if np.isfinite(d)]
    if valid:
        xv, dv = zip(*valid)
        ax2.scatter(xv, dv, c="crimson", s=50, zorder=5, edgecolors="darkred",
                    linewidths=0.5, label="profondeur estimée")
        ax2.plot(xv, dv, "r-", alpha=0.4, lw=1)
    for i, (cx, cy) in enumerate(mine_centroids):
        d_real = y_max - cy
        ax2.axvline(cx, color="red", lw=2, ls="--")
        ax2.axhline(d_real, color="goldenrod", lw=1, ls=":",
                    label=f"prof. réelle mine = {d_real:.2f} m")
    ax2.invert_yaxis()
    ax2.set_xlabel("Position source x (m)", fontsize=11)
    ax2.set_ylabel("Profondeur (m)", fontsize=10)
    ax2.set_title("Profondeur de la réflexion vs position source", fontsize=10)
    ax2.legend(fontsize=8, loc="lower right")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    fig_path = os.path.join(out_dir, "scan_profile.png")
    plt.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close()
    print(f"  scan_profile.png   -> {fig_path}")

    # ── LOCALISATION AUTOMATIQUE DES MINES ───────────────────────────────────
    detected_mines = localize_mines(results, y_max, mine_centroids, out_dir)

    return results


# ─────────────────────────────────────────────────────────────────────────────
# 4c. Localisation automatique des mines à partir du scan
# ─────────────────────────────────────────────────────────────────────────────

def localize_mines(results, y_max, mine_centroids_truth=None, out_dir=None):
    """
    Analyse les résultats du scan pour détecter automatiquement les mines.
    Méthode :
      1. Construire le profil d'énergie réfléchie E(x)
      2. Détecter les pics d'énergie → positions x des mines
      3. Estimer la profondeur à chaque pic
      4. Comparer à la vérité terrain si disponible
    Produit :
      - rapport textuel dans le terminal
      - scan_localisation.png : carte de localisation
      - scan_rapport.txt     : rapport texte
    """
    from scipy.signal import find_peaks

    xs       = np.array([r[0] for r in results])
    energies = np.array([r[4] for r in results])
    depths   = np.array([r[3] for r in results])
    t_echos  = np.array([r[2] if r[2] is not None else np.nan for r in results])

    # Remplacer NaN dans energies par 0
    energies = np.where(np.isfinite(energies), energies, 0.0)

    # ── Détection des pics d'énergie ────────────────────────────────────────
    median_e = np.median(energies)
    std_e    = np.std(energies)
    threshold = median_e + 0.8 * std_e

    # Distance minimale entre deux mines : au moins 0.9 m
    dx = float(xs[1] - xs[0]) if len(xs) > 1 else 0.15
    min_dist_idx = max(5, int(0.9 / dx))

    peaks, props = find_peaks(energies, height=threshold,
                              distance=min_dist_idx, prominence=0.1 * std_e)

    # ── Fusion des pics proches (< 1.2 m) ───────────────────────────────────
    # Le profil d'énergie peut présenter un plateau large au-dessus d'une mine
    # avec plusieurs pics locaux distincts.  On regroupe les pics voisins et on
    # conserve une seule détection par cluster (position = moyenne pondérée).
    # On stocke (best_idx, lo_idx, hi_idx) pour élargir la fenêtre de
    # raffinement sur toute l'étendue du cluster.
    if len(peaks) > 1:
        merge_dist = 1.2  # m
        groups = [[peaks[0]]]
        for pk in peaks[1:]:
            if xs[pk] - xs[groups[-1][-1]] < merge_dist:
                groups[-1].append(pk)
            else:
                groups.append([pk])
        peak_groups = []
        for g in groups:
            g = np.array(g)
            best = int(g[np.argmax(energies[g])])
            peak_groups.append((best, int(g.min()), int(g.max())))
    else:
        peak_groups = [(int(pk), int(pk), int(pk)) for pk in peaks]

    # ── Construire la liste des mines détectées ──────────────────────────────
    detected = []
    w = 2  # marge autour du cluster pour la fenêtre de pondération
    for (pk, g_lo, g_hi) in peak_groups:
        e_mine = float(energies[pk])
        # Fenêtre de raffinement = étendue du cluster ± marge
        i_lo = max(0, g_lo - w)
        i_hi = min(len(xs) - 1, g_hi + w)
        weights = energies[i_lo:i_hi+1]
        if weights.sum() > 0:
            x_refined = float(np.average(xs[i_lo:i_hi+1], weights=weights))
        else:
            x_refined = float(xs[pk])
        # Profondeur : moyenne pondérée sur la fenêtre
        d_vals = depths[i_lo:i_hi+1]
        mask = np.isfinite(d_vals)
        if mask.any() and weights[mask].sum() > 0:
            d_refined = float(np.average(d_vals[mask], weights=weights[mask]))
        else:
            d_refined = float(depths[pk]) if np.isfinite(depths[pk]) else np.nan
        detected.append({
            "x": x_refined,
            "depth": d_refined,
            "y": y_max - d_refined if np.isfinite(d_refined) else np.nan,
            "energy": e_mine,
        })

    # ── Rapport textuel ──────────────────────────────────────────────────────
    sep = "=" * 60
    lines = []
    lines.append("")
    lines.append(sep)
    lines.append("  RÉSULTAT DE LA DÉTECTION DE MINES")
    lines.append(sep)
    lines.append("")

    if not detected:
        lines.append("  Aucune mine détectée.")
    else:
        lines.append(f"  {len(detected)} mine(s) détectée(s) :")
        lines.append("")
        for i, m in enumerate(detected):
            lines.append(f"  ┌─ MINE {i+1} ─────────────────────────────────")
            lines.append(f"  │  Position horizontale : x = {m['x']:.3f} m")
            if np.isfinite(m['depth']):
                lines.append(f"  │  Profondeur estimée   : {m['depth']:.3f} m")
                lines.append(f"  │  Position verticale   : y = {m['y']:.3f} m")
            else:
                lines.append(f"  │  Profondeur           : non déterminée")
            lines.append(f"  │  Énergie réfléchie    : {m['energy']:.2e}")

            # Comparaison vérité terrain
            if mine_centroids_truth:
                dists = [np.hypot(m['x'] - cx, (m['y'] - cy) if np.isfinite(m['y']) else 0)
                         for cx, cy in mine_centroids_truth]
                best_i = int(np.argmin(dists))
                cx, cy = mine_centroids_truth[best_i]
                err_x = abs(m['x'] - cx)
                err_d = abs(m['depth'] - (y_max - cy)) if np.isfinite(m['depth']) else np.nan
                lines.append(f"  │  Vérité terrain       : mine @ ({cx:.3f}, {cy:.3f})")
                lines.append(f"  │  Erreur en x          : {err_x:.3f} m ({err_x/max(cx,0.01)*100:.1f}%)")
                if np.isfinite(err_d):
                    lines.append(f"  │  Erreur en profondeur : {err_d:.3f} m ({err_d/max(y_max-cy,0.01)*100:.1f}%)")
            lines.append(f"  └───────────────────────────────────────────")
            lines.append("")

    lines.append(sep)
    report = "\n".join(lines)
    print(report)

    # ── Sauvegarde du rapport ────────────────────────────────────────────────
    if out_dir:
        report_path = os.path.join(out_dir, "scan_rapport.txt")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"  rapport            -> {report_path}")

    # ── FIGURE : carte de localisation ───────────────────────────────────────
    if out_dir:
        fig, ax = plt.subplots(figsize=(10, 5))

        # Profil d'énergie normalisé
        e_norm = energies / energies.max() if energies.max() > 0 else energies
        ax.fill_between(xs, 0, e_norm, alpha=0.3, color="steelblue", label="énergie réfléchie (normalisée)")
        ax.plot(xs, e_norm, color="steelblue", lw=1.5)

        # Seuil de détection
        th_norm = threshold / energies.max() if energies.max() > 0 else 0
        ax.axhline(th_norm, color="gray", ls=":", lw=1, label=f"seuil détection")

        # Mines détectées
        for i, m in enumerate(detected):
            ax.axvline(m['x'], color="red", lw=2.5, ls="-", alpha=0.8)
            label_txt = f"MINE {i+1}\nx={m['x']:.2f} m"
            if np.isfinite(m['depth']):
                label_txt += f"\nprof={m['depth']:.2f} m"
            ax.annotate(label_txt,
                        xy=(m['x'], e_norm.max() * 0.95),
                        ha="center", va="top", fontsize=9, fontweight="bold",
                        color="red",
                        bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                                  edgecolor="red", alpha=0.9))

        # Vérité terrain
        if mine_centroids_truth:
            for i, (cx, cy) in enumerate(mine_centroids_truth):
                ax.axvline(cx, color="lime", lw=2, ls="--", alpha=0.7,
                           label=f"vérité mine {i+1} (x={cx:.2f})")

        ax.set_xlabel("Position x (m)", fontsize=11)
        ax.set_ylabel("Énergie réfléchie (normalisée)", fontsize=10)
        ax.set_title("Localisation des mines par balayage sismique", fontsize=13, fontweight="bold")
        ax.legend(fontsize=8, loc="upper right")
        ax.set_xlim(xs.min() - 0.1, xs.max() + 0.1)
        ax.set_ylim(0, 1.15)
        ax.grid(True, alpha=0.2)

        plt.tight_layout()
        loc_path = os.path.join(out_dir, "scan_localisation.png")
        plt.savefig(loc_path, dpi=180, bbox_inches="tight")
        plt.close()
        print(f"  localisation       -> {loc_path}")

    return detected


def plot_surface_signals(signals, node_ids, out_path):
    """Trace ux, uy, |u| pour tous les nœuds de surface."""
    fig, axs = plt.subplots(3, 1, figsize=(12, 8), sharex=True)

    for nid in node_ids:
        s = signals[nid]
        axs[0].plot(s["time"] * 1e3, s["ux"],    label=f"nœud {nid}", lw=0.8)
        axs[1].plot(s["time"] * 1e3, s["uy"],    label=f"nœud {nid}", lw=0.8)
        axs[2].plot(s["time"] * 1e3, s["unorm"], label=f"nœud {nid}", lw=0.8)

    axs[0].set_ylabel("$u_x$ (m)")
    axs[1].set_ylabel("$u_y$ (m)")
    axs[2].set_ylabel("$|u|$ (m)")
    axs[2].set_xlabel("temps (ms)")

    for ax in axs:
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=7, ncol=4)

    fig.suptitle("Signaux aux nœuds de surface")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"  figure surface     -> {out_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 8. Exports
# ─────────────────────────────────────────────────────────────────────────────

def export_matlab(signals, node_ids, out_path):
    """
    Exporte les signaux des nœuds de surface dans un CSV pivot compatible MATLAB/Python.

    Colonnes : time, ux_<nid>, uy_<nid>, unorm_<nid>, ...
    """
    if not node_ids:
        return

    # Utilise la grille temporelle du premier nœud comme référence
    ref_time = signals[node_ids[0]]["time"]

    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        # En-tête
        header = ["time"]
        for nid in node_ids:
            header += [f"ux_{nid}", f"uy_{nid}", f"unorm_{nid}"]
        writer.writerow(header)

        for k, t in enumerate(ref_time):
            row = [t]
            for nid in node_ids:
                s = signals[nid]
                if k < len(s["time"]):
                    row += [s["ux"][k], s["uy"][k], s["unorm"][k]]
                else:
                    row += [0.0, 0.0, 0.0]
            writer.writerow(row)

    print(f"  export MATLAB      -> {out_path}")


def export_features(signals, out_path):
    """
    Extrait des caractéristiques scalaires par nœud et les exporte en CSV.

    Colonnes : node_id, arrival_time, peak_abs_ux, peak_abs_uy, peak_unorm, energy_unorm
    """
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["node_id", "arrival_time",
                         "peak_abs_ux", "peak_abs_uy",
                         "peak_unorm", "energy_unorm"])

        for nid in sorted(signals.keys()):
            s = signals[nid]
            t     = s["time"]
            unorm = s["unorm"]

            # Temps d'arrivée : première fois où |u| dépasse 1 % du max global
            u_max = float(unorm.max()) if unorm.size else 0.0
            threshold = 0.01 * u_max
            above = np.where(unorm > threshold)[0]
            arrival = float(t[above[0]]) if above.size > 0 else float("nan")

            dt_mean = float(np.mean(np.diff(t))) if len(t) > 1 else 1.0
            energy  = float(np.sum(unorm**2) * dt_mean)

            writer.writerow([nid,
                             arrival,
                             float(np.max(np.abs(s["ux"]))),
                             float(np.max(np.abs(s["uy"]))),
                             u_max,
                             energy])

    print(f"  export features    -> {out_path}")


# ─────────────────────────────────────────────────────────────────────────────
# 9. Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    vp_default = float(np.sqrt((LAMBDA_DEFAULT + 2*MU_DEFAULT) / RHO_DEFAULT))

    parser = argparse.ArgumentParser(description="Détection de mine par écho d'onde élastique")
    parser.add_argument("--ut",    default="U_t.csv",
                        help="fichier temporel de déplacements (défaut : U_t.csv)")
    parser.add_argument("--mesh",  default="Maillages/Amdba/Maillage_mines.amdba",
                        help="fichier maillage AMDBA")
    parser.add_argument("--out",   default=".",
                        help="dossier de sortie (défaut : .)")
    parser.add_argument("--vp",    type=float, default=vp_default,
                        help=f"vitesse onde P en m/s (défaut : {vp_default:.0f})")
    parser.add_argument("--seuil", type=float, default=0.05,
                        help="seuil de détection écho, fraction du pic (défaut : 0.05)")
    # Arguments de simulation (via binaire C++)
    parser.add_argument("--run-sim",   action="store_true",
                        help="compiler et lancer bin/detection_mines (écrase U_t.csv)")
    parser.add_argument("--steps",     type=int,   default=2000,
                        help="nombre de pas de temps (défaut : 2000)")
    parser.add_argument("--dt",        type=float, default=1e-6,
                        help="pas de temps en secondes (défaut : 1e-6, condition CFL acier)")
    parser.add_argument("--static",    action="store_true",
                        help="lancer aussi la simulation statique (disp_static.csv)")
    parser.add_argument("--snapshots",  type=int, default=9, metavar="N",
                        help="générer une grille de N snapshots de propagation (défaut : 9)")
    parser.add_argument("--snap-comp", default="unorm", choices=["ux","uy","unorm"],
                        help="composante à visualiser dans les snapshots (défaut : unorm)")
    parser.add_argument("--anim", action="store_true",
                        help="générer une animation GIF de la propagation")
    parser.add_argument("--anim-frames", type=int, default=80,
                        help="nombre de frames pour l'animation GIF (défaut : 80)")
    parser.add_argument("--anim-fps", type=int, default=12,
                        help="fps de l'animation GIF (défaut : 12)")
    # ── Mode scan sismique ───────────────────────────────────────────────────
    parser.add_argument("--scan", action="store_true",
                        help="balayage source gauche→droite sur toute la surface")
    parser.add_argument("--scan-steps", type=int, default=3000,
                        help="pas de temps par simulation du scan (défaut : 3000)")
    parser.add_argument("--scan-stride", type=int, default=10,
                        help="stride U_t.csv dans le scan (défaut : 10)")
    parser.add_argument("--scan-seuil", type=float, default=0.02,
                        help="seuil détection écho pour le scan (défaut : 0.02)")
    # ── Condition CFL : dt_max ≈ h_min / Vp. Avec Vp≈1265 m/s et h_min≈0.05 m → dt_max≈4e-5
    # On prend 5e-6 par défaut pour une marge de sécurité.
    parser.add_argument("--disp",      default=None,
                        help="fichier disp.csv du champ final (défaut : <out>/disp.csv)")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    # ── Mode scan sismique ───────────────────────────────────────────────────
    if args.scan:
        print(f"\n[SCAN] Lecture maillage {args.mesh} ...")
        if not os.path.exists(args.mesh):
            print(f"ERREUR : maillage introuvable : {args.mesh}")
            sys.exit(1)
        node_coords, triangles, boundaries, source_nodes = read_amdba(args.mesh)
        print(f"      {len(node_coords)} nœuds | {len(triangles)} triangles")
        print(f"\n[SCAN] Balayage de gauche à droite ({args.scan_steps} pas, dt={args.dt:.2e} s) ...")
        scan_surface(
            amdba_path=args.mesh,
            node_coords=node_coords,
            triangles=triangles,
            out_dir=args.out,
            steps=args.scan_steps,
            dt=args.dt,
            stride=args.scan_stride,
            vp=args.vp,
            seuil=args.scan_seuil,
        )
        print("\nScan terminé.")
        sys.exit(0)

    # ── Maillage ─────────────────────────────────────────────────────────────
    print(f"\n[1] Lecture maillage {args.mesh} ...")
    if not os.path.exists(args.mesh):
        print(f"ERREUR : maillage introuvable : {args.mesh}")
        sys.exit(1)
    node_coords, triangles, boundaries, source_nodes = read_amdba(args.mesh)

    if not source_nodes:
        print("ERREUR : aucun nœud source dans le maillage.")
        sys.exit(1)

    src      = source_nodes[0]
    src_pos  = node_coords[src]
    mine_pos = mine_centroid(node_coords, triangles)

    print(f"      {len(node_coords)} nœuds  |  {len(triangles)} triangles  |  {len(boundaries)} bords")
    print(f"      Source : nœud {src}  @  {src_pos}")
    print(f"      Mine   : centroïde @ {mine_pos}")

    if mine_pos is None:
        print("AVERTISSEMENT : aucun élément de matériau 3 (mine) dans le maillage.")
        dist_geo = float("nan")
    else:
        dx = src_pos[0] - mine_pos[0]
        dy = src_pos[1] - mine_pos[1]
        dist_geo = float(np.sqrt(dx**2 + dy**2))
        t_echo_attendu = 2.0 * dist_geo / args.vp
        print(f"      Distance géométrique source-mine : {dist_geo:.4f} m")
        print(f"      Vp = {args.vp:.0f} m/s  →  écho attendu : {t_echo_attendu*1e3:.4f} ms")

    # ── Simulation EF C++ (optionnelle) ──────────────────────────────────────
    ut_path = args.ut
    if args.run_sim:
        print(f"\n[2] Lancement simulation C++ (steps={args.steps}, dt={args.dt:.2e} s) ...")
        ut_path = run_cpp_simulation(
            amdba_path=args.mesh,
            out_dir=args.out,
            steps=args.steps,
            dt=args.dt,
            run_static=args.static,
        )
    else:
        print(f"\n[2] Utilisation de {ut_path} existant (--run-sim pour relancer la simulation C++)")

    # ── Chargement ──────────────────────────────────────────────────────────
    print(f"\n[3] Chargement {ut_path} ...")
    if not os.path.exists(ut_path):
        print(f"ERREUR : fichier introuvable : {ut_path}")
        print("       Lancez avec --run-sim pour générer U_t.csv via la simulation C++.")
        sys.exit(1)
    signals = load_ut(ut_path)
    n_steps = len(list(signals.values())[0]["time"])
    t_total = list(signals.values())[0]["time"][-1]
    print(f"      {len(signals)} nœuds  |  {n_steps} pas de temps  |  durée = {t_total*1e3:.3f} ms")

    if not np.isnan(dist_geo):
        t_echo_attendu = 2.0 * dist_geo / args.vp
        if t_echo_attendu > t_total:
            print(f"      ATTENTION : durée simulation ({t_total*1e3:.3f} ms) "
                  f"< temps écho ({t_echo_attendu*1e3:.4f} ms).")
            if n_steps > 1:
                dt_sim = list(signals.values())[0]["time"][1]
                steps_min = int(t_echo_attendu / dt_sim) + 500
                print(f"               → augmenter --steps à >= {steps_min}")

    # ── Détection ────────────────────────────────────────────────────────────
    print(f"\n[4] Détection écho au nœud source {src} ...")

    if src not in signals:
        print(f"ERREUR : nœud source {src} absent de {ut_path}.")
        sys.exit(1)

    sig_src = signals[src]
    t_emit, t_echo = detect_echo(sig_src["time"], sig_src["unorm"], seuil=args.seuil)

    if t_echo is not None:
        dist_calc = distance_depuis_echo(t_emit, t_echo, args.vp)
        print(f"      t_emission = {t_emit*1e3:.4f} ms")
        print(f"      t_echo     = {t_echo*1e3:.4f} ms")
        print(f"      Δt         = {(t_echo-t_emit)*1e3:.4f} ms")
        print(f"      Distance calculée : {dist_calc:.4f} m")
        if not np.isnan(dist_geo):
            erreur = abs(dist_calc - dist_geo) / dist_geo * 100.0
            print(f"      Distance réelle   : {dist_geo:.4f} m")
            print(f"      Erreur            : {erreur:.1f} %")
    else:
        dist_calc = 0.0
        print("      Aucun écho visible dans la durée de simulation actuelle.")

    # ── Exports ──────────────────────────────────────────────────────────────
    print(f"\n[5] Export dans {args.out}/ ...")

    plot_detection(
        sig_src["time"], sig_src["unorm"],
        t_emit, t_echo,
        dist_calc, dist_geo, args.vp,
        os.path.join(args.out, "detection_echo.png"),
    )

    surf_ids = surface_node_ids(node_coords, signals)
    if surf_ids:
        plot_surface_signals(
            signals, surf_ids,
            os.path.join(args.out, "surface_signals.png"),
        )
        export_matlab(
            signals, surf_ids,
            os.path.join(args.out, "surface_signals_matlab.csv"),
        )

    export_features(signals, os.path.join(args.out, "features_nodes.csv"))

    # ── Champ de déplacement final (disp.csv) ─────────────────────────────────
    disp_path = args.disp or os.path.join(args.out, "disp.csv")
    if os.path.exists(disp_path):
        print(f"\n[6] Champ de d\u00e9placement dynamique ({disp_path}) ...")
        disp = load_disp(disp_path)
        for comp in ("ux", "uy", "unorm"):
            plot_displacement_field(
                node_coords, triangles, disp, comp,
                src_pos, mine_pos,
                os.path.join(args.out, f"disp_{comp}.png"),
                title=f"Champ de d\u00e9placement dynamique \u2013 \u00e9tat final \u2013 {comp}",
            )
    else:
        print(f"\n[6] disp.csv introuvable \u2014 relancez avec --run-sim.")

    # \u2500\u2500 Champ de d\u00e9placement statique \u2500\u2500
    disp_static_path = os.path.join(args.out, "disp_static.csv")
    if os.path.exists(disp_static_path):
        print(f"\n[7] Champ de d\u00e9placement statique ({disp_static_path}) ...")
        disp_static = load_disp(disp_static_path)
        for comp in ("ux", "uy", "unorm"):
            plot_displacement_field(
                node_coords, triangles, disp_static, comp,
                src_pos, mine_pos,
                os.path.join(args.out, f"disp_static_{comp}.png"),
                title=f"Champ de d\u00e9placement statique \u2013 {comp}",
            )
    elif args.static:
        print(f"\n[7] disp_static.csv introuvable apr\u00e8s simulation \u2014 v\u00e9rifier les erreurs C++.")
    # \u2500\u2500 Animation GIF \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    # ── Grille de snapshots (statique) ────────────────────────────────────────
    if args.snapshots > 0:
        print(f"\n[8] Grille de {args.snapshots} snapshots ({args.snap_comp}) ...")
        make_snapshot_grid(
            node_coords, triangles, ut_path,
            signals=signals,
            src_node=src,
            t_emit=t_emit,
            t_echo=t_echo,
            component=args.snap_comp,
            n_snapshots=args.snapshots,
            out_path=os.path.join(args.out, f"propagation_{args.snap_comp}.png"),
        )

    # ── Animation GIF (dynamique) ─────────────────────────────────────────────
    if args.anim:
        print(f"\n[9] Animation GIF ({args.anim_frames} frames, {args.anim_fps} fps, {args.snap_comp}) ...")
        make_animation(
            node_coords, triangles, ut_path,
            signals=signals,
            src_node=src,
            component=args.snap_comp,
            n_frames=args.anim_frames,
            fps=args.anim_fps,
            out_path=os.path.join(args.out, f"animation_{args.snap_comp}.gif"),
        )
    print("\nTerminé.")


if __name__ == "__main__":
    main()
