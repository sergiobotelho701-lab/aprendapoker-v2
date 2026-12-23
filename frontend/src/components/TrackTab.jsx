import React, { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  BookOpen,
  CheckCircle2,
  Infinity as InfinityIcon,
  Play,
  ArrowLeft,
  ChevronRight,
  XCircle,
  Sparkles,
} from 'lucide-react';
import { api } from '../api.js';
import { CardRow, PlayingCard } from './PlayingCard.jsx';
import { RangeMatrix13x13 } from './RangeMatrix13x13.jsx';
import { MarkdownCoachCard } from './MarkdownCoachCard.jsx';

export function TrackTab() {
  const [modules, setModules] = useState([]);
  const [selectedMod, setSelectedMod] = useState(null);
  const [viewMode, setViewMode] = useState('list'); // list | lesson | practice | drill
  const [lessonMatrix, setLessonMatrix] = useState(null);

  const [spot, setSpot] = useState(null);
  const [loadingSpot, setLoadingSpot] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [coachResp, setCoachResp] = useState(null);
  const [coachLoading, setCoachLoading] = useState(false);
  const recentKeysRef = useRef([]);

  // Drill filters
  const [drillModule, setDrillModule] = useState('mod1_rfi');
  const [drillPosition, setDrillPosition] = useState('');

  const loadCurriculum = () => {
    api.getCurriculum().then((d) => setModules(d.modules || [])).catch(console.error);
  };

  useEffect(() => {
    loadCurriculum();
  }, []);

  const openLesson = async (mod) => {
    setSelectedMod(mod);
    setViewMode('lesson');
    setLessonMatrix(null);
    if (mod.lesson?.type === 'matrix' && mod.lesson.matrix_ref) {
      const { format, scenario, position } = mod.lesson.matrix_ref;
      try {
        const m = await api.getRangeMatrix(format, scenario, position);
        setLessonMatrix(m);
      } catch (e) {
        console.error(e);
      }
    }
  };

  const fetchSpot = async (modId, isDrill = false, posFilter = '') => {
    setLoadingSpot(true);
    setFeedback(null);
    setCoachResp(null);
    try {
      const next = isDrill
        ? await api.getDrillSpot(modId, posFilter, '', recentKeysRef.current.slice(-15))
        : await api.getNextSpot(modId, recentKeysRef.current.slice(-15));
      if (next.dedup_key) {
        recentKeysRef.current = [...recentKeysRef.current.slice(-20), next.dedup_key];
      }
      setSpot(next);
    } finally {
      setLoadingSpot(false);
    }
  };

  const openPractice = (mod) => {
    setSelectedMod(mod);
    setViewMode('practice');
    fetchSpot(mod.id, false);
  };

  const openDrill = () => {
    setViewMode('drill');
    fetchSpot(drillModule, true, drillPosition);
  };

  const handleMarkLessonDone = async () => {
    if (!selectedMod) return;
    await api.completeLesson(selectedMod.id);
    loadCurriculum();
    openPractice(selectedMod);
  };

  const handleAnswer = async (action) => {
    if (!spot || feedback || submitting) return;
    setSubmitting(true);
    try {
      const res = await api.submitSpot(spot, action);
      setFeedback(res);
      loadCurriculum();
    } finally {
      setSubmitting(false);
    }
  };

  const handleAskCoach = async () => {
    if (!spot || !feedback) return;
    setCoachLoading(true);
    try {
      const r = await api.askCoachSpot(
        { ...spot, concept_tag: feedback.concept_tag, explanation: feedback.explanation },
        feedback.chosen_action
      );
      setCoachResp(r);
    } finally {
      setCoachLoading(false);
    }
  };

  // ==================== LISTAGEM DOS 6 MÓDULOS ====================
  if (viewMode === 'list') {
    return (
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3 bg-gradient-to-r from-slate-900 to-emerald-950/50 border border-slate-800 rounded-xl p-4">
          <div>
            <h2 className="text-lg font-bold text-slate-100">Trilha Pedagógica v2.0</h2>
            <p className="text-xs text-slate-400">
              Fluxo <strong className="text-emerald-300">Aprender (2 min) → Praticar</strong> em 6 módulos com matrizes 13×13 e matemática exata.
            </p>
          </div>
          <button
            type="button"
            onClick={openDrill}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs transition shadow"
          >
            <InfinityIcon className="w-4 h-4" />
            Treino Infinito (Drill)
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => {
            const p = m.progress || { lesson_done: false, attempts: 0, correct: 0, target: 8 };
            const practicePct = Math.min(100, Math.round((p.attempts / p.target) * 100));
            const acc = p.attempts > 0 ? Math.round((p.correct / p.attempts) * 100) : 0;

            return (
              <div
                key={m.id}
                className="bg-slate-900/90 border border-slate-800 hover:border-emerald-700/70 rounded-xl p-4 flex flex-col justify-between transition"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-[11px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-800 text-emerald-300 border border-slate-700">
                      Módulo {m.number}
                    </span>
                    <span className="text-[11px] text-slate-400 capitalize">
                      {m.category === 'preflop' ? 'Pré-Flop' : 'Pós-Flop'}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-slate-100 mb-1.5 leading-snug">{m.title}</h3>
                  <p className="text-xs text-slate-400 mb-4">{m.description}</p>

                  {/* Barras de progresso claras: Aula Demonstrativa vs Prática */}
                  <div className="space-y-2 mb-4">
                    <div>
                      <div className="flex justify-between text-[11px] mb-1">
                        <span className="text-slate-300">Aula Demonstrativa</span>
                        <span className={p.lesson_done ? 'text-emerald-400 font-semibold' : 'text-slate-500'}>
                          {p.lesson_done ? 'Concluída' : 'Pendente'}
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full bg-sky-500 transition-all"
                          style={{ width: p.lesson_done ? '100%' : '0%' }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between text-[11px] mb-1">
                        <span className="text-slate-300">Prática</span>
                        <span className="text-slate-400">
                          {p.attempts}/{p.target} {p.attempts > 0 ? `(${acc}% acerto)` : ''}
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full bg-emerald-500 transition-all"
                          style={{ width: `${practicePct}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => openLesson(m)}
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-sky-300"
                  >
                    <BookOpen className="w-3.5 h-3.5" />
                    Aula (2 min)
                  </button>
                  <button
                    type="button"
                    onClick={() => openPractice(m)}
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
                  >
                    <Play className="w-3.5 h-3.5" />
                    Praticar
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  // ==================== AULA DEMONSTRATIVA (2 MIN) ====================
  if (viewMode === 'lesson' && selectedMod) {
    const lesson = selectedMod.lesson;
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => setViewMode('list')}
            className="inline-flex items-center gap-1.5 text-xs text-slate-300 hover:text-white"
          >
            <ArrowLeft className="w-4 h-4" /> Voltar à Trilha
          </button>
          <span className="text-xs px-2.5 py-1 rounded-full bg-sky-950 border border-sky-700 text-sky-300 font-semibold">
            Aula Demonstrativa • {lesson.duration}
          </span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-5">
          <div>
            <div className="text-xs text-emerald-400 font-bold uppercase mb-1">
              Módulo {selectedMod.number} — {selectedMod.short_title}
            </div>
            <h2 className="text-xl font-bold text-slate-100 mb-2">{lesson.headline}</h2>
            <ul className="space-y-1.5 text-sm text-slate-300 list-disc pl-5">
              {lesson.bullets.map((b, i) => (
                <li key={i}>{b}</li>
              ))}
            </ul>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
            {/* Visual: Matriz 13x13 OU Demonstração Pós-Flop */}
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4">
              {lesson.type === 'matrix' ? (
                lessonMatrix ? (
                  <RangeMatrix13x13
                    matrix={lessonMatrix.matrix}
                    summary={lessonMatrix.summary}
                    title={`${lessonMatrix.format_label} • ${lessonMatrix.scenario} • ${lessonMatrix.position}`}
                    compact
                  />
                ) : (
                  <div className="py-12 text-center text-xs text-slate-400 animate-pulse">
                    Carregando matriz 13×13...
                  </div>
                )
              ) : (
                <div className="space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-300">
                    Demonstração Visual de Cartas & Outs
                  </h4>
                  <div className="poker-felt rounded-xl p-4 border border-emerald-900 space-y-3">
                    <div>
                      <div className="text-[11px] text-emerald-200/80 mb-1">Bordo</div>
                      <CardRow cards={lesson.demo_cards.board} size="compact" />
                    </div>
                    <div>
                      <div className="text-[11px] text-emerald-200/80 mb-1">Sua Mão</div>
                      <CardRow cards={lesson.demo_cards.hero} size="compact" />
                    </div>
                    <div className="text-xs bg-slate-950/75 rounded-lg p-2.5 border border-emerald-800/50 text-emerald-200">
                      {lesson.demo_cards.outs_hint}
                    </div>
                    <div className="text-xs font-mono text-amber-300">
                      {lesson.demo_cards.formula_summary}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Exemplo Resolvido Comentado */}
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-300 uppercase">
                <Sparkles className="w-3.5 h-3.5" /> Exemplo Resolvido
              </div>
              <h3 className="text-base font-bold text-slate-100">{lesson.worked_example.title}</h3>
              <p className="text-xs text-slate-400">{lesson.worked_example.context}</p>
              <div className="flex flex-wrap items-center gap-4 py-2">
                <div>
                  <span className="block text-[10px] text-slate-400 mb-1">Herói</span>
                  <CardRow cards={lesson.worked_example.cards} size="compact" />
                </div>
                {lesson.worked_example.board.length > 0 && (
                  <div>
                    <span className="block text-[10px] text-slate-400 mb-1">Bordo</span>
                    <CardRow cards={lesson.worked_example.board} size="compact" />
                  </div>
                )}
              </div>
              <ul className="space-y-1 text-xs text-slate-300 list-disc pl-5">
                {lesson.worked_example.math_notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
              <div className="p-2.5 rounded-lg bg-emerald-950/60 border border-emerald-700/60 text-xs font-bold text-emerald-300">
                {lesson.worked_example.conclusion}
              </div>
            </div>
          </div>

          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleMarkLessonDone}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm transition"
            >
              Concluir Aula e Ir para Prática <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ==================== PRÁTICA / TREINO INFINITO (DRILL) ====================
  const isDrill = viewMode === 'drill';
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setViewMode('list')}
          className="inline-flex items-center gap-1.5 text-xs text-slate-300 hover:text-white"
        >
          <ArrowLeft className="w-4 h-4" /> Voltar à Trilha
        </button>

        {isDrill && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={drillModule}
              onChange={(e) => {
                setDrillModule(e.target.value);
                setDrillPosition('');
                fetchSpot(e.target.value, true, '');
              }}
              className="px-2.5 py-1.5 text-xs rounded-lg bg-slate-900 border border-slate-700 text-slate-100"
            >
              {modules.map((m) => (
                <option key={m.id} value={m.id}>
                  Mód. {m.number}: {m.short_title}
                </option>
              ))}
            </select>
            {['mod1_rfi', 'mod2_blinds', 'mod3_3bet', 'mod6_short_stack'].includes(drillModule) && (
              <select
                value={drillPosition}
                onChange={(e) => {
                  setDrillPosition(e.target.value);
                  fetchSpot(drillModule, true, e.target.value);
                }}
                className="px-2.5 py-1.5 text-xs rounded-lg bg-slate-900 border border-slate-700 text-slate-100"
              >
                <option value="">Todas Posições</option>
                <option value="UTG">UTG</option>
                <option value="HJ">HJ</option>
                <option value="CO">CO</option>
                <option value="BTN">BTN</option>
                <option value="SB">SB</option>
                <option value="BB">BB</option>
              </select>
            )}
            <span className="inline-flex items-center gap-1 text-xs font-bold px-2.5 py-1 rounded-full bg-amber-950/70 border border-amber-700/60 text-amber-300">
              <InfinityIcon className="w-3.5 h-3.5" /> Drill Infinito
            </span>
          </div>
        )}
      </div>

      {loadingSpot && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-sm text-slate-400 animate-pulse">
          Gerando spot procedural...
        </div>
      )}

      {!loadingSpot && spot && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* Mesa e Decisão */}
          <div className="lg:col-span-7 space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
              {/* CABEÇALHO 100% NEUTRO — ZERO SPOILER */}
              <div className="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between gap-2">
                <span className="text-sm font-bold text-slate-100">{spot.context_header}</span>
                {feedback && (
                  <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-950 border border-emerald-700 text-emerald-300">
                    {feedback.concept_tag}
                  </span>
                )}
              </div>

              {/* Mesa de Feltro */}
              <div className="poker-felt p-5 flex flex-col items-center gap-4 min-h-[250px] justify-center">
                <div className="flex flex-wrap items-center justify-center gap-3 text-xs">
                  <span className="px-2.5 py-1 rounded-full bg-slate-950/75 border border-emerald-800/70 text-emerald-100">
                    Pote: <strong>{spot.pot_bb}bb</strong>
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-slate-950/75 border border-emerald-800/70 text-emerald-100">
                    Stack Efetivo: <strong>{spot.effective_stack_bb}bb</strong>
                  </span>
                  {spot.math_metrics?.spr != null && (
                    <span className="px-2.5 py-1 rounded-full bg-slate-950/75 border border-emerald-800/70 text-amber-300">
                      SPR: <strong>{spot.math_metrics.spr}</strong>
                    </span>
                  )}
                  {spot.bet_to_call_bb > 0 && (
                    <span className="px-2.5 py-1 rounded-full bg-rose-950/80 border border-rose-700/70 text-rose-200">
                      Pagar: <strong>{spot.bet_to_call_bb}bb</strong>
                    </span>
                  )}
                </div>

                {spot.board_cards?.length > 0 && (
                  <div className="flex flex-col items-center gap-1">
                    <span className="text-[10px] uppercase tracking-wider text-emerald-200/70">Bordo</span>
                    <CardRow cards={spot.board_cards} size="normal" emptySlots={5} />
                  </div>
                )}

                <div className="flex flex-col items-center gap-1 mt-1">
                  <span className="text-[10px] uppercase tracking-wider text-emerald-200/70">
                    Sua Mão ({spot.hero_position})
                  </span>
                  <CardRow cards={spot.hero_cards} size="lg" />
                </div>
              </div>

              {/* Prompt + Botões de Decisão */}
              <div className="p-4 space-y-3">
                <p className="text-sm text-slate-200 font-medium">{spot.prompt}</p>
                <div className="flex flex-wrap gap-2">
                  {spot.options.map((opt) => {
                    let cls =
                      'px-5 py-2.5 rounded-lg font-bold text-sm border transition flex-1 min-w-[100px] ';
                    if (!feedback) {
                      cls += 'bg-slate-800 hover:bg-emerald-600 border-slate-700 hover:border-emerald-400 text-slate-100';
                    } else if (opt === feedback.correct_action) {
                      cls += 'bg-emerald-600 border-emerald-300 text-white shadow-lg';
                    } else if (opt === feedback.chosen_action && !feedback.is_correct) {
                      cls += 'bg-rose-700 border-rose-400 text-white';
                    } else {
                      cls += 'bg-slate-900 border-slate-800 text-slate-500';
                    }
                    return (
                      <button
                        key={opt}
                        type="button"
                        disabled={!!feedback || submitting}
                        onClick={() => handleAnswer(opt)}
                        className={cls}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>

                {/* Cards matemáticos pós-flop */}
                {spot.category === 'postflop' && (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2">
                    <MetricCard label="SPR" value={spot.math_metrics?.spr} />
                    <MetricCard
                      label="Pot Odds"
                      value={spot.math_metrics?.pot_odds_pct != null ? `${spot.math_metrics.pot_odds_pct}%` : '—'}
                    />
                    <MetricCard
                      label="MDF"
                      value={spot.math_metrics?.mdf_pct != null ? `${spot.math_metrics.mdf_pct}%` : '—'}
                    />
                    <MetricCard
                      label="Equidade (vs Range)"
                      value={
                        feedback
                          ? `${spot.math_metrics?.equity_pct}%`
                          : 'Responda p/ ver'
                      }
                      accent={!!feedback}
                    />
                  </div>
                )}
              </div>
            </div>

            {feedback && (
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={() => fetchSpot(isDrill ? drillModule : selectedMod.id, isDrill, drillPosition)}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm"
                >
                  Próximo Spot <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>

          {/* Coluna Direita: Feedback, Mini-Matriz 13x13 ou Outs Visuais + Coach IA */}
          <div className="lg:col-span-5 space-y-4">
            {!feedback ? (
              <div className="bg-slate-900/60 border border-dashed border-slate-700 rounded-xl p-6 text-center text-xs text-slate-400">
                Escolha sua ação à esquerda para revelar o conceito, a matemática exata e o gabarito visual (matriz 13×13 ou outs).
              </div>
            ) : (
              <>
                <div
                  className={`rounded-xl p-4 border ${
                    feedback.is_correct
                      ? 'bg-emerald-950/50 border-emerald-600/70'
                      : 'bg-rose-950/40 border-rose-600/70'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-1.5">
                    {feedback.is_correct ? (
                      <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    ) : (
                      <XCircle className="w-5 h-5 text-rose-400" />
                    )}
                    <h4 className="font-bold text-sm text-slate-100">
                      {feedback.is_correct
                        ? `Correto! (${feedback.correct_action})`
                        : `Incorreto — você marcou ${feedback.chosen_action}, o ideal é ${feedback.correct_action}`}
                    </h4>
                  </div>
                  <div className="coach-md text-xs text-slate-200">
                    <ReactMarkdown>{feedback.explanation}</ReactMarkdown>
                  </div>
                </div>

                {/* Mini-Matriz 13x13 Pós-Resposta (Pré-Flop) */}
                {feedback.matrix_review && (
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                    <RangeMatrix13x13
                      matrix={feedback.matrix_review.matrix}
                      highlightHand={feedback.matrix_review.highlight_hand}
                      summary={feedback.matrix_review.summary}
                      title={`Range Correto: ${feedback.matrix_review.position}`}
                      compact
                    />
                  </div>
                )}

                {/* Outs Visuais (Pós-Flop) */}
                {feedback.outs?.total_outs > 0 && (
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 space-y-2">
                    <div className="text-xs font-bold text-amber-300">
                      Outs Visuais ({feedback.outs.summary})
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {feedback.outs.outs.map((o) => (
                        <PlayingCard key={o.card} card={o.card} size="mini" />
                      ))}
                    </div>
                  </div>
                )}

                <MarkdownCoachCard
                  response={coachResp}
                  loading={coachLoading}
                  onAsk={handleAskCoach}
                  askLabel="Análise do Coach IA"
                />
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value, accent = false }) {
  return (
    <div
      className={`rounded-lg p-2.5 border text-center ${
        accent ? 'bg-emerald-950/60 border-emerald-700/70' : 'bg-slate-950 border-slate-800'
      }`}
    >
      <div className="text-[10px] uppercase tracking-wider text-slate-400">{label}</div>
      <div className={`text-sm font-bold ${accent ? 'text-emerald-300' : 'text-slate-100'}`}>
        {value ?? '—'}
      </div>
    </div>
  );
}
