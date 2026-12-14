
// CareNova Dashboard Interactions

document.addEventListener("DOMContentLoaded", function () {

    // Patient search
    const searchInput = document.querySelector(".search-box input");

    if (searchInput) {
        searchInput.addEventListener("input", function () {
            const searchText = this.value.toLowerCase();

            // Filter patient updates
            document.querySelectorAll(".update-row").forEach(row => {
                row.style.display = row.innerText
                    .toLowerCase()
                    .includes(searchText) ? "flex" : "none";
            });

            // Filter bed cards
            document.querySelectorAll(".bed").forEach(bed => {
                bed.style.display = bed.innerText
                    .toLowerCase()
                    .includes(searchText) ? "flex" : "none";
            });
        });
    }

    // Welcome message
    console.log("CareNova Dashboard Loaded Successfully 💜");

});
