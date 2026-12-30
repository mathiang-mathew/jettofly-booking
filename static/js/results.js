// Filters, sorting and "Show more" on the results page.
// Without this file the page still shows every flight.
const flightList = document.querySelector("[data-flight-list]");

if (flightList) {
  const filtersForm = document.querySelector("[data-filters]");
  const filtersPanel = document.getElementById("filters");
  const filtersButton = document.querySelector("[data-filters-toggle]");
  const countText = document.querySelector("[data-count]");
  const showMoreButton = document.querySelector("[data-show-more]");
  const noMatchNote = document.querySelector("[data-no-match]");
  const sortButtons = document.querySelectorAll("[data-sort]");

  const PAGE_SIZE = 10;
  let cards = Array.from(flightList.querySelectorAll("[data-flight]"));
  let howManyToShow = PAGE_SIZE;

  function ticked(name) {
    const boxes = filtersForm.querySelectorAll('input[name="' + name + '"]:checked');
    return Array.from(boxes).map(function (box) { return box.value; });
  }

  // A card passes a filter group when nothing in that group is ticked,
  // or when its value is one of the ticked ones.
  function passes(card, stops, times, airlines) {
    if (stops.length && !stops.includes(card.dataset.stops)) return false;
    if (times.length && !times.includes(card.dataset.time)) return false;
    if (airlines.length && !airlines.includes(card.dataset.airline)) return false;
    return true;
  }

  function showCards() {
    const stops = ticked("stops");
    const times = ticked("time");
    const airlines = ticked("airline");
    let matching = 0;

    cards.forEach(function (card) {
      if (passes(card, stops, times, airlines)) {
        matching += 1;
        card.hidden = matching > howManyToShow;
      } else {
        card.hidden = true;
      }
    });

    countText.textContent = matching === 1 ? "1 flight" : matching + " flights";
    showMoreButton.hidden = matching <= howManyToShow;
    noMatchNote.hidden = matching > 0;
  }

  function sortCards(key) {
    cards.sort(function (a, b) {
      return Number(a.dataset[key]) - Number(b.dataset[key]) || Number(a.dataset.price) - Number(b.dataset.price);
    });
    cards.forEach(function (card) { flightList.appendChild(card); });
    sortButtons.forEach(function (button) {
      button.setAttribute("aria-pressed", button.dataset.sort === key ? "true" : "false");
    });
    showCards();
  }

  filtersForm.addEventListener("change", function () {
    howManyToShow = PAGE_SIZE;
    showCards();
  });

  // The Reset button clears the boxes; wait a moment so the form has updated.
  filtersForm.addEventListener("reset", function () {
    setTimeout(showCards, 0);
  });

  document.querySelector("[data-clear-filters]").addEventListener("click", function () {
    filtersForm.reset();
  });

  sortButtons.forEach(function (button) {
    button.addEventListener("click", function () { sortCards(button.dataset.sort); });
  });

  showMoreButton.addEventListener("click", function () {
    howManyToShow += PAGE_SIZE;
    showCards();
  });

  // On phones the filters sit behind a button.
  filtersButton.addEventListener("click", function () {
    const isOpen = filtersPanel.classList.toggle("is-open");
    filtersButton.setAttribute("aria-expanded", isOpen ? "true" : "false");
  });

  showCards();
}
