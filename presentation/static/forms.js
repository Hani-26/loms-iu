/* Preserve formset indexes and submit removed rows with Django's deletion flag. */
const sectionRows = document.getElementById("section-rows");
const addSection = document.getElementById("add-section");

function removeSectionAssignment(event) {
  const button = event.target.closest("[data-remove-section]");
  if (!button) return;
  const row = button.closest(".section-assignment");
  row.querySelector("[data-section-delete]").value = "on";
  row.hidden = true;
  addSection.focus();
}

sectionRows?.addEventListener("click", removeSectionAssignment);

addSection?.addEventListener("click", () => {
  const total = document.getElementById("id_sections-TOTAL_FORMS");
  const maximum = document.getElementById("id_sections-MAX_NUM_FORMS");
  const removed = sectionRows.querySelector(".section-assignment[hidden]");
  const index = removed ? Array.from(sectionRows.children).indexOf(removed) : Number(total.value);
  if (!removed && index >= Number(maximum.value)) return;
  const template = document.getElementById("empty-section").content.cloneNode(true);
  for (const element of template.querySelectorAll("[id], [name], [for]")) {
    for (const attribute of ["id", "name", "for"]) {
      const value = element.getAttribute(attribute);
      if (value) element.setAttribute(attribute, value.replaceAll("__prefix__", String(index)));
    }
  }
  const newRow = template.firstElementChild;
  if (removed) {
    removed.replaceWith(template);
  } else {
    sectionRows.append(template);
    total.value = index + 1;
  }
  newRow.querySelector("input").focus();
});
