"""
Vue principale PySide6 de KAJIZMO - Poutre (BAEL 91 révisé 99).
Fenêtre compacte à taille fixe, charte graphique KAJIZMO : fond Brume marine,
barre supérieure transparente, cartes translucides arrondies et 3 cartes de
résultats en bas avec pastilles VALIDE / NON VALIDE.
"""

import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QLocale
from PySide6.QtGui import QAction, QDoubleValidator, QIcon
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMenu, QPushButton,
    QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from src.views.theme import BrumeMarineCanvas


def resource_path(relative_path: str) -> str:
    """Rend les chemins compatibles avec PyInstaller et le mode développement."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


def _make_card(title: str | None = None, centered: bool = False, uppercase: bool = False) -> tuple[QFrame, QVBoxLayout]:
    """Crée une carte KAJIZMO standard (QFrame#Card) avec titre optionnel."""
    card = QFrame()
    card.setObjectName("Card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    if title:
        display = title.upper() if uppercase else title
        lbl = QLabel(display)
        lbl.setObjectName("ResultTitle" if uppercase else "SectionTitle")
        if centered:
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)
    return card, layout


class MainView:
    """Interface principale compacte et non redimensionnable KAJIZMO - Poutre."""

    def __init__(self, app_name: str = "KAJIZMO - Poutre"):
        self.app_name = app_name
        self.window = QMainWindow()
        self.ui = self.window
        self.window.setWindowTitle(app_name)

        # Boutons standards (minimiser + fermer actifs ; redimensionnement/agrandissement bloqués par setFixedSize)
        self.window.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        icon_path = Path(resource_path(os.path.join("assets", "kajizmo_rsa.ico")))
        if icon_path.exists():
            self.window.setWindowIcon(QIcon(str(icon_path)))

        self._build_ui()
        self._setup_validators()

        # Taille fixe compacte et harmonieuse (non redimensionnable)
        self.window.adjustSize()
        self.window.setFixedSize(660, max(540, self.window.sizeHint().height()))

    def _build_ui(self):
        self.canvas = BrumeMarineCanvas()
        self.window.setCentralWidget(self.canvas)

        root = QVBoxLayout(self.canvas)
        self.root_layout = root
        root.setContentsMargins(20, 6, 20, 20)
        root.setSpacing(6)

        # =====================================================================
        # BARRE SUPÉRIEURE TRANSPARENTE : [Exporter] [Réinitialiser] ... [⋮]
        # =====================================================================
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self.b_export = QPushButton("Exporter")
        self.b_export.setObjectName("HeaderMenu")
        header.addWidget(self.b_export)

        self.b_reset = QPushButton("Réinitialiser")
        self.b_reset.setObjectName("HeaderMenu")
        header.addWidget(self.b_reset)

        header.addStretch()

        self.btn_menu_dots = QPushButton("⋮")
        self.btn_menu_dots.setObjectName("MenuDots")
        self.btn_menu_dots.setCursor(Qt.CursorShape.PointingHandCursor)
        self.menu_dots = QMenu(self.btn_menu_dots)
        self.menu_unites = QMenu("Unités", self.menu_dots)
        self.menu_dots.addMenu(self.menu_unites)
        self.menu_dots.addSeparator()
        self.act_guide = QAction("Guide rapide", self.window)
        self.act_about = QAction("À propos", self.window)
        self.menu_dots.addAction(self.act_guide)
        self.menu_dots.addAction(self.act_about)
        self.btn_menu_dots.setMenu(self.menu_dots)
        header.addWidget(self.btn_menu_dots)

        root.addLayout(header)

        # =====================================================================
        # ZONE SUPÉRIEURE : 2 COLONNES (Entrées à gauche | Armatures à droite)
        # =====================================================================
        upper = QHBoxLayout()
        upper.setSpacing(12)

        # ----- COLONNE GAUCHE -----
        col_left = QVBoxLayout()
        col_left.setSpacing(10)

        # Carte : Géométrie
        card_geom, geom_v = _make_card("Géométrie")
        grid_geom = QGridLayout()
        grid_geom.setHorizontalSpacing(8)
        grid_geom.setVerticalSpacing(8)

        lbl_b = QLabel("b")
        lbl_b.setToolTip("Largeur de la section")
        self.e_b = QLineEdit()
        self.e_b.setFixedWidth(74)
        self.e_b.setPlaceholderText("25")
        self.e_b.setToolTip("Largeur de la section")
        unit_b = QLabel("cm")
        unit_b.setObjectName("MutedLabel")

        lbl_h = QLabel("h")
        lbl_h.setToolTip("Hauteur de la section")
        self.e_h = QLineEdit()
        self.e_h.setFixedWidth(74)
        self.e_h.setPlaceholderText("60")
        self.e_h.setToolTip("Hauteur de la section")
        unit_h = QLabel("cm")
        unit_h.setObjectName("MutedLabel")

        lbl_L = QLabel("L")
        lbl_L.setToolTip("Portée libre de la poutre")
        self.e_L = QLineEdit()
        self.e_L.setFixedWidth(74)
        self.e_L.setPlaceholderText("6.00")
        self.e_L.setToolTip("Portée libre de la poutre")
        unit_L = QLabel("m")
        unit_L.setObjectName("MutedLabel")

        lbl_c = QLabel("c")
        lbl_c.setToolTip("Enrobage des armatures")
        self.e_c = QLineEdit("3.0")
        self.e_c.setFixedWidth(74)
        self.e_c.setToolTip("Enrobage des armatures")
        unit_c = QLabel("cm")
        unit_c.setObjectName("MutedLabel")

        grid_geom.addWidget(lbl_b, 0, 0)
        grid_geom.addWidget(self.e_b, 0, 1)
        grid_geom.addWidget(unit_b, 0, 2)
        grid_geom.setColumnMinimumWidth(3, 18)
        grid_geom.addWidget(lbl_h, 0, 4)
        grid_geom.addWidget(self.e_h, 0, 5)
        grid_geom.addWidget(unit_h, 0, 6)

        grid_geom.addWidget(lbl_L, 1, 0)
        grid_geom.addWidget(self.e_L, 1, 1)
        grid_geom.addWidget(unit_L, 1, 2)
        grid_geom.addWidget(lbl_c, 1, 4)
        grid_geom.addWidget(self.e_c, 1, 5)
        grid_geom.addWidget(unit_c, 1, 6)
        grid_geom.setColumnStretch(7, 1)

        geom_v.addLayout(grid_geom)
        col_left.addWidget(card_geom)

        # Carte : Charges / Efforts
        card_charges, charges_v = _make_card("Charges / Efforts")
        self.cb_mode_saisie = QComboBox()
        self.cb_mode_saisie.addItems(["Charges (G, Q)", "Sollicitations"])
        charges_v.addWidget(self.cb_mode_saisie)

        self.stack_sollic = QStackedWidget()
        self.stack_sollic.setObjectName("TransparentPage")

        # Page 0 : Charges G et Q
        page_gq = QWidget()
        page_gq.setObjectName("TransparentPage")
        grid_gq = QGridLayout(page_gq)
        grid_gq.setContentsMargins(0, 2, 0, 0)
        grid_gq.setHorizontalSpacing(8)
        grid_gq.setVerticalSpacing(7)

        lbl_g = QLabel("G")
        lbl_g.setToolTip("Charge permanente")
        grid_gq.addWidget(lbl_g, 0, 0)
        self.e_G = QLineEdit()
        self.e_G.setFixedWidth(105)
        self.e_G.setPlaceholderText("16.0")
        self.e_G.setToolTip("Charge permanente")
        grid_gq.addWidget(self.e_G, 0, 1)
        self.lbl_u_g = QLabel("kN/m")
        self.lbl_u_g.setObjectName("MutedLabel")
        grid_gq.addWidget(self.lbl_u_g, 0, 2)

        lbl_q = QLabel("Q")
        lbl_q.setToolTip("Charge d'exploitation")
        grid_gq.addWidget(lbl_q, 1, 0)
        self.e_Q = QLineEdit()
        self.e_Q.setFixedWidth(105)
        self.e_Q.setPlaceholderText("10.0")
        self.e_Q.setToolTip("Charge d'exploitation")
        grid_gq.addWidget(self.e_Q, 1, 1)
        self.lbl_u_q = QLabel("kN/m")
        self.lbl_u_q.setObjectName("MutedLabel")
        grid_gq.addWidget(self.lbl_u_q, 1, 2)

        self.chk_poids_propre = QCheckBox("Poids propre béton")
        self.chk_poids_propre.setChecked(False)
        grid_gq.addWidget(self.chk_poids_propre, 2, 0, 1, 4)
        grid_gq.setColumnStretch(3, 1)
        self.stack_sollic.addWidget(page_gq)

        # Page 1 : Sollicitations Mu, Mser, Vu
        page_sol = QWidget()
        page_sol.setObjectName("TransparentPage")
        grid_sol = QGridLayout(page_sol)
        grid_sol.setContentsMargins(0, 2, 0, 0)
        grid_sol.setHorizontalSpacing(8)
        grid_sol.setVerticalSpacing(7)

        lbl_mu = QLabel("M<sub>u</sub>")
        lbl_mu.setTextFormat(Qt.TextFormat.RichText)
        lbl_mu.setToolTip("Moment fléchissant ultime")
        grid_sol.addWidget(lbl_mu, 0, 0)
        self.e_Mu = QLineEdit()
        self.e_Mu.setFixedWidth(105)
        self.e_Mu.setPlaceholderText("180.0")
        self.e_Mu.setToolTip("Moment fléchissant ultime")
        grid_sol.addWidget(self.e_Mu, 0, 1)
        self.lbl_u_mu = QLabel("kN·m")
        self.lbl_u_mu.setObjectName("MutedLabel")
        grid_sol.addWidget(self.lbl_u_mu, 0, 2)

        lbl_mser = QLabel("M<sub>ser</sub>")
        lbl_mser.setTextFormat(Qt.TextFormat.RichText)
        lbl_mser.setToolTip("Moment fléchissant de service")
        grid_sol.addWidget(lbl_mser, 1, 0)
        self.e_Mser = QLineEdit()
        self.e_Mser.setFixedWidth(105)
        self.e_Mser.setPlaceholderText("125.0")
        self.e_Mser.setToolTip("Moment fléchissant de service")
        grid_sol.addWidget(self.e_Mser, 1, 1)
        self.lbl_u_mser = QLabel("kN·m")
        self.lbl_u_mser.setObjectName("MutedLabel")
        grid_sol.addWidget(self.lbl_u_mser, 1, 2)

        lbl_vu = QLabel("V<sub>u</sub>")
        lbl_vu.setTextFormat(Qt.TextFormat.RichText)
        lbl_vu.setToolTip("Effort tranchant ultime")
        grid_sol.addWidget(lbl_vu, 2, 0)
        self.e_Vu = QLineEdit()
        self.e_Vu.setFixedWidth(105)
        self.e_Vu.setPlaceholderText("120.0")
        self.e_Vu.setToolTip("Effort tranchant ultime")
        grid_sol.addWidget(self.e_Vu, 2, 1)
        self.lbl_u_vu = QLabel("kN")
        self.lbl_u_vu.setObjectName("MutedLabel")
        grid_sol.addWidget(self.lbl_u_vu, 2, 2)
        grid_sol.setColumnStretch(3, 1)
        self.stack_sollic.addWidget(page_sol)

        charges_v.addWidget(self.stack_sollic)
        col_left.addWidget(card_charges)

        # Carte : Matériaux
        card_mat, mat_v = _make_card("Matériaux")
        grid_mat = QGridLayout()
        grid_mat.setHorizontalSpacing(8)
        grid_mat.setVerticalSpacing(7)

        lbl_fc28 = QLabel("f<sub>c28</sub>")
        lbl_fc28.setTextFormat(Qt.TextFormat.RichText)
        lbl_fc28.setToolTip("Résistance caractéristique du béton")
        grid_mat.addWidget(lbl_fc28, 0, 0)
        self.cb_fc28 = QComboBox()
        self.cb_fc28.addItems(["20", "25", "30", "35", "40", "45", "50"])
        self.cb_fc28.setCurrentText("25")
        self.cb_fc28.setFixedWidth(82)
        self.cb_fc28.setToolTip("Résistance caractéristique du béton")
        grid_mat.addWidget(self.cb_fc28, 0, 1)
        u_fc = QLabel("MPa")
        u_fc.setObjectName("MutedLabel")
        grid_mat.addWidget(u_fc, 0, 2)

        lbl_fe = QLabel("f<sub>e</sub>")
        lbl_fe.setTextFormat(Qt.TextFormat.RichText)
        lbl_fe.setToolTip("Limite élastique de l'acier")
        grid_mat.addWidget(lbl_fe, 1, 0)
        self.cb_fe = QComboBox()
        self.cb_fe.addItems(["400", "500"])
        self.cb_fe.setCurrentText("500")
        self.cb_fe.setFixedWidth(82)
        self.cb_fe.setToolTip("Limite élastique de l'acier")
        grid_mat.addWidget(self.cb_fe, 1, 1)
        u_fe = QLabel("MPa")
        u_fe.setObjectName("MutedLabel")
        grid_mat.addWidget(u_fe, 1, 2)

        self.cb_fis = QComboBox()
        self.cb_fis.addItems([
            "Fissuration peu préjudiciable",
            "Fissuration préjudiciable",
            "Fissuration très préjudiciable",
        ])
        self.cb_fis.setCurrentIndex(1)
        self.cb_fis.setToolTip("Mode de fissuration")
        grid_mat.addWidget(self.cb_fis, 2, 0, 1, 4)
        grid_mat.setColumnStretch(3, 1)

        mat_v.addLayout(grid_mat)
        col_left.addWidget(card_mat)
        col_left.addStretch()
        upper.addLayout(col_left, stretch=1)

        # ----- COLONNE DROITE -----
        col_right = QVBoxLayout()
        col_right.setSpacing(10)

        # Carte : Armatures longitudinales
        card_long, long_v = _make_card("Armatures longitudinales")

        # Deux grandes boîtes égales : A_th et A_réelle
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)

        self.box_ath = QFrame()
        self.box_ath.setObjectName("FormulaPill")
        self.box_ath.setMinimumHeight(72)
        self.box_ath.setToolTip("Armature théorique")
        ath_l = QVBoxLayout(self.box_ath)
        ath_l.setContentsMargins(10, 8, 10, 8)
        ath_l.setSpacing(2)
        ath_title = QLabel("A<sub>th</sub>")
        ath_title.setTextFormat(Qt.TextFormat.RichText)
        ath_title.setObjectName("MutedLabel")
        ath_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ath_title.setToolTip("Armature théorique")
        self.lbl_sec = QLabel("—")
        self.lbl_sec.setObjectName("KpiValue")
        self.lbl_sec.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_sec.setToolTip("Armature théorique")
        ath_l.addWidget(ath_title)
        ath_l.addWidget(self.lbl_sec)
        kpi_row.addWidget(self.box_ath, stretch=1)

        self.box_areel = QFrame()
        self.box_areel.setObjectName("FormulaPill")
        self.box_areel.setMinimumHeight(72)
        self.box_areel.setToolTip("Armature réelle")
        areel_l = QVBoxLayout(self.box_areel)
        areel_l.setContentsMargins(10, 8, 10, 8)
        areel_l.setSpacing(2)
        areel_title = QLabel("A<sub>réelle</sub>")
        areel_title.setTextFormat(Qt.TextFormat.RichText)
        areel_title.setObjectName("MutedLabel")
        areel_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        areel_title.setToolTip("Armature réelle")
        self.lbl_areel = QLabel("0.00 cm²")
        self.lbl_areel.setObjectName("KpiValue")
        self.lbl_areel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_areel.setToolTip("Armature réelle")
        areel_l.addWidget(areel_title)
        areel_l.addWidget(self.lbl_areel)
        kpi_row.addWidget(self.box_areel, stretch=1)

        long_v.addLayout(kpi_row)

        # 3 lignes compactes et centrées : [n]  HA  [Ø]
        grid_bars = QGridLayout()
        grid_bars.setHorizontalSpacing(10)
        grid_bars.setVerticalSpacing(7)

        diametres = ["10", "12", "14", "16", "20", "25", "32"]
        self.spin_nb_1 = QSpinBox()
        self.spin_nb_1.setRange(0, 8)
        self.spin_nb_1.setFixedWidth(74)
        self.cb_phi_1 = QComboBox()
        self.cb_phi_1.addItems(diametres)
        self.cb_phi_1.setCurrentText("20")
        self.cb_phi_1.setFixedWidth(74)

        self.spin_nb_2 = QSpinBox()
        self.spin_nb_2.setRange(0, 8)
        self.spin_nb_2.setFixedWidth(74)
        self.cb_phi_2 = QComboBox()
        self.cb_phi_2.addItems(diametres)
        self.cb_phi_2.setCurrentText("16")
        self.cb_phi_2.setFixedWidth(74)

        self.spin_nb_3 = QSpinBox()
        self.spin_nb_3.setRange(0, 6)
        self.spin_nb_3.setFixedWidth(74)
        self.cb_phi_3 = QComboBox()
        self.cb_phi_3.addItems(diametres)
        self.cb_phi_3.setCurrentText("14")
        self.cb_phi_3.setFixedWidth(74)

        grid_bars.setColumnStretch(0, 1)
        for row_idx, (spin, combo) in enumerate([
            (self.spin_nb_1, self.cb_phi_1),
            (self.spin_nb_2, self.cb_phi_2),
            (self.spin_nb_3, self.cb_phi_3),
        ]):
            ha_lbl = QLabel("HA")
            ha_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ha_lbl.setObjectName("MutedLabel")
            grid_bars.addWidget(spin, row_idx, 1)
            grid_bars.addWidget(ha_lbl, row_idx, 2)
            grid_bars.addWidget(combo, row_idx, 3)
        grid_bars.setColumnStretch(4, 1)

        long_v.addLayout(grid_bars)

        self.btn_auto_bars = QPushButton("Proposer barres optimales")
        long_v.addWidget(self.btn_auto_bars)

        col_right.addWidget(card_long)

        # Carte conditionnelle : Armatures comprimées (visible uniquement si A_c > 0)
        self.card_comp, comp_v = _make_card("Armatures comprimées")
        self.lbl_ac_val = QLabel("A'<sub>th</sub> : —")
        self.lbl_ac_val.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_ac_val.setObjectName("VerifLabel")
        self.lbl_ac_reco = QLabel("Recommandé : —")
        self.lbl_ac_reco.setObjectName("MutedLabel")
        comp_v.addWidget(self.lbl_ac_val)
        comp_v.addWidget(self.lbl_ac_reco)
        self.card_comp.setVisible(False)
        col_right.addWidget(self.card_comp)

        # Carte : Armatures transversales
        card_trans, trans_v = _make_card("Armatures transversales")
        grid_trans = QGridLayout()
        grid_trans.setHorizontalSpacing(10)
        grid_trans.setVerticalSpacing(7)

        grid_trans.addWidget(QLabel("Nb de brins"), 0, 0)
        self.spin_nb_4 = QSpinBox()
        self.spin_nb_4.setRange(2, 100)
        self.spin_nb_4.setSingleStep(1)
        self.spin_nb_4.setValue(2)
        self.spin_nb_4.setFixedWidth(78)
        grid_trans.addWidget(self.spin_nb_4, 0, 1)

        lbl_phit = QLabel("Diamètre Ø<sub>t</sub>")
        lbl_phit.setTextFormat(Qt.TextFormat.RichText)
        grid_trans.addWidget(lbl_phit, 1, 0)
        self.cb_phi_4 = QComboBox()
        self.cb_phi_4.addItems(["6", "8", "10", "12"])
        self.cb_phi_4.setCurrentText("8")
        self.cb_phi_4.setFixedWidth(78)
        grid_trans.addWidget(self.cb_phi_4, 1, 1)
        grid_trans.setColumnStretch(2, 1)

        trans_v.addLayout(grid_trans)
        col_right.addWidget(card_trans)
        col_right.addStretch()
        upper.addLayout(col_right, stretch=1)

        root.addLayout(upper)

        # =====================================================================
        # BOUTON PRINCIPAL PLEINE LARGEUR
        # =====================================================================
        self.b_armLong = QPushButton("CALCULER LE FERRAILLAGE")
        self.b_armLong.setObjectName("PrimaryButton")
        self.b_armLong.setMinimumHeight(40)
        root.addWidget(self.b_armLong)

        # =====================================================================
        # RÉSULTATS EN BAS : 3 CARTES INDÉPENDANTES (titres MAJUSCULES centrés)
        # =====================================================================
        results_row = QHBoxLayout()
        results_row.setSpacing(10)

        # Carte 1 : LONGITUDINALE
        card_res_long, res_long_v = _make_card("Longitudinale", centered=True, uppercase=True)
        self.lbl_res_long = QLabel("—")
        self.lbl_res_long.setObjectName("ResultValue")
        self.lbl_res_long.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_res_long.setWordWrap(True)
        res_long_v.addStretch()
        res_long_v.addWidget(self.lbl_res_long)
        res_long_v.addStretch()
        results_row.addWidget(card_res_long, stretch=1)

        # Carte 2 : TRANSVERSALE
        card_res_trans, res_trans_v = _make_card("Transversale", centered=True, uppercase=True)
        self.lbl_res_trans = QLabel("—")
        self.lbl_res_trans.setObjectName("ResultValue")
        self.lbl_res_trans.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_res_trans.setWordWrap(True)
        res_trans_v.addStretch()
        res_trans_v.addWidget(self.lbl_res_trans)
        res_trans_v.addStretch()
        results_row.addWidget(card_res_trans, stretch=1)

        # Carte 3 : VÉRIFICATIONS (pastilles VALIDE / NON VALIDE)
        card_res_verif, res_verif_v = _make_card("Vérifications", centered=True, uppercase=True)
        grid_verif = QGridLayout()
        grid_verif.setContentsMargins(2, 0, 2, 0)
        grid_verif.setHorizontalSpacing(10)
        grid_verif.setVerticalSpacing(8)

        lbl_cis_name = QLabel("Cisaillement")
        lbl_cis_name.setObjectName("VerifLabel")
        lbl_cis_name.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.lbl_verif_cis = QLabel("—")
        self.lbl_verif_cis.setObjectName("StatusPillNeutral")
        self.lbl_verif_cis.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_verif_cis.setFixedSize(98, 24)

        lbl_fleche_name = QLabel("Flèche")
        lbl_fleche_name.setObjectName("VerifLabel")
        lbl_fleche_name.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.lbl_verif_fleche = QLabel("—")
        self.lbl_verif_fleche.setObjectName("StatusPillNeutral")
        self.lbl_verif_fleche.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_verif_fleche.setFixedSize(98, 24)

        grid_verif.addWidget(lbl_cis_name, 0, 0)
        grid_verif.addWidget(self.lbl_verif_cis, 0, 1, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        grid_verif.addWidget(lbl_fleche_name, 1, 0)
        grid_verif.addWidget(self.lbl_verif_fleche, 1, 1, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        grid_verif.setColumnStretch(0, 1)
        res_verif_v.addStretch()
        res_verif_v.addLayout(grid_verif)
        res_verif_v.addStretch()
        results_row.addWidget(card_res_verif, stretch=1)

        root.addLayout(results_row)

    def _setup_validators(self):
        validator = QDoubleValidator(0.0, 99999.0, 3)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        validator.setLocale(QLocale(QLocale.Language.English))
        for field in [
            self.e_b, self.e_h, self.e_L, self.e_c,
            self.e_G, self.e_Q,
            self.e_Mu, self.e_Mser, self.e_Vu,
        ]:
            field.setValidator(validator)

    def show(self):
        """Affiche la fenêtre compacte à taille fixe."""
        self.window.show()
