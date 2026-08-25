document.addEventListener('DOMContentLoaded', () => {
    function getCSRFToken() {
        const cookieValue = document.cookie
            .split('; ')
            .find(row => row.startsWith('csrftoken='))
            ?.split('=')[1];
        return cookieValue || '';
    }

    // Coupon Code Application
    const applyCouponBtn = document.getElementById('applyCouponBtn');
    const couponInput = document.getElementById('couponInput');
    const couponMessage = document.getElementById('couponMessage');

    if (applyCouponBtn && couponInput) {
        applyCouponBtn.addEventListener('click', async () => {
            const code = couponInput.value.trim();
            if (!code) {
                if (couponMessage) {
                    couponMessage.textContent = 'Please enter a coupon code.';
                    couponMessage.className = 'text-danger small mt-2';
                }
                return;
            }

            const formData = new FormData();
            formData.append('coupon_code', code);

            try {
                const response = await fetch('/apply-coupon/', {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCSRFToken(),
                    },
                    body: formData,
                });

                const data = await response.json();

                if (data.success) {
                    if (couponMessage) {
                        couponMessage.textContent = data.message || 'Coupon applied successfully!';
                        couponMessage.className = 'text-success small mt-2';
                    }
                    setTimeout(() => window.location.reload(), 1000);
                } else {
                    if (couponMessage) {
                        couponMessage.textContent = data.message || 'Invalid coupon code.';
                        couponMessage.className = 'text-danger small mt-2';
                    }
                }
            } catch (err) {
                console.error('Coupon Application Error:', err);
            }
        });
    }

    // Checkout Form Validation
    const checkoutForm = document.getElementById('checkoutForm');
    if (checkoutForm) {
        checkoutForm.addEventListener('submit', (e) => {
            const addressSelected = document.querySelector('input[name="address"]:checked');
            if (!addressSelected) {
                e.preventDefault();
                alert('Please select a delivery address to proceed.');
            }
        });
    }
});