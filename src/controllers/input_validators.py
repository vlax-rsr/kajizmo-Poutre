"""
Module de validation pour Kajizmo.
Gère la validation robuste des entrées utilisateur selon le BAEL 91.
"""

import logging
from typing import Optional, Tuple, List
from src.utils import safe_float

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Exception levée lors d'une validation échouée."""
    pass


class InputValidator:
    """Validateur centralisé pour les entrées utilisateur."""
    
    # Constantes de validation
    MIN_B, MAX_B = 10, 200
    MIN_H, MAX_H = 15, 300
    MIN_L, MAX_L = 0.5, 50
    MIN_CHARGE, MAX_CHARGE = 0.0, 5000.0  # kN/m
    MIN_M, MAX_M = 0.01, 50000
    MIN_V, MAX_V = 0.01, 10000
    
    @staticmethod
    def valider_b(value: float) -> Tuple[bool, str]:
        """Valide la largeur."""
        if value <= 0:
            return False, "La largeur b doit être supérieure à 0 cm"
        if not (InputValidator.MIN_B <= value <= InputValidator.MAX_B):
            return False, f"b doit être entre {InputValidator.MIN_B} et {InputValidator.MAX_B} cm"
        return True, ""
    
    @staticmethod
    def valider_h(value: float) -> Tuple[bool, str]:
        """Valide la hauteur."""
        if value <= 0:
            return False, "La hauteur h doit être supérieure à 0 cm"
        if not (InputValidator.MIN_H <= value <= InputValidator.MAX_H):
            return False, f"h doit être entre {InputValidator.MIN_H} et {InputValidator.MAX_H} cm"
        return True, ""
    
    @staticmethod
    def valider_l(value: float) -> Tuple[bool, str]:
        """Valide la portée."""
        if value <= 0:
            return False, "La portée L doit être supérieure à 0 m"
        if not (InputValidator.MIN_L <= value <= InputValidator.MAX_L):
            return False, f"L doit être entre {InputValidator.MIN_L} et {InputValidator.MAX_L} m"
        return True, ""

    @staticmethod
    def valider_charge(label: str, value: float) -> Tuple[bool, str]:
        """Valide une charge linéique en kN/m."""
        if value < 0:
            return False, f"La charge {label} ne peut pas être négative"
        if value > InputValidator.MAX_CHARGE:
            return False, f"La charge {label} doit être ≤ {InputValidator.MAX_CHARGE} kN/m"
        return True, ""
    
    @staticmethod
    def valider_moment(label: str, value: float) -> Tuple[bool, str]:
        """Valide un moment."""
        if value <= 0:
            return False, f"Le moment {label} doit être supérieur à 0"
        if not (InputValidator.MIN_M <= value <= InputValidator.MAX_M):
            return False, f"{label} doit être entre {InputValidator.MIN_M} et {InputValidator.MAX_M} kN.m"
        return True, ""
    
    @staticmethod
    def valider_effort_tranchant(value: float) -> Tuple[bool, str]:
        """Valide l'effort tranchant."""
        if value <= 0:
            return False, "L'effort tranchant Vu doit être supérieur à 0"
        if not (InputValidator.MIN_V <= value <= InputValidator.MAX_V):
            return False, f"Vu doit être entre {InputValidator.MIN_V} et {InputValidator.MAX_V} kN"
        return True, ""
    
    @staticmethod
    def valider_nb_brins(value: int) -> Tuple[bool, str]:
        """Valide le nombre de brins."""
        if value <= 0:
            return False, "Le nombre de brins doit être supérieur à 0"
        return True, ""
    
    @staticmethod
    def valider_diametre(value: str) -> Tuple[bool, str]:
        """Valide la sélection d'un diamètre."""
        if not value or value.strip() == "":
            return False, "Sélectionnez un diamètre"
        try:
            phi = int(value)
            if phi <= 0:
                return False, "Diamètre invalide"
            return True, ""
        except ValueError:
            return False, "Diamètre invalide"
    
    @staticmethod
    def valider_toutes_entrees_charges(
        b_text: str, h_text: str, l_text: str,
        g_text: str, q_text: str,
    ) -> Tuple[bool, List[str]]:
        """
        Valide tous les champs de géométrie (obligatoires) et charges appliquées G et Q.
        """
        errors = []
        
        b = safe_float(b_text, 0.0)
        h = safe_float(h_text, 0.0)
        l = safe_float(l_text, -1.0)
        g = safe_float(g_text, -1.0)
        q = safe_float(q_text, -1.0)

        # Géométrie strictement obligatoire (b, h, L)
        if l <= 0:
            errors.append("La portée L doit être supérieure à 0 m")
        else:
            is_valid, msg = InputValidator.valider_l(l)
            if not is_valid:
                errors.append(msg)

        if b <= 0:
            errors.append("La largeur b doit être supérieure à 0 cm")
        else:
            is_valid, msg = InputValidator.valider_b(b)
            if not is_valid:
                errors.append(msg)

        if h <= 0:
            errors.append("La hauteur h doit être supérieure à 0 cm")
        else:
            is_valid, msg = InputValidator.valider_h(h)
            if not is_valid:
                errors.append(msg)

        # Charges G et Q
        if g < 0:
            errors.append("Renseignez la charge permanente G (≥ 0 kN/m)")
        else:
            is_valid, msg = InputValidator.valider_charge("G", g)
            if not is_valid:
                errors.append(msg)

        if q < 0:
            errors.append("Renseignez la charge d'exploitation Q (≥ 0 kN/m)")
        else:
            is_valid, msg = InputValidator.valider_charge("Q", q)
            if not is_valid:
                errors.append(msg)

        if g == 0 and q == 0:
            errors.append("La somme des charges (G + Q) doit être strictement positive")

        return len(errors) == 0, errors

    @staticmethod
    def valider_toutes_entrees_sollicitations(
        b_text: str, h_text: str, l_text: str,
        mu_text: str, mser_text: str, vu_text: str,
    ) -> Tuple[bool, List[str]]:
        """
        Valide la géométrie (obligatoire) et les sollicitations directes Mu, Mser, Vu.
        """
        errors = []

        b = safe_float(b_text, 0.0)
        h = safe_float(h_text, 0.0)
        l = safe_float(l_text, -1.0)
        mu = safe_float(mu_text, -1.0)
        mser = safe_float(mser_text, -1.0)
        vu = safe_float(vu_text, -1.0)

        # Géométrie strictement obligatoire (b, h, L)
        if l <= 0:
            errors.append("La portée L doit être supérieure à 0 m")
        else:
            is_valid, msg = InputValidator.valider_l(l)
            if not is_valid:
                errors.append(msg)

        if b <= 0:
            errors.append("La largeur b doit être supérieure à 0 cm")
        else:
            is_valid, msg = InputValidator.valider_b(b)
            if not is_valid:
                errors.append(msg)

        if h <= 0:
            errors.append("La hauteur h doit être supérieure à 0 cm")
        else:
            is_valid, msg = InputValidator.valider_h(h)
            if not is_valid:
                errors.append(msg)

        # Sollicitations directes ELU/ELS
        is_valid, msg = InputValidator.valider_moment("Mu", mu)
        if not is_valid:
            errors.append(msg)

        is_valid, msg = InputValidator.valider_moment("Mser", mser)
        if not is_valid:
            errors.append(msg)

        if mu > 0 and mser > 0 and mser > mu:
            errors.append("Le moment de service Mser ne doit pas dépasser le moment ultime Mu")

        is_valid, msg = InputValidator.valider_effort_tranchant(vu)
        if not is_valid:
            errors.append(msg)

        return len(errors) == 0, errors

    # Rétrocompatibilité
    @staticmethod
    def valider_toutes_entrees(
        b_text: str, h_text: str, l_text: str,
        mu_text: str, mser_text: str, vu_text: str = "0",
    ) -> Tuple[bool, List[str]]:
        return InputValidator.valider_toutes_entrees_sollicitations(
            b_text, h_text, l_text, mu_text, mser_text, vu_text
        )
