// Interface AAD69 : le peu de JavaScript nécessaire.
// 1) ouvrir / fermer le panneau des réglages ; 2) recalculer dès qu'on change un menu marqué data-auto.
const formulaireTextes = document.querySelector("[data-form-textes]");
if (formulaireTextes) {
  const cartes = formulaireTextes.querySelector("[data-cartes-discours]");
  const boutonAjouter = formulaireTextes.querySelector("[data-ajouter-discours]");
  const modeleCarte = formulaireTextes.querySelector("[data-modele-carte-discours]");
  const lienSansJavaScript = formulaireTextes.querySelector(".ajout-sans-js");

  const ajusterHauteur = (champ) => {
    champ.style.height = "auto";
    const bordures = champ.offsetHeight - champ.clientHeight;
    champ.style.height = `${champ.scrollHeight + bordures}px`;
  };
  const compter = (carte) => {
    const champ = carte.querySelector("textarea");
    const texte = champ.value;
    ajusterHauteur(champ);
    const phrases = (texte.match(/[^.!?…]+(?:[.!?…]+|$)/g) || []).filter((phrase) => phrase.trim()).length;
    const mots = texte.trim() ? texte.trim().split(/\s+/).length : 0;
    const sortie = carte.querySelector("[data-compteurs]");
    sortie.textContent = `${phrases} phrases · ${mots} mots`;
    sortie.hidden = false;
  };
  const numeroter = () => {
    cartes.querySelectorAll("[data-carte-discours]").forEach((carte, index) => {
      carte.querySelector("[data-titre-carte]").textContent = `Discours ${index + 1}`;
      const nom = carte.querySelector("input[name='nom']");
      if (!nom.dataset.modifie)       nom.value = `discours-${index + 1}`;
      carte.querySelector("textarea").setAttribute("aria-label", `Texte du discours ${index + 1}`);
      compter(carte);
    });
  };

  cartes.replaceChildren();
  lienSansJavaScript.hidden = true;
  boutonAjouter.hidden = false;

  boutonAjouter.addEventListener("click", () => {
    const numero = cartes.querySelectorAll("[data-carte-discours]").length + 1;
    const carte = modeleCarte.content.firstElementChild.cloneNode(true);
    carte.innerHTML = carte.innerHTML.replaceAll("__NUMERO__", String(numero));
    carte.querySelector("[data-retirer-discours]").hidden = false;
    cartes.append(carte);
    numeroter();
    carte.querySelector("input[name='nom']").focus();
  });
  cartes.addEventListener("input", (event) => {
    if (event.target.matches("textarea")) compter(event.target.closest("[data-carte-discours]"));
    if (event.target.matches("input[name='nom']")) event.target.dataset.modifie = "true";
  });
  window.addEventListener("resize", () => {
    cartes.querySelectorAll("textarea[data-hauteur-auto]").forEach(ajusterHauteur);
  });
  cartes.addEventListener("click", (event) => {
    const retirer = event.target.closest("[data-retirer-discours]");
    if (!retirer) return;
    retirer.closest("[data-carte-discours]").remove();
    numeroter();
  });
}

document.addEventListener("click", (e) => {
  const ouvre = e.target.closest("[data-ouvre]");
  if (ouvre) document.getElementById(ouvre.dataset.ouvre).showModal();
  const ferme = e.target.closest("[data-ferme]");
  if (ferme) document.getElementById(ferme.dataset.ferme).close();
});
document.addEventListener("change", (e) => {
  if (e.target.matches("select[data-auto]")) e.target.form.submit();
});
document.addEventListener("submit", (e) => {
  const form = e.target;
  const message = form.dataset.loadingMessage;
  if (!message) return;
  form.setAttribute("aria-busy", "true");
  const status = document.getElementById("loading-status");
  if (!status) return;
  status.hidden = false;
  status.textContent = message;
  const bouton = form.querySelector("button[type='submit']");
  if (bouton) {
    bouton.disabled = true;
    bouton.dataset.originalLabel = bouton.textContent;
    bouton.textContent = "Chargement…";
  }
});
document.addEventListener("click", (e) => {
  const vider = e.target.closest("[data-vide-textes]");
  if (!vider) return;
  const formulaire = vider.closest("form");
  formulaire.querySelectorAll("textarea").forEach((champ) => {
    champ.value = "";
    champ.dispatchEvent(new Event("input", { bubbles: true }));
  });
  formulaire.querySelectorAll("input[type='file']").forEach((champ) => { champ.value = ""; });
});
// Un clic sur le fond assombri ferme le panneau.
document.querySelectorAll("dialog").forEach((d) =>
  d.addEventListener("click", (e) => { if (e.target === d) d.close(); }));

