# Rapport technique — « Réalité Déchirée » Hypercar (Phase 1)

**Livrable** : `Realite_DeChiree_Hypercar_Phase1.blend` + 9 rendus de contrôle 1920×1080 + scripts Python + archive ZIP.
**Moteur** : Cycles (GPU-compatible), échantillons96 pour les rendus finaux (128 par défaut dans le fichier), débruitage actif, échantillonnage adaptatif, transformée de vue AgX, exposition +0.45.

---

## 1. Conformité au cahier des charges

| Exigence | Statut | Détail |
|---|---|---|
| Voiture d'origine ~4,80 m × 2,05 m × 1,20 m | **PARTIELLEMENT** | Mesuré (bbox totale, aéro + miroirs inclus) : **4,96 × 2,20 × 1,21 m**. Carrosserie seule : 4,06 × 1,99 m. Longueur +3 % (éclateur + aileron), largeur +7 % (miroirs + plates d'aileron), hauteur conforme. |
| Empattement 2,90 m | **OUI** | Roues en x = ±1,45 m → 2,90 m exacts. |
| 4 roues, 2 places | **OUI** | 4 roues montées (avant 20"/arrière 21" proportionnels), 2 sièges-baquets. |
| Peinture noire profonde métallisée bleu | **OUI** | `CarPaint_DeepBlue_Black` : base (0,012 / 0,016 / 0,035), métal 0,85, vernis (coat) 1,0, écaillage procédural. |
| Carbone, alu sombre, titane brossé | **OUI** | `Carbon_Fiber_Twill` (texture tissage embarquée), `Metal_Aluminium_Dark`, `Metal_Titanium_Brushed` (échappements), `Rim_Gunmetal`. |
| Phares blancs froid / bleu électrique | **OUI** | LED blanches (DRL, barre arrière segmentée) + LED bleue (bandeau arrière, projecteurs, rétroviseurs, seuil). |
| Verre fumé | **OUI** | `Glass_Tinted` : transmission 1,0 + absorption volumique densité 420 (teinte fumée bleutée). |
| Jantes/raies/étrieurs détaillés | **OUI** | Jantes à 10 branches (révolution), pneus à sculpture (texture bump), disques percés/entailles, étriers bleus avec texte, rotules, ressorts. |
| Intérieur modélisé (2 sièges, tableau, volant, écrans) | **OUI** | 59 objets : sièges (coussin/dossier/appuie-tête/bolsters/fentes de harnais/ceintures), tableau + binnacle incliné, console, volant (jante + moyeu + manettes + colonne), 2 écrans (UI procédurale), pédalier, rétroviseur. |
| Pièces séparées pour future transformation | **PARTIELLEMENT** | Capot, portes G/D, pare-chocs, panneaux de toit/montants, roues, aileron, panneaux extraits = objets séparés avec origines propres. Les pivots optimaux pour la séquence de transformation ne sont pas encore validés (hors périmètre Phase 1). |
| 9 caméras nommées | **OUI** | CAMERA_01…09 (avant/arrière 3/4, profil, face, arrière, dessus, roupe, carrosserie, intérieur). |
| Éclairage studio + Cycles | **OUI** | 7 sources (key incliné, bandeau avant,2 rim, remplissage arrière, fond, fill intérieur), cyclorama. |
| ≥8 rendus ≥1920×1080 | **OUI** | **9 fichiers** FINAL_CAMERA_*.png, tous 1920×1080, 96 spp. |
| Réouverture réelle du .blend testée | **OUI** | Voir §5. |
| Textures externes ou embarquées | **OUI** | 4 textures générées embarquées (packed) : carbone, gomme,2 écrans. Aucune dépendance fichier externe manquante. |
| Scripts Python livrés | **OUI** | 9 fichiers dans `scripts/`. |
| Archive ZIP complète | **OUI** | `Realite_DeChiree_Hypercar_Phase1.zip`. |

## 2. Organisation du fichier (13 collections)

```
01_CAR_BODY        coque, panneaux extraits (capot, portes, pare-chocs, toit, montants), aileron
02_FRONT_DETAILS   phares (logements, DRL, projecteurs), grilles, canards, éclateur
03_REAR_DETAILS    barre LED + segments, grilles moteur, pots, diffuseur + aileron
04_SIDE_DETAILS    prises d'air, poignées encastrées, rétroviseurs, seuils
05_WHEELS          4 roues (pneus, jantes, moyeux), liners d'arche
06_BRAKES          disques, étriers + texte, flexibles
07_INTERIOR        59 objets (sièges, tableau, volant, console, écrans…)
08_GLASS           vitrage fumé (pare-brise, lateraux, lunette)
09_LIGHTS          7 sources
10_MECHANICAL_PARTS suspension (rotules, bras, ressorts)
11_MATERIALS_SUPPORT textures/sources embarquées
12_STUDIO          cyclorama, fond
13_CAMERAS         9 caméras
```

