# src/models/formatting.py
"""Formatage des rapports TXT (3 colonnes alignées) et CSV (Excel UTF-8 BOM)."""

import csv
import logging
from collections import Counter

from .constant import MU_LIM

logger = logging.getLogger(__name__)

LARGEUR_RACCORD = 75


def _row_txt(nom: str, param: str, valeur: str) -> str:
    """Formate une ligne TXT en 3 colonnes : Désignation | Paramètre | Valeur."""
    return f"  {nom:<32} {param:<26} = {valeur}"


def _section_txt(titre: str) -> list[str]:
    return [
        "\n" + "=" * LARGEUR_RACCORD,
        f"{titre:^{LARGEUR_RACCORD}}",
        "=" * LARGEUR_RACCORD,
    ]


def _group_caquot(disposition: list) -> str:
    """Regroupe une liste d'espacements Caquot, ex. '1×20 → 7×40 cm'."""
    if not disposition:
        return "—"
    blocs = []
    courant = disposition[0]
    compte = 0
    for val in disposition:
        if val == courant:
            compte += 1
        else:
            blocs.append(f"{compte}×{courant:g}")
            courant = val
            compte = 1
    blocs.append(f"{compte}×{courant:g}")
    return " → ".join(blocs) + " cm"


# =============================================================================
# RAPPORT TXT (3 colonnes alignées, libellés concis, statuts VALIDE/NON VALIDE)
# =============================================================================

def afficher_resume(poutre) -> list[str]:
    """Génère l'en-tête et les propriétés initiales de la poutre."""
    logger.info("Génération du résumé TXT.")
    ev_mpa = 3700.0 * (poutre.fc28_MPa ** (1.0 / 3.0))
    txt_res = [
        *_section_txt("PROPRIÉTÉS INITIALES DE LA POUTRE (BAEL 91)"),
        "\nGÉOMÉTRIE",
        _row_txt("Largeur", "b0", f"{poutre.b_cm:8.2f} cm"),
        _row_txt("Hauteur", "h", f"{poutre.h_cm:8.2f} cm"),
        _row_txt("Portée", "L", f"{poutre.l_m:8.2f} m"),
        _row_txt("Hauteur utile", "d = 0.9·h", f"{poutre.d_m:8.2f} m ({poutre.d_m*100:.1f} cm)"),
        _row_txt("Aciers comprimés", "d' = min(0.05, 0.1·h)", f"{poutre.d_prim_m:8.2f} m ({poutre.d_prim_m*100:.1f} cm)"),
        _row_txt("Moment quadratique", "I = b0·h³/12", f"{poutre.I_m4:8.6f} m⁴"),
        "\nMATÉRIAUX",
        _row_txt("Résistance compression", "fc28", f"{poutre.fc28_MPa:8.0f} MPa"),
        _row_txt("Résistance traction", "ft28 = 0.6 + 0.06·fc28", f"{poutre.ft28_MPa:8.2f} MPa"),
        _row_txt("Limite élastique acier", "fe", f"{poutre.fe_MPa:8.0f} MPa"),
        _row_txt("Contrainte béton ELU", "fbu = 0.85·fc28/(θ·γb)", f"{poutre.fbu_MPa:8.2f} MPa"),
        _row_txt("Contrainte acier ELU", "fsu = fe/γs", f"{poutre.fsu_MPa:8.2f} MPa"),
        _row_txt("Module instantané", "Eb = 11000·fc28^(1/3)", f"{poutre.Eb_MPa:8.0f} MPa"),
        _row_txt("Module différé", "Ev = 3700·fc28^(1/3)", f"{ev_mpa:8.0f} MPa"),
        "\nCHARGES & SOLLICITATIONS",
    ]
    if getattr(poutre, "G_kN_m", 0) > 0 or getattr(poutre, "Q_kN_m", 0) > 0:
        txt_res.extend([
            _row_txt("Charge permanente", "G", f"{poutre.G_kN_m:8.2f} kN/m"),
            _row_txt("Charge d'exploitation", "Q", f"{poutre.Q_kN_m:8.2f} kN/m"),
            _row_txt("Charge ultime", "pu = 1.35·G + 1.50·Q", f"{poutre.pu_kN_m:8.2f} kN/m"),
            _row_txt("Charge de service", "pser = G + Q", f"{poutre.pser_kN_m:8.2f} kN/m"),
        ])
    txt_res.extend([
        _row_txt("Moment ultime", "Mu", f"{poutre.M_u_kNm:8.2f} kN·m"),
        _row_txt("Moment de service", "Mser", f"{poutre.M_ser_kNm:8.2f} kN·m"),
        _row_txt("Effort tranchant", "Vu", f"{poutre.V_u_kN:8.2f} kN"),
        _row_txt("Effort réduit au nu", "Vu0", f"{poutre.V_u0_kN:8.2f} kN"),
        "\nELS & LIMITES",
        _row_txt("Fissuration", "Classe", f"{poutre.fis:>8}"),
        _row_txt("Contrainte béton ELS", "σ_bc = 0.6·fc28", f"{poutre.sigma_bc_bar_MPa:8.2f} MPa"),
        _row_txt("Contrainte acier ELS", "σ_st", f"{poutre.sigma_st_bar_MPa:8.2f} MPa"),
        _row_txt("Section minimale", "A_min", f"{poutre.A_min_cm2:8.2f} cm²"),
        _row_txt("Section maximale", "A_max = 0.05·b0·h", f"{poutre.A_max_cm2:8.2f} cm²"),
    ])
    return txt_res


