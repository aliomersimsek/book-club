// The home screen instructions shown once after sign-up: modal, and only the steps for this phone.
const installHelp = document.getElementById("install-help");
if (installHelp) {
  const platform = /iPhone|iPad|iPod/.test(navigator.userAgent)
    ? "ios"
    : /Android/.test(navigator.userAgent)
      ? "android"
      : null;
  if (platform) {
    for (const section of installHelp.querySelectorAll("[data-platform]")) {
      section.hidden = section.dataset.platform !== platform;
    }
  }
  installHelp.close();
  if (!matchMedia("(display-mode: standalone)").matches) installHelp.showModal();
}

// Show a readable message when an HTMX request fails.
for (const name of ["htmx:responseError", "htmx:sendError", "htmx:timeout"]) {
  document.body.addEventListener(name, () => {
    document.getElementById("network-error").hidden = false;
  });
}
document.body.addEventListener("htmx:beforeRequest", () => {
  document.getElementById("network-error").hidden = true;
});
