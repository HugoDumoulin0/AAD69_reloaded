"""Mise en tableaux des résultats (Python pur, sans Flask).

Utilisé par les onglets (affichage) ET par l'export (CSV) : ce qu'on voit à l'écran est
exactement ce qu'on télécharge. Chaque fonction renvoie une liste de dictionnaires
(une ligne = un dictionnaire) ; les pages HTML les affichent, l'export les écrit en CSV.
"""

from __future__ import annotations

from collections import Counter

from markupsafe import Markup, escape

from aad69.arcs_svg import arbre_arcs as arbre_arcs
from aad69.modele import CASES, OPERATEURS_1969, VIDE, Enonce
from aad69.pipeline import Resultats
from aad69 import tableau_domaines

# Annexe 2 du manuel (p. 54) : libellés des codes de connecteurs les plus fréquents.
LIBELLES_1972 = {
    "01": "δ1", "02": "δ2", "05": "IMP", "06": "PRG1", "07": "PRG2", "08": "SPE", "09": "CIRC",
    "11": "que", "12": "comme", "13": "si", "22": "quand", "40": "et", "47": "mais", "49": "ou",
    "60": "point", "63": "c.-à-d.", "71": "car", "72": "puisque", "73": "pour que", "74": "au point que",
    "80": "si", "85": "bien que", "99": "énoncé vide",
}

# Symboles courts pour la matrice des relations entre domaines (ligne x, colonne y).
SYMBOLES_MATRICE = {
    "ORIGINES_COMMUNES": ("⊕", "⊕"), "INCLUT": ("⊃", "⊂"), "INTERSECTION": ("∩", "∩"),
    "DEP1": ("⇒1", "⇐1"), "DEP2": ("⇒2", "⇐2"), "DEP3": ("→3", "←3"), "DEP4": ("→4", "←4"),
    "RECIPROQUE": ("⇄", "⇄"), "DISJOINTS": ("∥", "∥"),
    "IDORG": ("=", "="), "INCLU": ("⊂", "⊃"), "INTER": ("∩", "∩"),
    "DEPENDANCE_POSSIBLE": ("→?", "←?"), "DEPENDANCE_POSSIBLE_RECIPROQUE": ("↔?", "↔?"), "AUCUNE": ("", ""),
}

LEGENDE_MATRICE = {
    "1969": "⊕ origines communes · ⊃/⊂ inclusion · ∩ intersection · ⇒1 ⇒2 →3 →4 dépendance (degrés 1 à 4, "
            "la flèche part du domaine qui commande) · ⇄ réciproque · ∥ disjoints",
    "1972": "= IDORG · ⊂/⊃ INCLU (« x ⊂ y » : x INCLU y) · ∩ INTER · →? dépendance possible · "
            "↔? dépendance possible dans les deux sens · vide : aucune relation",
}


def operateur(code: str, version: str) -> str:
    """Convertit un code d'opérateur en libellé destiné à l'affichage.

    En 1969, renvoie le symbole (par exemple `δ2`) ; en 1972, ajoute le code
    numérique devant le libellé connu (par exemple `02 δ2`).
    """
    if version == "1969" or code in OPERATEURS_1969:
        return OPERATEURS_1969.get(code, code)
    return f"{code} {LIBELLES_1972[code]}" if code in LIBELLES_1972 else code


def resume(e: Enonce) -> str:
    """Produit un résumé lisible d'un énoncé avec ses cases nominales remplies."""
    return " ".join(x for x in (e.N1, e.V, e.PP, e.D2, e.N2_3) if x != VIDE) or "(vide)"


def _par_indice(res: Resultats) -> dict[int, Enonce]:
    """Prépare l'accès aux énoncés à partir de leur numéro."""
    return {e.indice: e for e in res.corpus.enonces}


