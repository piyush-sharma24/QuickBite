document.addEventListener('DOMContentLoaded', () => {
  const grid = document.getElementById('restaurant-grid');
  if (!grid) return;
  const search = document.getElementById('restaurant-filter-search');
  const sort = document.getElementById('restaurant-sort');
  const count = document.getElementById('restaurant-result-count');
  const empty = document.getElementById('restaurant-empty-filter');
  const storageKey = 'quickbite-favourite-restaurants';
  let activeFilter = 'all';
  const saved = new Set(JSON.parse(localStorage.getItem(storageKey) || '[]'));
  const cards = () => Array.from(grid.querySelectorAll('.restaurant-card-col'));

  function updateFavouriteButtons() {
    document.querySelectorAll('[data-favourite-id]').forEach(button => {
      const isSaved = saved.has(button.dataset.favouriteId);
      button.classList.toggle('is-saved', isSaved);
      button.setAttribute('aria-pressed', String(isSaved));
      button.querySelector('i').className = isSaved ? 'fa-solid fa-heart' : 'fa-regular fa-heart';
    });
  }
  function applyFilters() {
    const term = (search?.value || '').trim().toLowerCase();
    let visible = 0;
    cards().forEach(card => {
      const matchesTerm = !term || `${card.dataset.restaurantName} ${card.dataset.cuisine}`.includes(term);
      const matchesFilter = activeFilter === 'all' ||
        (activeFilter === 'open' && card.dataset.open === 'true') ||
        (activeFilter === 'offer' && card.dataset.offer === 'true') ||
        (activeFilter === 'rating' && Number(card.dataset.rating) >= 4) ||
        (activeFilter === 'favourites' && saved.has(card.dataset.restaurantId));
      const show = matchesTerm && matchesFilter;
      card.classList.toggle('d-none', !show);
      if (show) visible += 1;
    });
    count.textContent = `${visible} restaurant${visible === 1 ? '' : 's'} found`;
    empty.classList.toggle('d-none', visible !== 0);
  }
  function sortCards() {
    const mode = sort.value;
    cards().sort((a, b) => mode === 'rating' ? Number(b.dataset.rating) - Number(a.dataset.rating) : mode === 'name' ? a.dataset.restaurantName.localeCompare(b.dataset.restaurantName) : 0).forEach(card => grid.appendChild(card));
    applyFilters();
  }
  document.querySelectorAll('.filter-pill[data-filter]').forEach(button => button.addEventListener('click', () => { activeFilter = button.dataset.filter; document.querySelectorAll('.filter-pill[data-filter]').forEach(item => item.classList.toggle('active', item === button)); applyFilters(); }));
  document.querySelectorAll('[data-favourite-id]').forEach(button => button.addEventListener('click', () => { const id = button.dataset.favouriteId; saved.has(id) ? saved.delete(id) : saved.add(id); localStorage.setItem(storageKey, JSON.stringify([...saved])); updateFavouriteButtons(); applyFilters(); }));
  search?.addEventListener('input', applyFilters); sort?.addEventListener('change', sortCards);
  document.querySelector('[data-clear-restaurant-filters]')?.addEventListener('click', () => { activeFilter = 'all'; search.value = ''; document.querySelector('.filter-pill[data-filter="all"]')?.click(); });
  updateFavouriteButtons(); applyFilters();
});
