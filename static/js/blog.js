// "Load more articles" on the blog page, and "Copy link" on an article.

// Show six articles first, then six more each time the button is pressed.
const postGrid = document.querySelector("[data-post-grid]");
const loadMoreButton = document.querySelector("[data-load-more]");

if (postGrid && loadMoreButton) {
  const cards = postGrid.querySelectorAll("[data-post]");
  let shown = 6;

  function showPosts() {
    cards.forEach(function (card, index) {
      card.hidden = index >= shown;
    });
    loadMoreButton.hidden = cards.length <= shown;
  }

  loadMoreButton.addEventListener("click", function () {
    shown += 6;
    showPosts();
  });
  showPosts();
}

// Copy the article's address so it can be pasted anywhere.
const copyButton = document.querySelector("[data-copy-link]");
const copiedNote = document.querySelector("[data-copied]");

if (copyButton) {
  copyButton.addEventListener("click", function () {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(window.location.href);
    }
    copiedNote.hidden = false;
    setTimeout(function () { copiedNote.hidden = true; }, 2500);
  });
}
