import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Bot, Settings2, Check } from 'lucide-react';
import { api } from '../api.js';

export function MarkdownCoachCard({ response, loading = false, onAsk, askLabel = 'Consultar Coach IA' }) {
  const [showSettings, setShowSettings] = useState(false);
  const [modelsData, setModelsData] = useState(null);
  const [primary, setPrimary] = useState('');
  const [fallback, setFallback] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    if (!showSettings || modelsData) return;
    api.getAIModels()
      .then((d) => {
        setModelsData(d);
        setPrimary(d.primary_model || '');
        setFallback(d.fallback_model || '');
      })
      .catch(() => {
        setModelsData({ configured: false, models: [], message: 'Falha ao consultar modelos.' });
      });
  }, [showSettings, modelsData]);

  const handleSave = async () => {
    setSaving(true);
    setSavedMsg('');
    try {
      await api.saveAIModels(primary, fallback);
      setSavedMsg('Preferências salvas!');
      setTimeout(() => setSavedMsg(''), 2000);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-slate-900/90 border border-slate-700/80 rounded-xl p-4 shadow-lg">
      <div className="flex items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-slate-100">Coach IA</h4>
            <p className="text-[11px] text-slate-400">Cadeia de fallback resiliente + modo offline</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {onAsk && (
            <button
              type="button"
              onClick={onAsk}
              disabled={loading}
              className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white transition"
            >
              {loading ? 'Analisando...' : askLabel}
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowSettings((s) => !s)}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
            title="Configurar modelos Gemini"
          >
            <Settings2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {showSettings && (
        <div className="mb-3 p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
          <div className="text-xs text-slate-300 font-semibold">
            Modelos Gemini (descoberta dinâmica via <code>GET /api/ai/models</code>)
          </div>
          {modelsData?.message && (
            <div className="text-[11px] text-slate-400">{modelsData.message}</div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Modelo Primário</label>
              <select
                value={primary}
                onChange={(e) => setPrimary(e.target.value)}
                className="w-full px-2 py-1.5 text-xs rounded bg-slate-900 border border-slate-700 text-slate-100"
              >
                <option value="">Usar GEMINI_MODELS / Offline</option>
                {(modelsData?.models || []).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.display_name} ({m.id})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Modelo Reserva (Fallback)</label>
              <select
                value={fallback}
                onChange={(e) => setFallback(e.target.value)}
                className="w-full px-2 py-1.5 text-xs rounded bg-slate-900 border border-slate-700 text-slate-100"
              >
                <option value="">Nenhum / Offline</option>
                {(modelsData?.models || []).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.display_name} ({m.id})
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleSave}
              disabled={saving}
              className="px-3 py-1 text-xs rounded bg-sky-600 hover:bg-sky-500 text-white font-semibold"
            >
              {saving ? 'Salvando...' : 'Salvar Modelos'}
            </button>
            {savedMsg && (
              <span className="inline-flex items-center gap-1 text-xs text-emerald-400">
                <Check className="w-3.5 h-3.5" /> {savedMsg}
              </span>
            )}
          </div>
        </div>
      )}

      {loading && (
        <div className="py-4 text-center text-xs text-slate-400 animate-pulse">
          Consultando motor de análise...
        </div>
      )}

      {!loading && response?.markdown && (
        <>
          <div className="coach-md bg-slate-950/70 border border-slate-800 rounded-lg p-3">
            <ReactMarkdown>{response.markdown}</ReactMarkdown>
          </div>
          <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
            <span>{response.engine_used || 'Modo Offline Determinístico'}</span>
            {response.fallback_triggered && (
              <span className="px-1.5 py-0.5 rounded bg-amber-950/70 border border-amber-700/50 text-amber-300">
                Fallback local ativo
              </span>
            )}
          </div>
        </>
      )}

      {!loading && !response?.markdown && (
        <p className="text-xs text-slate-500">
          Clique em <strong>{askLabel}</strong> para receber a análise estruturada em 3 blocos.
        </p>
      )}
    </div>
  );
}
