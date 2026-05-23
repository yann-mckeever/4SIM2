// ============================================================
// MAILLAGE PROJET MINES - CONDITIONS LIMITES SEPAREES
// ============================================================

Mesh.MshFileVersion = 2.2;

// 1. Paramètres
// --------------
lc_sol = 0.15;   
lc_mine = 0.03;  

L = 3.0;
H_roche = 1.0;
H_terre = 1.0; 
y_base = 1.4;

// Dimensions Mine (Chapeau)
mb_w = 0.30; mb_h = 0.05; 
mt_w = 0.10; mt_h = 0.05; 

// 2. Géométrie
// ------------

// --- ROCHE (Bas) ---
Point(1) = {0, 0, 0, lc_sol};
Point(2) = {L, 0, 0, lc_sol};
Point(3) = {L, H_roche, 0, lc_sol};  // Droite Interface
Point(4) = {0, H_roche, 0, lc_sol};  // Gauche Interface

Line(1) = {1, 2};  // FOND (Sigma_f)
Line(2) = {2, 3};  // Droite Roche
Line(3) = {3, 4};  // Interface
Line(4) = {4, 1};  // Gauche Roche

Line Loop(10) = {1, 2, 3, 4}; 
Plane Surface(1) = {10}; // Surface ROCHE

// --- TERRE (Haut) ---
Point(5) = {L, H_roche + H_terre, 0, lc_sol}; // Coin Haut-Droit
Point(6) = {0, H_roche + H_terre, 0, lc_sol}; // Coin Haut-Gauche

// Point IMPACT (Milieu de la surface)
Point(7) = {L/2, H_roche + H_terre, 0, lc_sol}; 

Line(5) = {3, 5};  // Droite Terre
// Surface Libre divisée en deux segments pour inclure le point impact
Line(61) = {5, 7}; // Droite -> Milieu
Line(62) = {7, 6}; // Milieu -> Gauche
Line(7) = {6, 4};  // Gauche Terre

// Boucle Terre : 3->5->7->6->4 ... et retour par -3
Line Loop(20) = {5, 61, 62, 7, -3}; 

// --- MINE 1 (Gauche) ---
x1 = 1.0; 
Point(101) = {x1 - mb_w/2, y_base, 0, lc_mine};          
Point(102) = {x1 + mb_w/2, y_base, 0, lc_mine};          
Point(103) = {x1 + mb_w/2, y_base + mb_h, 0, lc_mine};   
Point(104) = {x1 + mt_w/2, y_base + mb_h, 0, lc_mine};   
Point(105) = {x1 + mt_w/2, y_base + mb_h + mt_h, 0, lc_mine}; 
Point(106) = {x1 - mt_w/2, y_base + mb_h + mt_h, 0, lc_mine}; 
Point(107) = {x1 - mt_w/2, y_base + mb_h, 0, lc_mine};   
Point(108) = {x1 - mb_w/2, y_base + mb_h, 0, lc_mine};   
Line(101) = {101, 102}; Line(102) = {102, 103}; Line(103) = {103, 104};
Line(104) = {104, 105}; Line(105) = {105, 106}; Line(106) = {106, 107};
Line(107) = {107, 108}; Line(108) = {108, 101};
Line Loop(30) = {101, 102, 103, 104, 105, 106, 107, 108}; 

// --- MINE 2 (Droite) ---
x2 = 2.0; 
Point(201) = {x2 - mb_w/2, y_base, 0, lc_mine};
Point(202) = {x2 + mb_w/2, y_base, 0, lc_mine};
Point(203) = {x2 + mb_w/2, y_base + mb_h, 0, lc_mine};
Point(204) = {x2 + mt_w/2, y_base + mb_h, 0, lc_mine};
Point(205) = {x2 + mt_w/2, y_base + mb_h + mt_h, 0, lc_mine};
Point(206) = {x2 - mt_w/2, y_base + mb_h + mt_h, 0, lc_mine};
Point(207) = {x2 - mt_w/2, y_base + mb_h, 0, lc_mine};
Point(208) = {x2 - mb_w/2, y_base + mb_h, 0, lc_mine};
Line(201) = {201, 202}; Line(202) = {202, 203}; Line(203) = {203, 204};
Line(204) = {204, 205}; Line(205) = {205, 206}; Line(206) = {206, 207};
Line(207) = {207, 208}; Line(208) = {208, 201};
Line Loop(40) = {201, 202, 203, 204, 205, 206, 207, 208}; 

// --- Surfaces ---
Plane Surface(2) = {20, 30, 40}; // Terre avec trous
Plane Surface(3) = {30};         // Mine 1
Plane Surface(4) = {40};         // Mine 2

// ==========================================================
// 3. GROUPES PHYSIQUES (TAGS MIS A JOUR)
// ==========================================================

// --- VOLUMES ---
Physical Surface("TERRE", 1) = {2};
Physical Surface("ROCHE", 2) = {1};
Physical Surface("MINES", 3) = {3, 4};

// --- BORDS ---
// Sigma + (Droite) : Lignes 2 (Roche) et 5 (Terre)
Physical Line("SIGMA_PLUS", 11) = {2, 5};

// Sigma - (Gauche) : Lignes 4 (Roche) et 7 (Terre)
Physical Line("SIGMA_MOINS", 12) = {4, 7};

// Sigma f (Fond) : Ligne 1
Physical Line("SIGMA_F", 13) = {1};

// Surface Libre (Haut) : Lignes 61 et 62
Physical Line("SURFACE_LIBRE", 14) = {61, 62};

// Interface (Facultatif, pour info)
Physical Line("INTERFACE", 15) = {3};

// --- POINT SOURCE (Pour condition localisée) ---
// Tag 99 pour le retrouver facilement
Physical Point("SOURCE_IMPACT", 99) = {7};