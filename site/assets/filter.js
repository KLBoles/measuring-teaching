// Catalog filters: OR within a group, AND across groups, plus text search.
(function () {
  const form = document.querySelector(".filters");
  if (!form) return;
  const cards = [...document.querySelectorAll(".grid .card")];
  const count = document.getElementById("count");
  const q = document.getElementById("q");
  function apply() {
    const groups = {};
    form.querySelectorAll("fieldset[data-group]").forEach(fs => {
      const on = [...fs.querySelectorAll("input:checked")].map(i => i.value);
      if (on.length) groups[fs.dataset.group] = on;
    });
    const text = (q.value || "").trim().toLowerCase();
    let n = 0;
    cards.forEach(c => {
      let ok = Object.entries(groups).every(([g, vals]) => {
        const have = (c.dataset[g] || "").split(" ");
        return vals.some(v => have.includes(v));
      });
      if (ok && text) ok = c.dataset.text.includes(text);
      c.hidden = !ok;
      if (ok) n++;
    });
    count.textContent = `Showing ${n} of ${cards.length}`;
  }
  form.addEventListener("input", apply);
  apply();
})();
