import math
from .constant import SUITE_CAQUOT, M_TO_CM, CM2_TO_MM2


def calculer_ferraillage_transversale(poutre, nb_brin: int, phi_t: int) -> dict:
    """
    Calcule le dimensionnement des armatures transversales selon BAEL 91 (Art. A.5.1).
    Formule : At / (b0 * st) >= max((tau_u0 - 0.3 * k * ft28) / (0.9 * fe / gamma_s), 0.4 / fe)
    """
    # Section totale d'un cours d'armatures transversales en cm²
    A_t_trans_cm2 = poutre.calculer_section_reelle([(nb_brin, phi_t)])
    A_t_m2 = A_t_trans_cm2 / 10000.0

    # Résistance à la traction plafonnée à 3.3 MPa pour le cisaillement
    ft28_cis = min(poutre.ft28_MPa, 3.3)
    k = 1.0  # Flexion simple sans reprise de bétonnage

    # Terme lié au béton : 0.3 * k * ft28
    terme_beton = 0.3 * k * ft28_cis
    tau_u0 = poutre.tau_u0_MPa

    # At / (b0 * st) requis par l'effort tranchant
    if tau_u0 > terme_beton:
        ratio_effort = (tau_u0 - terme_beton) / (0.9 * poutre.fsu_MPa)
    else:
        ratio_effort = 0.0

    # Ratio minimal réglementaire BAEL : (At * fe) / (b0 * st) >= 0.4 MPa
    ratio_min = 0.4 / poutre.fe_MPa

    # Ratio déterminant
    ratio_requis = max(ratio_effort, ratio_min)

    # Espacement calculé st (en m puis cm)
    if ratio_requis > 0:
        st_m = A_t_m2 / (poutre.b_m * ratio_requis)
        st_cm = st_m * 100.0
    else:
        st_cm = 40.0

    # Espacement maximal réglementaire BAEL (Art. A.5.1,22)
    # st_max = min(0.9 * d, 40 cm, At * fe / (0.4 * b0))
    st_max_regle1 = 0.9 * poutre.d_m * 100.0
    st_max_regle2 = 40.0
    st_max_regle3 = (A_t_trans_cm2 * poutre.fe_MPa) / (0.4 * poutre.b_cm)
    st_max_cm = min(st_max_regle1, st_max_regle2, st_max_regle3)

    # Espacement théorique retenu
    st_theorique_cm = min(st_cm, st_max_cm)

    # Arrondi ou choix dans la suite de Caquot
    poutre.st_cm = round(st_theorique_cm, 2)
    poutre.st_max_cm = round(st_max_cm, 2)

    # Répartition Caquot sur la demi-portée
    rep = repartition_caquot(poutre)

    return {
        "phi_t": phi_t,
        "nb_brin": nb_brin,
        "A_t_trans_cm2": round(A_t_trans_cm2, 2),
        "tau_u0": round(tau_u0, 3),
        "terme_beton": round(terme_beton, 3),
        "st_calcule": round(st_cm, 2),
        "st_max": round(st_max_cm, 2),
        "st0": rep["st0"],
        "st": round(st_theorique_cm, 2),
        "disposition": rep["disposition"],
        "suite_caquot_detail": rep.get("detail", ""),
    }


def repartition_caquot(poutre) -> dict:
    """
    Effectue la répartition des cadres selon la suite de Caquot sur la demi-portée de la poutre.
    Règle : 
    - Le premier cours est placé à st0 = st / 2 du nu d'appui.
    - La valeur de départ est la valeur de la suite immédiatement <= st calculé.
    - Chaque valeur de la suite est répétée n fois (n = ceil(L / 2) en mètres).
    - On arrête dès que la somme des espacements atteint ou dépasse la demi-portée L/2.
    """
    st_cible = min(poutre.st_cm, poutre.st_max_cm)
    
    # Premier cours à st0 = st / 2
    st0_cm = round(st_cible / 2.0, 1)
    poutre.st0_cm = st0_cm

    # Nombre de répétitions par espacement = demi-portée arrondie au mètre supérieur
    repetition = max(1, math.ceil(poutre.l_m / 2.0))

    # Trouver la valeur de départ dans la suite de Caquot (valeur <= st_cible)
    valeurs_admissibles = [x for x in SUITE_CAQUOT if x <= st_cible]
    if valeurs_admissibles:
        st_debut = max(valeurs_admissibles)
    else:
        st_debut = SUITE_CAQUOT[0]

    suite_a_utiliser = [x for x in SUITE_CAQUOT if x >= st_debut]

    disposition = [st0_cm]
    distance_cumulee = st0_cm
    demi_portee_cm = poutre.l_demi_cm

    for espacement in suite_a_utiliser:
        for _ in range(repetition):
            if distance_cumulee >= demi_portee_cm:
                break
            disposition.append(espacement)
            distance_cumulee += espacement
        if distance_cumulee >= demi_portee_cm:
            break

    # Si la demi-portée n'est pas encore couverte, répéter le dernier espacement
    while distance_cumulee < demi_portee_cm:
        dernier = disposition[-1] if len(disposition) > 1 else SUITE_CAQUOT[-1]
        disposition.append(dernier)
        distance_cumulee += dernier

    poutre.disposition = disposition

    return {
        "st0": st0_cm,
        "st": st_cible,
        "st_max": poutre.st_max_cm,
        "disposition": disposition,
    }
