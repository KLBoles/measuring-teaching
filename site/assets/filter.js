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
      if (on.length) groups[fs.dataset.group] = (groups[fs.dataset.group] || []).concat(on);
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

// Crosswalk toggle: both / math-specific / content-general
(function () {
  const bar = document.querySelector(".xtoggle");
  if (!bar) return;
  bar.addEventListener("click", ev => {
    const b = ev.target.closest("button");
    if (!b) return;
    bar.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
    document.querySelectorAll(".xblock").forEach(s => {
      s.hidden = b.dataset.show !== "all" && s.dataset.block !== b.dataset.show;
    });
  });
})();