def table_enonces(res: Resultats) -> list[dict]:
    """Prépare une ligne par énoncé, avec sa partition, son occurrence et ses cases."""
    return [{"n°": e.indice, "discours": e.discours, "occurrence": e.occurrence or e.discours,
             **dict(zip(CASES, e.cases())), "source": e.source}
            for e in res.corpus.enonces]


def table_anaphores(res: Resultats) -> list[dict]:
    """Prépare une ligne par pronom résolu ou examiné (I7).

    Chaque ligne indique le discours et la phrase, le pronom, son antécédent,
    la règle appliquée, le statut et les candidats. Le résultat est vide si
    les anaphores n'ont pas été résolues ou si le corpus vient de tables.
    """
    partitions = {e.occurrence or e.discours: e.discours for e in res.corpus.enonces}
    lignes = []
    for occurrence, table in res.corpus.anaphores.items():
        for (phrase, mot), r in table.items():
            lignes.append({"discours": partitions.get(occurrence, occurrence), "occurrence": occurrence,
                           "phrase": phrase, "mot": mot, "pronom": r.forme,
                           "antécédent": r.lemme if r.resolue else "",
                           "phrase de l'antécédent": r.antecedent[0] if r.antecedent else "",
                           "règle": r.regle, "statut": r.statut, "candidats": " | ".join(r.candidats)})
    return lignes


def table_relations(res: Resultats) -> list[dict]:
    """Prépare une ligne d'affichage pour chaque relation du corpus."""
    p = _par_indice(res)
    v = res.reglages.version
    lignes = []
    for r in res.corpus.relations:
        destination = p[r.droit]
        # Signale à vérifier les relations « à » dont la destination peut être un lieu ou un destinataire.
        a_verifier = (
            "Lieu ou destinataire ?"
            if r.operateur in {"alpha", "08"} and destination.PP == "à"
            else ""
        )
        lignes.append({
            "gauche": r.gauche,
            "opérateur": operateur(r.operateur, v),
            "droit": r.droit,
            "discours": p[r.gauche].discours,
            "occurrence": p[r.gauche].occurrence or p[r.gauche].discours,
            "énoncé gauche": resume(p[r.gauche]),
            "énoncé droit": resume(destination),
            "saturation": "oui" if r.saturation else "",
            "variante": r.variante or "",
            "à vérifier": a_verifier,
        })
    return lignes


def table_zones(res: Resultats) -> list[dict]:
    """Prépare une ligne par zone, avec opérateurs, couples comparés et scores."""
    v = res.reglages.version
    p = _par_indice(res)
    return [{"gauches (Ei/Ej)": f"{z.gauche[0]}/{z.gauche[1]}",
             "occurrences (Ei/Ej)": " / ".join(
                 p[i].occurrence or p[i].discours for i in z.gauche
             ),
             "opérateurs": " / ".join(dict.fromkeys(
                 operateur(op, v) for op in z.operateur.split("/")
             )),
             "type": "inter-opérateurs (exploratoire)" if z.directe else "même opérateur",
             "droites (Ek/Em)": f"{z.droite[0]}/{z.droite[1]}", "P1": z.P1, "P2": z.P2, "score": z.score}
            for z in res.zones]


def groupes_zones_affichage(res: Resultats) -> list[dict]:
    """Regroupe les zones par paire de discours pour l'affichage compact."""
    par_indice = _par_indice(res)
    groupes = {}
    for zone in res.zones:
        e1, e2 = (par_indice[i] for i in zone.gauche)
        discours1 = e1.occurrence or e1.discours or f"énoncé {e1.indice}"
        discours2 = e2.occurrence or e2.discours or f"énoncé {e2.indice}"
        paire = (discours1, discours2)
        titre = discours1 if discours1 == discours2 else f"{discours1} ↔ {discours2}"
        groupe = groupes.setdefault(paire, {"titre": titre, "zones": []})

        marqueurs = []
        if zone.directe:
            marqueurs.append("Inter-opérateurs")
        if e1.occurrence and e1.occurrence == e2.occurrence:
            marqueurs.append("Intra-occurrence")
        operateurs = " / ".join(
            dict.fromkeys(operateur(code, res.reglages.version) for code in zone.operateur.split("/"))
        )
        groupe["zones"].append({
            "gauches": f"{zone.gauche[0]}/{zone.gauche[1]}",
            "operateurs": operateurs,
            "droites": f"{zone.droite[0]}/{zone.droite[1]}",
            "P1": zone.P1,
            "P2": zone.P2,
            "score": zone.score,
            "marqueurs": marqueurs,
        })
    return list(groupes.values())


