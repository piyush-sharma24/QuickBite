document.addEventListener('DOMContentLoaded', () => {
    const searchForm = document.getElementById('searchForm');
    const searchInput = document.getElementById('searchInput');

    // Save recent search queries locally
    if (searchForm && searchInput) {
        searchForm.addEventListener('submit', () => {
            const query = searchInput.value.trim();
            if (query) {
                let recent = JSON.parse(localStorage.getItem('recentSearches') || '[]');
                if (!recent.includes(query)) {
                    recent.unshift(query);
                    if (recent.length > 5) recent.pop();
                    localStorage.setItem('recentSearches', JSON.stringify(recent));
                }
            }
        });
    }

    // Category / Filter Toggle Buttons
    const filterPills = document.querySelectorAll('.filter-pill');
    filterPills.forEach(pill => {
        pill.addEventListener('click', () => {
            filterPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            
            const selectedCategory = pill.dataset.category;
            const items = document.querySelectorAll('.food-card-item');

            items.forEach(item => {
                if (!selectedCategory || selectedCategory === 'all' || item.dataset.category === selectedCategory) {
                    item.style.display = 'block';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    });
});