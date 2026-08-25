document.addEventListener('DOMContentLoaded', () => {
    // Helper function to extract Django CSRF Token from cookies
    function getCSRFToken() {
        const cookieValue = document.cookie
            .split('; ')
            .find(row => row.startsWith('csrftoken='))
            ?.split('=')[1];
        return cookieValue || '';
    }

    // 1. Add To Cart / Update Cart Controls on Menu & Search Pages
    document.body.addEventListener('click', async (e) => {
        const btn = e.target.closest('.js-add-to-cart');
        if (!btn) return;

        e.preventDefault();

        const menuId = btn.dataset.menuId;
        const restaurantId = btn.dataset.restaurantId;
        const change = btn.dataset.change || 1;

        const formData = new FormData();
        formData.append('menu_id', menuId);
        formData.append('restaurant_id', restaurantId);
        formData.append('change', change);

        try {
            const response = await fetch('/add-cart/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCSRFToken(),
                },
                body: formData,
            });

            const data = await response.json();

            // Redirect unauthenticated user to login while saving pending cart
            if (data.login_required) {
                window.location.href = data.login_url;
                return;
            }

            if (data.success) {
                // Update quantity count on page UI dynamically
                const qtyElement = document.querySelector(`#qty-counter-${menuId}`);
                if (qtyElement) {
                    qtyElement.textContent = data.quantity;
                }
            } else {
                alert(data.message || 'Error updating cart item.');
            }
        } catch (err) {
            console.error('Cart update error:', err);
        }
    });

    // 2. AJAX Controls inside Cart Page (Increase / Decrease / Delete)
    document.body.addEventListener('click', async (e) => {
        const actionBtn = e.target.closest('.js-cart-action');
        if (!actionBtn) return;

        e.preventDefault();

        const cartId = actionBtn.dataset.cartId;
        const action = actionBtn.dataset.action; // "increase", "decrease", or "remove"
        const currentQty = parseInt(actionBtn.dataset.quantity || '1', 10);

        let endpoint = `/ajax/cart/${action}/${cartId}/`;
        const formData = new FormData();
        if (action !== 'remove') {
            formData.append('quantity', currentQty);
        }

        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCSRFToken(),
                },
                body: formData,
            });

            const data = await response.json();

            if (data.success) {
                if (data.deleted || action === 'remove') {
                    const row = document.querySelector(`#cart-item-row-${cartId}`);
                    if (row) row.remove();
                    window.location.reload(); 
                } else {
                    const qtyDisplay = document.querySelector(`#cart-qty-${cartId}`);
                    if (qtyDisplay) qtyDisplay.textContent = data.quantity;
                    window.location.reload(); 
                }
            } else {
                alert('Could not update cart quantity.');
            }
        } catch (err) {
            console.error('AJAX Cart Action Error:', err);
        }
    });
});