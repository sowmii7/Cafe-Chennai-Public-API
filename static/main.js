// Flip cards on tap/click (hover is handled in CSS for mouse users)
(function () {
  const cards = document.querySelectorAll(".flip-card");

  cards.forEach((card) => {
    card.addEventListener("click", (event) => {
      // Let buttons and links on the back work normally
      if (event.target.closest("a, button")) return;
      card.classList.toggle("is-flipped");
    });

    card.addEventListener("keydown", (event) => {
      if (event.target !== card) return;
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        card.classList.toggle("is-flipped");
      }
    });
  });

  // Tapping outside closes any flipped card (useful on phones)
  document.addEventListener("click", (event) => {
    if (event.target.closest(".flip-card")) return;
    cards.forEach((card) => card.classList.remove("is-flipped"));
  });
})();

// Success page: count down, then return to the home page
(function () {
  const { redirect, redirectSeconds } = document.body.dataset;
  if (!redirect) return;

  let seconds = parseInt(redirectSeconds, 10) || 4;
  const label = document.getElementById("countdown");

  const timer = setInterval(() => {
    seconds -= 1;
    if (label) label.textContent = Math.max(seconds, 0);
    if (seconds <= 0) {
      clearInterval(timer);
      window.location.href = redirect;
    }
  }, 1000);
})();

(function () {
  const grid = document.querySelector(".card-grid[data-auto-flip]");
  if (!grid) return;

  const cards = grid.querySelectorAll(".flip-card");

  // Short delay so the visitor sees the flip animation
  setTimeout(() => {
    cards.forEach((card) => card.classList.add("is-flipped"));
    if (cards.length) {
      cards[0].scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, 400);
})();