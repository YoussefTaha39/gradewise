// The sheet on the front page: a visitor marks an answer the way a teacher does.
(() => {
  const demo = document.getElementById("demo");
  const sheets = [...demo.querySelectorAll("[data-sheet]")];
  const tabs = [...demo.querySelectorAll("[data-show]")];

  demo.querySelector(".demo-tabs").hidden = false;
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((other) => other.setAttribute("aria-pressed", String(other === tab)));
      sheets.forEach((sheet, index) => (sheet.hidden = index !== Number(tab.dataset.show)));
    });
  });

  sheets.forEach((sheet) => {
    const suggested = Number(sheet.dataset.marks);
    const max = Number(sheet.dataset.max);
    const mark = sheet.querySelector(".grade");
    const value = sheet.querySelector(".grade-value");
    const approve = sheet.querySelector("[data-approve]");
    const status = sheet.querySelector(".demo-status");
    const steps = [...sheet.querySelectorAll("[data-step]")];
    let marks = suggested;
    let approved = false;

    const draw = () => {
      value.textContent = marks;
      mark.classList.toggle("grade-pencil", !approved);
      mark.classList.toggle("grade-ink", approved);
      approve.textContent = approved ? "Change the mark" : `Approve ${marks} of ${max}`;
      approve.classList.toggle("btn-pen", !approved);
      approve.classList.toggle("btn-outline", approved);
      steps.forEach((step) => {
        const next = marks + Number(step.dataset.step);
        step.disabled = approved || next < 0 || next > max;
      });
      if (approved) {
        status.textContent =
          marks === suggested ? "Approved by you" : `Approved by you. GradeWise suggested ${suggested}`;
      } else {
        status.textContent = marks === suggested ? "Suggested by GradeWise" : "Your change, not approved yet";
      }
    };

    steps.forEach((step) =>
      step.addEventListener("click", () => {
        marks += Number(step.dataset.step);
        draw();
      }),
    );
    approve.addEventListener("click", () => {
      approved = !approved;
      draw();
    });
    sheet.querySelector(".sheet-actions").hidden = false;
    draw();
  });
})();
