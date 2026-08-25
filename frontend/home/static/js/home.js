const placeholders = [
    "🍕 Pizza",
    "🍔 Burger",
    "🥘 Paneer Butter Masala",
    "🍜 Chinese",
    "🍰 Chocolate Cake",
    "🥤 Thick Shake",
    "🍟 French Fries",
    "🌮 Tacos"
];

let i = 0;

setInterval(() => {

    const input = document.getElementById("searchInput");

    if (input) {

        input.placeholder = "Search for " + placeholders[i];

        i = (i + 1) % placeholders.length;

    }

}, 1800);


// ===============================
// Hero Search Validation
// ===============================

const heroSearch = document.querySelector(".hero-search");

if (heroSearch) {

    heroSearch.addEventListener("submit", function (e) {

        const qInput = document.querySelector("[name='q']");
        const categoryInput = document.querySelector("[name='category']");

        const q = qInput ? qInput.value.trim() : "";
        const category = categoryInput ? categoryInput.value : "";

        if (q === "" && category === "") {

            e.preventDefault();

            alert("Please enter a food name or select a category.");

        }

    });

}