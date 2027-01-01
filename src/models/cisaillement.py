def verifier_cisaillement(poutre) -> dict:
    """
    Vérifie la contrainte tangente de cisaillement au nu de l'appui selon le BAEL 91.
    tau_u = Vu / (b0 * d)
    tau_u0 = Vu0 / (b0 * d)
    """
    condition = poutre.tau_u0_MPa <= poutre.tau_lim_MPa
    return {
        "tau_u_MPa": round(poutre.tau_u_MPa, 3),
        "tau_u0_MPa": round(poutre.tau_u0_MPa, 3),
        "tau_lim_MPa": round(poutre.tau_lim_MPa, 3),
        "V_u_kN": round(poutre.V_u_kN, 2),
        "V_u0_kN": round(poutre.V_u0_kN, 2),
        "condition": condition,
    }