def afficher_result_long(poutre) -> list[str]:
    """Formate les résultats du ferraillage longitudinal."""
    res_long = poutre.calculer_ferraillage_longitudinal()
    res_elu = res_long["res_elu"]
    res_els = res_long["res_els"]

    txt_res = [*_section_txt("FERRAILLAGE LONGITUDINAL (BAEL 91)")]

    if res_elu.get("utilite"):
        mu_lu = res_elu.get("mu_lu", MU_LIM)
        config_txt = "Simple armature" if res_elu["config"] == "Simple" else "Double armature"
        txt_res.extend([
            "\nELU",
            _row_txt("Moment réduit", "μ_bu = Mu/(b0·d²·fbu)", f"{res_elu['mu']:8.3f}"),
            _row_txt("Moment réduit limite", "μ_lu (Jean Perchat)", f"{mu_lu:8.3f}"),
            f"  ► {config_txt} (Pivot {res_elu.get('pivot', 'A')})",
            _row_txt("Axe neutre relatif", "α = 1.25·(1-√(1-2·μ_bu))", f"{res_elu['alpha']:8.3f}"),
            _row_txt("Bras de levier", "z = d·(1 - 0.4·α)", f"{res_elu['z']:8.3f} m"),
        ])
        if res_elu.get("M_r") is not None:
            txt_res.append(_row_txt("Moment résistant béton", "M_r", f"{res_elu['M_r']:8.3f} MN·m"))
        if res_elu.get("sigma_sc") is not None:
            txt_res.append(_row_txt("Contrainte comprimée", "σ_sc", f"{res_elu['sigma_sc']:8.2f} MPa"))
        txt_res.append(_row_txt("Section tendue ELU", "A_t,ELU", f"{res_elu['A_t']:8.2f} cm²"))
        if res_elu.get("A_c") and res_elu["A_c"] > 0:
            txt_res.append(_row_txt("Section comprimée ELU", "A_c,ELU", f"{res_elu['A_c']:8.2f} cm²"))

    if res_els.get("utilite") and poutre.fis != "FPP":
        config_els = "Simple armature" if res_els["config"] == "Simple" else "Double armature"
        txt_res.extend([
            "\nELS",
            _row_txt("Alpha service", "α_ser", f"{res_els['alpha']:8.3f}"),
            _row_txt("Axe neutre élastique", "y1 = α_ser·d", f"{res_els['y1']:8.3f} m"),
            _row_txt("Bras de levier ELS", "z_ser = d·(1 - α_ser/3)", f"{res_els['z']:8.3f} m"),
            _row_txt("Moment résistant béton", "M_rsb", f"{res_els['M_rsb']:8.3f} MN·m"),
            f"  ► {config_els}",
            _row_txt("Section tendue ELS", "A_t,ELS", f"{res_els['A_t']:8.2f} cm²"),
        ])
        if res_els.get("A_c") and res_els["A_c"] > 0:
            txt_res.append(_row_txt("Section comprimée ELS", "A_c,ELS", f"{res_els['A_c']:8.2f} cm²"))
    elif poutre.fis == "FPP":
        txt_res.append("\nELS : Fissuration peu préjudiciable (ELU déterminant).")

    txt_res.extend([
        "\nBILAN",
        _row_txt("Section théorique", "A_th", f"{poutre.A_t_final_cm2:8.2f} cm²"),
    ])
    if getattr(poutre, "A_c_final_cm2", 0) > 0:
        txt_res.append(_row_txt("Section comprimée", "A_c", f"{poutre.A_c_final_cm2:8.2f} cm²"))
    txt_res.extend([
        _row_txt("Section minimale", "A_min", f"{poutre.A_min_cm2:8.2f} cm²"),
        _row_txt("Section maximale", "A_max", f"{poutre.A_max_cm2:8.2f} cm²"),
    ])
    return txt_res


