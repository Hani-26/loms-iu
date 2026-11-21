/* Local UI state only: saving and permissions remain server-owned. */
(() => {
  const ar = document.documentElement.lang.startsWith("ar");
  const text = (arabic, english) => (ar ? arabic : english);
  const forms = [...document.querySelectorAll("form[data-unsaved]")];
  const initial = new Map(
    forms.map((form) => [form, new URLSearchParams(new FormData(form)).toString()]),
  );
  const dirty = (form) => new URLSearchParams(new FormData(form)).toString() !== initial.get(form);
  let navigating = false;
  forms.forEach((form) => {
    const refresh = () => {
      const changed = dirty(form);
      form.classList.toggle("has-unsaved", changed);
      form.querySelector("[data-save-status]").textContent = changed
        ? text(
            "تغييرات غير محفوظة — اضغط حفظ لتطبيقها.",
            "Unsaved changes — select Save to apply them.",
          )
        : "";
    };
    form.addEventListener("input", refresh);
    form.addEventListener("change", refresh);
  });
  window.addEventListener("beforeunload", (event) => {
    if (!navigating && forms.some(dirty)) {
      event.preventDefault();
      event.returnValue = "";
    }
  });
  document.addEventListener("submit", (event) => {
    if (
      forms.some((form) => form !== event.target && dirty(form)) &&
      !window.confirm(
        text(
          "توجد تغييرات غير محفوظة في نموذج آخر. هل تريد المغادرة دون حفظها؟",
          "Another form has unsaved changes. Leave without saving those changes?",
        ),
      )
    ) {
      event.preventDefault();
      return;
    }
    navigating = true;
  });
  const search = document.getElementById("student-search");
  const filter = document.getElementById("student-filter");
  if (!search || !filter) return;
  const rows = [...document.querySelectorAll("[data-student-row]")];
  const apply = () => {
    const query = search.value.trim().toLocaleLowerCase();
    let visible = 0;
    rows.forEach((row) => {
      const matches =
        row.dataset.name.toLocaleLowerCase().includes(query) &&
        (filter.value === "all" ||
          (filter.value === "missing" && row.dataset.missing === "true") ||
          (["withdrawn", "denied", "incomplete", "continuing"].includes(filter.value) &&
            row.dataset.status === filter.value) ||
          (filter.value === "override" && row.dataset.override === "true"));
      row.hidden = !matches;
      if (matches && row.id.startsWith("marks-")) visible++;
    });
    document.getElementById("student-filter-count").textContent =
      text("الطلاب المعروضون: ", "Students shown: ") + visible;
  };
  search.addEventListener("input", apply);
  filter.addEventListener("change", apply);
  window.addEventListener("hashchange", () => {
    if (/^#(marks|grades)-/.test(location.hash)) {
      search.value = "";
      filter.value = "all";
      apply();
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }
  });
  apply();
})();
