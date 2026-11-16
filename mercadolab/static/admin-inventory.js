(() => {
    'use strict';
    const root = document.querySelector('[data-admin-inventory]');
    if (!root) return;

    const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es').trim();

    // --- FILTRADO DE PRODUCTOS ---
    const prodSearch = root.querySelector('#admin-product-search');
    const prodStatus = root.querySelector('#admin-product-status');
    const prodCount = root.querySelector('[data-product-count]');
    const prodEmpty = root.querySelector('[data-product-no-results]');
    const prodRows = Array.from(root.querySelectorAll('[data-product-row]'), (row) => ({
        row,
        name: normalize(row.querySelector('[data-product-name]').textContent),
        seller: normalize(row.querySelector('[data-product-seller]') ? row.querySelector('[data-product-seller]').textContent : ''),
        availability: row.dataset.availability
    }));

    function filterProducts() {
        const term = normalize(prodSearch.value);
        let visible = 0;
        prodRows.forEach(({ row, name, seller, availability }) => {
            const matchesSearch = name.includes(term) || seller.includes(term);
            const matchesStatus = prodStatus.value === 'all' || availability === prodStatus.value;
            row.hidden = !(matchesSearch && matchesStatus);
            if (!row.hidden) visible++;
            if (row.hidden) row.querySelectorAll('details[open]').forEach(d => d.open = false);
        });
        if (prodCount) prodCount.textContent = `${visible} de ${prodRows.length} productos`;
        if (prodEmpty) prodEmpty.hidden = visible !== 0;
    }

    if (prodSearch && prodStatus) {
        prodSearch.addEventListener('input', filterProducts);
        prodStatus.addEventListener('change', filterProducts);
        const prodReset = root.querySelector('[data-product-reset]');
        if (prodReset) {
            prodReset.addEventListener('click', () => {
                prodSearch.value = '';
                prodStatus.value = 'all';
                filterProducts();
                prodSearch.focus();
            });
        }
        filterProducts();
    }

    // --- FILTRADO DE USUARIOS ---
    const userSearch = root.querySelector('#admin-user-search');
    const userRole = root.querySelector('#admin-user-role');
    const userStatus = root.querySelector('#admin-user-role') ? root.querySelector('#admin-user-status') : null;
    const userCount = root.querySelector('[data-user-count]');
    const userEmpty = root.querySelector('[data-user-no-results]');
    const userRows = Array.from(root.querySelectorAll('[data-user-row]'), (row) => ({
        row,
        name: normalize(row.querySelector('[data-user-name]').textContent),
        email: normalize(row.querySelector('[data-user-email]').textContent),
        role: row.dataset.role,
        status: row.dataset.status
    }));

    function filterUsers() {
        const term = normalize(userSearch.value);
        let visible = 0;
        userRows.forEach(({ row, name, email, role, status }) => {
            const matchesSearch = name.includes(term) || email.includes(term);
            const matchesRole = userRole.value === 'all' || role === userRole.value;
            const matchesStatus = userStatus.value === 'all' || status === userStatus.value;
            row.hidden = !(matchesSearch && matchesRole && matchesStatus);
            if (!row.hidden) visible++;
            if (row.hidden) row.querySelectorAll('details[open]').forEach(d => d.open = false);
        });
        if (userCount) userCount.textContent = `${visible} de ${userRows.length} usuarios`;
        if (userEmpty) userEmpty.hidden = visible !== 0;
    }

    if (userSearch && userRole && userStatus) {
        userSearch.addEventListener('input', filterUsers);
        userRole.addEventListener('change', filterUsers);
        userStatus.addEventListener('change', filterUsers);
        const userReset = root.querySelector('[data-user-reset]');
        if (userReset) {
            userReset.addEventListener('click', () => {
                userSearch.value = '';
                userRole.value = 'all';
                userStatus.value = 'all';
                filterUsers();
                userSearch.focus();
            });
        }
        filterUsers();
    }
})();