"""
Contrôleur principal de KAJIZMO - Poutre (BAEL 91 révisé 99).
Orchestre la saisie, les calculs du moteur BAEL, la mise à jour des cartes
de résultats, l'export TXT et les dialogues Guide rapide / À propos.
"""

import logging
from pathlib import Path
from typing import Optional

from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QFileDialog, QMessageBox

from src.controllers.calculation_coordinator import CalculationCoordinator
from src.controllers.input_validators import InputValidator
from src.services.preferences import (
    charger_preferences,
    obtenir_unite,
    sauvegarder_preferences,
    unites_depuis_config,
)
from src.utils import safe_float
from src.views.dialogs import AboutDialog, QuickGuideDialog
from src.views.main_view import MainView, resource_path

logger = logging.getLogger(__name__)


def _format_longitudinal_text(compositions: list) -> str:
    """Formate une liste de tuples (nb, phi) en texte concis, ex. '4 HA 20 + 2 HA 16'."""
    parts = [f"{int(nb)} HA {int(phi)}" for nb, phi in compositions if nb > 0 and phi > 0]
    return " + ".join(parts) if parts else "—"


class MainController:
    """Orchestrateur principal de l'application."""

    def __init__(self, app_config: Optional[dict] = None, project_root: Optional[Path] = None):
        self.app_config = app_config or {
            "app_name": "KAJIZMO - Poutre",
            "version": "1.0.0",
            "apropos": {
                "titre": "KAJIZMO - POUTRE",
                "sous_titre": "Dimensionnement d'une poutre selon BAEL 91 révisé 99",
                "description": (
                    "Application de bureau pour le dimensionnement des poutres en béton armé "
                    "(flexion, cisaillement, flèche) selon le règlement BAEL 91 révisé 99."
                ),
                "norme": "BAEL 91 révisé 99",
                "signature": "© 2027 Riana Stellia",
            },
            "guide_rapide": "docs/GUIDE_RAPIDE.md",
        }
        self.project_root = Path(project_root) if project_root else Path(resource_path("."))
        self.logo_path = self.project_root / "assets" / "kajizmo_rsa.png"
        self.guide_path = self.project_root / self.app_config.get("guide_rapide", "docs/GUIDE_RAPIDE.md")

        logger.info("Initialisation du MainController")
        self.view = MainView(app_name=self.app_config.get("app_name", "KAJIZMO - Poutre"))
        self.calc_coordinator = CalculationCoordinator()

        # Gestion des unités de force (comme KAJIZMO - Charge-Permanente)
        self.unites = unites_depuis_config(self.app_config)
        self.prefs = charger_preferences(self.project_root, self.app_config)
        self.unite_actuelle = obtenir_unite(self.prefs["unite_force"], self.unites)
        self._build_units_menu()
        self._appliquer_libelles_unite()

        self._connect_signals()
        logger.info("MainController initialisé avec succès")

    def _connect_signals(self):
        # Actions de l'en-tête
        self.view.b_export.clicked.connect(self.action_export_txt)
        self.view.b_reset.clicked.connect(self.action_reset)
        self.view.act_guide.triggered.connect(self.action_show_guide)
        self.view.act_about.triggered.connect(self.action_show_about)

        # Bascule Charges (G, Q) / Sollicitations
        self.view.cb_mode_saisie.currentIndexChanged.connect(self._changer_mode_saisie)

        # Actions principales
        self.view.b_armLong.clicked.connect(self.calculer_ferraillage_complet)
        self.view.btn_auto_bars.clicked.connect(self.action_proposer_barres_auto)

        # Recalcul instantané de A_réelle et du texte Longitudinale
        for spin in [self.view.spin_nb_1, self.view.spin_nb_2, self.view.spin_nb_3]:
            spin.valueChanged.connect(self._mettre_a_jour_section_reelle)
        for combo in [self.view.cb_phi_1, self.view.cb_phi_2, self.view.cb_phi_3]:
            combo.currentTextChanged.connect(self._mettre_a_jour_section_reelle)

        # Recalcul instantané de Transversale quand nb_brins ou Ø_t change
        self.view.spin_nb_4.valueChanged.connect(self.calculer_armature_transversale)
        self.view.cb_phi_4.currentTextChanged.connect(self.calculer_armature_transversale)

    def _build_units_menu(self):
        """Construit le sous-menu ⋮ → Unités (kN, daN, tf, kgf)."""
        self.view.menu_unites.clear()
        self._unit_group = QActionGroup(self.view.window)
        self._unit_group.setExclusive(True)
        for symbole, unite in self.unites.items():
            act = QAction(unite.label, self.view.window)
            act.setCheckable(True)
            act.setChecked(symbole == self.unite_actuelle.symbole)
            act.triggered.connect(lambda _checked, s=symbole: self._changer_unite(s))
            self._unit_group.addAction(act)
            self.view.menu_unites.addAction(act)

    def _appliquer_libelles_unite(self):
        s = self.unite_actuelle.symbole
        self.view.lbl_u_g.setText(f"{s}/m")
        self.view.lbl_u_q.setText(f"{s}/m")
        self.view.lbl_u_mu.setText(f"{s}·m")
        self.view.lbl_u_mser.setText(f"{s}·m")
        self.view.lbl_u_vu.setText(s)

    def _changer_unite(self, nouveau_symbole: str):
        if nouveau_symbole not in self.unites or nouveau_symbole == self.unite_actuelle.symbole:
            return
        ancienne = self.unite_actuelle
        nouvelle = self.unites[nouveau_symbole]
        ratio = nouvelle.facteur / ancienne.facteur

        # Convertir les champs déjà remplis
        for widget in (self.view.e_G, self.view.e_Q, self.view.e_Mu, self.view.e_Mser, self.view.e_Vu):
            txt = widget.text().strip()
            if txt:
                val = safe_float(txt, -1.0)
                if val >= 0:
                    widget.setText(f"{val * ratio:.{nouvelle.decimales}f}")

        self.unite_actuelle = nouvelle
        self.prefs["unite_force"] = nouvelle.symbole
        sauvegarder_preferences(self.project_root, self.prefs)
        self._appliquer_libelles_unite()

    def _changer_mode_saisie(self, index: int):
        self.view.stack_sollic.setCurrentIndex(index)

    def _get_charges_actuelles(self):
        """Calcule G total (en kN/m, poids propre béton inclus si coché) et Q (en kN/m)."""
        facteur = self.unite_actuelle.facteur
        g_base = safe_float(self.view.e_G.text(), 0.0) / facteur
        q = safe_float(self.view.e_Q.text(), 0.0) / facteur

        if self.view.chk_poids_propre.isChecked():
            b_cm = safe_float(self.view.e_b.text(), 0.0)
            h_cm = safe_float(self.view.e_h.text(), 0.0)
            if b_cm > 0 and h_cm > 0:
                g_base += 25.0 * (b_cm / 100.0) * (h_cm / 100.0)

        return g_base, q

    def _get_fissuration_code(self) -> str:
        texte = self.view.cb_fis.currentText().lower()
        if "peu" in texte:
            return "FPP"
        if "très" in texte or "tres" in texte:
            return "FTP"
        return "FP"

    # ==================== CALCUL COMPLET ====================

    def calculer_ferraillage_complet(self):
        """Exécute le dimensionnement complet BAEL 91."""
        logger.info("Début du dimensionnement complet BAEL 91")
        try:
            b_text = self.view.e_b.text().strip()
            h_text = self.view.e_h.text().strip()
            l_text = self.view.e_L.text().strip()

            b = safe_float(b_text, 0.0)
            h = safe_float(h_text, 0.0)
            l = safe_float(l_text, 0.0)

            fc28 = safe_float(self.view.cb_fc28.currentText(), 25.0)
            fe = safe_float(self.view.cb_fe.currentText(), 500.0)
            fis = self._get_fissuration_code()

            if self.view.cb_mode_saisie.currentIndex() == 1:
                facteur = self.unite_actuelle.facteur
                mu_knm = safe_float(self.view.e_Mu.text(), 0.0) / facteur
                mser_knm = safe_float(self.view.e_Mser.text(), 0.0) / facteur
                vu_kn = safe_float(self.view.e_Vu.text(), 0.0) / facteur

                is_valid, errors = InputValidator.valider_toutes_entrees_sollicitations(
                    b_text, h_text, l_text, str(mu_knm), str(mser_knm), str(vu_kn)
                )
                if not is_valid:
                    QMessageBox.warning(self.view.window, "Données invalides", "• " + "\n• ".join(errors))
                    return

                poutre = self.calc_coordinator.construire_poutre(
                    b_cm=b, h_cm=h, l_m=l, fc28_MPa=fc28, fe_MPa=fe, fis=fis,
                    M_u_kNm=mu_knm,
                    M_ser_kNm=mser_knm,
                    V_u_kN=vu_kn,
                )
            else:
                g, q = self._get_charges_actuelles()
                is_valid, errors = InputValidator.valider_toutes_entrees_charges(
                    b_text, h_text, l_text, str(g), str(q)
                )
                if not is_valid:
                    QMessageBox.warning(self.view.window, "Données invalides", "• " + "\n• ".join(errors))
                    return

                poutre = self.calc_coordinator.construire_poutre(
                    b_cm=b, h_cm=h, l_m=l, fc28_MPa=fc28, fe_MPa=fe, fis=fis,
                    G_kN_m=g, Q_kN_m=q,
                )

            if not poutre:
                QMessageBox.critical(self.view.window, "Erreur", "Impossible de créer la poutre.")
                return

            # 1. Flexion longitudinale
            arm_long = self.calc_coordinator.calculer_ferraillage_longitudinal()
            ath = arm_long.get("A_t_final_cm2", 0.0)
            ac = arm_long.get("A_c_final_cm2", 0.0)
            self.view.lbl_sec.setText(f"{ath:.2f} cm²")
            self._update_comp_card(ac, poutre)

            # 2. Cisaillement et flèche
            cis = self.calc_coordinator.verifier_cisaillement()
            fleche = self.calc_coordinator.verifier_fleche()

            # 3. Proposition automatique longitudinale si aucune barre saisie
            if (
                self.view.spin_nb_1.value() == 0
                and self.view.spin_nb_2.value() == 0
                and self.view.spin_nb_3.value() == 0
                and ath > 0
            ):
                self.action_proposer_barres_auto()
            else:
                self._mettre_a_jour_section_reelle()

            # 4. Armatures transversales
            self.calculer_armature_transversale()

            # 5. Mise à jour de la carte Vérifications
            self._update_verifications_card(cis, fleche)

        except Exception as e:
            logger.error(f"Erreur calcul : {e}", exc_info=True)
            QMessageBox.critical(self.view.window, "Erreur de calcul", str(e))

    def action_proposer_barres_auto(self):
        """Remplit automatiquement la combinaison optimale de barres longitudinales."""
        if not self.calc_coordinator.poutre_actuelle or self.calc_coordinator.A_t_final_cm2 <= 0:
            self.calculer_ferraillage_complet()
            return

        combinaison = self.calc_coordinator.proposer_armatures_longitudinales()
        if combinaison:
            self.view.spin_nb_1.setValue(0)
            self.view.spin_nb_2.setValue(0)
            self.view.spin_nb_3.setValue(0)

            for idx, (spin, combo) in enumerate([
                (self.view.spin_nb_1, self.view.cb_phi_1),
                (self.view.spin_nb_2, self.view.cb_phi_2),
                (self.view.spin_nb_3, self.view.cb_phi_3),
            ]):
                if idx < len(combinaison):
                    n, phi = combinaison[idx]
                    spin.setValue(int(n))
                    found = combo.findText(str(int(phi)))
                    if found >= 0:
                        combo.setCurrentIndex(found)

        self._mettre_a_jour_section_reelle()

    def _mettre_a_jour_section_reelle(self):
        """Met à jour A_réelle (couleur vert/rouge sans texte OK) et la carte Longitudinale."""
        compositions = [
            (self.view.spin_nb_1.value(), safe_float(self.view.cb_phi_1.currentText(), 0)),
            (self.view.spin_nb_2.value(), safe_float(self.view.cb_phi_2.currentText(), 0)),
            (self.view.spin_nb_3.value(), safe_float(self.view.cb_phi_3.currentText(), 0)),
        ]
        areel = self.calc_coordinator.mettre_a_jour_compositions(compositions)
        ath = self.calc_coordinator.A_t_final_cm2

        self.view.lbl_areel.setText(f"{areel:.2f} cm²")
        self.view.lbl_res_long.setText(_format_longitudinal_text(compositions))

        # Indication par couleur uniquement sur le contour EXTÉRIEUR (vert si vérifiée, rouge sinon)
        if ath > 0 and areel > 0:
            if areel >= ath:
                self.view.lbl_areel.setStyleSheet("color: #1E7A46; font-size: 21px; font-weight: 700; background: transparent; border: none;")
                self.view.box_areel.setStyleSheet("QFrame#FormulaPill { background-color: #ECFDF5; border: 1.5px solid #1E7A46; border-radius: 10px; }")
            else:
                self.view.lbl_areel.setStyleSheet("color: #C9372C; font-size: 21px; font-weight: 700; background: transparent; border: none;")
                self.view.box_areel.setStyleSheet("QFrame#FormulaPill { background-color: #FDF2F2; border: 1.5px solid #C9372C; border-radius: 10px; }")
        else:
            self.view.lbl_areel.setStyleSheet("color: #17365D; font-size: 21px; font-weight: 700; background: transparent; border: none;")
            self.view.box_areel.setStyleSheet("")

    def calculer_armature_transversale(self):
        """Calcule l'armature transversale et affiche « HA {Ø} — esp. {st} cm »."""
        if not self.calc_coordinator.poutre_actuelle:
            return
        try:
            nb_brins = self.view.spin_nb_4.value()
            phi_t = int(safe_float(self.view.cb_phi_4.currentText(), 8.0))
            res = self.calc_coordinator.calculer_ferraillage_transversale(nb_brin=nb_brins, phi_t=phi_t)
            st_val = res.get("st", 0.0)
            st_txt = f"{st_val:.0f}" if abs(st_val - round(st_val)) < 0.05 else f"{st_val:.1f}"
            self.view.lbl_res_trans.setText(f"HA {phi_t} — esp. {st_txt} cm")
        except Exception as e:
            logger.warning(f"Erreur transversal : {e}")

    def _update_comp_card(self, ac_cm2: float, poutre):
        """Affiche la carte Armatures comprimées uniquement lorsque A_c > 0."""
        if ac_cm2 > 0.01:
            reco = poutre.proposer_armatures_longitudinales(
                A_requis_cm2=ac_cm2, b_cm=poutre.b_cm, h_cm=poutre.h_cm
            )
            reco_txt = _format_longitudinal_text(reco)
            self.view.lbl_ac_val.setText(f"A'<sub>th</sub> : <b>{ac_cm2:.2f} cm²</b>")
            self.view.lbl_ac_reco.setText(f"Recommandé : {reco_txt}")
            self.view.card_comp.setVisible(True)
        else:
            self.view.card_comp.setVisible(False)
        self.view.window.adjustSize()
        self.view.window.setFixedSize(660, max(540, self.view.window.sizeHint().height()))

    def _set_status_pill(self, label, is_valid: bool | None):
        """Met à jour une pastille VALIDE / NON VALIDE avec rafraîchissement QSS."""
        if is_valid is None:
            label.setText("—")
            label.setObjectName("StatusPillNeutral")
        elif is_valid:
            label.setText("VALIDE")
            label.setObjectName("StatusPillValid")
        else:
            label.setText("NON VALIDE")
            label.setObjectName("StatusPillInvalid")
        label.style().unpolish(label)
        label.style().polish(label)

    def _update_verifications_card(self, cis: dict, fleche: dict):
        """Met à jour les pastilles Cisaillement et Flèche (VALIDE / NON VALIDE)."""
        self._set_status_pill(self.view.lbl_verif_cis, bool(cis.get("condition", False)))
        self._set_status_pill(self.view.lbl_verif_fleche, bool(fleche.get("condition", False)))

    # ==================== ACTIONS MENU & EN-TÊTE ====================

    def action_show_guide(self):
        dlg = QuickGuideDialog(
            guide_path=self.guide_path,
            app_name=self.app_config.get("app_name", "KAJIZMO - Poutre"),
            parent=self.view.window,
        )
        dlg.exec()

    def action_show_about(self):
        dlg = AboutDialog(
            app_config=self.app_config,
            logo_path=self.logo_path,
            parent=self.view.window,
        )
        dlg.exec()

    def action_export_txt(self):
        if not self.calc_coordinator.poutre_actuelle:
            QMessageBox.information(
                self.view.window,
                "Export impossible",
                "Calculez d'abord la poutre avant d'exporter.",
            )
            return

        chemin, filtre = QFileDialog.getSaveFileName(
            self.view.window,
            "Exporter la note de calcul BAEL 91",
            "Note_de_calcul_Poutre_BAEL91.csv",
            "Rapport CSV (*.csv);;Note de calcul Texte (*.txt)",
        )
        if chemin:
            nb_brins = self.view.spin_nb_4.value()
            phi_t = int(safe_float(self.view.cb_phi_4.currentText(), 8.0))
            if chemin.lower().endswith(".csv") or ("csv" in filtre.lower() and not chemin.lower().endswith(".txt")):
                if not chemin.lower().endswith(".csv"):
                    chemin += ".csv"
                self.calc_coordinator.export_csv(chemin, phi_t=phi_t, nb_brins=nb_brins)
                QMessageBox.information(self.view.window, "Succès", "Rapport CSV exporté avec succès.")
            else:
                self.calc_coordinator.export_txt(chemin, phi_t=phi_t, nb_brins=nb_brins)
                QMessageBox.information(self.view.window, "Succès", "Note de calcul TXT exportée avec succès.")

    def action_reset(self):
        self.calc_coordinator.reinitialiser()
        for w in [
            self.view.e_b, self.view.e_h, self.view.e_L,
            self.view.e_G, self.view.e_Q,
            self.view.e_Mu, self.view.e_Mser, self.view.e_Vu,
        ]:
            w.clear()
        self.view.e_c.setText("3.0")
        self.view.chk_poids_propre.setChecked(False)
        self.view.lbl_sec.setText("—")
        self.view.card_comp.setVisible(False)
        self.view.window.adjustSize()
        self.view.window.setFixedSize(660, max(540, self.view.window.sizeHint().height()))
        self.view.lbl_areel.setText("0.00 cm²")
        self.view.lbl_areel.setStyleSheet("color: #17365D; font-size: 21px; font-weight: 700; background: transparent; border: none;")
        self.view.box_areel.setStyleSheet("")
        self.view.spin_nb_1.setValue(0)
        self.view.spin_nb_2.setValue(0)
        self.view.spin_nb_3.setValue(0)
        self.view.lbl_res_long.setText("—")
        self.view.lbl_res_trans.setText("—")
        self._set_status_pill(self.view.lbl_verif_cis, None)
        self._set_status_pill(self.view.lbl_verif_fleche, None)

    def show(self):
        self.view.show()
