document.addEventListener('DOMContentLoaded', () => {
    function getCSRFToken() {
        const cookieValue = document.cookie
            .split('; ')
            .find(row => row.startsWith('csrftoken='))
            ?.split('=')[1];
        return cookieValue || '';
    }

    // Avatar / Profile Picture Upload Preview
    const avatarInput = document.getElementById('avatarInput');
    const avatarPreview = document.getElementById('avatarPreview');

    if (avatarInput && avatarPreview) {
        avatarInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (event) => {
                    avatarPreview.src = event.target.result;
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // Address Deletion AJAX Handler
    document.body.addEventListener('click', async (e) => {
        const deleteBtn = e.target.closest('.js-delete-address');
        if (!deleteBtn) return;

        e.preventDefault();

        if (!confirm('Are you sure you want to delete this address?')) return;

        const addressId = deleteBtn.dataset.addressId;

        try {
            const response = await fetch(`/delete-address/${addressId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCSRFToken(),
                },
            });

            const data = await response.json();

            if (data.success) {
                const addressCard = document.querySelector(`#address-card-${addressId}`);
                if (addressCard) {
                    addressCard.remove();
                } else {
                    window.location.reload();
                }
            } else {
                alert(data.message || 'Could not delete address.');
            }
        } catch (err) {
            console.error('Delete Address Error:', err);
        }
    });
});