document.addEventListener("submit", (event) => {
  const form = event.target.closest("[data-avis-emprunteur]");
  if (!form) {
    return;
  }

  const submitButton = form.querySelector('button[type="submit"]');
  if (submitButton) {
    submitButton.disabled = true;
    submitButton.setAttribute("aria-busy", "true");
  }
});
