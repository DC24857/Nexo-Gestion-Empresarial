document.addEventListener("DOMContentLoaded", () => {
  const menuToggle = document.querySelector("#menu-toggle");
  const primaryMenu = document.querySelector("#primary-menu");

  if (menuToggle && primaryMenu) {
    menuToggle.addEventListener("click", () => {
      const isExpanded = menuToggle.getAttribute("aria-expanded") === "true";
      menuToggle.setAttribute("aria-expanded", String(!isExpanded));
      menuToggle.setAttribute("aria-label", isExpanded ? "Abrir menú" : "Cerrar menú");
      primaryMenu.classList.toggle("hidden", isExpanded);
    });

    primaryMenu.querySelectorAll(".menu-link").forEach((link) => {
      link.addEventListener("click", () => {
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.setAttribute("aria-label", "Abrir menú");
        primaryMenu.classList.add("hidden");
      });
    });
  }

  const packageDetails = {
    emprendedor: {
      title: "Paquete Inicio",
      description: "Ideal para formalizar tu negocio y llevar tus obligaciones iniciales en orden.",
      items: [
        "Orientación para constitución",
        "Alta y obligaciones fiscales",
        "Asesoría contable inicial",
      ],
    },
    pyme: {
      title: "Paquete Crecimiento",
      description: "Acompañamiento para una operación en marcha que busca crecer con control.",
      items: [
        "Contabilidad y declaraciones periódicas",
        "Gestión de nómina y seguridad social",
        "Revisión de cumplimiento y asesoría",
      ],
    },
    corporativo: {
      title: "Paquete Integral",
      description: "Coordinación especializada para operaciones consolidadas y necesidades diversas.",
      items: [
        "Gestión contable, fiscal y laboral",
        "Auditoría preventiva y cumplimiento",
        "Acompañamiento y reportes periódicos",
      ],
    },
  };
  const packageTitle = document.querySelector("#package-title");
  const packageDescription = document.querySelector("#package-description");
  const packageIncludes = document.querySelector("#package-includes");

  document.querySelectorAll('input[name="company-size"]').forEach((radio) => {
    radio.addEventListener("change", (event) => {
      const selectedPackage = packageDetails[event.target.value];
      if (!selectedPackage || !packageTitle || !packageDescription || !packageIncludes) {
        return;
      }
      packageTitle.textContent = selectedPackage.title;
      packageDescription.textContent = selectedPackage.description;
      packageIncludes.replaceChildren(
        ...selectedPackage.items.map((item) => {
          const entry = document.createElement("li");
          entry.className = "flex gap-2";
          const check = document.createElement("span");
          check.className = "font-bold text-emerald-600";
          check.textContent = "✓";
          check.setAttribute("aria-hidden", "true");
          entry.append(check, document.createTextNode(item));
          return entry;
        }),
      );
    });
  });

  document.querySelectorAll(".faq-trigger").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const answer = document.getElementById(trigger.getAttribute("aria-controls"));
      if (!answer) {
        return;
      }
      const isExpanded = trigger.getAttribute("aria-expanded") === "true";
      trigger.setAttribute("aria-expanded", String(!isExpanded));
      answer.hidden = isExpanded;
      const icon = trigger.querySelector(".faq-icon");
      if (icon) {
        icon.textContent = isExpanded ? "+" : "−";
      }
    });
  });

  const contactForm = document.querySelector("#contact-form");
  if (contactForm) {
    contactForm.querySelectorAll(".form-field").forEach((field) => {
      const errorMessage = field.parentElement.querySelector(".field-error");
      if (!errorMessage) {
        return;
      }
      const updateError = () => {
        field.setCustomValidity("");
        if (!field.checkValidity()) {
          field.setCustomValidity(
            field.validity.typeMismatch
              ? "Ingresa un correo electrónico válido."
              : field.validity.valueMissing
                ? "Este campo es obligatorio."
                : "Revisa el formato o la longitud de este campo.",
          );
        }
        errorMessage.textContent = field.validity.valid ? "" : field.validationMessage;
      };
      field.addEventListener("input", updateError);
      field.addEventListener("change", updateError);
    });
  }

  const currentYear = document.querySelector("#current-year");
  if (currentYear) {
    currentYear.textContent = String(new Date().getFullYear());
  }
});
