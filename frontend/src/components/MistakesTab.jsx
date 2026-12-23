import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Trash2, AlertTriangle, RefreshCw } from 'lucide-react';
import { api } from '../api.js';
import { CardRow } from './PlayingCard.jsx';
import { RangeMatrix13x13 } from './RangeMatrix13x13.jsx';

export function MistakesTab() {
  const [mistakes, setMistakes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [matrixReview, setMatrixReview] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const d = await api.getMistakes();
      setMistakes(d.mistakes || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSelect = async (m) => {
    setSelected(m);
    setMatrixReview(null);
    const mm = m.spot?.matrix_meta;
    if (mm?.format && mm?.scenario && mm?.position) {
      try {
        const res = await api.getRangeMatrix(mm.format, mm.scenario, mm.position);
        setMatrixReview({ ...res, highlight_hand: mm.hero_hand_class });
      } catch {
        setMatrixReview(null);
      }
    }
  };

  const handleDelete = async (attemptId) => {
    await api.deleteMistake(attemptId);
    if (selected?.attempt_id === attemptId) {
      setSelected(null);
      setMatrixReview(null);
    }
    load();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-100">Revisar Erros</h2>
          <p className="text-xs text-slate-400">Revise spots que você errou, com a matriz 13×13 correta ou explicação matemática.</p>
        </div>
        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Atualizar
        </button>
      </div>

      {loading && <div className="text-xs text-slate-400 py-8 text-center">Carregando histórico...</div>}

      {!loading && mistakes.length === 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-10 text-center text-sm text-slate-400">
          Nenhum erro salvo ainda. Pratique na aba <strong>Trilha</strong> para montar sua fila de revisão.
        </div>
      )}

      {!loading && mistakes.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-5 space-y-2 max-h-[600px] overflow-y-auto pr-1">
            {mistakes.map((m) => (
              <div
                key={m.attempt_id}
                onClick={() => handleSelect(m)}
                className={`p-3 rounded-xl border cursor-pointer transition flex items-center justify-between gap-2 ${
                  selected?.attempt_id === m.attempt_id
                    ? 'bg-slate-800 border-emerald-500'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-slate-100 truncate">
                    <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                    {m.spot?.context_header}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    Você: <span className="text-rose-300 font-semibold">{m.chosen_action}</span> • Ideal:{' '}
                    <span className="text-emerald-300 font-semibold">{m.correct_action}</span>
                  </div>
                  {m.spot?.concept_tag && (
                    <div className="text-[10px] text-amber-300 mt-0.5">{m.spot.concept_tag}</div>
                  )}
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(m.attempt_id);
                  }}
                  className="p-1.5 rounded hover:bg-slate-700 text-slate-400 hover:text-rose-400"
                  title="Marcar como revisado"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>

          <div className="lg:col-span-7">
            {!selected ? (
              <div className="bg-slate-900/60 border border-dashed border-slate-700 rounded-xl p-8 text-center text-xs text-slate-400">
                Selecione um erro à esquerda para ver detalhes, cartas e a matriz 13×13 correta.
              </div>
            ) : (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-100">{selected.spot?.context_header}</h3>
                  <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-950 border border-emerald-700 text-emerald-300 font-semibold">
                    {selected.spot?.concept_tag}
                  </span>
                </div>
                <div className="flex flex-wrap gap-6">
                  <div>
                    <div className="text-[10px] uppercase text-slate-400 mb-1">Herói</div>
                    <CardRow cards={selected.spot?.hero_cards || []} size="compact" />
                  </div>
                  {selected.spot?.board_cards?.length > 0 && (
                    <div>
                      <div className="text-[10px] uppercase text-slate-400 mb-1">Bordo</div>
                      <CardRow cards={selected.spot.board_cards} size="compact" />
                    </div>
                  )}
                </div>
                <div className="coach-md bg-slate-950 border border-slate-800 rounded-lg p-3">
                  <ReactMarkdown>{selected.spot?.explanation || ''}</ReactMarkdown>
                </div>
                {matrixReview && (
                  <RangeMatrix13x13
                    matrix={matrixReview.matrix}
                    highlightHand={matrixReview.highlight_hand}
                    summary={matrixReview.summary}
                    title={`Matriz Correta: ${matrixReview.position}`}
                    compact
                  />
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
