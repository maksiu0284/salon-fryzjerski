"use strict";
document.getElementById("pomin-wszystkie-pozycje")?.addEventListener("click", () => {
  document.querySelectorAll('select[name^="produkt_"]').forEach((pole) => {
    pole.value = "pomin";
    pole.dispatchEvent(new Event("change", {bubbles: true}));
  });
});