// Remarque 2: le format d'un fichier déposé se lit UNIQUEMENT sur son extension,
// jamais sur son contenu (un .txt avec des tabulations reste un texte brut).
// Le serveur fait la même vérification ; ici on bloque avant envoi, avec un message clair.
const extensionsParFormat = { textes: [".txt", ".md"], conllu: [".conllu"], tables: [".csv"] };
document.querySelectorAll("form[data-format-fixe] input[type='file']").forEach((champ) => {
  champ.addEventListener("change", () => {
    const attendues = extensionsParFormat[champ.closest("form").dataset.formatFixe] || [];
    const extension = (nom) => nom.slice(nom.lastIndexOf(".")).toLowerCase();
    const mauvais = [...champ.files].filter((f) => !attendues.includes(extension(f.name)));
    if (mauvais.length) {
      champ.value = "";
      alert(`Format refusé : ${mauvais.map((f) => f.name).join(", ")}.\nExtensions attendues ici : ${attendues.join(", ")}.`);
    }
  });
});

document.querySelectorAll("[data-relation-view]").forEach((vue) => {
  const phrases = JSON.parse(vue.dataset.phrases || "{}");
  const detail = vue.querySelector("[data-detail-relation]");
  let declencheurDetail = null;

  const appliquerFiltres = () => {
    const actifs = new Set(
      [...vue.querySelectorAll("[data-filtre-operateur]:checked")].map((filtre) => filtre.value),
    );
    vue.querySelectorAll("svg.graphe .lien").forEach((lien) => {
      lien.style.display = actifs.has(lien.dataset.operateur) ? "" : "none";
    });
  };

  const afficherRelation = (relation, declencheur) => {
    const gauche = relation.dataset.gauche;
    const droit = relation.dataset.droit;
    const titre = relation.querySelector("title")?.textContent
      || `E${gauche} ${relation.dataset.operateur} E${droit}`;
    detail.querySelector("[data-detail-titre]").textContent = titre;
    detail.querySelector("[data-titre-gauche]").textContent = `Énoncé E${gauche}`;
    detail.querySelector("[data-titre-droit]").textContent = `Énoncé E${droit}`;
    detail.querySelector("[data-phrase-gauche]").textContent =
      phrases[gauche] || "Phrase source indisponible pour ce corpus.";
    detail.querySelector("[data-phrase-droit]").textContent =
      phrases[droit] || "Phrase source indisponible pour ce corpus.";
    detail.hidden = false;
    declencheurDetail = declencheur;
    detail.focus();
  };

  vue.addEventListener("change", (event) => {
    if (!event.target.matches("[data-filtre-operateur]")) return;
    appliquerFiltres();
  });

  vue.addEventListener("click", (event) => {
    const tous = event.target.closest("[data-tout-operateurs]");
    if (tous) {
      const afficher = tous.dataset.toutOperateurs === "tout";
      vue.querySelectorAll("[data-filtre-operateur]").forEach((filtre) => {
        filtre.checked = afficher;
      });
      appliquerFiltres();
      return;
    }

    const fermer = event.target.closest("[data-fermer-detail]");
    if (fermer) {
      detail.hidden = true;
      declencheurDetail?.focus();
      return;
    }

    const lien = event.target.closest("svg.graphe .lien");
    const bouton = event.target.closest("[data-afficher-relation]");
    if (lien) afficherRelation(lien, lien);
    else if (bouton) afficherRelation(bouton, bouton);
  });

  vue.addEventListener("keydown", (event) => {
    const lien = event.target.closest("svg.graphe .lien");
    if (!lien || !["Enter", " "].includes(event.key)) return;
    event.preventDefault();
    afficherRelation(lien, lien);
  });
});

document.querySelectorAll("table[data-triable]").forEach((table) => {
  table.addEventListener("click", (event) => {
    const bouton = event.target.closest("[data-trier]");
    if (!bouton) return;

    const entete = bouton.closest("th");
    const indice = [...entete.parentElement.children].indexOf(entete);
    const sens = entete.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
    const multiplicateur = sens === "ascending" ? 1 : -1;
    const lignes = [...table.tBodies[0].rows];
    const valeur = (ligne) => ligne.cells[indice].dataset.sortValue || ligne.cells[indice].textContent.trim();
    const numerique = (texte) => /^-?\d+(?:[.,]\d+)?$/.test(texte);

    lignes.sort((a, b) => {
      const gauche = valeur(a);
      const droite = valeur(b);
      if (numerique(gauche) && numerique(droite)) {
        return (Number(gauche.replace(",", ".")) - Number(droite.replace(",", "."))) * multiplicateur;
      }
      return gauche.localeCompare(droite, "fr", { numeric: true, sensitivity: "base" }) * multiplicateur;
    });
    lignes.forEach((ligne) => table.tBodies[0].append(ligne));
    table.querySelectorAll("th[aria-sort]").forEach((th) => th.setAttribute("aria-sort", "none"));
    entete.setAttribute("aria-sort", sens);
  });
});

