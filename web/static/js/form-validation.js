/**
 * Form Validation Helper — Validation SHACL en temps réel
 * Utilisé par les formulaires de saisie (parcelle, titre, mutation, acte)
 */

class FormValidator {
  constructor(formElement, apiEndpoint = "/api/valider-saisie") {
    this.form = formElement;
    this.apiEndpoint = apiEndpoint;
    this.messageContainer = null;
    this.setupUI();
  }

  setupUI() {
    // Chercher ou créer un conteneur pour les messages d'erreur
    this.messageContainer = this.form.querySelector(".validation-messages");
    if (!this.messageContainer) {
      this.messageContainer = document.createElement("div");
      this.messageContainer.className = "validation-messages mt-3";
      this.form.prepend(this.messageContainer);
    }
  }

  /**
   * Valide les données du formulaire via l'API /api/valider-saisie
   */
  async valider() {
    const typeSaisie = this.getTypeSaisie();
    if (!typeSaisie) {
      console.error("Impossible de déterminer le type de saisie");
      return false;
    }

    const data = this.collectData();

    try {
      const response = await fetch(this.apiEndpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          type: typeSaisie,
          data: data,
        }),
      });

      const result = await response.json();
      this.afficherResultat(result);
      return result.valide;
    } catch (error) {
      console.error("Erreur validation:", error);
      this.afficherErreur(`Erreur serveur: ${error.message}`);
      return false;
    }
  }

  /**
   * Détermine le type de saisie à partir du formulaire
   */
  getTypeSaisie() {
    const formId = this.form.id || "";
    if (formId.includes("parcelle")) return "parcelle";
    if (formId.includes("titre")) return "titre";
    if (formId.includes("mutation")) return "mutation";
    if (formId.includes("acte")) return "acte";
    if (formId.includes("proprietaire")) return "proprietaire";
    return null;
  }

  /**
   * Collecte les données du formulaire
   */
  collectData() {
    const formData = new FormData(this.form);
    const data = {};
    for (const [key, value] of formData.entries()) {
      data[key] = value;
    }
    return data;
  }

  /**
   * Affiche le résultat de la validation
   */
  afficherResultat(result) {
    this.messageContainer.innerHTML = "";

    if (result.valide) {
      this.messageContainer.innerHTML = `
        <div class="alert alert-success alert-dismissible fade show">
          <i class="bi bi-check-circle me-2"></i>
          <strong>Validation OK</strong> — Les données sont conformes aux normes LADM ISO 19152.
          <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
      `;
    } else {
      let html = `
        <div class="alert alert-danger alert-dismissible fade show">
          <i class="bi bi-exclamation-triangle me-2"></i>
          <strong>Erreurs de validation</strong>
          <ul class="mb-0 mt-2">
      `;

      if (result.erreurs && result.erreurs.length > 0) {
        for (const erreur of result.erreurs) {
          html += `<li>${erreur}</li>`;
        }
      }

      html += `
          </ul>
          <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
      `;

      this.messageContainer.innerHTML = html;
    }

    // Avertissements
    if (result.avertissements && result.avertissements.length > 0) {
      let warningHtml = `
        <div class="alert alert-warning alert-dismissible fade show">
          <i class="bi bi-exclamation-circle me-2"></i>
          <strong>Avertissements</strong>
          <ul class="mb-0 mt-2">
      `;

      for (const warn of result.avertissements) {
        warningHtml += `<li>${warn}</li>`;
      }

      warningHtml += `
          </ul>
          <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
      `;

      this.messageContainer.innerHTML += warningHtml;
    }
  }

  /**
   * Affiche une erreur simple
   */
  afficherErreur(message) {
    this.messageContainer.innerHTML = `
      <div class="alert alert-danger alert-dismissible fade show">
        <i class="bi bi-bug me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
      </div>
    `;
  }

  /**
   * Attache les validateurs à l'événement onsubmit du formulaire
   */
  attacherValidateur(allowSubmit = false) {
    this.form.addEventListener("submit", async (e) => {
      if (!allowSubmit) {
        e.preventDefault();
      }
      const isValid = await this.valider();
      if (!isValid && !allowSubmit) {
        return false;
      }
    });
  }

  /**
   * Valide au blur sur les champs importants
   */
  attacherValidationBlur(nomsChampsClés = []) {
    for (const nomChamp of nomsChampsClés) {
      const field = this.form.querySelector(`[name="${nomChamp}"]`);
      if (field) {
        field.addEventListener("blur", () => this.valider());
      }
    }
  }
}

/**
 * Usage dans les templates Jinja:
 * 
 * <form id="formParcelle" method="POST" novalidate>
 *   <!-- champs du formulaire -->
 *   <div class="validation-messages"></div>
 *   <button type="button" id="btnValider">Valider</button>
 *   <button type="submit">Enregistrer</button>
 * </form>
 * 
 * <script src="{{ url_for('static', filename='js/form-validation.js') }}"></script>
 * <script>
 *   const validator = new FormValidator(document.getElementById("formParcelle"));
 *   document.getElementById("btnValider").addEventListener("click", async () => {
 *     const isValid = await validator.valider();
 *     if (isValid) {
 *       document.getElementById("formParcelle").submit();
 *     }
 *   });
 * </script>
 */
