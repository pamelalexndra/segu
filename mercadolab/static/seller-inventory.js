(() => {
  "use strict";
  const inventory = document.querySelector("[data-inventory]");
  if (!inventory) return;
  inventory.querySelectorAll("[data-action-menu]").forEach((menu) => {
    menu.hidden = true;
  });
  const dialog = inventory.querySelector("[data-delete-dialog]");
  if (dialog && typeof dialog.showModal === "function") {
    const form = dialog.querySelector("[data-delete-form]");
    let trigger;
    inventory.querySelectorAll("[data-delete-open]").forEach((button) => {
      const row = button.closest("[data-inventory-row]");
      const fallback = row.querySelector("[data-delete-fallback]");
      button.hidden = false;
      fallback.hidden = true;
      button.addEventListener("click", () => {
        trigger = button;
        form.action = fallback.querySelector("form").action;
        dialog.querySelector("[data-delete-name]").textContent =
          row.querySelector("[data-product-name]").textContent;
        dialog.showModal();
        document.documentElement.classList.add("inventory-dialog-open");
      });
    });
    dialog
      .querySelector("[data-delete-cancel]")
      .addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => {
      document.documentElement.classList.remove("inventory-dialog-open");
      if (trigger) trigger.focus();
    });
  }
  const controls = inventory.querySelector("[data-inventory-controls]");
  if (!controls) return;
  const search = inventory.querySelector("#inventory-search");
  const status = inventory.querySelector("#inventory-status");
  const normalize = (value) =>
    value
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLocaleLowerCase("es")
      .trim();
  const products = Array.from(
    inventory.querySelectorAll("[data-inventory-row]"),
    (row) => ({
      row,
      name: normalize(row.querySelector("[data-product-name]").textContent),
      availability: row.dataset.availability,
    }),
  );
  const count = inventory.querySelector("[data-inventory-count]");
  const empty = inventory.querySelector("[data-inventory-no-results]");
  function filter() {
    const term = normalize(search.value);
    let visible = 0;
    products.forEach(({ row, name, availability }) => {
      row.hidden = !(
        name.includes(term) &&
        (status.value === "all" || status.value === availability)
      );
      if (!row.hidden) visible += 1;
      if (row.hidden)
        row.querySelectorAll("details[open]").forEach((details) => {
          details.open = false;
        });
    });
    count.textContent = `${visible} de ${products.length} productos`;
    empty.hidden = visible !== 0;
  }
  search.addEventListener("input", filter);
  status.addEventListener("change", filter);
  inventory
    .querySelector("[data-inventory-reset]")
    .addEventListener("click", () => {
      search.value = "";
      status.value = "all";
      filter();
      search.focus();
    });
  controls.hidden = false;
  filter();
})();