def afficher_result_cisaillement(poutre) -> list[str]:
    res = poutre.verifier_cisaillement()
    statut = "VALIDE" if res["condition"] else "NON VALIDE"
    return [
        *_section_txt("CISAILLEMENT (BAEL 91)"),
        _row_txt("Effort tranchant", "Vu", f"{res['V_u_kN']:8.2f} kN"),
        _row_txt("Effort réduit au nu", "Vu0", f"{res['V_u0_kN']:8.2f} kN"),
        _row_txt("Contrainte brute", "τ_u = Vu/(b0·d)", f"{res['tau_u_MPa']:8.3f} MPa"),
        _row_txt("Contrainte au nu", "τ_u0 = Vu0/(b0·d)", f"{res['tau_u0_MPa']:8.3f} MPa"),
        _row_txt("Contrainte limite", "τ_lim", f"{res['tau_lim_MPa']:8.3f} MPa"),
        _row_txt("Statut", "τ_u0 ≤ τ_lim", f"{statut}"),
    ]


def afficher_choix(poutre, compositions: list) -> list[str]:
    compteur = Counter()
    for nb, phi in compositions:
        if nb > 0 and phi > 0:
            compteur[int(phi)] += int(nb)
    choix_str = " + ".join(f"{nb} HA {phi}" for phi, nb in sorted(compteur.items(), reverse=True)) or "—"
    a_reel = poutre.calculer_section_reelle(compositions)
    statut = "VALIDE" if a_reel >= poutre.A_t_final_cm2 else "NON VALIDE"
    ecart = a_reel - poutre.A_t_final_cm2
    return [
        *_section_txt("ARMATURE RÉELLE SÉLECTIONNÉE"),
        _row_txt("Combinaison", "Barres", f"{choix_str}"),
        _row_txt("Section réelle", "A_réelle", f"{a_reel:8.2f} cm²"),
        _row_txt("Statut", "A_réelle ≥ A_th", f"{statut} ({ecart:+.2f} cm²)"),
    ]


def afficher_result_trans(poutre, phi_t: int, nb_brins: int) -> list[str]:
    res = poutre.calculer_ferraillage_transversale(nb_brin=nb_brins, phi_t=phi_t)
    return [
        *_section_txt("FERRAILLAGE TRANSVERSAL (BAEL 91)"),
        _row_txt("Cours retenu", f"{nb_brins} brins", f"HA {phi_t}"),
        _row_txt("Section d'un cours", "A_t = n·π·Øt²/4", f"{res['A_t_trans_cm2']:8.2f} cm²"),
        _row_txt("Terme béton", "0.3·k·min(ft28, 3.3)", f"{res['terme_beton']:8.3f} MPa"),
        _row_txt("Espacement calculé", "St_calc", f"{res['st_calcule']:8.2f} cm"),
        _row_txt("Espacement maximal", "St_max", f"{res['st_max']:8.2f} cm"),
        _row_txt("Espacement retenu", "St = min(St_calc, St_max)", f"{res['st']:8.2f} cm"),
        _row_txt("Premier cours", "St0 = St / 2", f"{res['st0']:8.2f} cm"),
    ]


def afficher_repartition_arm_trans(poutre, nb_brins: int, phi_t: int) -> str:
    rep = _group_caquot(getattr(poutre, "disposition", []))
    return f"\n  Répartition sur L/2 (Suite de Caquot) : {rep}"


