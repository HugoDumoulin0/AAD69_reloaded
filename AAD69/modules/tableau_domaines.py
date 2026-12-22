"""Mise en forme des domaines comme dans les livres (affichage seulement : aucun calcul ne change).

Deux présentations, une par ouvrage
-----------------------------------
1. 1969 — la SYNTHÈSE de l'annexe III (Jeanne d'Arc, p. 125) :

       (φ₂, δ₂) ( J {aller | chercher | essayer} Ø ) ( J {trouver | voir | …} * roi ) ( roi ε {de France | Charles VII} )

   Une parenthèse par position de la chaîne (les premiers énoncés des chaînes, puis les deuxièmes…) ;
   ce qui est commun s'écrit une fois, ce qui varie est empilé entre barres verticales dans
   l'interface (entre accolades dans le rendu texte). Pêcheux n'y écrit ni F ni les déterminants :
   on garde N1, V, ADV, PP, N2/3. Le « * » ne s'écrit que si la préposition est commune.

2. 1972 — le TABLEAU INTERPRÉTÉ de la p. 52 du manuel (« Interprétation du tableau des domaines ») :
   chaque relation du domaine est écrite comme une seule phrase, puis les phrases sont
   superposées : ce qui est commun une fois, ce qui varie empilé entre deux barres verticales.

       c'est | apollo          | sur la lune          (domaine 4 du manuel)
             | des cosmonautes |

   La p. 52 est une mise en forme faite à la main par les auteurs à partir de la sortie du
   programme (p. 51). La règle qu'on y lit, et que l'on programme ici, dépend du connecteur :
   - 01 (δ1) : l'énoncé droit précise le SUJET de l'énoncé gauche : « l'ouverture de la porte
     porte un préjudice » (domaine 8) ;
   - 02 (δ2) : il précise le COMPLÉMENT : « dans un module lunaire » (domaine 1) ;
     dans les deux cas, ce que l'énoncé droit ajoute se place juste après le nom précisé (après une
     copule E, ε : seulement ce qui suit la copule ; sinon le prédicat, comme une relative) ;
     s'il a le même verbe que l'énoncé gauche, il se place à la fin, sans répéter le verbe
     (domaine 10 : « ils sont sur la lune dans un module ») ;
   - 99 (énoncé vide) : l'énoncé gauche seul (domaines 11 et 12) ;
   - tout autre connecteur s'écrit en MOT entre les deux énoncés : « … PARCE QUE un danger… »
     (domaine 5, connecteur 71), « … SI l'homme ouvre la porte » (domaines 6 et 7, connecteur 80).
   La même règle sert pour les chaînes de 1969 (δ1, δ2 fondus ; φ écrits en mots).

Ce qui ne change pas : nos énoncés gardent leur notation (lemmes, codes de déterminants : L, U,
DS…). La p. 52 est écrite en français courant (« des cosmonautes ») : cette réécriture est une
interprétation que le programme ne fait pas. F et « * » (complément direct) ne sont pas écrits
dans le tableau de 1972, comme à la p. 52.

Barres et flèches (manuel, p. 47-49)
------------------------------------
Les barres marquent une substitution symétrique (équivalence). Une flèche marquerait une
substitution orientée (implication) ; le manuel dit qu'elle ne se décide automatiquement que
rarement (« interprétation manuelle ») : ce module ne trace que des barres.

Factorisation
-------------
Les énoncés à superposer sont d'abord mis en LIGNES de cases de même longueur (une case par
place : sujet, verbe, complément, partie fondue…). Puis :
- une case qui a la même valeur dans toutes les lignes s'écrit une fois ;
- des cases VOISINES qui varient forment UN SEUL bloc empilé, dont chaque ligne est une
  combinaison qui existe vraiment (on n'empile pas les colonnes séparément, ce qui ferait croire
  à des combinaisons inexistantes) ;
- dans un bloc, les lignes qui commencent pareil sont regroupées (« un sous-marin | immergé /
  en mer », p. 52).
Deux blocs séparés par une partie commune ne s'empilent séparément que si toutes leurs
combinaisons existent, connecteurs compris. La présentation moins stricte du manuel reste
disponible en option (`compact=True`), mais n'est pas utilisée dans l'interface.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from html import escape

from .modele import CASES, VIDE, Enonce

# --- Les morceaux du tableau ----------------------------------------------------------------------


@dataclass(frozen=True)
class Pile:
    """Des variantes empilées entre deux barres : chaque branche est elle-même une suite de
    morceaux (texte commun ou nouvelle pile)."""

    branches: tuple[tuple, ...]


def _dedoublonner(lignes):
    vues, sortie = set(), []
    for ligne in lignes:
        if ligne not in vues:
            vues.add(ligne)
            sortie.append(ligne)
    return sortie


def _texte(cases) -> str:
    return " ".join(c for c in cases if c)


def _fusionner(morceaux: list) -> tuple:
    """Colle les textes voisins : ["a", "b", Pile] -> ("a b", Pile)."""
    sortie: list = []
    for m in morceaux:
        if isinstance(m, str):
            if not m:
                continue
            if sortie and isinstance(sortie[-1], str):
                sortie[-1] = f"{sortie[-1]} {m}"
                continue
        sortie.append(m)
    return tuple(sortie)


def factoriser(lignes: list[tuple[str, ...]], coupures: frozenset[int] = frozenset(),
               compact: bool = False) -> tuple:
    """Superpose des lignes de cases de même longueur (voir le docstring du module).

    Une case vide ("") n'est pas écrite. Par défaut, toutes les combinaisons doivent exister,
    même autour des connecteurs. `compact=True` autorise des piles indépendantes de part et
    d'autre des connecteurs indiqués par `coupures`, comme à la p. 52.
    Renvoie une suite de morceaux : textes et `Pile`.
    """
    lignes = _dedoublonner([tuple(l) for l in lignes])
    if not lignes:
        return ()
    if len(lignes) == 1:
        return _fusionner([_texte(lignes[0])])
    n = len(lignes[0])
    if any(len(l) != n for l in lignes):
        raise ValueError("factoriser : toutes les lignes doivent avoir le même nombre de cases")
    # Les cases vides partout ne comptent pas (elles ne s'écrivent pas).
    garder = [j for j in range(n) if any(l[j] for l in lignes)]
    coupures = frozenset(k for k, j in enumerate(garder) if j in coupures)
    lignes = [tuple(l[j] for j in garder) for l in lignes]
    n = len(garder)
    constante = [len({l[j] for l in lignes}) == 1 for j in range(n)]

    # Les blocs variables, séparés par des cases communes : [début, fin[.
    blocs, j = [], 0
    while j < n:
        if constante[j]:
            j += 1
            continue
        k = j
        while k < n and not constante[k]:
            k += 1
        blocs.append([j, k])
        j = k

    # Ne pas suggérer des phrases absentes, sauf dans la présentation compacte explicitement demandée.
    def independants(a, b) -> bool:
        if compact and any(a[1] <= c < b[0] for c in coupures):
            return True
        gauche = {l[a[0]:a[1]] for l in lignes}
        droite = {l[b[0]:b[1]] for l in lignes}
        ensemble = {(l[a[0]:a[1]], l[b[0]:b[1]]) for l in lignes}
        return len(ensemble) == len(gauche) * len(droite)

    fusion = True
    while fusion:
        fusion = False
        for i in range(len(blocs) - 1):
            if not independants(blocs[i], blocs[i + 1]):
                blocs[i] = [blocs[i][0], blocs[i + 1][1]]
                del blocs[i + 1]
                fusion = True
                break

    # Garder le nom avec son déterminant en fin de bloc, sauf si seul le déterminant varie.
    for bloc in blocs:
        if bloc[1] - bloc[0] > 1:
            while bloc[1] < n and all(
                l[bloc[1] - 1] in CODES_DETERMINANTS or not l[bloc[1] - 1] for l in lignes
            ):
                bloc[1] += 1
    reunis: list = []
    for bloc in blocs:
        if reunis and bloc[0] <= reunis[-1][1]:
            reunis[-1][1] = max(reunis[-1][1], bloc[1])
        else:
            reunis.append(bloc)
    blocs = reunis

    morceaux, j = [], 0
    for d, f in blocs:
        morceaux += [lignes[0][x] for x in range(j, d)]
        morceaux.append(_pile([l[d:f] for l in lignes]))
        j = f
    morceaux += [lignes[0][x] for x in range(j, n)]
    return _fusionner(morceaux)


# Codes de déterminants (D1, D2) : un code seul ne fait pas un groupe (« L » enfant, « L » dame…).
CODES_DETERMINANTS = {"L", "LS", "U", "U1", "U2", "DS", "C", "CS", "R", "TL", "TS", VIDE}


def _tete(ligne: tuple) -> tuple:
    """Le début qui sert à regrouper des lignes : le premier mot, avec son déterminant s'il commence
    par un code (« L enfant » et « U enfant » ne se regroupent pas sous « L » ou « U »)."""
    if len(ligne) > 1 and ligne[0] in CODES_DETERMINANTS:
        return ligne[:2]
    return ligne[:1]


def _pile(sous_lignes: list[tuple[str, ...]]) -> Pile:
    """Les branches d'un bloc variable ; les lignes qui commencent pareil sont regroupées, sinon
    celles qui finissent pareil (« un danger / des radiations | être à l'extérieur », p. 52)."""
    sous_lignes = _dedoublonner(sous_lignes)
    squelettes = [tuple("" if c in CODES_DETERMINANTS else c for c in l) for l in sous_lignes]
    comptes = Counter(squelettes)
    groupes: dict[tuple, list] = {}
    for l, squelette in zip(sous_lignes, squelettes):
        cle = ("=",) + squelette if comptes[squelette] > 1 else _tete(l)
        groupes.setdefault(cle, []).append(l)
    if all(len(g) == 1 for g in groupes.values()):
        groupes = {}
        for l in sous_lignes:
            groupes.setdefault((l[-1],), []).append(l)
    if len(groupes) == 1:
        groupes = {(i,): [l] for i, l in enumerate(sous_lignes)}
    branches = []
    for groupe in groupes.values():
        if len(groupe) == 1:
            branches.append(_fusionner([_texte(groupe[0])]) or (VIDE,))
        else:
            branches.append(factoriser(groupe))
    return Pile(tuple(branches))


# --- Rendus ---------------------------------------------------------------------------------------

def en_texte(morceaux: tuple) -> str:
    """Rendu sur une ligne, variantes entre accolades : « J {aller | chercher} Ø ». Sert à la
    synthèse de 1969 (c'est la notation de l'annexe III) et aux tests."""
    parties = []
    for m in morceaux:
        if isinstance(m, Pile):
            parties.append("{" + " | ".join(en_texte(b) for b in m.branches) + "}")
        else:
            parties.append(m)
    return " ".join(parties)


def en_html(morceaux: tuple) -> str:
    """Rendu à la manière de la p. 52 : variantes empilées entre deux barres verticales.
    Classes CSS : .tableau-p52, .pile, .branche (voir static/style.css)."""
    parties = []
    for m in morceaux:
        if isinstance(m, Pile):
            branches = "".join(f'<span class="branche">{en_html(b)}</span>' for b in m.branches)
            parties.append(f'<span class="pile">{branches}</span>')
        else:
            parties.append(f'<span class="commun">{escape(m)}</span>')
    return "".join(parties)


# --- 1969 : synthèse de l'annexe III --------------------------------------------------------------

def _cases_synthese_1969(e: Enonce) -> tuple[str, ...]:
    """N1 V ADV PP N2/3, comme la synthèse de l'annexe III : ni F ni déterminants ; un PP vide
    n'est pas écrit ; un complément vide s'écrit Ø (« J {aller | chercher} Ø »)."""
    complement_vide = e.PP == VIDE and e.N2_3 == VIDE
    return (e.N1, e.V, "" if e.ADV == VIDE else e.ADV, "" if e.PP == VIDE else e.PP,
            VIDE if complement_vide else ("" if e.N2_3 == VIDE else e.N2_3))


def chaines_p124(chaines) -> list[tuple[tuple[int, int], ...]]:
    """Les couples des chaînes du domaine, rangés dans l'ordre du texte (p. 124)."""
    return sorted(c.couples for c in chaines)


def colonnes_p124(chaines) -> list[list[tuple[tuple[int, int], ...]]]:
    """Les chaînes triées, réparties en colonnes de dix maximum."""
    lignes = chaines_p124(chaines)
    return [lignes[k:k + 10] for k in range(0, len(lignes), 10)]


def positions_p125(positions, enonces: dict[int, Enonce]) -> list[list[tuple]]:
    """Par position, le numéro puis les huit cases complètes de chaque énoncé (p. 125)."""
    return [[(i,) + tuple(getattr(enonces[i], c) for c in CASES) for i in sorted(pos)] for pos in positions]


def synthese_1969(positions, enonces: dict[int, Enonce]) -> list[tuple]:
    """Un bloc factorisé par position du domaine (annexe III, p. 125)."""
    blocs = []
    for pos in positions:
        lignes = [_cases_synthese_1969(enonces[i]) for i in sorted(pos)]
        if len({l[3] for l in lignes}) > 1:
            # PP variable : « de France / Charles VII », sans « * » devant Charles VII.
            lignes = [l[:3] + ("" if l[3] == "*" else l[3],) + l[4:] for l in lignes]
        blocs.append(factoriser(lignes))
    return blocs


# --- 1972 (et chaînes de 1969) : tableau interprété de la p. 52 -----------------------------------

COPULES = {"E", "ε"}
DETERMINATION_SUJET = {"01", "d1"}
DETERMINATION_COMPLEMENT = {"02", "d2"}
ENONCE_VIDE = {"99"}

# Le connecteur écrit en mot, comme à la p. 52 (« PARCE QUE », « SI »). Codes 1972 : annexe 2 du
# manuel ; 1969 : opérateurs de l'annexe I (φ1 lorsque, φ2 point, φ3 et, φ4 deux-points).
MOTS_CONNECTEURS = {
    "11": "QUE", "12": "COMME", "13": "SI", "22": "QUAND", "40": "ET", "47": "MAIS", "49": "OU",
    "60": ",", "63": ":", "71": "PARCE QUE", "72": "PUISQUE", "73": "POUR QUE",
    "74": "AU POINT QUE", "80": "SI", "85": "BIEN QUE",
    "phi1": "LORSQUE", "phi2": ".", "phi3": "ET", "phi4": ":", "phi5": "SI … QUE",
}


def mot_connecteur(code: str, libelle: str = "") -> str:
    """Le connecteur dans la phrase ; à défaut, son libellé sans le numéro (« 08 SPE » -> « SPE »)."""
    if code in MOTS_CONNECTEURS:
        return MOTS_CONNECTEURS[code]
    if code.startswith("phi[") and code.endswith("]"):          # phi[parce que] -> PARCE QUE
        return code[4:-1].upper()
    if libelle.startswith(code + " "):
        return libelle[len(code) + 1:]
    return libelle or code


def _ecrit(valeur: str) -> str:
    """Une case telle qu'elle s'écrit dans le tableau 1972 : ni Ø ni « * »."""
    return "" if valeur in (VIDE, "*") else valeur


def _reste(e: Enonce, verbe_precedent: str) -> tuple[list[str], bool]:
    """Ce qu'un énoncé qui en précise un autre ajoute : ce qui suit la copule (« lunaire »,
    « de L porte »), ou son prédicat entier si ce n'est pas une copule ; le verbe n'est pas
    répété s'il est celui de l'énoncé précisé (domaine 10 : « ils sont sur la lune dans un
    module »). Renvoie aussi s'il s'agissait d'une copule (le reste se place alors contre le nom
    précisé). Les cinq cases restent présentes pour conserver le même alignement entre lignes."""
    copule = e.V in COPULES
    verbe = "" if copule or e.V == verbe_precedent else e.V
    cases = [verbe, e.ADV, e.PP, e.D2, e.N2_3]
    return [_ecrit(c) for c in cases], copule


def _cases_1972(e: Enonce) -> dict[str, list[str]]:
    # La copule de détermination (E, ε) ne s'écrit pas : « l'abri de un danger » (p. 52, domaine 3).
    verbe = "" if e.V in COPULES else _ecrit(e.V)
    return {"N1": [_ecrit(e.D1), _ecrit(e.N1)], "pred": [verbe, _ecrit(e.ADV)],
            "N2": [_ecrit(e.PP), _ecrit(e.D2), _ecrit(e.N2_3)], "N1+": [], "N2+": [], "fin+": []}


def ligne_p52(enonces: list[Enonce], connecteurs: list[tuple[str, str]]) -> tuple[tuple[str, ...], frozenset[int]]:
    """Une relation (ou une chaîne) écrite comme une phrase du tableau de la p. 52.

    `enonces` : E0, E1… ; `connecteurs` : [(code, libellé)] entre eux (un de moins).
    Les lignes d'un même domaine ont toutes le même nombre de cases (mêmes connecteurs), ce qui
    permet de les superposer. Renvoie (cases, numéros des cases où s'écrit un connecteur).
    """
    blocs: list = []                          # suite de dict de cases ou de mots de connecteur
    precedent: dict | None = None
    for i, e in enumerate(enonces):
        if i == 0:
            precedent = _cases_1972(e)
            blocs.append(precedent)
            continue
        code, libelle = connecteurs[i - 1]
        if code in ENONCE_VIDE:
            continue
        if code in DETERMINATION_SUJET | DETERMINATION_COMPLEMENT and precedent is not None:
            reste, copule = _reste(e, precedent["pred"][0])
            meme_verbe = e.V == precedent["pred"][0] and not copule
            place = "fin+" if meme_verbe else ("N1+" if code in DETERMINATION_SUJET else "N2+")
            for autre in ("N1+", "N2+", "fin+"):           # même nombre de cases partout
                precedent[autre] += reste if autre == place else [""] * len(reste)
            continue
        blocs.append([mot_connecteur(code, libelle)])
        precedent = _cases_1972(e)
        blocs.append(precedent)
    cases: list[str] = []
    coupures = set()
    for b in blocs:
        if isinstance(b, dict):
            cases += b["N1"] + b["N1+"] + b["pred"] + b["N2"] + b["N2+"] + b["fin+"]
        else:
            coupures.add(len(cases))
            cases += b
    return tuple(cases), frozenset(coupures)


def _superposer(lignes, compact: bool = False) -> tuple:
    """Superpose des lignes rendues par `ligne_p52` (cases, coupures)."""
    coupures = frozenset().union(*(k for _, k in lignes)) if lignes else frozenset()
    return factoriser([c for c, _ in lignes], coupures, compact)


def tableau_1972(relations, enonces: dict[int, Enonce], libelle: str = "", compact: bool = False) -> tuple:
    """Le domaine 1972 (une liste de RelationBinaire) mis en forme comme à la p. 52."""
    return _superposer([ligne_p52([enonces[r.gauche], enonces[r.droit]], [(r.operateur, libelle)])
                        for r in relations], compact)


def tableau_chaines_1969(chaines, enonces: dict[int, Enonce], libelles: list[str] | None = None,
                         compact: bool = False) -> tuple:
    """Les chaînes d'un domaine 1969 mises en forme comme à la p. 52 : chaque séquence de chaque
    chaîne (Ei ψ1 Ek ψ2 …) est une ligne."""
    lignes = []
    for c in chaines:
        ops = [(op, (libelles or [""] * len(c.operateurs))[k]) for k, op in enumerate(c.operateurs)]
        for sequence in c.sequences():
            lignes.append((sequence, ligne_p52([enonces[i] for i in sequence], ops)))
    return _superposer([ligne for _, ligne in sorted(lignes, key=lambda x: x[0])], compact)
