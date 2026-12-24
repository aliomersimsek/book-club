// Shrink photos in the browser before upload: longest side 1600 px, JPEG.
for (const input of document.querySelectorAll("input[type=file][data-shrink]")) {
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    const button = input.form.querySelector("button");
    button.disabled = true;
    try {
      const bitmap = await createImageBitmap(file);
      const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(bitmap.width * scale);
      canvas.height = Math.round(bitmap.height * scale);
      const context = canvas.getContext("2d");
      context.fillStyle = "#fff";
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
      const transfer = new DataTransfer();
      transfer.items.add(new File([blob], "avatar.jpg", { type: "image/jpeg" }));
      input.files = transfer.files;
    } catch {
      // Keep the original file; the server validates it anyway.
    } finally {
      button.disabled = false;
    }
  });
}
