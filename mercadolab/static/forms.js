(() => {
  "use strict";

  document
    .querySelector("[data-print-invoice]")
    ?.addEventListener("click", () => window.print());
  document.querySelectorAll("[data-confirm-delete]").forEach((button) => {
    button.addEventListener("click", (event) => {
      if (!window.confirm("¿Confirmas que deseas eliminar este registro?"))
        event.preventDefault();
    });
  });

  document.querySelectorAll(".password-field").forEach((field) => {
    const input = field.querySelector(
      'input[type="password"], input[type="text"]',
    );
    const toggle = field.querySelector(".password-toggle");
    if (!input || !toggle) return;
    const eye =
      '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>';
    const eyeOff =
      '<path d="M3 3l18 18M10.6 10.6a2 2 0 002.8 2.8M9.9 5.2A10.8 10.8 0 0112 5c6.4 0 10 7 10 7a13 13 0 01-3.1 3.8M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10.5 10.5 0 004-.8"/>';
    toggle.addEventListener("click", () => {
      const visible = input.type === "password";
      input.type = visible ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(visible));
      toggle.setAttribute(
        "aria-label",
        visible ? "Ocultar contraseña" : "Mostrar contraseña",
      );
      toggle.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${visible ? eyeOff : eye}</svg>`;
      input.focus();
    });
  });

  const userForm = document.querySelector("[data-user-form]");
  if (userForm) {
    const password = userForm.querySelector("[data-strength-password]");
    const confirmation = userForm.querySelector("[data-confirm-password]");
    const save = userForm.querySelector("[data-user-save]");
    const strength = userForm.querySelector("[data-strength]");
    const match = userForm.querySelector("[data-password-match]");
    const editing = !confirmation;
    const rules = {
      upper: (v) => /[A-Z]/.test(v),
      lower: (v) => /[a-z]/.test(v),
      number: (v) => /[0-9]/.test(v),
      symbol: (v) => /[^A-Za-z0-9]/.test(v),
      length: (v) => v.length >= 12,
    };
    const update = () => {
      const value = password?.value || "";
      let strong = true;
      let score = 0;
      if (strength) {
        strength.hidden = value.length === 0;
        Object.entries(rules).forEach(([name, test]) => {
          const passed = test(value);
          const item = strength.querySelector(`[data-rule="${name}"]`);
          item.classList.toggle("is-valid", passed);
          item.classList.toggle("is-invalid", value.length > 0 && !passed);
          if (passed) score += 1;
          else strong = false;
        });
        const progress = strength.querySelector("[data-strength-progress]");
        const label = strength.querySelector("[data-strength-label]");
        progress.style.width = `${score * 20}%`;
        progress.classList.remove(
          "strength-weak",
          "strength-medium",
          "strength-strong",
        );
        label.classList.remove(
          "strength-label-weak",
          "strength-label-medium",
          "strength-label-strong",
        );
        if (!value) label.textContent = "";
        else if (score <= 2) {
          progress.classList.add("strength-weak");
          label.classList.add("strength-label-weak");
          label.textContent = "Débil";
        } else if (score <= 3) {
          progress.classList.add("strength-medium");
          label.classList.add("strength-label-medium");
          label.textContent = "Media";
        } else {
          progress.classList.add("strength-strong");
          label.classList.add("strength-label-strong");
          label.textContent = "Fuerte";
        }
      }
      const same =
        editing ||
        (confirmation.value.length > 0 && value === confirmation.value);
      if (match) {
        match.textContent =
          same && !editing
            ? "✓ Las contraseñas coinciden."
            : confirmation.value.length
              ? "✕ Las contraseñas no coinciden."
              : "Las contraseñas deben coincidir.";
        match.classList.toggle("is-valid", same && !editing);
        match.classList.toggle(
          "is-invalid",
          !same && confirmation.value.length > 0,
        );
      }
      const requiredFilled = Array.from(
        userForm.querySelectorAll("[required]"),
      ).every((el) => el.value.trim() !== "" && el.checkValidity());
      save.disabled = !(requiredFilled && (editing || (strong && same)));
    };
    userForm.addEventListener("input", update);
    userForm.addEventListener("change", update);
    update();
  }

  /* Los menús se mueven temporalmente al body para evitar que tablas con
  overflow:auto/hidden los recorten. Se reposicionan respecto al botón.*/
  let openedMenu = null;
  const closeMenu = () => {
    if (!openedMenu) return;
    const { menu, marker, trigger } = openedMenu;
    if (marker.parentNode) marker.parentNode.insertBefore(menu, marker);
    marker.remove();
    menu.hidden = true;
    menu.classList.remove("is-portal-menu");
    trigger.setAttribute("aria-expanded", "false");
    openedMenu = null;
  };
  const placeMenu = () => {
    if (!openedMenu) return;
    const { menu, trigger } = openedMenu;
    const rect = trigger.getBoundingClientRect();
    const menuRect = menu.getBoundingClientRect();
    const gap = 5;
    const below = window.innerHeight - rect.bottom;
    const top =
      below >= menuRect.height + gap || rect.top < menuRect.height + gap
        ? rect.bottom + gap
        : rect.top - menuRect.height - gap;
    const left = Math.max(
      8,
      Math.min(
        rect.right - menuRect.width,
        window.innerWidth - menuRect.width - 8,
      ),
    );
    menu.style.top = `${Math.max(8, top)}px`;
    menu.style.left = `${left}px`;
  };
  document.querySelectorAll("[data-action-menu-trigger]").forEach((trigger) => {
    trigger.setAttribute("aria-expanded", "false");
    trigger.addEventListener("click", (event) => {
      event.stopPropagation();
      if (openedMenu?.trigger === trigger) {
        closeMenu();
        return;
      }
      closeMenu();
      const holder = trigger.closest("[data-action-menu-holder]");
      const menu = holder?.querySelector("[data-action-menu]");
      if (!menu) return;
      const marker = document.createComment("action-menu-position");
      menu.parentNode.insertBefore(marker, menu);
      document.body.appendChild(menu);
      menu.hidden = false;
      menu.classList.add("is-portal-menu");
      openedMenu = { menu, marker, trigger };
      trigger.setAttribute("aria-expanded", "true");
      placeMenu();
    });
  });
  document.addEventListener("click", (event) => {
    if (
      openedMenu &&
      !openedMenu.menu.contains(event.target) &&
      event.target !== openedMenu.trigger
    )
      closeMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && openedMenu) {
      const trigger = openedMenu.trigger;
      closeMenu();
      trigger.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (
      openedMenu &&
      openedMenu.menu.contains(event.target) &&
      event.target.closest("a, button, form")
    )
      closeMenu();
  });
  window.addEventListener("resize", placeMenu);
  window.addEventListener("scroll", closeMenu, true);
})();
