// Show a readable message when an HTMX request fails.
for (const name of ["htmx:responseError", "htmx:sendError", "htmx:timeout"]) {
  document.body.addEventListener(name, () => {
    document.getElementById("network-error").hidden = false;
  });
}
document.body.addEventListener("htmx:beforeRequest", () => {
  document.getElementById("network-error").hidden = true;
});