document.querySelectorAll("tr[data-anaphore-ligne]").forEach((ligne) => {
  const detail = document.getElementById(ligne.dataset.detailId);
  const bouton = ligne.querySelector("[data-ouvre-contexte]");
  const basculer = () => {
    detail.hidden = !detail.hidden;
    bouton.setAttribute("aria-expanded", String(!detail.hidden));
    ligne.classList.toggle("ouverte", !detail.hidden);
  };

  bouton.addEventListener("click", basculer);
  ligne.addEventListener("click", (event) => {
    if (event.target.closest("button, a, input, select, textarea")) return;
    basculer();
  });
  ligne.addEventListener("keydown", (event) => {
    if (event.target !== ligne || !["Enter", " "].includes(event.key)) return;
    event.preventDefault();
    basculer();
  });
});

  document.querySelectorAll(".propositions-page").forEach((page) => {
    const liste = page.querySelector(".liste-props");
    const messageVide = page.querySelector("#aucune-prop");
    const liens = [...page.querySelectorAll(".liste-props a[data-prop]")];

    const actualiserSelection = () => {
      const lienActif = liens.find((lien) => lien.hash === window.location.hash);
      liens.forEach((lien) => lien.classList.toggle("actif", lien === lienActif));
      if (messageVide) messageVide.hidden = Boolean(lienActif);
    };

    if (liste) {
      liste.addEventListener("click", (event) => {
        if (!(event.target instanceof Element)) return;
        const lien = event.target.closest("a[data-prop]");
        if (!lien) return;
        liens.forEach((item) => item.classList.toggle("actif", item === lien));
        if (messageVide) messageVide.hidden = true;
      });
    }
    window.addEventListener("hashchange", actualiserSelection);
    actualiserSelection();

    const svgs = [...page.querySelectorAll("svg.arcs")];
    const messageAide = "Survolez un mot ou un arc pour afficher ses informations ; cliquez sur un mot pour l’épingler. Échap pour désépingler.";
    let epingle = null;

    svgs.forEach((svg) => {
      const infos = svg.parentElement.querySelector(".arcs-infos");
      if (!infos) return;

      const nettoyer = () => {
        svg.querySelectorAll(".actif").forEach((element) => element.classList.remove("actif"));
      };
      const surligner = (id) => {
        svg.querySelectorAll(".mot-g, .dep").forEach((element) => {
          const concerne = element.classList.contains("mot-g")
            ? element.dataset.i === id
            : element.dataset.i === id || element.dataset.h === id;
          if (concerne) element.classList.add("actif");
        });
      };
      const creerTexte = (balise, classe, texte) => {
        const element = document.createElement(balise);
        if (classe) element.className = classe;
        element.textContent = texte;
        return element;
      };
      const afficherMot = (mot) => {
        infos.replaceChildren(
          creerTexte("b", "", mot.dataset.f),
          document.createTextNode(` : lemme ${mot.dataset.l} (${mot.dataset.u}) · `),
          creerTexte("span", "rel", mot.dataset.r),
        );
      };
      const afficherArc = (arc) => {
        const dependant = [...svg.querySelectorAll(".mot-g")].find((mot) => mot.dataset.i === arc.dataset.i);
        const tete = [...svg.querySelectorAll(".mot-g")].find((mot) => mot.dataset.i === arc.dataset.h);
        infos.replaceChildren(
          document.createTextNode("Relation : "),
          creerTexte("span", "rel", arc.dataset.r),
          document.createTextNode(` · dépendant : ${dependant?.dataset.f || arc.dataset.i} · tête : ${tete?.dataset.f || arc.dataset.h}`),
        );
      };
      const afficher = (element) => {
        if (element.classList.contains("mot-g")) afficherMot(element);
        else afficherArc(element);
      };

      svg.addEventListener("mouseover", (event) => {
        if (!(event.target instanceof Element) || epingle) return;
        const element = event.target.closest(".mot-g, .dep");
        if (!element || !svg.contains(element)) return;
        nettoyer();
        surligner(element.dataset.i);
        afficher(element);
      });
      svg.addEventListener("mouseout", (event) => {
        if (!(event.target instanceof Element)) return;
        const element = event.target.closest(".mot-g, .dep");
        if (!element || !svg.contains(element)) return;
        if (event.relatedTarget instanceof Node && element.contains(event.relatedTarget)) return;
        if (epingle) return;
        nettoyer();
        infos.textContent = messageAide;
      });
      svg.addEventListener("click", (event) => {
        if (!(event.target instanceof Element)) return;
        const element = event.target.closest(".mot-g");
        if (!element || !svg.contains(element)) return;
        if (epingle?.element === element) {
          element.classList.remove("epingle");
          epingle.nettoyer();
          epingle = null;
          infos.textContent = messageAide;
          return;
        }
        if (epingle) {
          epingle.element.classList.remove("epingle");
          epingle.nettoyer();
          epingle.infos.textContent = messageAide;
        }
        epingle = { element, nettoyer, infos };
        element.classList.add("epingle");
        nettoyer();
        surligner(element.dataset.i);
        afficher(element);
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      if (!epingle) return;
      epingle.element.classList.remove("epingle");
      epingle.nettoyer();
      epingle.infos.textContent = messageAide;
      epingle = null;
    });
  });