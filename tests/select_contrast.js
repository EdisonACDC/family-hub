// The colours of every drop-down list of the page, as the open list shows them (0.14.1b1).
// The browser draws an open list outside the page, so it is worked out from the computed style: the
// option over its background, over the select's, over the browser's own page colour for that
// color-scheme. Used by the panel's tests and the web app's. Gives [how many lists, what is wrong].
(theme) => {
  if (theme) document.documentElement.setAttribute("data-theme", theme);
  const parse = (c) => {
    const n = c.match(/[\d.]+/g).map(Number);
    return [n[0], n[1], n[2], n.length > 3 ? n[3] : 1];
  };
  const over = (top, under) => [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
  const light = (c) => {
    const [r, g, b] = c.map((v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const lists = [...document.querySelectorAll("select")].filter((s) => s.options.length);
  const wrong = [];
  for (const select of lists) {
    const name = select.id || select.name || select.getAttribute("aria-label") ||
      (select.closest("label") || select.parentElement).textContent.slice(0, 40);
    const own = getComputedStyle(select);
    const page = own.colorScheme.includes("dark") ? [18, 18, 18, 1] : [255, 255, 255, 1];
    const list = over(parse(own.backgroundColor), page);
    for (const item of select.querySelectorAll("option, optgroup")) {
      const style = getComputedStyle(item);
      const behind = over(parse(style.backgroundColor), list);
      const a = light(over(parse(style.color), behind)), b = light(behind);
      const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      if (ratio < 4.5) {
        wrong.push(`${name}: "${item.label}" ${ratio.toFixed(2)}, ${style.color} on ${behind}`);
        break;
      }
      // Light text on a list the browser draws light (or the opposite) is unreadable at its edges;
      // the chosen entry has its own blue.
      if (!item.selected && (b < 0.18) !== own.colorScheme.includes("dark")) {
        wrong.push(`${name}: "${item.label}" on ${behind} with color-scheme ${own.colorScheme}`);
        break;
      }
    }
  }
  return [lists.length, wrong];
}