def table_chaines(res: Resultats) -> list[dict]:
    """Prépare une ligne par chaîne de similitude (version 1969)."""
    v = res.reglages.version
    return [{"groupe opérateur": "(" + ", ".join(operateur(o, v) for o in c.operateurs) + ")",
             "couples": " ".join(f"({a}/{b})" for a, b in c.couples),
             "séquences": "  |  ".join("-".join(map(str, s)) for s in c.sequences())}
            for c in res.chaines]


def table_domaines(res: Resultats) -> list[dict]:
    """Prépare les lignes détaillées des domaines.

    En 1969, chaque ligne présente un énoncé et sa position dans le domaine ;
    en 1972, chaque ligne présente une relation.
    """
    p = _par_indice(res)
    v = res.reglages.version
    lignes = []
    for nom, d in res.domaines.items():
        if v == "1969":
            groupe = "(" + ", ".join(operateur(o, v) for o in d.groupe) + ")"
            for k, position in enumerate(d.positions, 1):
                for i in sorted(position):
                    lignes.append({"domaine": nom, "groupe": groupe, "position": k, "énoncé": i,
                                   "discours": p[i].discours, "occurrence": p[i].occurrence or p[i].discours,
                                   **dict(zip(CASES, p[i].cases()))})
        else:
            for r in d.relations:
                lignes.append({"domaine": nom, "connecteur": operateur(d.connecteur, v),
                               "gauche": r.gauche, "énoncé gauche": resume(p[r.gauche]),
                               "droit": r.droit, "énoncé droit": resume(p[r.droit]),
                               "discours": p[r.gauche].discours,
                               "occurrence": p[r.gauche].occurrence or p[r.gauche].discours})
    return lignes


def relations_par_domaine(res: Resultats) -> list[dict]:
    """Prépare les relations 1972 sous forme de lignes, regroupées par domaine."""
    if res.reglages.version != "1972":
        return []

    p = _par_indice(res)
    groupes = []
    for nom, domaine in res.domaines.items():
        relations = [
            {"gauche": r.gauche, "texte_gauche": resume(p[r.gauche]),
             "operateur": operateur(r.operateur, "1972"),
             "droit": r.droit, "texte_droit": resume(p[r.droit])}
            for r in domaine.relations
        ]
        groupes.append({"nom": nom, "titre": f"{len(relations)} relations", "relations": relations})
    return groupes


def synthese_domaines(res: Resultats) -> list[dict]:
    """Résume chaque domaine sur une ligne, à la manière de l'annexe III (p. 125).

    En 1969, les résumés d'énoncés sont regroupés par position dans les chaînes.
    En 1972, les énoncés à gauche et à droite des relations sont présentés séparément.
    """
    p = _par_indice(res)
    v = res.reglages.version
    lignes = []
    for nom, d in res.domaines.items():
        if v == "1969":
            colonnes = [" | ".join(sorted({resume(p[i]) for i in pos})) for pos in d.positions]
            lignes.append({"domaine": nom, "groupe": "(" + ", ".join(operateur(o, v) for o in d.groupe) + ")",
                           "chaînes": len(d.chaines), "énoncés": len(d.enonces()),
                           "synthèse": "  ⟶  ".join(f"[{c}]" for c in colonnes)})
        else:
            gauches = " | ".join(sorted({resume(p[i]) for i in d.gauches}))
            droites = " | ".join(sorted({resume(p[i]) for i in d.droites}))
            lignes.append({"domaine": nom, "connecteur": operateur(d.connecteur, v),
                           "relations": len(d.relations),
                           "synthèse": f"[{gauches}]  ⟶  [{droites}]"})
    return lignes