def afficher_result_fleche(poutre) -> list[str]:
    res = poutre.verifier_fleche()
    disp = res["details_dispense"]
    s1 = "VALIDE" if disp["cond1_ok"] else "NON VALIDE"
    s2 = "VALIDE" if disp["cond2_ok"] else "NON VALIDE"
    s3 = "VALIDE" if disp["cond3_ok"] else "NON VALIDE"
    sf = "VALIDE" if res["condition"] else "NON VALIDE"
    return [
        *_section_txt("VÉRIFICATION DE LA FLÈCHE (BAEL 91 - ART. B.6.5,1)"),
        _row_txt("Condition 1", "h/L ≥ 1/16", f"{disp['cond1_val']:.4f} ≥ {disp['cond1_lim']:.4f} ({s1})"),
        _row_txt("Condition 2", "h/L ≥ 1/10", f"{disp['cond2_val']:.4f} ≥ {disp['cond2_lim']:.4f} ({s2})"),
        _row_txt("Condition 3", "As/(b0·d) ≤ 4.2/fe", f"{disp['cond3_val']:.5f} ≤ {disp['cond3_lim']:.5f} ({s3})"),
        _row_txt("Flèche estimée", "f = 5·Mser·L²/(48·Ev·I)", f"{res['f_cm']:8.2f} cm"),
        _row_txt("Flèche limite", "f_lim", f"{res['f_lim_cm']:8.2f} cm"),
        _row_txt("Statut final", "Dispense ou f ≤ f_lim", sf),
        "=" * LARGEUR_RACCORD,
    ]


# =============================================================================
# RAPPORT CSV STRUCTURÉ (séparateur ';', UTF-8 BOM pour Excel)
# Colonnes : Désignation ; Paramètre ; Formule ; Valeur ; Unité ; Observation
# =============================================================================

