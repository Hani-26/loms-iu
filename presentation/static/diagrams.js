(() => {
  const select = document.getElementById("diagram-select");
  const image = document.getElementById("diagram-image");
  const canvas = document.getElementById("diagram-canvas");
  let width = 1000;
  function zoom(factor) {
    width = Math.max(200, Math.min(30000, width * factor));
    image.style.width = width + "px";
  }
  function fit() {
    width = Math.min(
      canvas.clientWidth - 20,
      (image.naturalWidth * (canvas.clientHeight - 20)) / image.naturalHeight,
    );
    image.style.width = width + "px";
    canvas.scrollTo(0, 0);
  }
  function load() {
    const prefix = "/professor/diagrams/" + select.value;
    const version = "?v=" + encodeURIComponent(select.dataset.version);
    image.src = prefix + "/svg/" + version;
    image.alt = select.selectedOptions[0].textContent;
    document.getElementById("diagram-png").href = prefix + "/png/" + version;
    document.getElementById("diagram-source").href = prefix + "/puml/" + version;
  }
  image.addEventListener("load", fit);
  select.addEventListener("change", load);
  document.getElementById("zoom-in").onclick = () => zoom(1.3);
  document.getElementById("zoom-out").onclick = () => zoom(1 / 1.3);
  document.getElementById("fit-diagram").onclick = fit;
  let pointer = null;
  canvas.addEventListener("pointerdown", (event) => {
    pointer = {
      x: event.clientX,
      y: event.clientY,
      left: canvas.scrollLeft,
      top: canvas.scrollTop,
    };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (pointer)
      canvas.scrollTo(
        pointer.left + pointer.x - event.clientX,
        pointer.top + pointer.y - event.clientY,
      );
  });
  canvas.addEventListener("pointerup", () => {
    pointer = null;
  });
  canvas.addEventListener("pointercancel", () => {
    pointer = null;
  });
  load();
})();
