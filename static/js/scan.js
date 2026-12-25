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
  const OTHER_WAYS = "Barkod fotoğrafı yükleyebilir, ISBN ile arayabilir veya elle ekleyebilirsin.";
  let stream = null;

  const say = (text) => {
    status.textContent = text;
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
      if (codes.length) say("Bu kodda kitap bilgisi yok.");
      return false;
    }
    stop();
    say("Kod okundu, kitap aranıyor…");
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
        return say(`Tarayıcı barkod okuyamadı. ${OTHER_WAYS}`);
      }
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
  };

  startButton.addEventListener("click", async () => {
    startButton.disabled = true;
    say("Kamera açılıyor…");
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
      say("Barkodu veya QR kodu kameraya göster.");
      watch(stream);
    } catch (error) {
      stop();
      const reason = error.name === "NotAllowedError" ? "Kamera izni verilmedi." : "Kamera açılamadı.";
      say(`${reason} ${OTHER_WAYS}`);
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
    say("Fotoğraf okunuyor…");
    try {
      const codes = await detector.detect(file);
      if (!use(codes) && !codes.length) say("Fotoğrafta kod bulunamadı. Daha yakından ve net çek.");
    } catch {
      say(`Fotoğraf okunamadı. ${OTHER_WAYS}`);
    }
    photo.value = "";
  });

  window.addEventListener("pagehide", stop);
}