## 3. Méthode de construction (scripts)

- `scommon.py` — maillage loft/catmull-rom borné, booléens, extraction de panneaux (`extract_panel` + `clamp_to_box`), caméras/lumières.
- `smaterials.py` — 24 matériaux PBR + textures générées embarquées (tissage carbone, sculpture pneu, UI écrans).
- `sbody.py` — carrosserie par sections transversales (2,77→−2,38 m), profil vitrage, découpes structurelles (arches, prises d'air, pare-chocs), extraction des panneaux, aéro basse.
- `swheels.py` — jantes par révolution de profil, pneus sculptés, étriers, suspension, liners d'arche.
- `sinterior.py` — sièges, tableau, volant, console, écrans.
- `sdetails.py` — face avant, arrière, latéraux, aileron (profil aérodynamique).
- `sstudio.py` — cyclorama,7 sources,9 caméras.
- `build.py` — orchestrateur par étapes (matériaux → carrosserie → roues → intérieur → détails → studio → finalisation).
- `render.py` — rendu multi-caméras par ligne de commande.

## 4. Défauts découverts et corrigés (journal de QA)

1. **Panneaux explosés** à l'extraction → `extract_panel` réécrit (boîte de sélection + `clamp_to_box`).
2. **446 faces pliées** → tangentes Catmull-Rom bornées (Hermite), orientation des caps corrigée, test de volume par normales pondérées.
3. **Normales des panneaux** → `recalc_face_normals` à l'extraction (plis résiduels : capot14, portes4, pare-chocs… vérifié visuellement ensuite).
4. **Roues à l'origine** → construction en coordonnées locales, pivot local.
5. **Trop lumineux** → énergies des sources réduites, sol assombri.
6. **Bande grise sur les arches** (diagnostic long) : le liner, spéculaire à forte rugosité sous projecteurs → `Specular IOR Level` 0,05, rugosité 0,95, albedo 0,0008 ; tunnel d'arche absent ; carbone/CUI/alcantara assombris.
7. **Rotation après création** (binnacle/sièges/pivot tournant autour du monde) → géométrie créée centrée à l'origine, puis localisation/rotation.
8. **Intérieur blanc** → verre fumé réel (absorption volumique420), sheen0,1, luminaire intérieur6 W, écrans à faible émission.
9. **Vitrage « capsule »** → profil élargi (demi-toit0,715→0,735), pare-brise étendu à x0,75, toit moins saillant.
10. **Tache blanche en vue de dessus** → clearcoat rugosité0,03→0,10, key incliné, caméra06 en71°.
11. **LED brûlées** → émissions réduites (blanc3,5 / bleu2,5).

## 5. Test d'intégrité par réouverture (exécuté)

Fichier rouvert depuis le disque (`wm.open_mainfile`) après construction :

- 288 objets (264 meshes,9 caméras,7 lumières),24 matériaux
- **13 collections** conformes `01_CAR_BODY … 13_CAMERAS`
- **0 mesh sans matériau**
-4 textures embarquées (packed), **0 fichier externe manquant**
- Cycles,1920×1080 par défaut, débruitage + adaptatif actifs
- Matériaux clés présents (peinture, verre, carbone, alcantara, plastique)

## 6. Rendus de contrôle (9 ×1920×1080,96 spp)

| Fichier | Vue |
|---|---|
| FINAL_CAMERA_01_FRONT_3Q.png | Avant3/4 (générale) |
| FINAL_CAMERA_02_REAR_3Q.png | Arrière3/4 |
| FINAL_CAMERA_03_SIDE.png | Profil |
| FINAL_CAMERA_04_FRONT.png | Face avant |
| FINAL_CAMERA_05_REAR.png | Face arrière |
| FINAL_CAMERA_06_TOP.png | Dessus (angle haut71°) |
| FINAL_CAMERA_07_WHEEL_CLOSEUP.png | Roupe |
| FINAL_CAMERA_08_BODY_CLOSEUP.png | Carrosserie |
| FINAL_CAMERA_09_INTERIOR.png | Intérieur |

Durées :6–14 min par rendu (adaptatif).

## 7. Limites connues (déclarées honnêtement)

- Légères ondulations de reflet sur capot/toit (panneaux extraits lissés par normales de sommet).
- Détails de face avant (projecteurs, grilles) plus simples que le reste de la carrosserie.
- Le bandeau arrière LED est volontairement proche de la saturation (effet LED).
- Les pivots optimaux pour la transformation ne seront à valider qu'en Phase 2.
- Dimensions hors cahier des charges : +3 % en longueur, +7 % en largeur (aéro + miroirs inclus).
