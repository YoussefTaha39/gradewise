// While the answers are being graded, ask now and then if they are ready, and then reload.
(() => {
  const note = document.querySelector("[data-progress]");
  const text = note.querySelector("p");
  const ask = async () => {
    try {
      const response = await fetch(note.dataset.progress, { redirect: "manual" });
      const { waiting, running } = await response.json();
      if (!running) return location.reload();
      text.textContent = `GradeWise is reading. Answers left: ${waiting}.`;
    } catch {
      // The next question may work again.
    }
    setTimeout(ask, 2000);
  };
  setTimeout(ask, 1500);
})();
