const BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let msg = `Erro HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  getCurriculum: () => request('/curriculum'),
  completeLesson: (moduleId) => request(`/curriculum/${moduleId}/lesson-complete`, { method: 'POST' }),
  getNextSpot: (moduleId, exclude = []) => {
    const qs = new URLSearchParams({ module_id: moduleId });
    if (exclude.length) qs.set('exclude', exclude.join(','));
    return request(`/spots/next?${qs.toString()}`);
  },
  getDrillSpot: (moduleId, position = '', format = '', exclude = []) => {
    const qs = new URLSearchParams({ module_id: moduleId });
    if (position) qs.set('position', position);
    if (format) qs.set('format', format);
    if (exclude.length) qs.set('exclude', exclude.join(','));
    return request(`/drill/spot?${qs.toString()}`);
  },
  submitSpot: (spot, chosenAction) =>
    request('/spots/submit', {
      method: 'POST',
      body: JSON.stringify({ spot, chosen_action: chosenAction }),
    }),
  getMistakes: () => request('/mistakes'),
  deleteMistake: (attemptId) => request(`/mistakes/${attemptId}`, { method: 'DELETE' }),
  getRangesCatalog: () => request('/ranges/catalog'),
  getRangeMatrix: (format, scenario, position) =>
    request(`/ranges/matrix?format=${encodeURIComponent(format)}&scenario=${encodeURIComponent(scenario)}&position=${encodeURIComponent(position)}`),
  getExplorerPresets: () => request('/explorer/presets'),
  simulateMonteCarlo: (payload) =>
    request('/explorer/simulate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getAIModels: () => request('/ai/models'),
  saveAIModels: (primary_model, fallback_model) =>
    request('/ai/models', {
      method: 'POST',
      body: JSON.stringify({ primary_model, fallback_model }),
    }),
  askCoachSpot: (spot, chosen_action) =>
    request('/ai/coach', {
      method: 'POST',
      body: JSON.stringify({ spot, chosen_action }),
    }),
  importLabFile: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return request('/lab/import', { method: 'POST', body: fd });
  },
  importLabSample: () => request('/lab/import-sample', { method: 'POST' }),
  getLabHands: () => request('/lab/hands'),
  askCoachHand: (handId) => request(`/lab/hands/${encodeURIComponent(handId)}/coach`, { method: 'POST' }),
};
