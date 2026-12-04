// Dependency-free SVG chart: average price per sowing week with min-max whiskers.
function priceChart(el, weeks, { selected, best, worst, onPick }) {
  const W = 960, H = 300, L = 54, R = 10, T = 14, B = 34;
  const max = Math.max(...weeks.map(w => w.max)) * 1.05;
  const bw = (W - L - R) / weeks.length;
  const y = v => T + (H - T - B) * (1 - v / max);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Average price by sowing week">`;
  for (let i = 0; i <= 4; i++) {
    const v = max * i / 4;
    s += `<line class="axis" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${Math.round(v / 100) * 100}</text>`;
  }
  weeks.forEach((w, i) => {
    const x = L + i * bw, cx = x + bw / 2;
    const col = w.sow_week === selected ? "#f2b705" : w.sow_week === best ? "#2e9e4f" : w.sow_week === worst ? "#d6452f" : "#4a9a67";
    const op = (w.sow_week === selected || w.sow_week === best || w.sow_week === worst) ? 1 : .55;
    s += `<g data-week="${w.sow_week}" style="cursor:pointer"><title>Sow week ${w.sow_week} → harvest week ${w.harvest_week}: avg ₹${w.avg} (₹${w.min}–₹${w.max})</title>
      <rect x="${x + 1}" y="${T}" width="${bw - 2}" height="${H - T - B}" fill="transparent"/>
      <rect x="${x + 1.5}" y="${y(w.avg)}" width="${bw - 3}" height="${H - B - y(w.avg)}" rx="3" fill="${col}" opacity="${op}"/>
      <line x1="${cx}" x2="${cx}" y1="${y(w.max)}" y2="${y(w.min)}" stroke="currentColor" stroke-opacity=".45" stroke-width="1.4"/></g>`;
    if (w.sow_week % 4 === 1) s += `<text x="${cx}" y="${H - 14}" text-anchor="middle">${w.sow_week}</text>`;
  });
  s += `<text x="${(L + W) / 2}" y="${H - 1}" text-anchor="middle">Sowing week of year</text></svg>`;
  el.innerHTML = s;
  el.onclick = e => { const g = e.target.closest("[data-week]"); if (g && onPick) onPick(+g.dataset.week); };
}