def table_relations_domaines(res: Resultats) -> list[dict]:
    """Prépare une ligne par relation entre deux domaines, avec son symbole."""
    return [{"domaine x": r.x, "relation": r.type, "symbole": SYMBOLES_MATRICE[r.type][0], "domaine y": r.y}
            for r in res.relations_domaines]


def matrice_relations_domaines(res: Resultats) -> list[dict]:
    """Construit la matrice des relations entre domaines (tableau p. 127)."""
    noms = list(res.domaines)
    cases = {(a, b): "" for a in noms for b in noms}
    for r in res.relations_domaines:
        direct, inverse = SYMBOLES_MATRICE[r.type]
        cases[(r.x, r.y)], cases[(r.y, r.x)] = direct, inverse
    return [{"": a, **{b: ("·" if a == b else cases[(a, b)]) for b in noms}} for a in noms]


def table_hyperdomaines(res: Resultats, noms: dict[int, str] | None = None) -> list[dict]:
    """Prépare une ligne par hyperdomaine, avec les domaines et le nom donné par l'analyste."""
    noms = noms or {}
    return [{"hyperdomaine": f"H{h.numero}", "domaines": ", ".join(h.domaines),
             "origine commune à tous": ("(domaine seul)" if len(h.domaines) == 1 else
                                        ", ".join(map(str, sorted(h.origine_commune))) or "AUCUNE"),
             "nom (analyste)": noms.get(h.numero, "")} for h in res.hyperdomaines]


def paradigmes(res: Resultats) -> list[dict]:
    """Présente chaque domaine sous forme de colonnes, comme chez Pêcheux.

    Les positions sont séparées par les opérateurs. Dans chaque colonne, les
    résumés d'énoncés identiques sont regroupés avec leur nombre (« J aller ×3 »).
    Cette présentation suit l'annexe III (p. 125) et le manuel (p. 52).

    Renvoie, par domaine : nom, titre, colonnes = [[(texte, nombre), …], …], operateurs = [ψ1, ψ2…].
    """
    p = _par_indice(res)
    v = res.reglages.version

    def colonne(indices) -> list[tuple[str, int]]:
        # Compte les résumés identiques, puis place les plus fréquents en premier.
        compte = Counter(resume(p[i]) for i in indices)
        return sorted(compte.items(), key=lambda t: (-t[1], t[0]))

    sortie = []
    for nom, d in res.domaines.items():
        if v == "1969":
            ops = [operateur(o, v) for o in d.groupe]
            titre = f"({', '.join(ops)}), {len(d.chaines)} chaînes, {len(d.enonces())} énoncés"
            colonnes = [colonne(pos) for pos in d.positions]
        else:
            ops = [operateur(d.connecteur, v)]
            titre = f"connecteur {ops[0]}, {len(d.relations)} relations"
            colonnes = [colonne(d.gauches), colonne(d.droites)]
        sortie.append({"nom": nom, "titre": titre, "colonnes": colonnes, "operateurs": ops})
    return sortie


def paradigmes_groupes(res: Resultats, reg) -> list[dict]:
    """Présente chaque groupe de classification hiérarchique en deux colonnes."""
    p = _par_indice(res)
    version = res.reglages.version

    def colonne(indices) -> list[tuple[str, int]]:
        # Regroupe les mêmes résumés d'énoncé et compte leurs occurrences.
        compte = Counter(resume(p[i]) for i in indices)
        return sorted(compte.items(), key=lambda t: (-t[1], t[0]))

    return [
        {
            "nom": nom,
            "titre": f"{len(domaine.relations)} relations",
            "operateurs": [operateur(domaine.connecteur, version)],
            "colonnes": [colonne(domaine.gauches), colonne(domaine.droites)],
            "classe": f"groupe-cah-{(int(nom[1:]) - 1) % 8 + 1}",
        }
        for nom, domaine in reg.domaines.items()
    ]


