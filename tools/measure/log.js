export function makeLog(out, meta) {
  const events = [];
  let recent = [], timer = null;
  return {
    events,
    add(e) {
      const entry = { t: Math.round(performance.now() * 10) / 10, ...e };
      events.push(entry);
      // Redraw at most 4 times a second, so that logging does not slow the measurement.
      recent = [entry, ...recent.slice(0, 29)];
      timer ??= setTimeout(() => { timer = null; out.textContent = recent.map(x => JSON.stringify(x)).join('\n'); }, 250);
    },
    download(name) {
      const a = document.createElement('a');
      const body = { exported: new Date().toISOString(), userAgent: navigator.userAgent, ...meta(), events };
      a.href = URL.createObjectURL(new Blob([JSON.stringify(body)], { type: 'application/json' }));
      a.download = `${name}-${Date.now()}.json`;
      a.click();
    },
  };
}
export const fillPorts = (select, map) => select.replaceChildren(...[...map.values()].map(p => new Option(p.name, p.id)));
