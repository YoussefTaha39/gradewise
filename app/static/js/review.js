// Marking a paper: change a mark, approve it, and see the pencil turn into ink.
(() => {
  const page = document.getElementById("review");
  const marked = page.querySelector("[data-marked]");
  const total = page.querySelector("[data-total]");
  const unsaved = new Set();

  page.querySelectorAll("[data-decision]").forEach((form) => {
    const sheet = form.closest(".sheet");
    const grade = sheet.querySelector(".grade");
    const value = sheet.querySelector(".grade-value");
    const input = form.elements.marks;
    const feedback = form.elements.feedback;
    const button = form.querySelector("[data-approve]");
    const status = form.querySelector("[data-status]");
    const hint = form.querySelector("[data-hint]");
    const steps = [...form.querySelectorAll("[data-step]")];
    const max = Number(form.dataset.max);
    const suggested = form.dataset.suggested;
    const firstFeedback = feedback.value;
    let approved = form.dataset.approved === "yes";
    let saved = { marks: input.value, feedback: feedback.value };

    const isChanged = () => input.value !== saved.marks || feedback.value !== saved.feedback;
    const draw = () => {
      const inInk = approved && !isChanged();
      value.textContent = input.value === "" ? "?" : Number(input.value);
      grade.classList.toggle("grade-ink", inInk);
      grade.classList.toggle("grade-pencil", !inInk);
      button.textContent = approved ? "Save change" : input.value === "" ? "Approve" : `Approve ${Number(input.value)} of ${max}`;
      button.disabled = inInk;
      steps.forEach((step) => {
        const next = Number(input.value) + Number(step.dataset.step);
        step.disabled = next < 0 || next > max;
      });
      hint.hidden = inInk || suggested === "" || Number(input.value) === Number(suggested) || feedback.value !== firstFeedback || !firstFeedback;
      if (isChanged()) unsaved.add(form);
      else unsaved.delete(form);
    };
    const edit = () => {
      draw();
      if (isChanged()) status.textContent = "Your change, not saved yet";
    };

    steps.forEach((step) => {
      step.hidden = false;
      step.addEventListener("click", () => {
        input.value = Number(input.value) + Number(step.dataset.step);
        edit();
      });
    });
    input.addEventListener("input", edit);
    feedback.addEventListener("input", edit);

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const sending = { marks: input.value, feedback: feedback.value };
      button.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "fetch" },
          redirect: "manual",
        });
        if (response.status === 400 && response.headers.get("Content-Type").includes("json")) {
          status.textContent = (await response.json()).error;
          button.disabled = false;
          return;
        }
        if (!response.ok) throw new Error(String(response.status));
        const result = await response.json();
        saved = sending;
        approved = true;
        draw();
        const differs = suggested !== "" && result.marks !== Number(suggested);
        status.textContent = differs ? `Approved by you. GradeWise suggested ${suggested}` : "Approved by you";
        marked.textContent = result.marked;
        total.textContent = result.total;
      } catch {
        status.textContent = "Not saved. Check your connection, or reload the page and log in again.";
        button.disabled = false;
      }
    });
    draw();
  });

  window.addEventListener("beforeunload", (event) => {
    if (unsaved.size) event.preventDefault();
  });
})();
