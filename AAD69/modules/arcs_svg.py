"""Diagramme d'arcs de dépendances CoNLL-U, inspiré des visualiseurs usuels.

Les mots de la phrase sont posés en ligne et chaque dépendance est dessinée
de sa tête vers son dépendant, avec la relation syntaxique.
"""
from collections.abc import Iterable
from html import escape
from itertools import count

from .conllu import Phrase

_LARGEUR_CAR = 7.6
_PAD_MOT = 18.0
_PAD_X = 26.0
_PAS_NIVEAU = 15
_NIVEAUX_MAX = 6
_MARGE_HAUT = 18.0
_MARGE_BAS = 24.0
_NUMEROS_MARQUEURS = count(1)


def _niveau(ecart: int) -> int:
    """Un arc qui saute beaucoup de mots monte plus haut."""
    return min(max(ecart, 1), _NIVEAUX_MAX)


def arbre_arcs(
    phrase: Phrase,
    focus: int | None = None,
    corrections: Iterable[int] = (),
) -> str:
    """Renvoie le SVG de la phrase, ou une chaîne vide si elle a moins de deux mots.

    `focus` marque un mot d'intérêt dans l'arbre. `corrections` contient les
    identifiants des mots dont le rattachement a été corrigé par le Linguiste.
    """
    mots = sorted(
        (mot for mot in phrase.mots.values() if mot.id),
        key=lambda mot: mot.id,
    )
    if len(mots) < 2:
        return ""

    corriges = set(corrections)
    x = _PAD_X
    centres: dict[int, float] = {}
    for mot in mots:
        largeur = max(34.0, len(mot.forme) * _LARGEUR_CAR + _PAD_MOT)
        centres[mot.id] = x + largeur / 2
        x += largeur
    largeur_svg = x + _PAD_X

    arcs = []
    niveau_max = 1
    for mot in mots:
        tete = mot.tete
        if not tete or tete == mot.id or tete not in centres:
            continue
        niveau = _niveau(abs(mot.id - tete))
        niveau_max = max(niveau_max, niveau)
        arcs.append((centres[tete], centres[mot.id], niveau, mot.relation, mot.id, tete))

    y_mots = _MARGE_HAUT + niveau_max * _PAS_NIVEAU + 14
    hauteur = y_mots + _MARGE_BAS
    y_ligne = y_mots - 7
    marqueur = f"fleche-{next(_NUMEROS_MARQUEURS)}"

    parties = [
        f'<svg class="arcs" viewBox="0 0 {largeur_svg:.0f} {hauteur:.0f}" '
        'role="img" aria-label="Arbre de dépendances de la phrase">',
        f'<defs><marker id="{marqueur}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0 0 L8 4 L0 8 z"/></marker></defs>',
    ]

    for cx_tete, cx_dependant, niveau, relation, dependant, tete in arcs:
        hauteur_arc = 9 + niveau * _PAS_NIVEAU
        controle_y = y_ligne - 2 * hauteur_arc
        milieu_x = (cx_tete + cx_dependant) / 2
        parties.append(
            f'<g class="dep" data-i="{dependant}" data-h="{tete}" data-r="{escape(relation)}">'
            f'<path class="arc" d="M {cx_tete:.1f} {y_ligne} Q {milieu_x:.1f} {controle_y:.1f} '
            f'{cx_dependant:.1f} {y_ligne}" marker-end="url(#{marqueur})"/>'
            f'<text class="rel" x="{milieu_x:.1f}" y="{y_ligne - hauteur_arc - 3:.1f}" '
            f'text-anchor="middle">{escape(relation)}</text></g>'
        )

    for mot in mots:
        classes = ["mot"]
        if mot.tete == 0:
            classes.append("racine")
        if mot.id in corriges:
            classes.append("corrige")
        if focus is not None and mot.id == focus:
            classes.append("focus")
        parties.append(
            f'<g class="mot-g" data-i="{mot.id}" data-f="{escape(mot.forme)}" '
            f'data-l="{escape(mot.lemme)}" data-u="{escape(mot.upos)}" '
            f'data-r="{escape(mot.relation)}" data-t="{mot.tete}">'
            f'<text class="{" ".join(classes)}" x="{centres[mot.id]:.1f}" y="{y_mots}" '
            f'text-anchor="middle">{escape(mot.forme)}</text></g>'
        )
    parties.append("</svg>")
    return "".join(parties)
