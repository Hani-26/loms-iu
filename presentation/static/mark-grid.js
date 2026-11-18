/* Move between mark cells without changing their values or submitting the form. */
const markGrid = document.querySelector('[data-mark-grid]');

markGrid?.addEventListener('keydown', (event) => {
  if (!event.target.matches('.mark-input') || event.isComposing ||
      event.altKey || event.ctrlKey || event.metaKey) return;

  const input = event.target;
  const cell = input.closest('td');
  const row = cell.parentElement;
  let destination;

  if (event.key === 'Enter') {
    const inputs = Array.from(markGrid.querySelectorAll('tr:not([hidden]) .mark-input'));
    destination = inputs[inputs.indexOf(input) + (event.shiftKey ? -1 : 1)];
  } else if (event.shiftKey && ['ArrowUp', 'ArrowDown'].includes(event.key)) {
    let adjacent = event.key === 'ArrowUp' ? row.previousElementSibling : row.nextElementSibling;
    while (adjacent?.hidden) adjacent = event.key === 'ArrowUp' ? adjacent.previousElementSibling : adjacent.nextElementSibling;
    destination = adjacent?.cells[cell.cellIndex]?.querySelector('.mark-input');
  } else {
    return;
  }

  event.preventDefault();
  if (destination) {
    destination.focus();
    if (destination.type === 'text') destination.select();
  }
});
