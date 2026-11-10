(() => {
  'use strict';
  const form = document.getElementById('catalog-filter-form');
  if (!form) return;
  const sidebar = form.closest('.catalog-filter-sidebar');
  const filterToggle = sidebar.querySelector('.catalog-filter-toggle');
  const mobileFilters = window.matchMedia('(max-width: 600px)');
  const setFilterState = (expanded) => {
    filterToggle.setAttribute('aria-expanded', String(expanded));
    filterToggle.setAttribute('aria-label', expanded ? 'Ocultar filtros' : 'Mostrar filtros');
    sidebar.classList.toggle('is-collapsed', !expanded);
  };
  const syncFilterState = () => setFilterState(!mobileFilters.matches);
  filterToggle.addEventListener('click', () => setFilterState(filterToggle.getAttribute('aria-expanded') !== 'true'));
  mobileFilters.addEventListener('change', syncFilterState);
  syncFilterState();
  const minimum = document.getElementById('filter-min-price');
  const maximum = document.getElementById('filter-max-price');
  const priceLimit = 9999;
  const params = new URLSearchParams(window.location.search);
  const readPrice = (name) => {
    const raw = params.get(name);
    if (!raw || !/^\d+(\.\d{1,2})?$/.test(raw)) return '';
    return Number.isFinite(Number(raw)) ? String(Math.min(Number(raw), priceLimit)) : '';
  };
  minimum.value = readPrice('min_price');
  maximum.value = readPrice('max_price');
  if (minimum.value && maximum.value && Number(minimum.value) > Number(maximum.value)) {
    minimum.value = '';
    maximum.value = '';
  }
  const availability = ['available', 'sold-out'].includes(params.get('availability')) ? params.get('availability') : '';
  form.querySelectorAll('[name="availability"]').forEach((input) => { input.checked = input.value === availability; });
  const cards = [...document.querySelectorAll('#catalog .catalog-product')];
  let visible = 0;
  cards.forEach((card) => {
    const price = Number(card.dataset.price);
    const stock = Number(card.dataset.stock);
    card.hidden = (minimum.value !== '' && price < Number(minimum.value)) ||
      (maximum.value !== '' && price > Number(maximum.value)) ||
      (availability === 'available' && stock === 0) ||
      (availability === 'sold-out' && stock > 0);
    if (!card.hidden) visible += 1;
  });
  const status = document.getElementById('catalog-result-count');
  status.textContent = `${visible} ${visible === 1 ? 'producto' : 'productos'}`;
  status.hidden = false;
  document.getElementById('catalog-filter-empty').hidden = visible > 0 || cards.length === 0;
  // Keep applied filters when submitting a new name search.
  const search = document.querySelector('.header-search');
  [['category', params.get('category') || ''], ['min_price', minimum.value], ['max_price', maximum.value], ['availability', availability]].forEach(([name, value]) => {
    if (!search || !value) return;
    const input = document.createElement('input');
    input.type = 'hidden'; input.name = name; input.value = value;
    search.append(input);
  });
  const validatePrices = () => {
    maximum.setCustomValidity(minimum.value !== '' && maximum.value !== '' && Number(minimum.value) > Number(maximum.value) ? 'El máximo debe ser mayor o igual al mínimo.' : '');
  };
  minimum.addEventListener('input', validatePrices);
  maximum.addEventListener('input', validatePrices);
  const minRange = document.getElementById('filter-min-range');
  const maxRange = document.getElementById('filter-max-range');
  const prices = cards.map((card) => Number(card.dataset.price)).filter(Number.isFinite);
  const syncRanges = () => {
    minRange.max = String(priceLimit);
    maxRange.max = String(priceLimit);
    minRange.value = minimum.value || '0';
    maxRange.value = maximum.value || String(priceLimit);
  };
  minimum.addEventListener('input', syncRanges);
  maximum.addEventListener('input', syncRanges);
  minRange.addEventListener('input', () => {
    minRange.value = String(Math.min(Number(minRange.value), Number(maxRange.value)));
    minimum.value = Number(minRange.value).toFixed(2);
    validatePrices();
  });
  maxRange.addEventListener('input', () => {
    maxRange.value = String(Math.max(Number(maxRange.value), Number(minRange.value)));
    maximum.value = Number(maxRange.value).toFixed(2);
    validatePrices();
  });
  syncRanges();
  document.getElementById('catalog-price-range').hidden = prices.length === 0;
})();
