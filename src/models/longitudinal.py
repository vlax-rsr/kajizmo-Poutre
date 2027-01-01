import math
from math import sqrt
from .constant import (
    GAMMA_B, GAMMA_S, COEF_EQUIVALENCE, M2_TO_CM2,
    calculer_mu_lu, calculer_alpha_lu
)
from .exceptions import SectionDepasseeError


def calculer_ferraillage_elu(poutre) -> dict:
    """
    Calcule le besoin d'acier à l'état limite ultime (ELU) selon les règles BAEL 91.
    """
    gamma = (poutre.M_u_kNm / poutre.M_ser_kNm) if poutre.M_ser_kNm > 0 else 1.4
    mu_lu = calculer_mu_lu(gamma, poutre.fc28_MPa, poutre.fe_MPa)

    mu_bu = poutre.M_u_MNm / (poutre.b_m * (poutre.d_m ** 2) * poutre.fbu_MPa)

    sol = {
        "utilite": True,
        "config": "Simple",
        "pivot": "A",
        "mu": round(mu_bu, 4),
        "mu_lu": round(mu_lu, 4),
        "alpha": None,
        "z": None,
        "M_r": None,
        "sigma_sc": None,
        "A_c": 0.0,
        "A_t": 0.0,
    }

    # Armatures comprimées si mu_bu > mu_lu
    if mu_bu > mu_lu:
        sol["config"] = "Double"
        sol["pivot"] = "B"
        alpha_l = calculer_alpha_lu(mu_lu)
        sol["alpha"] = round(alpha_l, 4)
        z_l = round(poutre.d_m * (1 - 0.4 * alpha_l), 4)
        sol["z"] = z_l
        
        # Moment résistant équilibré par le béton seul
        m_r = mu_lu * poutre.b_m * (poutre.d_m ** 2) * poutre.fbu_MPa
        sol["M_r"] = round(m_r, 4)
        m_res = poutre.M_u_MNm - m_r

        # Contrainte des aciers comprimés (formule de sécurité BAEL / Jean Perchat)
        delta_prime = poutre.d_prim_m / poutre.d_m
        sigma_sc_estime = 9.0 * gamma * poutre.fc28_MPa - delta_prime * (13.0 * poutre.fc28_MPa + 415.0)
        sigma_sc = min(poutre.fsu_MPa, max(100.0, sigma_sc_estime))
        sol["sigma_sc"] = round(sigma_sc, 2)

        # Calcul des sections d'armatures comprimées et tendues
        bras_aciers = max(0.01, poutre.d_m - poutre.d_prim_m)
        a_c = (m_res / (bras_aciers * sigma_sc)) * M2_TO_CM2
        a_t = ((m_r / (z_l * poutre.fsu_MPa)) + (m_res / (bras_aciers * poutre.fsu_MPa))) * M2_TO_CM2

        sol["A_c"] = round(max(0.0, a_c), 2)
        sol["A_t"] = round(max(0.0, a_t), 2)
    else:
        # Pivot A ou Pivot B standard
        alpha = 1.25 * (1.0 - sqrt(max(0.0, 1.0 - 2.0 * mu_bu)))
        sol["pivot"] = "A" if alpha < 0.259 else "B"
        sol["alpha"] = round(alpha, 4)
        z = round(poutre.d_m * (1 - 0.4 * alpha), 4)
        sol["z"] = z
        sol["A_t"] = round((poutre.M_u_MNm / (poutre.fsu_MPa * z)) * M2_TO_CM2, 2)
        sol["A_c"] = 0.0

    return sol


def calculer_ferraillage_els(poutre) -> dict:
    """
    Calcule le besoin d'acier à l'état limite de service (ELS) selon les règles BAEL 91.
    """
    alpha_bar = (COEF_EQUIVALENCE * poutre.sigma_bc_bar_MPa) / (
        COEF_EQUIVALENCE * poutre.sigma_bc_bar_MPa + poutre.sigma_st_bar_MPa
    )
    y1 = alpha_bar * poutre.d_m
    z_els = poutre.d_m * (1 - alpha_bar / 3)
    m_rsb = 0.5 * poutre.b_m * y1 * poutre.sigma_bc_bar_MPa * z_els

    sol = {
        "utilite": True,
        "config": "Simple",
        "alpha": round(alpha_bar, 4),
        "y1": round(y1, 4),
        "z": round(z_els, 4),
        "M_rsb": round(m_rsb, 4),
        "sigma_sc": None,
        "A_c": 0.0,
        "A_t": 0.0,
    }

    bras_aciers = max(0.01, poutre.d_m - poutre.d_prim_m)

    if poutre.M_ser_MNm > m_rsb:
        sol["config"] = "Double"
        # Contrainte dans les aciers comprimés à l'ELS
        sigma_sc = COEF_EQUIVALENCE * poutre.sigma_bc_bar_MPa * (y1 - poutre.d_prim_m) / max(0.001, y1)
        sigma_sc = max(10.0, sigma_sc)
        sol["sigma_sc"] = round(sigma_sc, 2)

        m_res = poutre.M_ser_MNm - m_rsb
        a_c = (m_res / (bras_aciers * sigma_sc)) * M2_TO_CM2
        a_t = ((m_rsb / (z_els * poutre.sigma_st_bar_MPa)) + (m_res / (bras_aciers * poutre.sigma_st_bar_MPa))) * M2_TO_CM2

        sol["A_c"] = round(max(0.0, a_c), 2)
        sol["A_t"] = round(max(0.0, a_t), 2)
    else:
        sol["A_t"] = round((poutre.M_ser_MNm / (z_els * poutre.sigma_st_bar_MPa)) * M2_TO_CM2, 2)
        sol["A_c"] = 0.0

    return sol


def calculer_ferraillage_longitudinal(poutre) -> dict:
    """
    Retourne la section longitudinale finale par enveloppe réglementaire ELU / ELS et non-fragilité.
    """
    res_elu = calculer_ferraillage_elu(poutre)
    res_els = calculer_ferraillage_els(poutre)

    # Détermination de l'utilité selon le cas de fissuration
    if poutre.fis == "FPP":
        # FPP : dimensionnement par l'ELU avec vérification compression du béton ELS
        a_t_theorique = res_elu["A_t"]
        a_c_theorique = res_elu["A_c"]
    else:
        # FP et FTP : enveloppe max(ELU, ELS)
        a_t_theorique = max(res_elu["A_t"], res_els["A_t"])
        a_c_theorique = max(res_elu["A_c"], res_els["A_c"])

    # Condition de non-fragilité
    a_t_final = max(a_t_theorique, poutre.A_min_cm2)
    a_c_final = a_c_theorique

    # Vérification section maximale admissible (5% de la section béton)
    if a_t_final > poutre.A_max_cm2:
        raise SectionDepasseeError(
            f"La section d'acier tendu requise ({a_t_final:.2f} cm²) dépasse le maximum admissible "
            f"({poutre.A_max_cm2:.2f} cm² = 5% b×h). Augmentez la section de béton."
        )

    return {
        "A_t_final_cm2": round(a_t_final, 2),
        "A_c_final_cm2": round(a_c_final, 2),
        "A_min_cm2": round(poutre.A_min_cm2, 2),
        "A_max_cm2": round(poutre.A_max_cm2, 2),
        "res_elu": res_elu,
        "res_els": res_els,
        "condition": a_t_final <= poutre.A_max_cm2,
        "arm_comp": a_c_final > 0.01,
    }
