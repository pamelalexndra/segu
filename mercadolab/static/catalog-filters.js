(() => {
  "use strict";
  const form = document.getElementById("catalog-filter-form");
  if (!form) return;
  const sidebar = form.closest(".catalog-filter-sidebar");
  const filterToggle = sidebar.querySelector(".catalog-filter-toggle");
  const mobileFilters = window.matchMedia("(max-width: 600px)");
  const setFilterState = (expanded) => {
    filterToggle.setAttribute("aria-expanded", String(expanded));
    filterToggle.setAttribute(
      "aria-label",
      expanded ? "Ocultar filtros" : "Mostrar filtros",
    );
    sidebar.classList.toggle("is-collapsed", !expanded);
  };
  const syncFilterState = () => setFilterState(!mobileFilters.matches);
  filterToggle.addEventListener("click", () =>
    setFilterState(filterToggle.getAttribute("aria-expanded") !== "true"),
  );
  mobileFilters.addEventListener("change", syncFilterState);
  syncFilterState();
  form.querySelectorAll(".catalog-filter-group-toggle").forEach((toggle) => {
    const content = document.getElementById(
      toggle.getAttribute("aria-controls"),
    );
    toggle.addEventListener("click", () => {
      const expanded = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", String(expanded));
      content.hidden = !expanded;
    });
  });
  const minimum = document.getElementById("filter-min-price");
  const maximum = document.getElementById("filter-max-price");
  const priceLimit = 9999;
  const params = new URLSearchParams(window.location.search);
  const readPrice = (name) => {
    const raw = params.get(name);
    if (!raw || !/^\d+(\.\d{1,2})?$/.test(raw)) return "";
    return Number.isFinite(Number(raw))
      ? String(Math.min(Number(raw), priceLimit))
      : "";
  };
  minimum.value = readPrice("min_price");
  maximum.value = readPrice("max_price");
  if (
    minimum.value &&
    maximum.value &&
    Number(minimum.value) > Number(maximum.value)
  ) {
    minimum.value = "";
    maximum.value = "";
  }
  const availability = ["available", "sold-out"].includes(
    params.get("availability"),
  )
    ? params.get("availability")
    : "";
  form.querySelectorAll('[name="availability"]').forEach((input) => {
    input.checked = input.value === availability;
  });
  const cards = [...document.querySelectorAll("#catalog .catalog-product")];
  const matchingCards = cards.filter((card) => {
    const price = Number(card.dataset.price);
    const stock = Number(card.dataset.stock);
    const filteredOut =
      (minimum.value !== "" && price < Number(minimum.value)) ||
      (maximum.value !== "" && price > Number(maximum.value)) ||
      (availability === "available" && stock === 0) ||
      (availability === "sold-out" && stock > 0);
    card.hidden = filteredOut;
    return !filteredOut;
  });
  const visible = matchingCards.length;
  const status = document.getElementById("catalog-result-count");
  status.hidden = false;
  document.getElementById("catalog-filter-empty").hidden =
    visible > 0 || cards.length === 0;
  const pagination = document.getElementById("catalog-pagination");
  const pageButtons = pagination.querySelector(".catalog-pagination-pages");
  const previous = pagination.querySelector('[data-page-action="previous"]');
  const next = pagination.querySelector('[data-page-action="next"]');
  const pageSize = 6;
  const pageCount = Math.ceil(visible / pageSize);
  const requestedPage = Number.parseInt(params.get("page"), 10);
  let currentPage = Number.isInteger(requestedPage)
    ? Math.min(Math.max(requestedPage, 1), Math.max(pageCount, 1))
    : 1;
  const paginationItems = () => {
    if (pageCount <= 5)
      return Array.from({ length: pageCount }, (_, index) => index + 1);
    const candidates = new Set([
      1,
      pageCount,
      currentPage - 1,
      currentPage,
      currentPage + 1,
    ]);
    const pages = [...candidates]
      .filter((page) => page >= 1 && page <= pageCount)
      .sort((a, b) => a - b);
    const items = [];
    pages.forEach((page, index) => {
      if (index && page - pages[index - 1] > 1) items.push("ellipsis");
      items.push(page);
    });
    return items;
  };
  const renderPage = (page, shouldScroll = false) => {
    currentPage = Math.min(Math.max(page, 1), Math.max(pageCount, 1));
    const start = (currentPage - 1) * pageSize;
    matchingCards.forEach((card, index) => {
      card.hidden = index < start || index >= start + pageSize;
    });
    status.textContent =
      pageCount > 1
        ? `${visible} ${visible === 1 ? "producto" : "productos"}, página ${currentPage} de ${pageCount}`
        : `${visible} ${visible === 1 ? "producto" : "productos"}`;
    previous.disabled = currentPage === 1;
    next.disabled = currentPage === pageCount;
    pageButtons.replaceChildren();
    paginationItems().forEach((item) => {
      if (item === "ellipsis") {
        const ellipsis = document.createElement("span");
        ellipsis.className = "catalog-pagination-ellipsis";
        ellipsis.textContent = "…";
        ellipsis.setAttribute("aria-hidden", "true");
        pageButtons.append(ellipsis);
        return;
      }
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = String(item);
      button.setAttribute("aria-label", `Ir a la página ${item}`);
      if (item === currentPage) {
        button.className = "is-current";
        button.setAttribute("aria-current", "page");
      }
      button.addEventListener("click", () => renderPage(item, true));
      pageButtons.append(button);
    });
    pagination.hidden = pageCount <= 1;
    const nextUrl = new URL(window.location.href);
    if (currentPage > 1) nextUrl.searchParams.set("page", String(currentPage));
    else nextUrl.searchParams.delete("page");
    window.history.replaceState(null, "", nextUrl);
    if (shouldScroll)
      document
        .querySelector(".catalog-results")
        .scrollIntoView({ behavior: "smooth", block: "start" });
  };
  previous.addEventListener("click", () => renderPage(currentPage - 1, true));
  next.addEventListener("click", () => renderPage(currentPage + 1, true));
  renderPage(currentPage);
  // Keep applied filters when submitting a new name search.
  const search = document.querySelector(".header-search");
  [
    ["category", params.get("category") || ""],
    ["min_price", minimum.value],
    ["max_price", maximum.value],
    ["availability", availability],
  ].forEach(([name, value]) => {
    if (!search || !value) return;
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    search.append(input);
  });
  const validatePrices = () => {
    maximum.setCustomValidity(
      minimum.value !== "" &&
        maximum.value !== "" &&
        Number(minimum.value) > Number(maximum.value)
        ? "El máximo debe ser mayor o igual al mínimo."
        : "",
    );
  };
  minimum.addEventListener("input", validatePrices);
  maximum.addEventListener("input", validatePrices);
  const minRange = document.getElementById("filter-min-range");
  const maxRange = document.getElementById("filter-max-range");
  const prices = cards
    .map((card) => Number(card.dataset.price))
    .filter(Number.isFinite);
  const syncRanges = () => {
    minRange.max = String(priceLimit);
    maxRange.max = String(priceLimit);
    minRange.value = minimum.value || "0";
    maxRange.value = maximum.value || String(priceLimit);
  };
  minimum.addEventListener("input", syncRanges);
  maximum.addEventListener("input", syncRanges);
  minRange.addEventListener("input", () => {
    minRange.value = String(
      Math.min(Number(minRange.value), Number(maxRange.value)),
    );
    minimum.value = Number(minRange.value).toFixed(2);
    validatePrices();
  });
  maxRange.addEventListener("input", () => {
    maxRange.value = String(
      Math.max(Number(maxRange.value), Number(minRange.value)),
    );
    maximum.value = Number(maxRange.value).toFixed(2);
    validatePrices();
  });
  syncRanges();
  document.getElementById("catalog-price-range").hidden = prices.length === 0;
})();
