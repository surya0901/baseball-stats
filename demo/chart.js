// A small line chart in SVG with a readout that follows the pointer.
const NS = 'http://www.w3.org/2000/svg';

function add(parent, tag, attrs, text) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

/** Round axis steps: 1, 2 or 5 times a power of ten, about `count` of them. */
function ticks(max, count = 5) {
  const rough = max / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rough);
  const out = [];
  for (let v = 0; v < max + step * 0.999; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

/**
 * series: [{ name, years, values, color }]. A null value or a missing year
 * breaks the line instead of being drawn through.
 */
export function lineChart(svg, readout, { series, format }) {
  svg.textContent = '';
  // Drawn at the size it is shown, so the text stays readable on a phone.
  const W = Math.max(300, Math.round(svg.clientWidth));
  const H = Math.round(Math.min(380, Math.max(250, W * 0.55)));
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.style.height = `${H}px`;

  const years = series.flatMap((s) => s.years);
  const x0 = Math.min(...years);
  const x1 = Math.max(...years);
  const marks = ticks(Math.max(...series.flatMap((s) => s.values.filter((v) => v !== null))));
  const top = marks.at(-1);
  const left = 12 + 7.2 * Math.max(...marks.map((m) => format(m).length));
  const right = W - 14;
  const bottom = H - 26;
  const X = (year) => left + ((year - x0) / (x1 - x0)) * (right - left);
  const Y = (value) => bottom - (value / top) * (bottom - 12);

  for (const m of marks) {
    add(svg, 'line', { x1: left, x2: right, y1: Y(m), y2: Y(m), class: 'grid' });
    add(svg, 'text', { x: left - 8, y: Y(m) + 4, 'text-anchor': 'end' }, format(m));
  }
  const span = x1 - x0;
  const step = [1, 2, 5, 10, 20, 25, 50].find((s) => (span / s) * 44 <= right - left) ?? 50;
  for (let y = Math.ceil(x0 / step) * step; y <= x1; y += step) add(svg, 'text', { x: X(y), y: H - 6, 'text-anchor': 'middle' }, y);

  for (const s of series) {
    let path = '';
    let previous = null;
    s.years.forEach((year, i) => {
      if (s.values[i] === null) return (previous = null);
      path += `${previous === year - 1 ? 'L' : 'M'}${X(year).toFixed(1)},${Y(s.values[i]).toFixed(1)}`;
      previous = year;
    });
    add(svg, 'path', { d: path, fill: 'none', stroke: s.color, 'stroke-width': 2, 'stroke-linejoin': 'round' });
  }

  const cursor = add(svg, 'g', {});
  function show(year) {
    cursor.textContent = '';
    add(cursor, 'line', { x1: X(year), x2: X(year), y1: 12, y2: bottom, class: 'cursor' });
    readout.replaceChildren(Object.assign(document.createElement('b'), { textContent: year }));
    for (const s of series) {
      const value = s.values[s.years.indexOf(year)] ?? null;
      if (value !== null) add(cursor, 'circle', { cx: X(year), cy: Y(value), r: 4.5, fill: s.color, stroke: '#fff', 'stroke-width': 2 });
      const item = document.createElement('span');
      const key = document.createElement('i');
      key.style.background = s.color;
      item.append(key, `${s.name} ${value === null ? 'no figure' : format(value)}`);
      readout.append(item);
    }
  }
  const all = [...new Set(years)].sort((a, b) => a - b);
  svg.onpointermove = svg.onpointerdown = (event) => {
    const at = ((event.clientX - svg.getBoundingClientRect().left) / svg.clientWidth) * W;
    const want = x0 + ((at - left) / (right - left)) * span;
    show(all.reduce((best, y) => (Math.abs(y - want) < Math.abs(best - want) ? y : best)));
  };
  show(x1);
}
