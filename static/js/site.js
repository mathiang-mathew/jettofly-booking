// Opens and closes the menu on phones.
const menuButton = document.querySelector("[data-menu-toggle]");
const mainNav = document.getElementById("main-nav");

if (menuButton && mainNav) {
  menuButton.addEventListener("click", function () {
    const isOpen = mainNav.classList.toggle("is-open");
    menuButton.setAttribute("aria-expanded", isOpen ? "true" : "false");
  });
}
