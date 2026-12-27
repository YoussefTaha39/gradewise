// Show times in the clock of the person who is reading. Without this script they stay in UTC.
document.querySelectorAll("time[data-local]").forEach((time) => {
  time.textContent = new Date(time.dateTime).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
});
