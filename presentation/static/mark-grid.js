/* Move between mark cells without changing their values or submitting the form. */
const markGrid = document.querySelector("[data-mark-grid]");

markGrid?.addEventListener("keydown", (event) => {
  if (
    !event.target.matches(".mark-input") ||
    event.isComposing ||
    event.altKey ||
    event.ctrlKey ||
    event.metaKey
  )
    return;

  const input = event.target;
  const cell = input.closest("td");
  const row = cell.parentElement;
  let destination;

  if (event.key === "Enter") {
    const inputs = Array.from(markGrid.querySelectorAll("tr:not([hidden]) .mark-input"));
    destination = inputs[inputs.indexOf(input) + (event.shiftKey ? -1 : 1)];
  } else if (event.shiftKey && ["ArrowUp", "ArrowDown"].includes(event.key)) {
    let adjacent = event.key === "ArrowUp" ? row.previousElementSibling : row.nextElementSibling;
    while (adjacent?.hidden)
      adjacent =
        event.key === "ArrowUp" ? adjacent.previousElementSibling : adjacent.nextElementSibling;
    destination = adjacent?.cells[cell.cellIndex]?.querySelector(".mark-input");
  } else {
    return;
  }

  event.preventDefault();
  if (destination) {
    destination.focus();
    if (destination.type === "text") destination.select();
  }
});

/* Preview a rectangular paste, validate every cell, then update the local form. */
markGrid?.addEventListener("paste", (event) => {
  const start = event.target;
  if (!start.matches(".mark-input")) return;
  const clipboard = event.clipboardData?.getData("text/plain") || "";
  if (!clipboard.includes("\t") && !clipboard.includes("\n")) return;
  event.preventDefault();
  const ar = document.documentElement.lang.startsWith("ar");
  const text = (arabic, english) => (ar ? arabic : english);
  const rows = [...markGrid.querySelectorAll("tbody tr:not([hidden])")];
  const rowIndex = rows.indexOf(start.closest("tr"));
  const columnIndex = [...rows[rowIndex].querySelectorAll(".mark-input")].indexOf(start);
  const matrix = clipboard
    .replace(/\r/g, "")
    .replace(/\n$/, "")
    .split("\n")
    .map((row) => row.split("\t"));
  const changes = [];
  let invalid = false;
  if (matrix.length > 500 || matrix.reduce((count, row) => count + row.length, 0) > 10000)
    invalid = true;
  matrix.forEach((values, offset) => {
    const inputs = rows[rowIndex + offset]?.querySelectorAll(".mark-input");
    values.forEach((raw, column) => {
      const value = raw.trim();
      const input = inputs?.[columnIndex + column];
      if (!input) {
        invalid = true;
        return;
      }
      // Blank spreadsheet cells preserve the existing entry.
      if (!value || value === input.value) return;
      const candidate = input.cloneNode();
      candidate.value = value;
      if (
        (candidate.type === "number" && candidate.value !== value) ||
        !candidate.checkValidity() ||
        value.length > (input.maxLength > 0 ? input.maxLength : 100)
      ) {
        invalid = true;
        return;
      }
      changes.push({ input, value });
    });
  });
  if (invalid) {
    window.alert(
      text(
        "تعذر اللصق. تحقق من حجم النطاق والدرجات والحد الأعلى لكل سؤال. لم تتغير الخلايا.",
        "Paste failed. Check the range, marks and question maximums. No cells changed.",
      ),
    );
    return;
  }
  if (!changes.length) return;
  const dialog = document.createElement("dialog");
  dialog.style.maxWidth = "min(900px, 95vw)";
  const heading = document.createElement("h2");
  heading.textContent = text("مراجعة الدرجات الملصقة", "Review pasted marks");
  const note = document.createElement("p");
  note.textContent = text(
    "الخلايا الفارغة تحتفظ بقيمها. بعد التطبيق اضغط حفظ الدرجات.",
    "Blank cells retain their values. After applying, select Save marks.",
  );
  const table = document.createElement("table");
  table.className = "table";
  const header = table.createTHead().insertRow();
  for (const title of [
    text("الطالب والسؤال", "Student and question"),
    text("السابق", "Previous"),
    text("الجديد", "New mark"),
  ]) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = title;
    header.append(cell);
  }
  const body = table.createTBody();
  for (const change of changes) {
    const row = body.insertRow();
    for (const value of [
      change.input.getAttribute("aria-label"),
      change.input.value || "—",
      change.value,
    ]) {
      row.insertCell().textContent = value;
    }
  }
  const container = document.createElement("div");
  container.style.maxHeight = "50vh";
  container.style.overflow = "auto";
  container.append(table);
  const apply = document.createElement("button");
  apply.type = "button";
  apply.className = "btn btn-primary m-2";
  apply.textContent = text("تطبيق التغييرات", "Apply changes");
  apply.addEventListener("click", () => {
    for (const change of changes) {
      change.input.value = change.value;
      change.input.dispatchEvent(new Event("input", { bubbles: true }));
    }
    dialog.close();
  });
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.className = "btn btn-outline-primary m-2";
  cancel.textContent = text("إلغاء", "Cancel");
  cancel.addEventListener("click", () => dialog.close());
  dialog.append(heading, note, container, apply, cancel);
  dialog.addEventListener("close", () => {
    dialog.remove();
    start.focus();
  });
  document.body.append(dialog);
  dialog.showModal();
});
