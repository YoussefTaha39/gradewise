// The exam page: save by itself while the student types, and say clearly if that fails.
(() => {
  const form = document.getElementById("exam");
  // On the paper page, the bar and the text boxes are not inside the form.
  const state = document.querySelector("[data-state]");
  const progress = document.querySelector("p[data-progress]");
  const boxes = [...form.elements].filter((element) => element.tagName === "TEXTAREA");
  const total = Number(form.dataset.total);
  const WAIT = 1500;
  const RETRY = 5000;
  let timer;
  let version = 0; // grows with every change
  let savedVersion = 0;
  let busy = false;
  let leaving = false;
  let locked = false;

  const show = (text, isProblem = false) => {
    form.dataset.unsaved = version === savedVersion ? "" : "yes"; // paper.js waits for this
    state.textContent = text;
    state.classList.toggle("is-problem", isProblem);
  };
  const count = () => {
    const answered = boxes.filter((box) => box.value.trim()).length;
    progress.textContent = `${answered} of ${total} answered`;
  };
  const grow = (box) => {
    box.style.height = "auto";
    box.style.height = `${box.scrollHeight}px`;
  };
  const plan = (delay) => {
    clearTimeout(timer);
    timer = setTimeout(save, delay);
  };

  async function save() {
    if (busy || locked || version === savedVersion) return;
    busy = true;
    const sending = version;
    show("Saving");
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "fetch" },
        redirect: "manual",
      });
      if (response.status === 409) {
        locked = true;
        show("This exam was closed or handed in. New changes are not saved.", true);
      } else if (!response.ok) {
        // After a logout, the site answers with a redirect or a refused form.
        show("Not saved. Copy your answers, then log in again.", true);
        plan(RETRY);
      } else {
        savedVersion = sending;
        const time = new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
        show(`Saved at ${time}`);
      }
    } catch {
      show("Not saved. Check your connection, we keep trying.", true);
      plan(RETRY);
    }
    busy = false;
    if (version !== sending && !locked) plan(WAIT);
  }

  boxes.forEach((box) => {
    grow(box);
    box.addEventListener("input", () => {
      version += 1;
      grow(box);
      count();
      if (!locked && !busy) show("Not saved yet");
      plan(WAIT);
    });
  });
  form.addEventListener("submit", () => {
    leaving = true;
    clearTimeout(timer);
  });
  window.addEventListener("pageshow", () => (leaving = false));
  window.addEventListener("beforeunload", (event) => {
    if (!leaving && version !== savedVersion) event.preventDefault();
  });
  document.querySelector("[data-save]").addEventListener("click", (event) => {
    event.preventDefault();
    if (version === savedVersion && !locked) show("Everything is saved");
    clearTimeout(timer);
    save();
  });
  progress.hidden = false;
  count();
})();
