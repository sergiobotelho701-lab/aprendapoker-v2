import React, { useEffect, useState } from 'react';
import { Upload, FileText, Tag, ChevronRight } from 'lucide-react';
import { api } from '../api.js';
import { CardRow } from './PlayingCard.jsx';
import { MarkdownCoachCard } from './MarkdownCoachCard.jsx';

export function LabTab() {
  const [hands, setHands] = useState([]);
  const [selectedHand, setSelectedHand] = useState(null);
  const [replayStreet, setReplayStreet] = useState('preflop');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [coachResp, setCoachResp] = useState(null);
  const [coachLoading, setCoachLoading] = useState(false);

  const loadHands = async () => {
    try {
      const d = await api.getLabHands();
      const list = d.hands || [];
      setHands(list);
      if (list.length > 0 && !selectedHand) {
        setSelectedHand(list[0]);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadHands();
  }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setUploading(true);
    try {
      const res = await api.importLabFile(file);
      await loadHands();
      if (res.hands?.length) {
        setSelectedHand(res.hands[0]);
        setReplayStreet(res.hands[0].all_in_street || 'preflop');
        setCoachResp(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleLoadSample = async () => {
    setError('');
    setUploading(true);
    try {
      const res = await api.importLabSample();
      await loadHands();
      if (res.hands?.length) {
        setSelectedHand(res.hands[0]);
        setReplayStreet(res.hands[0].all_in_street || 'preflop');
        setCoachResp(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleCoachHand = async () => {
    if (!selectedHand) return;
    setCoachLoading(true);
    try {
      const r = await api.askCoachHand(selectedHand.hand_id);
      setCoachResp(r);
    } finally {
      setCoachLoading(false);
    }
  };

  const streets = ['preflop', 'flop', 'turn', 'river'];
  const currentBoard = selectedHand?.board_by_street?.[replayStreet] || [];
  const currentActions = selectedHand?.street_actions?.[replayStreet] || [];
  const totalNetBb = hands.reduce((acc, h) => acc + (Number(h.net_bb) || 0), 0);
  const totalLeaks = hands.reduce((acc, h) => acc + (h.leak_tags?.length || 0), 0);

  return (
    <div className="space-y-4">
      {/* Header / Upload */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-100">Laboratório GGPoker (.txt)</h2>
          <p className="text-xs text-slate-400">
            Cálculo de <strong className="text-emerald-300">All-in EV na rua exata</strong> + Detector Automático de Leaks (zero tokens da IA).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleLoadSample}
            disabled={uploading}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-amber-300"
          >
            <FileText className="w-4 h-4" /> Carregar Exemplo GGPoker
          </button>
          <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white cursor-pointer">
            <Upload className="w-4 h-4" />
            {uploading ? 'Importando...' : 'Importar .txt'}
            <input type="file" accept=".txt" onChange={handleUpload} className="hidden" />
          </label>
        </div>
      </div>

      {error && <p className="text-xs text-rose-400">{error}</p>}

      {/* KPIs */}
      {hands.length > 0 && (
        <div className="grid grid-cols-3 gap-3">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-3 text-center">
            <div className="text-[10px] uppercase text-slate-400">Mãos Importadas</div>
            <div className="text-lg font-bold text-slate-100">{hands.length}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-3 text-center">
            <div className="text-[10px] uppercase text-slate-400">Resultado Total</div>
            <div className={`text-lg font-bold ${totalNetBb >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              {totalNetBb >= 0 ? '+' : ''}{totalNetBb.toFixed(1)} bb
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-3 text-center">
            <div className="text-[10px] uppercase text-slate-400">Tags de Leak</div>
            <div className="text-lg font-bold text-amber-300">{totalLeaks}</div>
          </div>
        </div>
      )}

      {hands.length === 0 ? (
        <div className="bg-slate-900/60 border border-dashed border-slate-700 rounded-xl p-10 text-center text-sm text-slate-400">
          Importe um arquivo <code>.txt</code> do GGPoker ou clique em <strong>Carregar Exemplo GGPoker</strong>.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* Lista de mãos */}
          <div className="lg:col-span-5 space-y-2 max-h-[600px] overflow-y-auto pr-1">
            {hands.map((h) => (
              <div
                key={h.hand_id}
                onClick={() => {
                  setSelectedHand(h);
                  setReplayStreet(h.all_in_street || 'preflop');
                  setCoachResp(null);
                }}
                className={`p-3 rounded-xl border cursor-pointer transition space-y-1.5 ${
                  selectedHand?.hand_id === h.hand_id
                    ? 'bg-slate-800 border-emerald-500'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-slate-100">
                    #{h.hand_id} • {h.stakes} ({h.hero_position})
                  </span>
                  <span className={`font-bold ${h.net_bb >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {h.net_bb >= 0 ? '+' : ''}{h.net_bb} bb
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <CardRow cards={h.hero_cards} size="mini" />
                  {h.all_in_street && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-sky-950 border border-sky-700 text-sky-300 font-semibold">
                      All-in: {h.all_in_street} ({h.all_in_equity_pct ?? '—'}%)
                    </span>
                  )}
                </div>
                {h.leak_tags?.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {h.leak_tags.map((tag) => (
                      <span
                        key={tag}
                        className="inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-amber-950/80 border border-amber-700/70 text-amber-300 font-semibold"
                      >
                        <Tag className="w-2.5 h-2.5" /> {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Replay + Barra de Equidade na rua exata do All-in + Coach IA */}
          <div className="lg:col-span-7 space-y-4">
            {selectedHand && (
              <>
                <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
                  <div className="px-4 py-2.5 bg-slate-950 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-bold text-slate-100">
                      Replay #{selectedHand.hand_id} ({selectedHand.stakes})
                    </span>
                    <div className="flex gap-1">
                      {streets.map((st) => (
                        <button
                          key={st}
                          type="button"
                          onClick={() => setReplayStreet(st)}
                          className={`px-2.5 py-1 text-[11px] rounded font-semibold uppercase ${
                            replayStreet === st
                              ? 'bg-emerald-600 text-white'
                              : 'bg-slate-800 text-slate-400 hover:text-white'
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="poker-felt p-5 flex flex-col items-center gap-3">
                    <div className="text-xs text-emerald-100 bg-slate-950/75 px-3 py-1 rounded-full border border-emerald-800">
                      Pote Total: <strong>{selectedHand.total_pot_bb}bb</strong>
                    </div>
                    <CardRow cards={currentBoard} size="normal" emptySlots={5} />
                    <div className="flex items-center gap-6 mt-2">
                      <div className="text-center">
                        <span className="block text-[10px] text-emerald-200/80 mb-1">Herói</span>
                        <CardRow cards={selectedHand.hero_cards} size="compact" />
                      </div>
                      {selectedHand.villain_cards?.length > 0 && (
                        <div className="text-center">
                          <span className="block text-[10px] text-rose-200/80 mb-1">Vilão</span>
                          <CardRow cards={selectedHand.villain_cards} size="compact" />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Ações da rua */}
                  <div className="p-3 bg-slate-950/70 border-t border-slate-800 space-y-1 max-h-36 overflow-y-auto">
                    {currentActions.length > 0 ? (
                      currentActions.map((ln, idx) => (
                        <div key={idx} className="text-xs font-mono text-slate-300 flex items-center gap-1">
                          <ChevronRight className="w-3 h-3 text-slate-500 shrink-0" /> {ln}
                        </div>
                      ))
                    ) : (
                      <div className="text-xs text-slate-500">Nenhuma ação registrada nesta rua.</div>
                    )}
                  </div>

                  {/* Barra inferior de equidade exata na rua do All-in */}
                  <div className="px-4 py-3 bg-slate-900 border-t border-slate-800 space-y-1.5">
                    {selectedHand.all_in_street && selectedHand.all_in_equity_pct != null ? (
                      <>
                        <div className="flex justify-between text-xs font-bold">
                          <span className="text-emerald-400">
                            Equidade exata no All-in ({selectedHand.all_in_street.toUpperCase()}): {selectedHand.all_in_equity_pct}%
                          </span>
                          <span className="text-sky-300">
                            EV Diff: {selectedHand.ev_diff_bb >= 0 ? '+' : ''}{selectedHand.ev_diff_bb} bb
                          </span>
                        </div>
                        <div className="h-3 rounded-full overflow-hidden flex bg-slate-800">
                          <div
                            className="bg-emerald-500 h-full"
                            style={{ width: `${selectedHand.all_in_equity_pct}%` }}
                          />
                          <div
                            className="bg-rose-500 h-full"
                            style={{ width: `${Math.max(0, 100 - selectedHand.all_in_equity_pct)}%` }}
                          />
                        </div>
                      </>
                    ) : (
                      <div className="text-xs text-slate-400">
                        Sem all-in com showdown registrado nesta mão.
                      </div>
                    )}
                  </div>
                </div>

                <MarkdownCoachCard
                  response={coachResp}
                  loading={coachLoading}
                  onAsk={handleCoachHand}
                  askLabel="Analisar Mão com Coach IA"
                />
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
