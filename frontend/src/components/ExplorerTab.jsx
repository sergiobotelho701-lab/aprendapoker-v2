import React, { useEffect, useMemo, useState } from 'react';
import { Calculator, Cpu, Grid3x3, Trash2 } from 'lucide-react';
import { api } from '../api.js';
import { PlayingCard } from './PlayingCard.jsx';
import { RangeMatrix13x13 } from './RangeMatrix13x13.jsx';

const RANKS_PICK = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'];
const SUITS_PICK = ['s', 'h', 'd', 'c'];

export function ExplorerTab() {
  const [subTab, setSubTab] = useState('mc'); // mc | ranges

  // Range Visualizer state
  const [catalog, setCatalog] = useState({});
  const [fmt, setFmt] = useState('6max_100bb');
  const [scenario, setScenario] = useState('RFI');
  const [position, setPosition] = useState('BTN');
  const [matrixPayload, setMatrixPayload] = useState(null);

  // Monte Carlo Simulator state
  const [presets, setPresets] = useState([]);
  const [heroCards, setHeroCards] = useState(['As', 'Js']);
  const [boardCards, setBoardCards] = useState(['Ks', '9h', '4d', '2s']);
  const [pickTarget, setPickTarget] = useState('hero'); // hero | board
  const [villainSpec, setVillainSpec] = useState('KK, 99, 44, KQ, KJ, KT');
  const [selectedClasses, setSelectedClasses] = useState(() => new Set(['KK', '99', '44', 'KQs', 'KQo', 'KJs', 'KJo', 'KTs', 'KTo']));
  const [useMatrixSelection, setUseMatrixSelection] = useState(false);
  const [potBb, setPotBb] = useState(18);
  const [callBb, setCallBb] = useState(6);
  const [simResult, setSimResult] = useState(null);
  const [simLoading, setSimLoading] = useState(false);
  const [simError, setSimError] = useState('');

  useEffect(() => {
    api.getRangesCatalog().then((d) => setCatalog(d.catalog || {})).catch(console.error);
    api.getExplorerPresets().then((d) => setPresets(d.presets || [])).catch(console.error);
  }, []);

  useEffect(() => {
    if (!catalog[fmt]) return;
    const scens = Object.keys(catalog[fmt].scenarios || {});
    const validScen = scens.includes(scenario) ? scenario : scens[0];
    if (validScen !== scenario) setScenario(validScen);
    const positions = catalog[fmt].scenarios?.[validScen] || [];
    const validPos = positions.includes(position) ? position : positions[0];
    if (validPos !== position) setPosition(validPos);
    if (validScen && validPos) {
      api.getRangeMatrix(fmt, validScen, validPos).then(setMatrixPayload).catch(console.error);
    }
  }, [catalog, fmt, scenario, position]);

  const deck = useMemo(() => {
    const arr = [];
    for (const r of RANKS_PICK) {
      for (const s of SUITS_PICK) {
        arr.push(`${r}${s}`);
      }
    }
    return arr;
  }, []);

  const handleCardPick = (card) => {
    if (heroCards.includes(card)) {
      setHeroCards(heroCards.filter((c) => c !== card));
      return;
    }
    if (boardCards.includes(card)) {
      setBoardCards(boardCards.filter((c) => c !== card));
      return;
    }
    if (pickTarget === 'hero') {
      if (heroCards.length < 2) setHeroCards([...heroCards, card]);
      else setHeroCards([heroCards[1], card]);
    } else {
      if (boardCards.length < 5) setBoardCards([...boardCards, card]);
    }
  };

  const handleSimulate = async () => {
    setSimError('');
    if (heroCards.length !== 2) {
      setSimError('Selecione exatamente 2 cartas para o Herói.');
      return;
    }
    if (![0, 3, 4, 5].includes(boardCards.length)) {
      setSimError('O Bordo deve ter 0, 3, 4 ou 5 cartas.');
      return;
    }
    const effectiveRange = useMatrixSelection
      ? Array.from(selectedClasses).join(', ')
      : villainSpec;
    if (!effectiveRange.trim()) {
      setSimError('Defina o range do vilão (preset ou células na matriz).');
      return;
    }
    setSimLoading(true);
    try {
      const res = await api.simulateMonteCarlo({
        hero_cards: heroCards,
        board_cards: boardCards,
        villain_range: effectiveRange,
        iterations: 6000,
        pot_bb: Number(potBb) || 0,
        call_bb: Number(callBb) || 0,
      });
      setSimResult(res);
    } catch (e) {
      setSimError(e.message);
    } finally {
      setSimLoading(false);
    }
  };

  // Recálculo instantâneo da calculadora de Pot Odds usando a equidade já simulada
  const livePotOdds = useMemo(() => {
    const p = Number(potBb) || 0;
    const c = Number(callBb) || 0;
    if (c <= 0 || !simResult) return null;
    const req = (c / (p + c)) * 100;
    const eq = simResult.hero_equity_pct;
    const ev = (eq / 100) * (p + c) - c;
    return {
      req: req.toFixed(1),
      ev: ev.toFixed(2),
      plusEv: ev >= 0,
    };
  }, [potBb, callBb, simResult]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setSubTab('mc')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold border transition ${
            subTab === 'mc'
              ? 'bg-emerald-600 border-emerald-400 text-white'
              : 'bg-slate-900 border-slate-700 text-slate-300 hover:text-white'
          }`}
        >
          <Cpu className="w-4 h-4" /> Simulador Monte Carlo (Mão vs Range)
        </button>
        <button
          type="button"
          onClick={() => setSubTab('ranges')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold border transition ${
            subTab === 'ranges'
              ? 'bg-emerald-600 border-emerald-400 text-white'
              : 'bg-slate-900 border-slate-700 text-slate-300 hover:text-white'
          }`}
        >
          <Grid3x3 className="w-4 h-4" /> Visualizador de Matrizes 13×13
        </button>
      </div>

      {/* ==================== VISUALIZADOR DE MATRIZES 13×13 ==================== */}
      {subTab === 'ranges' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Formato</label>
              <select
                value={fmt}
                onChange={(e) => setFmt(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                {Object.entries(catalog).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Cenário</label>
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                {Object.keys(catalog[fmt]?.scenarios || {}).map((sc) => (
                  <option key={sc} value={sc}>
                    {sc}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Posição</label>
              <select
                value={position}
                onChange={(e) => setPosition(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                {(catalog[fmt]?.scenarios?.[scenario] || []).map((pos) => (
                  <option key={pos} value={pos}>
                    {pos}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {matrixPayload && (
            <div className="flex flex-col lg:flex-row gap-6 items-start">
              <RangeMatrix13x13
                matrix={matrixPayload.matrix}
                summary={matrixPayload.summary}
                title={`${matrixPayload.format_label} • ${matrixPayload.scenario} • ${matrixPayload.position}`}
              />
              <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-2 text-xs text-slate-300 min-w-[240px]">
                <h4 className="font-bold text-slate-100">Resumo do Range</h4>
                <p>
                  Total de classes: <strong>{matrixPayload.summary.total_classes}</strong> (169)
                </p>
                <p>
                  Total de combos: <strong>{matrixPayload.summary.total_combos}</strong> (1.326)
                </p>
                <div className="pt-2 space-y-1">
                  {matrixPayload.summary.actions.map((a) => (
                    <div key={a.action} className="flex justify-between">
                      <span>{a.action}</span>
                      <span className="font-mono text-emerald-300">
                        {a.pct}% • {a.combos} combos
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== SIMULADOR MONTE CARLO ==================== */}
      {subTab === 'mc' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
          {/* Esquerda: Seleção de Cartas e Range do Vilão */}
          <div className="xl:col-span-7 space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div
                    onClick={() => setPickTarget('hero')}
                    className={`p-2 rounded-lg border cursor-pointer ${
                      pickTarget === 'hero'
                        ? 'border-amber-400 bg-slate-950'
                        : 'border-slate-800 bg-slate-950/50'
                    }`}
                  >
                    <div className="text-[10px] text-slate-400 uppercase mb-1">Herói (2 cartas)</div>
                    <div className="flex gap-1">
                      <PlayingCard card={heroCards[0]} size="compact" />
                      <PlayingCard card={heroCards[1]} size="compact" />
                    </div>
                  </div>
                  <div
                    onClick={() => setPickTarget('board')}
                    className={`p-2 rounded-lg border cursor-pointer ${
                      pickTarget === 'board'
                        ? 'border-amber-400 bg-slate-950'
                        : 'border-slate-800 bg-slate-950/50'
                    }`}
                  >
                    <div className="text-[10px] text-slate-400 uppercase mb-1">Bordo (0, 3, 4 ou 5)</div>
                    <div className="flex gap-1">
                      {[0, 1, 2, 3, 4].map((i) => (
                        <PlayingCard key={i} card={boardCards[i]} size="compact" />
                      ))}
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setHeroCards([]);
                    setBoardCards([]);
                    setSimResult(null);
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Limpar
                </button>
              </div>

              {/* Seletor visual 52 cartas (4 cores) */}
              <div className="grid grid-cols-13 gap-1 overflow-x-auto pb-1" style={{ gridTemplateColumns: 'repeat(13, minmax(0, 1fr))' }}>
                {deck.map((card) => {
                  const used = heroCards.includes(card) || boardCards.includes(card);
                  return (
                    <PlayingCard
                      key={card}
                      card={card}
                      size="mini"
                      selected={used}
                      onClick={() => handleCardPick(card)}
                    />
                  );
                })}
              </div>
            </div>

            {/* Range do Vilão */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-xs font-bold uppercase tracking-wide text-slate-200">
                  Range Explícito do Vilão
                </h4>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    onClick={() => setUseMatrixSelection(false)}
                    className={`px-2.5 py-1 text-[11px] rounded font-semibold ${
                      !useMatrixSelection ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    Texto / Preset
                  </button>
                  <button
                    type="button"
                    onClick={() => setUseMatrixSelection(true)}
                    className={`px-2.5 py-1 text-[11px] rounded font-semibold ${
                      useMatrixSelection ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    Matriz 13×13 ({selectedClasses.size})
                  </button>
                </div>
              </div>

              {!useMatrixSelection ? (
                <>
                  <div className="flex flex-wrap gap-1.5">
                    {presets.map((p) => (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => setVillainSpec(p.range_spec)}
                        className="px-2.5 py-1 text-[11px] rounded bg-slate-800 hover:bg-emerald-700 border border-slate-700 text-slate-200"
                      >
                        {p.label}
                      </button>
                    ))}
                  </div>
                  <input
                    type="text"
                    value={villainSpec}
                    onChange={(e) => setVillainSpec(e.target.value)}
                    placeholder="Ex: KK, 99, 44, Kx, QTs+, 22+"
                    className="w-full px-3 py-2 text-xs font-mono rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                  />
                </>
              ) : (
                <RangeMatrix13x13
                  interactive
                  compact
                  selectedSet={selectedClasses}
                  onToggleSet={setSelectedClasses}
                />
              )}

              {simError && <p className="text-xs text-rose-400">{simError}</p>}

              <button
                type="button"
                onClick={handleSimulate}
                disabled={simLoading}
                className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 font-bold text-sm text-white transition"
              >
                {simLoading ? 'Simulando...' : 'Simular Monte Carlo'}
              </button>
            </div>
          </div>

          {/* Direita: Resultado, Distribuição, Outs Visuais & Pot Odds */}
          <div className="xl:col-span-5 space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
              <h4 className="text-sm font-bold text-slate-100">Resultado da Simulação</h4>

              {!simResult ? (
                <p className="text-xs text-slate-400">
                  Selecione as cartas e clique em <strong>Simular Monte Carlo</strong> para calcular equidade exata (River/Turn) ou MC (Flop/Pré-Flop).
                </p>
              ) : (
                <div className="space-y-4">
                  {/* Barra Visual Hero vs Range */}
                  <div>
                    <div className="flex justify-between text-xs mb-1 font-bold">
                      <span className="text-emerald-400">Herói: {simResult.hero_equity_pct}%</span>
                      <span className="text-slate-400">Empate: {simResult.tie_pct}%</span>
                      <span className="text-rose-400">Vilão: {simResult.villain_equity_pct}%</span>
                    </div>
                    <div className="h-4 rounded-full overflow-hidden flex bg-slate-800 border border-slate-700">
                      <div
                        className="bg-emerald-500 h-full transition-all"
                        style={{ width: `${simResult.hero_equity_pct}%` }}
                      />
                      <div
                        className="bg-rose-500 h-full transition-all"
                        style={{ width: `${simResult.villain_equity_pct}%` }}
                      />
                    </div>
                    <div className="mt-1.5 text-[11px] text-slate-400 flex flex-wrap justify-between gap-1">
                      <span>Método: <code>{simResult.method}</code></span>
                      <span>{simResult.samples} runs • {simResult.villain_combos_count} combos • {simResult.elapsed_ms} ms</span>
                    </div>
                  </div>

                  {/* Força Atual + Distribuição */}
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2">
                    <div className="text-xs text-slate-300">
                      Força atual: <strong className="text-amber-300">{simResult.current_strength?.label}</strong>
                    </div>
                    <div className="space-y-1">
                      {(simResult.showdown_distribution || []).slice(0, 5).map((d) => (
                        <div key={d.category} className="flex items-center gap-2 text-[11px]">
                          <span className="w-24 text-slate-400 truncate">{d.category}</span>
                          <div className="flex-1 h-2 rounded bg-slate-800 overflow-hidden">
                            <div className="h-full bg-sky-500" style={{ width: `${d.pct}%` }} />
                          </div>
                          <span className="w-10 text-right font-mono text-slate-200">{d.pct}%</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Outs Visuais */}
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2">
                    <div className="text-xs font-bold text-amber-300">
                      Outs Visuais: {simResult.outs?.summary}
                    </div>
                    {simResult.outs?.outs?.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {simResult.outs.outs.map((o) => (
                          <PlayingCard key={o.card} card={o.card} size="mini" />
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Calculadora Rápida de Pot Odds (+EV / -EV) */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex items-center gap-2">
                <Calculator className="w-4 h-4 text-sky-400" />
                <h4 className="text-sm font-bold text-slate-100">Calculadora de Pot Odds (+EV / -EV)</h4>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Pote Atual (bb)</label>
                  <input
                    type="number"
                    min="0"
                    step="0.5"
                    value={potBb}
                    onChange={(e) => setPotBb(e.target.value)}
                    className="w-full px-3 py-1.5 text-sm rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Aposta p/ Pagar (bb)</label>
                  <input
                    type="number"
                    min="0"
                    step="0.5"
                    value={callBb}
                    onChange={(e) => setCallBb(e.target.value)}
                    className="w-full px-3 py-1.5 text-sm rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                  />
                </div>
              </div>
              {livePotOdds ? (
                <div
                  className={`p-3 rounded-lg border flex items-center justify-between text-xs ${
                    livePotOdds.plusEv
                      ? 'bg-emerald-950/60 border-emerald-600/70 text-emerald-200'
                      : 'bg-rose-950/60 border-rose-600/70 text-rose-200'
                  }`}
                >
                  <div>
                    <div>Equidade necessária: <strong>{livePotOdds.req}%</strong></div>
                    <div>EV do Call: <strong>{livePotOdds.plusEv ? '+' : ''}{livePotOdds.ev} bb</strong></div>
                  </div>
                  <span className="text-base font-extrabold">
                    {livePotOdds.plusEv ? '+EV CALL' : '-EV FOLD'}
                  </span>
                </div>
              ) : (
                <p className="text-[11px] text-slate-500">
                  Simule a mão acima para avaliar instantaneamente se o Call é +EV ou -EV.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
