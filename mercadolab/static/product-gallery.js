(() => {
  const galleries = document.querySelectorAll("[data-product-gallery]");

  galleries.forEach((gallery) => {
    const slides = Array.from(gallery.querySelectorAll("[data-gallery-slide]"));
    const previous = gallery.querySelector("[data-gallery-previous]");
    const next = gallery.querySelector("[data-gallery-next]");
    const status = gallery.querySelector("[data-gallery-status]");
    let current = 0;
    let timer;

    if (slides.length < 2) return;

    const show = (index) => {
      current = (index + slides.length) % slides.length;
      slides.forEach((slide, slideIndex) => {
        slide.hidden = slideIndex !== current;
      });
      status.textContent = `${current + 1} de ${slides.length}`;
    };

    const start = () => {
      window.clearInterval(timer);
      if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        timer = window.setInterval(() => show(current + 1), 5000);
      }
    };

    previous.addEventListener("click", () => {
      show(current - 1);
      start();
    });
    next.addEventListener("click", () => {
      show(current + 1);
      start();
    });
    gallery.addEventListener("mouseenter", () => window.clearInterval(timer));
    gallery.addEventListener("mouseleave", start);
    gallery.addEventListener("focusin", () => window.clearInterval(timer));
    gallery.addEventListener("focusout", start);
    start();
  });
})();
