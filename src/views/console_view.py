# src/views/console_view.py
from src.models.engine import Poutre
from PySide6.QtWidgets import QTextBrowser, QLabel


def qtext_long(poutre: Poutre, widget: QTextBrowser):
    """Génère un affichage HTML structuré des résultats longitudinaux dans le QTextBrowser."""
    res = poutre.calculer_ferraillage_longitudinal()
    res_elu = res.get("res_elu", {})
    res_els = res.get("res_els", {})

    lignes = [
        "<div style='font-family: Segoe UI, sans-serif; font-size: 12px;'>",
        "<b style='font-size: 13px; color: #1E293B;'>Résultats du dimensionnement longitudinal (BAEL 91) :</b><br>",
    ]

    # Détails ELU
    if res_elu.get("utilite"):
        mu_bu = res_elu.get("mu", 0)
        mu_lu = res_elu.get("mu_lu", 0.372)
        config_str = "Section simplement armée" if res_elu.get("config") == "Simple" else "<span style='color: #DC2626;'>Section doublement armée</span>"
        lignes.append(f"• <b>ELU :</b> μ<sub>bu</sub> = <b>{mu_bu:.3f}</b> | μ<sub>lu</sub> = <b>{mu_lu:.3f}</b> → {config_str}")
        lignes.append(f"&nbsp;&nbsp;&nbsp;&nbsp;A<sub>t,ELU</sub> = <b>{res_elu.get('A_t', 0):.2f} cm²</b>")
        if res_elu.get("A_c") and res_elu["A_c"] > 0:
            lignes.append(f"&nbsp;&nbsp;&nbsp;&nbsp;A<sub>c,ELU</sub> = <b>{res_elu['A_c']:.2f} cm²</b> (σ<sub>sc</sub> = {res_elu.get('sigma_sc', 0):.1f} MPa)")

    # Détails ELS
    if poutre.fis != "FPP" and res_els.get("utilite"):
        lignes.append(f"<br>• <b>ELS ({poutre.fis}) :</b> M<sub>ser</sub> = {poutre.M_ser_kNm:.1f} kN·m | M<sub>rsb</sub> = {res_els.get('M_rsb', 0)*1000:.1f} kN·m")
        lignes.append(f"&nbsp;&nbsp;&nbsp;&nbsp;A<sub>t,ELS</sub> = <b>{res_els.get('A_t', 0):.2f} cm²</b> (σ<sub>st</sub> = {poutre.sigma_st_bar_MPa:.1f} MPa)")
        if res_els.get("A_c") and res_els["A_c"] > 0:
            lignes.append(f"&nbsp;&nbsp;&nbsp;&nbsp;A<sub>c,ELS</sub> = <b>{res_els['A_c']:.2f} cm²</b>")

    # Bilan & Norme
    lignes.append("<br><b style='color: #2563EB;'>Sections réglementaires :</b>")
    lignes.append(f"• Section retenue A<sub>th</sub> : <b style='color: #047857; font-size: 13px;'>{res['A_t_final_cm2']:.2f} cm²</b>")
    if res.get("arm_comp") and res.get("A_c_final_cm2", 0) > 0:
        lignes.append(f"• Section comprimée A'<sub>th</sub> : <b style='color: #B45309;'>{res['A_c_final_cm2']:.2f} cm²</b>")
    lignes.append(f"• Condition non-fragilité A<sub>min</sub> : <b>{res['A_min_cm2']:.2f} cm²</b>")
    lignes.append(f"• Section maximale 5% b·h : <b>{res['A_max_cm2']:.2f} cm²</b>")
    lignes.append("</div>")

    if widget:
        widget.setHtml("<br>".join(lignes))


def qtext_fleche(poutre: Poutre, widget: QLabel):
    """Affiche le statut de flèche compact dans le QLabel dédié."""
    res_fleche = poutre.verifier_fleche()
    disp = res_fleche.get("details_dispense", {})

    if disp.get("dispense"):
        txt = f"✓ <b>Flèche conforme</b> (Dispense BAEL vérifiée : h/L={disp.get('cond1_val',0):.3f} ≥ 1/16, ρ={disp.get('cond3_val',0):.4f} ≤ 4.2/fe)"
    elif res_fleche.get("condition"):
        txt = f"✓ <b>Flèche conforme</b> : f = <b>{res_fleche['f_cm']:.2f} cm</b> ≤ f<sub>lim</sub> = <b>{res_fleche['f_lim_cm']:.2f} cm</b>"
    else:
        txt = f"✗ <span style='color: red;'><b>Flèche excessive</b> : f = <b>{res_fleche['f_cm']:.2f} cm</b> > f<sub>lim</sub> = <b>{res_fleche['f_lim_cm']:.2f} cm</b></span>"

    if widget:
        widget.setText(txt)


def qtext_trans(poutre: Poutre, widget: QTextBrowser, nb_brin: int, phi_t: int):
    """Affiche les détails de ferraillage transversal et de la suite de Caquot."""
    res_trans = poutre.calculer_ferraillage_transversale(nb_brin=nb_brin, phi_t=phi_t)

    # Répartition Caquot regroupée
    blocs = []
    if poutre.disposition:
        courant = poutre.disposition[0]
        compte = 0
        for val in poutre.disposition:
            if val == courant:
                compte += 1
            else:
                blocs.append(f"<b>{compte}</b> × <b>{courant:g} cm</b>")
                courant = val
                compte = 1
        blocs.append(f"<b>{compte}</b> × <b>{courant:g} cm</b>")

    rep_html = " &nbsp;→&nbsp; ".join(blocs)

    lignes = [
        "<div style='font-family: Segoe UI, sans-serif; font-size: 12px;'>",
        "<b style='font-size: 13px; color: #1E293B;'>Armatures transversales (BAEL 91 Art. A.5.1) :</b><br>",
        f"• Cours retenu : <b>{nb_brin} brins HA{phi_t}</b> (A<sub>t</sub> = {res_trans.get('A_t_trans_cm2', 0):.2f} cm²)<br>",
        f"• Contrainte tangente : τ<sub>u0</sub> = <b>{poutre.tau_u0_MPa:.3f} MPa</b> (limite : {poutre.tau_lim_MPa:.3f} MPa)<br>",
        f"• Terme béton 0.3·k·f<sub>t28</sub> : <b>{res_trans.get('terme_beton', 0):.3f} MPa</b><br>",
        f"• Espacement théorique S<sub>t</sub> : <b>{res_trans.get('st', 0):.1f} cm</b> (S<sub>tmax</sub> = {res_trans.get('st_max', 0):.1f} cm)<br>",
        f"• Premier cours au nu d'appui S<sub>t0</sub> : <b>{res_trans.get('st0', 0):.1f} cm</b><br>",
        "<br><b style='color: #2563EB;'>Répartition sur la demi-portée (Suite de Caquot) :</b><br>",
        f"<div style='background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 6px 10px; margin-top: 4px;'>{rep_html}</div>",
        "</div>"
    ]

    if widget:
        widget.setHtml("".join(lignes))
