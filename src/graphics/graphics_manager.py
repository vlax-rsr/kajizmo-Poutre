"""
Module de visualisation graphique pour Kajizmo.
Gère le tracé de la section transversale et de la coupe longitudinale avec armatures selon BAEL 91.
"""

from PySide6.QtWidgets import (
    QGraphicsScene, QGraphicsRectItem, QGraphicsEllipseItem,
    QGraphicsLineItem, QGraphicsTextItem
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPen, QBrush, QFont


class SectionTransversaleDrawer:
    """Dessine la section transversale de la poutre avec ses armatures et son cadre."""

    def __init__(self, scene: QGraphicsScene):
        self.scene = scene
        self.scale = 1.0  # pixels par cm

    def dessiner_section(
        self, b_cm: float, h_cm: float,
        compositions_tendues: list,
        compositions_comprimees: list = None,
        enrobage_cm: float = 3.0,
        phi_t_mm: float = 8.0
    ):
        """
        Dessine la section transversale de la poutre.
        """
        self.scene.clear()
        if b_cm <= 0 or h_cm <= 0:
            return

        self.scale = min(350.0 / b_cm, 350.0 / h_cm)

        # 1. Béton (contour et fond gris clair bleuté)
        w_px = b_cm * self.scale
        h_px = h_cm * self.scale
        concrete_rect = QGraphicsRectItem(0, 0, w_px, h_px)
        concrete_brush = QBrush(QColor(241, 245, 249))
        concrete_pen = QPen(QColor(71, 85, 105), 2)
        concrete_rect.setBrush(concrete_brush)
        concrete_rect.setPen(concrete_pen)
        self.scene.addItem(concrete_rect)

        # 2. Cadre transversal (contour en acier)
        phi_t_cm = (phi_t_mm or 8.0) / 10.0
        cadre_x = enrobage_cm * self.scale
        cadre_y = enrobage_cm * self.scale
        cadre_w = max(10, (b_cm - 2.0 * enrobage_cm) * self.scale)
        cadre_h = max(10, (h_cm - 2.0 * enrobage_cm) * self.scale)

        cadre_rect = QGraphicsRectItem(cadre_x, cadre_y, cadre_w, cadre_h)
        cadre_pen = QPen(QColor(37, 99, 235), max(1.5, phi_t_cm * self.scale))
        cadre_rect.setPen(cadre_pen)
        cadre_rect.setBrush(Qt.NoBrush)
        self.scene.addItem(cadre_rect)

        # 3. Armatures tendues (en bas)
        self._dessiner_lits(
            b_cm, h_cm, compositions_tendues,
            enrobage_cm=enrobage_cm, est_tendu=True
        )

        # 4. Armatures comprimées / de montage (en haut)
        if compositions_comprimees:
            self._dessiner_lits(
                b_cm, h_cm, compositions_comprimees,
                enrobage_cm=enrobage_cm, est_tendu=False
            )
        else:
            # 2 barres de montage constructives standards en haut
            self._dessiner_lits(
                b_cm, h_cm, [(2, 10)],
                enrobage_cm=enrobage_cm, est_tendu=False, est_montage=True
            )

        # 5. Cotes
        self._dessiner_cotes(b_cm, h_cm)

    def _dessiner_lits(
        self, b_cm: float, h_cm: float, compositions: list,
        enrobage_cm: float = 3.0, est_tendu: bool = True, est_montage: bool = False
    ):
        """Dessine les barres longitudinales avec taille réelle en cm."""
        barres = []
        for nb, phi in compositions:
            if nb > 0 and phi > 0:
                barres.extend([phi] * int(nb))

        if not barres:
            return

        nb_total = len(barres)
        largeur_dispo = b_cm - 2.0 * enrobage_cm

        if nb_total == 1:
            x_cm = [b_cm / 2.0]
        else:
            spacing = largeur_dispo / (nb_total - 1)
            x_cm = [enrobage_cm + i * spacing for i in range(nb_total)]

        y_base_cm = (h_cm - enrobage_cm) if est_tendu else enrobage_cm

        for i, phi_mm in enumerate(barres):
            phi_cm = phi_mm / 10.0
            rayon_px = (phi_cm / 2.0) * self.scale
            cx_px = x_cm[i] * self.scale
            cy_px = y_base_cm * self.scale

            circle = QGraphicsEllipseItem(
                cx_px - rayon_px,
                cy_px - rayon_px,
                rayon_px * 2.0,
                rayon_px * 2.0
            )

            if est_montage:
                circle.setPen(QPen(QColor(100, 116, 139), 1.5))
                circle.setBrush(QBrush(QColor(148, 163, 184)))
            elif est_tendu:
                circle.setPen(QPen(QColor(185, 28, 28), 1.5))
                circle.setBrush(QBrush(QColor(239, 68, 68)))
            else:
                circle.setPen(QPen(QColor(180, 83, 9), 1.5))
                circle.setBrush(QBrush(QColor(245, 158, 11)))

            self.scene.addItem(circle)

    def _dessiner_cotes(self, b_cm: float, h_cm: float):
        """Dessine les cotes de la section."""
        # Cote largeur (bas)
        line_bottom = QGraphicsLineItem(0, (h_cm + 1.5) * self.scale, b_cm * self.scale, (h_cm + 1.5) * self.scale)
        line_bottom.setPen(QPen(QColor(100, 116, 139), 1))
        self.scene.addItem(line_bottom)

        text_b = QGraphicsTextItem(f"b = {b_cm:.0f} cm")
        text_b.setFont(QFont("Segoe UI", 9, QFont.Bold))
        text_b.setDefaultTextColor(QColor(30, 41, 59))
        text_b.setPos(b_cm * self.scale / 2.0 - 25, (h_cm + 2.0) * self.scale)
        self.scene.addItem(text_b)

        # Cote hauteur (droite)
        line_right = QGraphicsLineItem((b_cm + 1.5) * self.scale, 0, (b_cm + 1.5) * self.scale, h_cm * self.scale)
        line_right.setPen(QPen(QColor(100, 116, 139), 1))
        self.scene.addItem(line_right)

        text_h = QGraphicsTextItem(f"h = {h_cm:.0f} cm")
        text_h.setFont(QFont("Segoe UI", 9, QFont.Bold))
        text_h.setDefaultTextColor(QColor(30, 41, 59))
        text_h.setPos((b_cm + 2.0) * self.scale, h_cm * self.scale / 2.0 - 10)
        self.scene.addItem(text_h)
