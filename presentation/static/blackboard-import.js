/* Show source maxima only when the instructor explicitly chooses assessment estimates. */
document.querySelectorAll('select[name^="column_"]').forEach((select) => {
  const maximum = document.querySelector(`[name="maximum_${select.name.slice(7)}"]`);
  const update = () => {
    if (!maximum) return;
    const selected = select.value.startsWith("assessment:");
    maximum.closest("p").hidden = !selected;
    maximum.required = selected;
  };
  select.addEventListener("change", update);
  update();
});
