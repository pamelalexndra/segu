(() => {
  "use strict";
  const input = document.querySelector(".product-editor #image");
  const error = document.querySelector("#image-error");
  if (!input || !error) return;
  input.addEventListener("change", () => {
    const file = input.files[0];
    const invalid = Boolean(
      file &&
      (file.type
        ? !["image/png", "image/jpeg", "image/webp"].includes(file.type)
        : !/\.(png|jpe?g|webp)$/i.test(file.name)),
    );
    error.hidden = !invalid;
    input.setCustomValidity(invalid ? error.textContent : "");
    if (invalid) input.setAttribute("aria-invalid", "true");
    else input.removeAttribute("aria-invalid");
  });
})();
