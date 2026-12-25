export function summarize(events) {
  const results = events.filter(e => e.event === 'result');
  const response = results.map(e => Number(e.responseMs)).filter(Number.isFinite).sort((a, b) => a - b);
  const percentile = p => response.length ? response[Math.min(response.length - 1, Math.ceil(p * response.length) - 1)] : null;
  const median = response.length ? (response.length % 2
    ? response[(response.length - 1) / 2]
    : (response[response.length / 2 - 1] + response[response.length / 2]) / 2) : null;
  const gaps = events.map(e => Number(e.gapMs ?? e.maxGapMs)).filter(Number.isFinite);
  return {
    transfers: results.length,
    acknowledged: results.filter(e => e.outcome === 'ack').length,
    failed: results.filter(e => e.outcome !== 'ack').length,
    responseMedianMs: median,
    responseP99Ms: percentile(0.99),
    responseMaxMs: response.length ? response[response.length - 1] : null,
    maxInterFrameGapMs: gaps.length ? Math.max(...gaps) : null,
    duplicateFrames: events.filter(e => e.event === 'duplicate_frame').length +
      events.reduce((n, e) => n + (Number(e.duplicateFrames) || 0), 0),
    cacheWindowExceeded: results.filter(e => e.cacheWindowExceeded).length,
  };
}

export function toCsv(events) {
  const columns = [...new Set(events.flatMap(e => Object.keys(e)))];
  const quote = value => {
    const normalized = value == null ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value);
    return '"' + normalized.replaceAll('"', '""') + '"';
  };
  return [columns.map(quote).join(','), ...events.map(e => columns.map(k => quote(e[k])).join(','))].join('\n');
}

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
      const body = { exported: new Date().toISOString(), userAgent: navigator.userAgent, ...meta(), events };
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(body)], { type: 'application/json' }));
      a.download = `${name}-${Date.now()}.json`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    },
    downloadCsv(name) {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([toCsv(events)], { type: 'text/csv' }));
      a.download = `${name}-${Date.now()}.csv`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    },
  };
}
export const fillPorts = (select, map) => select.replaceChildren(...[...map.values()].map(p => new Option(p.name, p.id)));
