/* Native details keyboard semantics with animated, interruptible dismissal. */
(() => {
  const menu = document.querySelector(".account-menu");
  if (!menu) return;
  const trigger = menu.querySelector("summary");
  const panel = menu.querySelector(".account-panel");
  let closing = false;
  const close = () => {
    if (!menu.open || closing) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      menu.open = false;
      return;
    }
    closing = true;
    const animation = panel.animate(
      [
        { opacity: 1, transform: "translateY(0)" },
        { opacity: 0, transform: "translateY(-6px)" },
      ],
      { duration: 140, easing: "ease-out" },
    );
    animation.onfinish = () => {
      menu.open = false;
      closing = false;
    };
  };
  trigger.addEventListener("click", (event) => {
    if (menu.open) {
      event.preventDefault();
      close();
    }
  });
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) close();
  });
  menu.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !menu.contains(event.relatedTarget)) close();
  });
  menu.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.open) {
      close();
      trigger.focus();
      event.preventDefault();
    }
  });
})();
