// The moving parts of the home page: the two sliders, the destinations row
// and the offers tabs. Without this file the page still shows the first
// slide and every destination and offer.

const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- Sliders (the big photo at the top, and the offers banner) ----------
document.querySelectorAll("[data-slider]").forEach(function (slider) {
  const slides = slider.querySelectorAll("[data-slide]");
  const texts = slider.querySelectorAll("[data-slide-text]");
  const dots = slider.querySelectorAll("[data-dot]");
  const delay = Number(slider.dataset.autoplay) || 0;
  let current = 0;
  let timer = null;

  function show(number) {
    current = (number + slides.length) % slides.length;
    [slides, texts].forEach(function (group) {
      group.forEach(function (item, index) {
        item.classList.toggle("is-active", index === current);
        item.setAttribute("aria-hidden", index === current ? "false" : "true");
      });
    });
    dots.forEach(function (dot, index) {
      if (index === current) {
        dot.setAttribute("aria-current", "true");
      } else {
        dot.removeAttribute("aria-current");
      }
    });
  }

  // Move on by itself, unless the visitor asked their device for less motion.
  function start() {
    stop();
    if (delay && !reduceMotion) {
      timer = setInterval(function () { show(current + 1); }, delay);
    }
  }
  function stop() {
    clearInterval(timer);
    timer = null;
  }

  dots.forEach(function (dot, index) {
    dot.addEventListener("click", function () { show(index); start(); });
  });
  const previous = slider.querySelector("[data-prev]");
  const next = slider.querySelector("[data-next]");
  if (previous) previous.addEventListener("click", function () { show(current - 1); start(); });
  if (next) next.addEventListener("click", function () { show(current + 1); start(); });

  // Pause while the visitor is pointing at it or using its buttons.
  slider.addEventListener("mouseenter", stop);
  slider.addEventListener("mouseleave", start);
  slider.addEventListener("focusin", stop);
  slider.addEventListener("focusout", start);

  show(0);
  start();
});

// ---------- Destinations row: the arrow buttons scroll it ----------
document.querySelectorAll("[data-scroll]").forEach(function (button) {
  button.addEventListener("click", function () {
    const row = document.getElementById(button.dataset.scroll);
    const distance = row.clientWidth * 0.8 * Number(button.dataset.step);
    row.scrollBy({ left: distance, behavior: reduceMotion ? "auto" : "smooth" });
  });
});

// ---------- Offers: tabs, and four offers at a time ----------
const offersSection = document.querySelector("[data-offers]");

if (offersSection) {
  const cards = Array.from(offersSection.querySelectorAll("[data-offer]"));
  const tabs = offersSection.querySelectorAll("[data-offer-tab]");
  const pageButtons = offersSection.querySelectorAll("[data-offer-page]");
  const PER_PAGE = 4;
  let chosen = "all";
  let page = 0;

  function showOffers() {
    const matching = cards.filter(function (card) {
      return chosen === "all" || card.dataset.offer === chosen;
    });
    const pages = Math.max(1, Math.ceil(matching.length / PER_PAGE));
    page = (page + pages) % pages;

    cards.forEach(function (card) { card.hidden = true; });
    matching.slice(page * PER_PAGE, page * PER_PAGE + PER_PAGE).forEach(function (card) {
      card.hidden = false;
    });
    pageButtons.forEach(function (button) { button.disabled = pages === 1; });
  }

  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      chosen = tab.dataset.offerTab;
      page = 0;
      tabs.forEach(function (other) {
        other.setAttribute("aria-pressed", other === tab ? "true" : "false");
      });
      showOffers();
    });
  });

  pageButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      page += Number(button.dataset.offerPage);
      showOffers();
    });
  });

  showOffers();
}
