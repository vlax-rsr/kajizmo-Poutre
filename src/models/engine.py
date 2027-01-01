import math
from math import sqrt
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional

from .constant import (
    GAMMA_B, GAMMA_S, THETA, COEF_EQUIVALENCE,
    COEF_FISSURATION, DIAMETRES, SECTIONS_HA, SUITE_CAQUOT,
    KN_TO_MN, M2_TO_CM2, M_TO_CM, CM2_TO_MM2, CM_TO_MM,
    calculer_mu_lu
)
from .longitudinal import calculer_ferraillage_longitudinal
from .exceptions import BaelError, SectionDepasseeError
from .cisaillement import verifier_cisaillement
from .transversal import calculer_ferraillage_transversale
from .fleche import verifier_fleche
from .charge import sollicitations


@dataclass
class Poutre:
    """Représente une poutre en béton armé selon le règlement BAEL 91."""

    b_cm: float
    h_cm: float
    l_m: float
    fc28_MPa: float
    fe_MPa: float
    fis: str
    G_kN_m: float = 0.00
    Q_kN_m: float = 0.00
    M_u_kNm: float = 0.00
    M_ser_kNm: float = 0.00
    V_u_kN: float = 0.00
    type_barre: str = "HA"

    pu_kN_m: float = field(init=False, default=0.0)
    pser_kN_m: float = field(init=False, default=0.0)
    b_m: float = field(init=False)
    h_m: float = field(init=False)
    M_u_MNm: float = field(init=False)
    M_ser_MNm: float = field(init=False)
    V_u_MN: float = field(init=False)
    V_u0_kN: float = field(init=False)
    d_m: float = field(init=False)
    d_prim_m: float = field(init=False)
    ft28_MPa: float = field(init=False)
    fbu_MPa: float = field(init=False)
    fsu_MPa: float = field(init=False)
    A_min_cm2: float = field(init=False)
    A_max_cm2: float = field(init=False)
    sigma_bc_bar_MPa: float = field(init=False)
    sigma_st_bar_MPa: float = field(init=False)
    tau_lim_MPa: float = field(init=False)
    tau_u_MPa: float = field(init=False)
    tau_u0_MPa: float = field(init=False)
    st0_cm: float = field(init=False)
    st_cm: float = field(init=False)
    st_max_cm: float = field(init=False)
    Eb_MPa: float = field(init=False)
    I_m4: float = field(init=False)
    f_lim_cm: float = field(init=False)
    f_cm: float = field(init=False)
    l_demi_cm: float = field(init=False)
    A_t_final_cm2: float = field(init=False)
    A_c_final_cm2: float = field(init=False)
    disposition: List[float] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        """Initialise les grandeurs et paramètres dérivés selon les règles BAEL 91."""
        self._calculer_parametres_derives()

    def _calculer_parametres_derives(self) -> None:
        """Calcule les caractéristiques mécaniques et géométriques de la section."""
        self.b_m = self.b_cm / 100.0
        self.h_m = self.h_cm / 100.0
        self.l_demi_cm = self.l_m * M_TO_CM / 2.0
        self.I_m4 = self.b_m * (self.h_m ** 3) / 12.0

        # Flèche limite admissible réglementaire (BAEL Art. B.6.5,3)
        if self.l_m <= 5.0:
            self.f_lim_cm = self.l_m * M_TO_CM / 500.0
        else:
            self.f_lim_cm = 0.5 + self.l_m * M_TO_CM / 1000.0

        # Si G et Q sont fournis, calcul automatique de pu, pser, Mu, Mser, Vu
        if (self.G_kN_m > 0 or self.Q_kN_m > 0) and self.l_m > 0:
            self.pu_kN_m = round(1.35 * self.G_kN_m + 1.50 * self.Q_kN_m, 3)
            self.pser_kN_m = round(self.G_kN_m + self.Q_kN_m, 3)
            self.M_u_kNm = round(self.pu_kN_m * (self.l_m ** 2) / 8.0, 3)
            self.M_ser_kNm = round(self.pser_kN_m * (self.l_m ** 2) / 8.0, 3)
            self.V_u_kN = round(self.pu_kN_m * self.l_m / 2.0, 3)
        elif self.l_m > 0 and self.V_u_kN > 0:
            self.pu_kN_m = round((2.0 * self.V_u_kN) / self.l_m, 3)
            self.pser_kN_m = round((8.0 * self.M_ser_kNm) / (self.l_m ** 2), 3) if self.M_ser_kNm > 0 else 0.0

        # Conversions d'efforts
        self.M_u_MNm = self.M_u_kNm * KN_TO_MN
        self.M_ser_MNm = self.M_ser_kNm * KN_TO_MN
        self.V_u_MN = self.V_u_kN * KN_TO_MN

        # Hauteurs utiles : d = 0.9 * h, d' = 0.05 m (ou 0.1 * h)
        self.d_m = 0.9 * self.h_m
        self.d_prim_m = min(0.05, 0.1 * self.h_m)

        # Résistances des matériaux selon BAEL 91
        self.ft28_MPa = round(0.06 * self.fc28_MPa + 0.6, 2)
        self.fbu_MPa = round(0.85 * self.fc28_MPa / (THETA * GAMMA_B), 2)
        self.fsu_MPa = round(self.fe_MPa / GAMMA_S, 2)

        # Module d'élasticité instantané du béton
        self.Eb_MPa = 11000.0 * (self.fc28_MPa ** (1.0 / 3.0))

        # Condition de non-fragilité (BAEL Art. A.4.2,1)
        self.A_min_cm2 = (
            0.23 * self.ft28_MPa * self.b_m * self.d_m / self.fe_MPa
        ) * M2_TO_CM2

        # Section maximale admissible (BAEL Art. A.4.1,2 : 5% de la section de béton)
        self.A_max_cm2 = 0.05 * self.b_cm * self.h_cm

        # Contraintes limites à l'ELS
        self.sigma_bc_bar_MPa = 0.6 * self.fc28_MPa
        self.sigma_st_bar_MPa = self._calculer_contrainte_acier_els()

        # Contrainte tangente limite admissible au cisaillement (BAEL Art. A.5.1,21)
        if self.fis == "FPP":
            self.tau_lim_MPa = min(round(0.20 * self.fc28_MPa / GAMMA_B, 2), 5.0)
        else:
            self.tau_lim_MPa = min(round(0.15 * self.fc28_MPa / GAMMA_B, 2), 4.0)

        # Effort tranchant réduit au nu d'appui pour charge uniformément répartie (BAEL A.5.1,23)
        if self.l_m > 0 and self.pu_kN_m > 0:
            v_u0 = self.V_u_kN - self.pu_kN_m * (5.0 * self.h_m / 6.0)
            self.V_u0_kN = max(0.0, v_u0)
        else:
            self.V_u0_kN = self.V_u_kN

        # Contrainte tangente conventionnelle : tau_u = Vu / (b0 * d)
        if self.b_m * self.d_m > 0:
            self.tau_u_MPa = round(self.V_u_MN / (self.b_m * self.d_m), 3)
            v_u0_mn = self.V_u0_kN * KN_TO_MN
            self.tau_u0_MPa = round(v_u0_mn / (self.b_m * self.d_m), 3)
        else:
            self.tau_u_MPa = 0.0
            self.tau_u0_MPa = 0.0

        self.A_t_final_cm2 = 0.0
        self.A_c_final_cm2 = 0.0
        self.st_cm = 0.0
        self.st0_cm = 0.0
        self.st_max_cm = 0.0
        self.f_cm = 0.0

    def _calculer_contrainte_acier_els(self) -> float:
        """Calcule la contrainte admissible des aciers à l'ELS selon la classe de fissuration."""
        coef_fiss = COEF_FISSURATION.get(self.type_barre, COEF_FISSURATION["HA"])
        if self.fis == "FPP":
            return float(self.fe_MPa)
        elif self.fis == "FP":
            return round(min(
                2.0 * self.fe_MPa / 3.0,
                max(0.5 * self.fe_MPa, 110.0 * sqrt(coef_fiss * self.ft28_MPa))
            ), 2)
        elif self.fis == "FTP":
            return round(min(
                0.5 * self.fe_MPa,
                max(0.4 * self.fe_MPa, 90.0 * sqrt(coef_fiss * self.ft28_MPa))
            ), 2)
        return float(self.fe_MPa)

    def calculer_ferraillage_longitudinal(self) -> dict:
        """Retourne la section longitudinale théorique requise (ELU + ELS)."""
        res = calculer_ferraillage_longitudinal(self)
        self.A_t_final_cm2 = res["A_t_final_cm2"]
        self.A_c_final_cm2 = res["A_c_final_cm2"]
        return res

    def verifier_cisaillement(self) -> dict:
        """Vérifie la contrainte de cisaillement au nu d'appui."""
        return verifier_cisaillement(self)

    @staticmethod
    def calculer_section_reelle(compositions: list) -> float:
        """Calcule la section d'acier réelle à partir d'une liste de tuples (nb_barres, phi_mm)."""
        section = 0.0
        for c in compositions:
            nb_barres, phi = c
            if nb_barres > 0 and phi > 0:
                section += nb_barres * (math.pi * (phi / 10.0) ** 2 / 4.0)
        return round(section, 2)

    def diametre_possible_arm_trans(self, phi_l_min_mm: float) -> list:
        """Retourne les diamètres transversaux admissibles selon BAEL (diam_t <= min(h/35, phi_l_min, b/10))."""
        diam_max = min(
            self.h_cm * CM_TO_MM / 35.0,
            phi_l_min_mm if phi_l_min_mm else 32.0,
            self.b_cm * CM_TO_MM / 10.0
        )
        return [x for x in DIAMETRES if x <= diam_max]

    def calculer_ferraillage_transversale(self, nb_brin: int, phi_t: int) -> dict:
        """Calcule l'armature transversale et sa disposition le long de la poutre."""
        return calculer_ferraillage_transversale(self, nb_brin, phi_t)

    def verifier_fleche(self) -> dict:
        """Vérifie les conditions de flèche forfaitaires et calcule la flèche estimée."""
        return verifier_fleche(self)

    def sollicitations(self, G_kN_m: float, Q_kN_m: float):
        """Calcule les sollicitations isostatiques sous charges réparties G et Q."""
        self.G_kN_m = G_kN_m
        self.Q_kN_m = Q_kN_m
        eff_interne = sollicitations(G_kN_m, Q_kN_m, self.l_m)
        self.M_u_kNm = eff_interne["M_u"]
        self.M_ser_kNm = eff_interne["M_ser"]
        self.V_u_kN = eff_interne["V_u"]
        self._calculer_parametres_derives()
        return eff_interne

    # =========================================================================
    # NOUVELLES FONCTIONNALITÉS INTÉGRÉES (MEILLEUR DES 2 VERSIONS)
    # =========================================================================

    @classmethod
    def proposer_armatures_longitudinales(
        cls,
        A_requis_cm2: float,
        b_cm: float,
        h_cm: float,
        enrobage_cm: float = 3.0,
        diametres_possibles: Optional[List[int]] = None
    ) -> List[Tuple[int, int]]:
        """
        Génère une proposition commerciale optimisée de barres longitudinales.
        Retourne une liste de tuples (nb_barres, diametre_mm), par exemple [(3, 20)] ou [(3, 20), (2, 16)].
        Respecte la largeur utile et l'espacement minimal entre barres selon BAEL.
        """
        if A_requis_cm2 <= 0:
            return [(2, 10)]

        if diametres_possibles is None:
            diametres_possibles = [10, 12, 14, 16, 20, 25, 32]

        largeur_utile_cm = b_cm - 2.0 * enrobage_cm - 1.6  # Déduction enrobage et étriers ~8mm

        meilleure_sol = None
        meilleur_ecart = float('inf')

        # 1. Tentative avec 1 seul lit homogène (2 à 5 barres)
        for phi in sorted(diametres_possibles, reverse=True):
            sec_barre = SECTIONS_HA[phi]
            phi_cm = phi / 10.0
            for n in range(2, 6):
                espacement_min = max(phi_cm, 2.0)
                encombrement = n * phi_cm + (n - 1) * espacement_min
                if encombrement <= largeur_utile_cm:
                    a_fourni = n * sec_barre
                    if a_fourni >= A_requis_cm2:
                        ecart = a_fourni - A_requis_cm2
                        if ecart < meilleur_ecart:
                            meilleur_ecart = ecart
                            meilleure_sol = [(n, phi)]
                        break

        # 2. Si non trouvé ou écart trop grand (> 3 cm²), tentative avec 2 lits
        if meilleure_sol is None or meilleur_ecart > 3.0:
            for phi1 in sorted(diametres_possibles, reverse=True):
                sec1 = SECTIONS_HA[phi1]
                for n1 in range(2, 5):
                    for phi2 in [p for p in diametres_possibles if p <= phi1]:
                        sec2 = SECTIONS_HA[phi2]
                        for n2 in range(2, 4):
                            a_fourni = n1 * sec1 + n2 * sec2
                            if a_fourni >= A_requis_cm2:
                                ecart = a_fourni - A_requis_cm2
                                if ecart < meilleur_ecart:
                                    meilleur_ecart = ecart
                                    meilleure_sol = [(n1, phi1), (n2, phi2)]

        if not meilleure_sol:
            sec14 = SECTIONS_HA[14]
            n = max(2, math.ceil(A_requis_cm2 / sec14))
            meilleure_sol = [(n, 14)]

        return meilleure_sol