def table_regroupements(res: Resultats) -> list[dict]:
    """Recalcule et prépare les groupes CAH pour les trois types de lien.

    Chaque ligne indique le lien utilisé, la borne, le groupe et les deux
    relations qui le composent. Les réglages sont repris de l'analyse affichée.
    """
    from aad69.regroupements import LIENS, regrouper

    reglages = res.reglages
    par_indice = _par_indice(res)
    lignes = []
    # Produit les groupes séparément pour le lien simple, moyen et complet.
    for lien in LIENS:
        resultat = regrouper(
            res.corpus.enonces,
            res.corpus.relations,
            lien,
            reglages.borne,
            reglages.poids,
            reglages.intermediaires,
            reglages.annulation,
            reglages.operateurs_exclus,
            regle=reglages.regle,
        )
        # Une ligne de sortie est créée pour chaque relation de chaque groupe.
        for nom, domaine in resultat.domaines.items():
            for relation in domaine.relations:
                lignes.append(
                    {
                        "lien": lien,
                        "borne": reglages.borne,
                        "groupe": nom,
                        "connecteur": operateur(relation.operateur, reglages.version),
                        "énoncé gauche": f"{relation.gauche} {resume(par_indice[relation.gauche])}",
                        "énoncé droit": f"{relation.droit} {resume(par_indice[relation.droit])}",
                    }
                )
    return lignes


# --- Domaines comme dans les livres (aad69/tableau_domaines.py) ----------------------------------

def chaines_annexe_III(d) -> Markup:
    """Les chaînes en paires verticales, dix par colonne (annexe III, p. 124)."""
    colonnes = []
    for colonne in tableau_domaines.colonnes_p124(d.chaines):
        lignes = []
        for couples in colonne:
            paires = "".join(f'<span class="paire"><span>{g}</span><span>{dr}</span></span>' for g, dr in couples)
            lignes.append(f'<div class="chaine-p124">{paires}</div>')
        colonnes.append(f'<div class="colonne-p124">{"".join(lignes)}</div>')
    return Markup(f'<div class="chaines-p124">{"".join(colonnes)}</div>')


def enonces_annexe_III(res: Resultats, d) -> Markup:
    """Les énoncés complets de chaque position (annexe III, p. 125)."""
    groupes = []
    for k, lignes in enumerate(tableau_domaines.positions_p125(d.positions, _par_indice(res)), 1):
        corps = "".join(f'<tr><th scope="row">({l[0]})</th>' + "".join(f"<td>{escape(c)}</td>" for c in l[1:]) + "</tr>"
                        for l in lignes)
        groupes.append(f'<table class="position-p125" aria-label="Position {k}"><tbody>{corps}</tbody></table>')
    return Markup("".join(groupes))


def synthese_annexe_III(res: Resultats, d) -> Markup:
    """1969 : une parenthèse par position, variantes empilées entre barres (annexe III, p. 125)."""
    blocs = tableau_domaines.synthese_1969(d.positions, _par_indice(res))
    return Markup(" ".join(f'<span class="parenthese">{tableau_domaines.en_html(b)}</span>' for b in blocs))


def tableau_p52(res: Resultats, d, version: str) -> Markup:
    """Le domaine mis en forme comme le tableau interprété du manuel (p. 52) : une phrase par
    relation (1972) ou par séquence de chaîne (1969), puis superposition."""
    enonces = _par_indice(res)
    if version == "1972":
        morceaux = tableau_domaines.tableau_1972(d.relations, enonces, operateur(d.connecteur, version))
    else:
        libelles = [operateur(op, version) for op in d.groupe]
        morceaux = tableau_domaines.tableau_chaines_1969(d.chaines, enonces, libelles)
    return Markup(tableau_domaines.en_html(morceaux))