def generer_lignes_csv(
    poutre,
    compositions: list | None = None,
    phi_t: int = 0,
    nb_brins: int = 0,
) -> list[list[str]]:
    """Construit toutes les lignes du rapport CSV détaillé."""
    ev_mpa = 3700.0 * (poutre.fc28_MPa ** (1.0 / 3.0))
    res_long = poutre.calculer_ferraillage_longitudinal()
    res_elu = res_long["res_elu"]
    res_els = res_long["res_els"]
    res_cis = poutre.verifier_cisaillement()
    res_fleche = poutre.verifier_fleche()
    disp = res_fleche["details_dispense"]

    rows: list[list[str]] = [
        ["Désignation", "Paramètre", "Formule", "Valeur", "Unité", "Observation"],
        [],
        ["GÉOMÉTRIE"],
        ["Largeur", "b0", "Donnée", f"{poutre.b_cm:.2f}", "cm", ""],
        ["Hauteur", "h", "Donnée", f"{poutre.h_cm:.2f}", "cm", ""],
        ["Portée", "L", "Donnée", f"{poutre.l_m:.2f}", "m", ""],
        ["Hauteur utile", "d", "0.9 * h", f"{poutre.d_m*100:.1f}", "cm", f"{poutre.d_m:.2f} m"],
        ["Distance aciers comprimés", "d'", "min(0.05, 0.1 * h)", f"{poutre.d_prim_m*100:.1f}", "cm", f"{poutre.d_prim_m:.2f} m"],
        ["Moment quadratique", "I", "b0 * h^3 / 12", f"{poutre.I_m4:.6f}", "m^4", "Section brute"],
        [],
        ["MATÉRIAUX"],
        ["Résistance compression", "fc28", "Donnée", f"{poutre.fc28_MPa:.0f}", "MPa", ""],
        ["Résistance traction", "ft28", "0.6 + 0.06 * fc28", f"{poutre.ft28_MPa:.2f}", "MPa", ""],
        ["Limite élastique acier", "fe", "Donnée", f"{poutre.fe_MPa:.0f}", "MPa", ""],
        ["Contrainte béton ELU", "fbu", "0.85 * fc28 / (theta * gamma_b)", f"{poutre.fbu_MPa:.2f}", "MPa", "gamma_b = 1.5"],
        ["Contrainte acier ELU", "fsu", "fe / gamma_s", f"{poutre.fsu_MPa:.2f}", "MPa", "gamma_s = 1.15"],
        ["Module instantané", "Eb", "11000 * fc28^(1/3)", f"{poutre.Eb_MPa:.0f}", "MPa", ""],
        ["Module différé", "Ev", "3700 * fc28^(1/3)", f"{ev_mpa:.0f}", "MPa", "Fluage"],
        ["Fissuration", "Classe", "Donnée", poutre.fis, "", ""],
        ["Contrainte béton ELS", "sigma_bc", "0.6 * fc28", f"{poutre.sigma_bc_bar_MPa:.2f}", "MPa", ""],
        ["Contrainte acier ELS", "sigma_st", "BAEL Art. A.4.5,3", f"{poutre.sigma_st_bar_MPa:.2f}", "MPa", ""],
        [],
        ["CHARGES & SOLLICITATIONS"],
    ]

    if getattr(poutre, "G_kN_m", 0) > 0 or getattr(poutre, "Q_kN_m", 0) > 0:
        rows.extend([
            ["Charge permanente", "G", "Donnée", f"{poutre.G_kN_m:.2f}", "kN/m", ""],
            ["Charge d'exploitation", "Q", "Donnée", f"{poutre.Q_kN_m:.2f}", "kN/m", ""],
            ["Charge ultime", "pu", "1.35 * G + 1.50 * Q", f"{poutre.pu_kN_m:.2f}", "kN/m", ""],
            ["Charge de service", "pser", "G + Q", f"{poutre.pser_kN_m:.2f}", "kN/m", ""],
        ])

    rows.extend([
        ["Moment ultime", "Mu", "pu * L^2 / 8" if poutre.G_kN_m or poutre.Q_kN_m else "Donnée", f"{poutre.M_u_kNm:.2f}", "kN·m", ""],
        ["Moment de service", "Mser", "pser * L^2 / 8" if poutre.G_kN_m or poutre.Q_kN_m else "Donnée", f"{poutre.M_ser_kNm:.2f}", "kN·m", ""],
        ["Effort tranchant", "Vu", "pu * L / 2" if poutre.G_kN_m or poutre.Q_kN_m else "Donnée", f"{poutre.V_u_kN:.2f}", "kN", ""],
        ["Effort réduit au nu", "Vu0", "max(0, Vu - pu * 5*h/6)", f"{poutre.V_u0_kN:.2f}", "kN", ""],
        [],
        ["FLEXION LONGITUDINALE - ELU"],
        ["Moment réduit agissant", "mu_bu", "Mu / (b0 * d^2 * fbu)", f"{res_elu['mu']:.3f}", "", f"Pivot {res_elu.get('pivot', 'A')}"],
        ["Moment réduit limite", "mu_lu", "Formule Jean Perchat", f"{res_elu.get('mu_lu', MU_LIM):.3f}", "", res_elu["config"]],
        ["Axe neutre relatif", "alpha", "1.25 * (1 - sqrt(1 - 2*mu_bu))", f"{res_elu['alpha']:.3f}", "", ""],
        ["Bras de levier", "z", "d * (1 - 0.4 * alpha)", f"{res_elu['z']:.3f}", "m", ""],
        ["Section tendue ELU", "A_t,ELU", "Mu / (z * fsu)", f"{res_elu['A_t']:.2f}", "cm²", ""],
        ["Section comprimée ELU", "A_c,ELU", "", f"{res_elu.get('A_c', 0.0):.2f}", "cm²", ""],
        [],
        ["FLEXION LONGITUDINALE - ELS"],
        ["Alpha service", "alpha_ser", "15*sigma_bc / (15*sigma_bc + sigma_st)", f"{res_els['alpha']:.3f}", "", ""],
        ["Axe neutre élastique", "y1", "alpha_ser * d", f"{res_els['y1']:.3f}", "m", ""],
        ["Bras de levier ELS", "z_ser", "d * (1 - alpha_ser / 3)", f"{res_els['z']:.3f}", "m", ""],
        ["Moment résistant béton", "M_rsb", "0.5 * b0 * y1 * sigma_bc * z_ser", f"{res_els['M_rsb']:.3f}", "MN·m", res_els["config"]],
        ["Section tendue ELS", "A_t,ELS", "Mser / (z_ser * sigma_st)", f"{res_els['A_t']:.2f}", "cm²", ""],
        ["Section comprimée ELS", "A_c,ELS", "", f"{res_els.get('A_c', 0.0):.2f}", "cm²", ""],
        [],
        ["BILAN & ARMATURE RÉELLE"],
        ["Section minimale", "A_min", "0.23 * ft28 * b0 * d / fe", f"{poutre.A_min_cm2:.2f}", "cm²", "Non-fragilité"],
        ["Section maximale", "A_max", "0.05 * b0 * h", f"{poutre.A_max_cm2:.2f}", "cm²", ""],
        ["Section théorique finale", "A_th", "max(A_t_ELU, A_t_ELS, A_min)", f"{poutre.A_t_final_cm2:.2f}", "cm²", "VALIDE" if res_long["condition"] else "NON VALIDE"],
    ])

    if compositions:
        compteur = Counter()
        for nb, phi in compositions:
            if nb > 0 and phi > 0:
                compteur[int(phi)] += int(nb)
        choix_str = " + ".join(f"{nb} HA {phi}" for phi, nb in sorted(compteur.items(), reverse=True))
        a_reel = poutre.calculer_section_reelle(compositions)
        rows.append([
            "Armature réelle choisie", "A_réelle", choix_str, f"{a_reel:.2f}", "cm²",
            "VALIDE" if a_reel >= poutre.A_t_final_cm2 else "NON VALIDE",
        ])

    rows.extend([
        [],
        ["CISAILLEMENT"],
        ["Contrainte brute", "tau_u", "Vu / (b0 * d)", f"{res_cis['tau_u_MPa']:.3f}", "MPa", ""],
        ["Contrainte au nu", "tau_u0", "Vu0 / (b0 * d)", f"{res_cis['tau_u0_MPa']:.3f}", "MPa", ""],
        ["Contrainte limite", "tau_lim", "BAEL Art. A.5.1,21", f"{res_cis['tau_lim_MPa']:.3f}", "MPa", "VALIDE" if res_cis["condition"] else "NON VALIDE"],
    ])

    if phi_t > 0 and nb_brins > 0:
        res_t = poutre.calculer_ferraillage_transversale(nb_brin=nb_brins, phi_t=phi_t)
        rows.extend([
            [],
            ["ARMATURES TRANSVERSALES"],
            ["Section d'un cours", "A_t", f"{nb_brins} * pi * {phi_t}^2 / 4", f"{res_t['A_t_trans_cm2']:.2f}", "cm²", f"{nb_brins} brins HA {phi_t}"],
            ["Terme béton", "0.3*k*ft28", "0.3 * k * min(ft28, 3.3)", f"{res_t['terme_beton']:.3f}", "MPa", "k = 1.0"],
            ["Espacement calculé", "St_calc", "A_t / (b0 * ratio_requis)", f"{res_t['st_calcule']:.2f}", "cm", ""],
            ["Espacement maximal", "St_max", "min(0.9*d, 40, A_t*fe/(0.4*b0))", f"{res_t['st_max']:.2f}", "cm", ""],
            ["Espacement retenu", "St", "min(St_calc, St_max)", f"{res_t['st']:.2f}", "cm", ""],
            ["Premier cours", "St0", "St / 2", f"{res_t['st0']:.2f}", "cm", ""],
            ["Répartition Caquot", "L/2", "Suite de Caquot", _group_caquot(res_t.get("disposition", [])), "", ""],
        ])

    rows.extend([
        [],
        ["FLÈCHE"],
        ["Condition 1", "h/L", ">= 1/16", f"{disp['cond1_val']:.4f}", "", "VALIDE" if disp["cond1_ok"] else "NON VALIDE"],
        ["Condition 2", "h/L", ">= 1/10", f"{disp['cond2_val']:.4f}", "", "VALIDE" if disp["cond2_ok"] else "NON VALIDE"],
        ["Condition 3", "As/(b0*d)", "<= 4.2/fe", f"{disp['cond3_val']:.5f}", "", "VALIDE" if disp["cond3_ok"] else "NON VALIDE"],
        ["Flèche estimée", "f", "5 * Mser * L^2 / (48 * Ev * I)", f"{res_fleche['f_cm']:.2f}", "cm", "Fluage"],
        ["Flèche limite", "f_lim", "BAEL Art. B.6.5,3", f"{res_fleche['f_lim_cm']:.2f}", "cm", "VALIDE" if res_fleche["condition"] else "NON VALIDE"],
    ])
    return rows


def exporter_csv(
    chemin_fichier: str,
    poutre,
    compositions: list | None = None,
    phi_t: int = 0,
    nb_brins: int = 0,
) -> int:
    """Écrit le rapport CSV (UTF-8 BOM, séparateur ';') et retourne le nombre de lignes."""
    rows = generer_lignes_csv(poutre, compositions=compositions, phi_t=phi_t, nb_brins=nb_brins)
    with open(chemin_fichier, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerows(rows)
    return len(rows)
