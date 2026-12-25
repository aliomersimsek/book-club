// Runs before the page paints so a dark phone never flashes white.
(() => {
  const media = matchMedia("(prefers-color-scheme: dark)");
  const stored = () => localStorage.getItem("theme") || "auto";
  const apply = () => {
    const dark = stored() === "dark" || (stored() === "auto" && media.matches);
    document.documentElement.classList.toggle("dark", dark);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#1c1a19" : "#ffffff");
  };
  apply();
  media.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const inputs = document.querySelectorAll('input[name="theme"]');
    const choose = (value) => {
      localStorage.setItem("theme", value);
      apply();
      for (const input of inputs) input.checked = input.value === value;
      // The chart picks its colours when it is drawn.
      if (document.getElementById("monthly-chart")) location.reload();
    };
    for (const input of inputs) {
      input.checked = input.value === stored();
      input.addEventListener("change", () => choose(input.value));
    }
    document.querySelector("[data-theme-toggle]")?.addEventListener("click", () => {
      choose(document.documentElement.classList.contains("dark") ? "light" : "dark");
    });
  });
})();
