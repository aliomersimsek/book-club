// Barcode and QR scanning. Decoding happens in the browser; only the decoded text is sent.
const scanner = document.getElementById("scanner");
if (scanner) {
  const { BarcodeDetector, prepareZXingModule } = window.BarcodeDetectionAPI;
  // The library would otherwise fetch its WebAssembly file from a CDN.
  prepareZXingModule({
    overrides: {
      locateFile: (path, prefix) => (path.endsWith(".wasm") ? scanner.dataset.wasm : prefix + path),
    },
  });
  const detector = new BarcodeDetector({ formats: ["ean_13", "qr_code"] });

  const video = scanner.querySelector("video");
  const startButton = scanner.querySelector("[data-start]");
  const stopButton = scanner.querySelector("[data-stop]");
  const photo = scanner.querySelector("input[type=file]");
  const status = scanner.querySelector("[data-status]");
  const form = scanner.querySelector("form");
  // Texts come from the page so they follow the chosen language.
  const text = scanner.dataset;
  let stream = null;

  const say = (message) => {
    status.textContent = message;
  };

  const stop = () => {
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = true;
    stopButton.hidden = true;
    startButton.hidden = false;
  };

  // Returns true once a code that can describe a book has been sent to the server.
  const use = (codes) => {
    const found =
      codes.find((code) => code.format === "ean_13" && /^97[89]/.test(code.rawValue)) ||
      codes.find((code) => code.format === "qr_code");
    if (!found) {
      if (codes.length) say(text.msgNoBook);
      return false;
    }
    stop();
    say(text.msgFound);
    form.elements.code.value = found.rawValue.slice(0, 500);
    form.requestSubmit();
    return true;
  };

  const watch = async (current) => {
    // Stop when the tab is switched, the page is hidden or another scan took over.
    while (stream === current) {
      if (!scanner.offsetParent || document.hidden) return stop();
      try {
        if (video.readyState >= 2 && use(await detector.detect(video))) return;
      } catch {
        stop();
        return say(`${text.msgUnreadable} ${text.msgOther}`);
      }
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
  };

  startButton.addEventListener("click", async () => {
    startButton.disabled = true;
    say(text.msgOpening);
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      video.srcObject = stream;
      video.hidden = false;
      stopButton.hidden = false;
      startButton.hidden = true;
      await video.play();
      say(text.msgAim);
      watch(stream);
    } catch (error) {
      stop();
      const reason = error.name === "NotAllowedError" ? text.msgDenied : text.msgFailed;
      say(`${reason} ${text.msgOther}`);
    } finally {
      startButton.disabled = false;
    }
  });

  stopButton.addEventListener("click", () => {
    stop();
    say("");
  });

  photo.addEventListener("change", async () => {
    const file = photo.files[0];
    if (!file) return;
    stop();
    say(text.msgReading);
    try {
      const codes = await detector.detect(file);
      if (!use(codes) && !codes.length) say(text.msgEmpty);
    } catch {
      say(`${text.msgPhotoFailed} ${text.msgOther}`);
    }
    photo.value = "";
  });

  window.addEventListener("pagehide", stop);
}
