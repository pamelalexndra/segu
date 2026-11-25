(() => {
    'use strict';
    const root = document.querySelector('[data-admin-inventory]');
    if (!root) return;
    // PESTAÑAS (TABS)
    const tabList = root.querySelector('[data-admin-tabs]');
    const tabs = Array.from(root.querySelectorAll('[data-tab-target]'));
    const panels = Array.from(root.querySelectorAll('[data-tab-panel]'));

    if (tabList && tabs.length && panels.length) {
        const STORAGE_KEY = 'admin-active-tab';

        function activateTab(target, persist = true) {
            const valid = panels.some((p) => p.dataset.tabPanel === target);
            const active = valid ? target : 'products';

            tabs.forEach((tab) => {
                const isSelected = tab.dataset.tabTarget === active;
                tab.setAttribute('aria-selected', String(isSelected));
            });

            panels.forEach((panel) => {
                panel.hidden = panel.dataset.tabPanel !== active;
            });

            if (persist) {
                try {
                    sessionStorage.setItem(STORAGE_KEY, active);
                } catch (_) { /* ignore */ }
                const hash = active === 'users' ? '#usuarios' : '#productos';
                if (window.location.hash !== hash) {
                    history.replaceState(null, '', hash);
                }
            }
        }

        tabs.forEach((tab) => {
            tab.addEventListener('click', () => activateTab(tab.dataset.tabTarget));
        });

        let initial = 'products';
        if (window.location.hash === '#usuarios') {
            initial = 'users';
        } else if (window.location.hash === '#productos') {
            initial = 'products';
        } else {
            try {
                initial = sessionStorage.getItem(STORAGE_KEY) || 'products';
            } catch (_) { /* ignore */ }
        }

        tabList.hidden = false;
        activateTab(initial, false);
    }

    // MODAL DE ELIMINACIÓN 
    const dialog = root.querySelector('[data-delete-dialog]');
    if (dialog && typeof dialog.showModal === 'function') {
        const form = dialog.querySelector('[data-delete-form]');
        const titleEl = dialog.querySelector('#delete-title');
        const descEl = dialog.querySelector('#delete-description');
        const nameEl = dialog.querySelector('[data-delete-name]');
        const submitBtn = form.querySelector('button[type="submit"]');
        let trigger;

        root.querySelectorAll('[data-delete-open]').forEach((button) => {
            const row = button.closest('[data-product-row], [data-user-row]');
            if (!row) return;
            const fallback = row.querySelector('[data-delete-fallback]');
            if (!fallback) return;

            button.hidden = false;
            fallback.hidden = true;

            button.addEventListener('click', () => {
                trigger = button;
                const isUser = row.hasAttribute('data-user-row');

                form.action = fallback.querySelector('form').action;
                nameEl.textContent = isUser
                    ? row.querySelector('[data-user-name]').textContent
                    : row.querySelector('[data-product-name]').textContent;

                if (titleEl) titleEl.textContent = isUser ? 'Eliminar usuario' : 'Eliminar producto';
                if (descEl) {
                    descEl.textContent = isUser
                        ? 'La cuenta dejará de estar activa en el sistema y sus productos también se desactivarán. Los datos históricos se conservan.'
                        : 'El producto dejará de mostrarse en el catálogo. Las facturas históricas se conservan con sus datos originales.';
                }
                if (submitBtn) submitBtn.textContent = isUser ? 'Eliminar usuario' : 'Eliminar producto';

                dialog.showModal();
            });
        });

        const cancelBtn = dialog.querySelector('[data-delete-cancel]');
        if (cancelBtn) cancelBtn.addEventListener('click', () => dialog.close());

        dialog.addEventListener('click', (event) => {
            const rect = dialog.getBoundingClientRect();
            const isOutside =
                event.clientX < rect.left ||
                event.clientX > rect.right ||
                event.clientY < rect.top ||
                event.clientY > rect.bottom;
            if (isOutside) dialog.close();
        });

        dialog.addEventListener('close', () => {
            if (trigger) trigger.focus();
        });
    }

    const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es').trim();

    // FILTRADO DE PRODUCTOS
    const prodTableWrap = root.querySelector('[data-product-table-wrap]');
    const prodControls = root.querySelector('[data-product-controls]');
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
        if (prodTableWrap) prodTableWrap.hidden = visible === 0;
        if (prodEmpty) prodEmpty.hidden = visible !== 0;
    }

    if (prodControls && prodSearch && prodStatus) {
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
        prodControls.hidden = false;
        filterProducts();
    }

    // FILTRADO DE USUARIOS
    const userTableWrap = root.querySelector('[data-user-table-wrap]');
    const userControls = root.querySelector('[data-user-controls]');
    const userSearch = root.querySelector('#admin-user-search');
    const userRole = root.querySelector('#admin-user-role');
    const userStatus = root.querySelector('#admin-user-status');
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
        if (userTableWrap) userTableWrap.hidden = visible === 0;
        if (userEmpty) userEmpty.hidden = visible !== 0;
    }

    if (userControls && userSearch && userRole && userStatus) {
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
        userControls.hidden = false;
        filterUsers();
    }
})();