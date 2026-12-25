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
    for (const input of document.querySelectorAll('input[name="theme"]')) {
      input.checked = input.value === stored();
      input.addEventListener("change", () => {
        localStorage.setItem("theme", input.value);
        apply();
      });
    }
  });
})();
