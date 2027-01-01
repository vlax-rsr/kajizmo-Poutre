# src/models/fleche.py
from .constant import KN_TO_MN, M_TO_CM


def verifier_conditions_dispense_fleche(poutre) -> dict:
    """
    Vérifie les 3 conditions de dispense de calcul de flèche selon le BAEL 91 (Art. B.6.5,1).
    Condition 1 : h / L >= 1 / 16
    Condition 2 : h / L >= (1 / 10) * (Mt / M0) (avec Mt = M0 pour poutre isostatique -> h/L >= 1/10)
    Condition 3 : As / (b0 * d) <= 4.2 / fe
    """
    h_m = poutre.h_m
    l_m = poutre.l_m
    b_m = poutre.b_m
    d_m = poutre.d_m

    # Ratio de hauteur
    ratio_hl = h_m / l_m if l_m > 0 else 0.0

    # Condition 1 (tolérance flottante 1e-9 pour éviter 0.6/6.0 < 0.1)
    cond1_lim = 1.0 / 16.0  # 0.0625
    cond1_ok = (ratio_hl + 1e-9) >= cond1_lim

    # Condition 2 (poutre simplement appuyée isostatique : Mt / M0 = 1.0)
    cond2_lim = 1.0 / 10.0  # 0.100
    cond2_ok = (ratio_hl + 1e-9) >= cond2_lim

    # Condition 3 : pourcentage d'armatures tendues
    a_t_cm2 = getattr(poutre, 'A_t_final_cm2', 0.0) or 0.0
    a_t_m2 = a_t_cm2 / 10000.0
    rho = a_t_m2 / (b_m * d_m) if (b_m * d_m) > 0 else 0.0
    cond3_lim = 4.2 / poutre.fe_MPa
    cond3_ok = rho <= (cond3_lim + 1e-9)

    dispense_accordee = cond1_ok and cond2_ok and cond3_ok

    return {
        "cond1_ok": cond1_ok,
        "cond1_val": round(ratio_hl, 4),
        "cond1_lim": round(cond1_lim, 4),
        "cond2_ok": cond2_ok,
        "cond2_val": round(ratio_hl, 4),
        "cond2_lim": round(cond2_lim, 4),
        "cond3_ok": cond3_ok,
        "cond3_val": round(rho, 5),
        "cond3_lim": round(cond3_lim, 5),
        "dispense": dispense_accordee,
    }


def calcul_fleche_estimee(poutre) -> float:
    """
    Calcul de la flèche de service sous moment M_ser (en cm) avec prise en compte du fluage du béton.
    Formule : f = 5 * M_ser * L² / (48 * E_eff * I)
    """
    # Module d'élasticité différé (fluage à long terme) selon BAEL : Ev = 3700 * (fc28)^(1/3)
    ev_mpa = 3700.0 * (poutre.fc28_MPa ** (1.0 / 3.0))
    # Moment quadratique brut
    i_m4 = poutre.I_m4
    # Flèche sous charge uniformément répartie
    m_ser_mnm = poutre.M_ser_MNm
    l_m = poutre.l_m

    if ev_mpa * i_m4 > 0:
        f_m = (5.0 / 48.0) * (m_ser_mnm * (l_m ** 2)) / (ev_mpa * i_m4)
        f_cm = f_m * M_TO_CM
    else:
        f_cm = 0.0

    return round(f_cm, 3)


def verifier_fleche(poutre) -> dict:
    """
    Vérification globale de la flèche (dispense BAEL ou vérification f <= f_lim).
    """
    dispense_info = verifier_conditions_dispense_fleche(poutre)
    poutre.f_cm = round(calcul_fleche_estimee(poutre), 2)

    # Flèche admissible réglementaire BAEL (Art. B.6.5,3)
    if poutre.l_m <= 5.0:
        f_lim_cm = poutre.l_m * 100.0 / 500.0
    else:
        f_lim_cm = 0.5 + (poutre.l_m * 100.0 / 1000.0)

    poutre.f_lim_cm = round(f_lim_cm, 2)

    # Si dispense BAEL vérifiée, la flèche est réglementairement réputée admissible
    condition = dispense_info["dispense"] or (poutre.f_cm <= poutre.f_lim_cm)

    return {
        "f_cm": poutre.f_cm,
        "f_lim_cm": poutre.f_lim_cm,
        "condition": condition,
        "dispense": dispense_info["dispense"],
        "details_dispense": dispense_info,
    }
