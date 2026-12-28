// The paper page: choose the part of a photo that holds the answer, and wait for the reading.
(() => {
  document.querySelectorAll("[data-upload]").forEach((form) => {
    const input = form.elements.photo;
    const crop = form.querySelector("[data-crop]");
    const stage = crop.querySelector(".crop-stage");
    const preview = crop.querySelector("[data-preview]");
    const box = crop.querySelector("[data-box]");
    const state = crop.querySelector("[data-crop-state]");
    const button = form.querySelector("button");
    let start = null;
    let address = null;

    const place = (event) => {
      const area = stage.getBoundingClientRect();
      const inside = (value) => Math.min(1, Math.max(0, value));
      return {
        x: inside((event.clientX - area.left) / area.width),
        y: inside((event.clientY - area.top) / area.height),
      };
    };
    const choose = (left, top, right, bottom) => {
      const whole = right - left < 0.02 || bottom - top < 0.02;
      box.hidden = whole;
      stage.classList.toggle("has-box", !whole);
      const sides = whole ? ["", "", "", ""] : [left, top, right, bottom];
      ["left", "top", "right", "bottom"].forEach((side, i) => (form.elements[side].value = sides[i]));
      box.style.left = `${left * 100}%`;
      box.style.top = `${top * 100}%`;
      box.style.width = `${(right - left) * 100}%`;
      box.style.height = `${(bottom - top) * 100}%`;
      state.textContent = whole ? "The whole photo will be read." : "Only the marked part will be read.";
    };

    input.addEventListener("change", () => {
      if (address) URL.revokeObjectURL(address);
      const [file] = input.files;
      crop.hidden = !file;
      if (!file) return;
      address = URL.createObjectURL(file);
      preview.src = address;
      choose(0, 0, 0, 0);
    });
    preview.addEventListener("error", () => {
      if (!input.files.length) return;
      crop.hidden = true;
      input.value = "";
      input.setCustomValidity("This file cannot be opened as a photo. Use a JPG or PNG file.");
      input.reportValidity();
      input.setCustomValidity("");
    });

    stage.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      stage.setPointerCapture(event.pointerId);
      start = place(event);
      choose(start.x, start.y, start.x, start.y);
    });
    stage.addEventListener("pointermove", (event) => {
      if (!start) return;
      const end = place(event);
      choose(Math.min(start.x, end.x), Math.min(start.y, end.y), Math.max(start.x, end.x), Math.max(start.y, end.y));
    });
    ["pointerup", "pointercancel"].forEach((name) => stage.addEventListener(name, () => (start = null)));

    form.addEventListener("submit", () => {
      button.disabled = true;
      button.textContent = "Uploading";
    });
  });

  // While photos are being read, ask now and then. Reload only when no text would be lost.
  const page = document.getElementById("paper");
  const text = document.getElementById("exam");
  if (!page.dataset.progressUrl) return;
  const ask = async () => {
    try {
      const response = await fetch(page.dataset.progressUrl, { redirect: "manual" });
      const { running } = await response.json();
      if (!running && !text.dataset.unsaved) return location.reload();
    } catch {
      // The next question may work again.
    }
    setTimeout(ask, 1500);
  };
  setTimeout(ask, 1200);
})();
