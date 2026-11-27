(() => {
  "use strict";
  const form = document.querySelector(".product-editor form");
  if (!form) return;
  const image = form.querySelector("#image");
  const imageError = form.querySelector("#image-error");
  const price = form.querySelector("#price");
  const save = form.querySelector("[data-product-save]");
  const requiredFields = Array.from(form.querySelectorAll("[required]"));
  const priceValid = () => {
    const value = price.value.trim();
    return /^[0-9]+([.,][0-9]{1,2})?$/.test(value) &&
      Number(value.replace(",", ".")) > 0 &&
      Number(value.replace(",", ".")) <= 9999.99;
  };
  const update = () => {
    const filled = requiredFields.every((field) => field.value.trim() !== "" && field.checkValidity());
    save.disabled = !(filled && priceValid());
  };
  price.addEventListener("input", () => {
    price.value = price.value.replace(/[^0-9.,]/g, "").replace(/([.,].*)[.,]/g, "$1");
    price.setCustomValidity(priceValid() ? "" : "Introduce un precio válido.");
    update();
  });
  price.addEventListener("blur", () => {
    if (price.value.includes(",")) price.value = price.value.replace(",", ".");
    update();
  });
  form.addEventListener("submit", (event) => {
    if (!priceValid()) {
      event.preventDefault();
      price.focus();
      price.reportValidity();
      return;
    }
    price.value = price.value.replace(",", ".");
  });
  requiredFields.forEach((field) => {
    field.addEventListener("input", update);
    field.addEventListener("change", update);
  });
  if (image && imageError) {
    image.addEventListener("change", () => {
      const file = image.files[0];
      const invalid = Boolean(file && (file.type
        ? !["image/png", "image/jpeg", "image/webp"].includes(file.type)
        : !/\.(png|jpe?g|webp)$/i.test(file.name)));
      imageError.hidden = !invalid;
      image.setCustomValidity(invalid ? imageError.textContent : "");
      if (invalid) image.setAttribute("aria-invalid", "true");
      else image.removeAttribute("aria-invalid");
      update();
    });
  }
  update();
})();