// Small helpers for the search form on the home page.
// The form still works if this file does not load.
const form = document.querySelector("[data-search-form]");

if (form) {
  const fromInput = document.getElementById("from");
  const toInput = document.getElementById("to");
  const departInput = document.getElementById("depart");
  const returnInput = document.getElementById("return");
  const returnField = form.querySelector("[data-return-field]");
  const travellers = form.querySelector("[data-travellers]");
  const travellersText = form.querySelector("[data-travellers-text]");

  // Swap "From" and "To".
  form.querySelector("[data-swap]").addEventListener("click", function () {
    const from = fromInput.value;
    fromInput.value = toInput.value;
    toInput.value = from;
  });

  // Hide the return date for one-way trips.
  function showReturnDate() {
    const oneWay = form.querySelector('input[name="trip"]:checked').value === "one_way";
    returnField.hidden = oneWay;
    returnInput.disabled = oneWay;
  }
  form.querySelectorAll('input[name="trip"]').forEach(function (radio) {
    radio.addEventListener("change", showReturnDate);
  });
  showReturnDate();

  // No dates in the past, and no return before departure.
  const today = new Date().toISOString().slice(0, 10);
  departInput.min = today;
  function setReturnMinimum() {
    returnInput.min = departInput.value || today;
    if (returnInput.value && returnInput.value < returnInput.min) {
      returnInput.value = returnInput.min;
    }
  }
  departInput.addEventListener("change", setReturnMinimum);
  setReturnMinimum();

  // Keep the "Travellers" box text up to date, e.g. "2 Adults, 1 Child".
  function plural(count, one, many) {
    return count + " " + (count === 1 ? one : many);
  }
  function updateTravellers() {
    const adults = Number(form.elements.adults.value);
    const children = Number(form.elements.children.value);
    const infants = Number(form.elements.infants.value);
    const parts = [plural(adults, "Adult", "Adults")];
    if (children) parts.push(plural(children, "Child", "Children"));
    if (infants) parts.push(plural(infants, "Infant", "Infants"));
    travellersText.textContent = parts.join(", ");
  }
  travellers.addEventListener("change", updateTravellers);

  // Close the travellers box when clicking somewhere else.
  document.addEventListener("click", function (event) {
    if (travellers.open && !travellers.contains(event.target)) {
      travellers.open = false;
    }
  });
}
