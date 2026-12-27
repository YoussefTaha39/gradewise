// Add and remove concept rows in the question form.
(() => {
  const list = document.querySelector("[data-concepts]");
  const add = document.querySelector("[data-add]");
  const blank = list.lastElementChild.cloneNode(true);
  blank.querySelectorAll("input").forEach((input) => input.setAttribute("value", ""));
  const max = Number(list.dataset.max);

  const update = () => {
    const rows = [...list.children];
    rows.forEach((row) => (row.querySelector("[data-remove]").hidden = rows.length === 1));
    add.hidden = rows.length >= max;
  };
  add.addEventListener("click", () => {
    const row = blank.cloneNode(true);
    list.append(row);
    update();
    row.querySelector("input").focus();
  });
  list.addEventListener("click", (event) => {
    const button = event.target.closest("[data-remove]");
    if (!button) return;
    button.closest("li").remove();
    update();
    list.querySelector("li:last-child input").focus();
  });
  update();
})();
