import math

# Coefficients de sécurité BAEL 91
GAMMA_B = 1.5           # Béton en situation durable
GAMMA_S = 1.15          # Acier en situation durable
THETA = 1.0             # Coefficient d'application des charges (> 24h)
COEF_EQUIVALENCE = 15   # Coefficient d'équivalence acier-béton (n = Es / Eb)
MU_LIM = 0.372          # Moment réduit limite indicatif (FeE500)
ALPHA_LIM = 0.612       # Alpha limite indicatif (FeE500)

# Diamètres standards en mm
DIAMETRES = [6, 8, 10, 12, 14, 16, 20, 25, 32]

# Section nominale d'une barre en mm² et en cm²
SECTIONS_HA_MM2 = {d: round(math.pi * d**2 / 4, 2) for d in DIAMETRES}
SECTIONS_HA = {d: round(math.pi * (d / 10)**2 / 4, 2) for d in DIAMETRES}  # cm²

# Suite de Caquot officielle pour la répartition des cadres (en cm)
SUITE_CAQUOT = [7, 8, 9, 10, 11, 13, 16, 20, 25, 30, 35, 40]

# Coefficients de fissuration eta selon le type d'acier
COEF_FISSURATION = {
    "rond lisse": 1.0,
    "RL": 1.0,
    "HA": 1.6,
    "HA inf. 6mm": 1.3,
    "TSHA": 1.3,
}

# Facteurs de conversion
KN_TO_MN = 1e-3
KN_TO_N = 1e3
M2_TO_CM2 = 1e4
M_TO_CM = 100
M_TO_MM = 1e3
CM2_TO_MM2 = 1e2
CM_TO_MM = 10
MPA_TO_KPA = 1e3


def calculer_mu_lu(gamma: float, fc28: float, fe: float = 500.0, theta: float = 1.0) -> float:
    """
    Calcule le moment réduit limite mu_lu selon les règles BAEL 91 (formule Jean Perchat).
    gamma = Mu / Mser (>= 1.0)
    Pour fe = 500 MPa : mu_lu = (3220*theta*gamma + 51*fc28/theta - 3100) / 10000
    Pour fe = 400 MPa : mu_lu = (3440*theta*gamma + 49*fc28/theta - 3050) / 10000
    """
    gamma_val = max(1.0, float(gamma))
    if fe <= 400:
        mu = (3440 * theta * gamma_val + 49 * (fc28 / theta) - 3050) / 10000.0
    else:
        mu = (3220 * theta * gamma_val + 51 * (fc28 / theta) - 3100) / 10000.0
    # Bornes de sécurité
    return max(0.25, min(round(mu, 4), 0.392))


def calculer_alpha_lu(mu_lu: float) -> float:
    """Calcule alpha_lu correspondant à mu_lu en pivot B (alpha = 1.25*(1 - sqrt(1 - 2*mu)))."""
    if mu_lu <= 0.5:
        return round(1.25 * (1.0 - math.sqrt(max(0.0, 1.0 - 2.0 * mu_lu))), 4)
    return 1.0
