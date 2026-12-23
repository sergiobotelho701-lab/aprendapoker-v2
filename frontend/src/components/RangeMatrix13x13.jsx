import React, { useMemo, useRef, useState } from 'react';

const RANKS_DESC = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'];

const ACTION_COLORS = {
  Raise: 'bg-emerald-600/90 text-white border-emerald-400/50',
  '3-Bet': 'bg-rose-600/90 text-white border-rose-400/50',
  '4-Bet': 'bg-purple-600/90 text-white border-purple-400/50',
  'All-in': 'bg-amber-600/90 text-white border-amber-400/50',
  Call: 'bg-sky-600/85 text-white border-sky-400/50',
  Fold: 'bg-slate-800/70 text-slate-400 border-slate-700/60',
  Selected: 'bg-emerald-500/90 text-slate-950 font-bold border-emerald-300',
};

function coordsToClass(row, col) {
  if (row === col) return `${RANKS_DESC[row]}${RANKS_DESC[col]}`;
  if (row < col) return `${RANKS_DESC[row]}${RANKS_DESC[col]}s`;
  return `${RANKS_DESC[col]}${RANKS_DESC[row]}o`;
}

function combosForClass(hc) {
  if (hc.length === 2) return 6;
  if (hc.endsWith('s')) return 4;
  return 12;
}

export function RangeMatrix13x13({
  matrix = {},
  highlightHand = null,
  compact = false,
  interactive = false,
  selectedSet = null,
  onToggleSet = null,
  summary = null,
  title = '',
}) {
  const [hovered, setHovered] = useState(null);
  const draggingRef = useRef(false);
  const dragModeRef = useRef(true);

  const cells = useMemo(() => {
    const out = [];
    for (let r = 0; r < 13; r++) {
      for (let c = 0; c < 13; c++) {
        const hc = coordsToClass(r, c);
        out.push({ r, c, hc, combos: combosForClass(hc) });
      }
    }
    return out;
  }, []);

  const applyToggle = (hc, addMode) => {
    if (!interactive || !onToggleSet || !selectedSet) return;
    const next = new Set(selectedSet);
    if (addMode) next.add(hc);
    else next.delete(hc);
    onToggleSet(next);
  };

  return (
    <div
      className="w-full select-none"
      onMouseUp={() => {
        draggingRef.current = false;
      }}
      onMouseLeave={() => {
        draggingRef.current = false;
        setHovered(null);
      }}
    >
      {(title || summary) && (
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          {title && <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wide">{title}</h4>}
          {summary?.actions && (
            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              {summary.actions.map((a) => (
                <span
                  key={a.action}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200"
                >
                  <span
                    className={`w-2 h-2 rounded-sm ${
                      (ACTION_COLORS[a.action] || 'bg-slate-600').split(' ')[0]
                    }`}
                  />
                  {a.action}: <strong>{a.pct}%</strong> ({a.combos})
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      <div
        className={`grid grid-cols-13 gap-[2px] w-full ${
          compact ? 'max-w-[390px]' : 'max-w-[540px]'
        } bg-slate-950 p-1 rounded-lg border border-slate-800`}
        style={{ gridTemplateColumns: 'repeat(13, minmax(0, 1fr))' }}
      >
        {cells.map(({ hc, combos }) => {
          const isSelected = interactive && selectedSet?.has(hc);
          const action = interactive ? (isSelected ? 'Selected' : 'Fold') : matrix[hc] || 'Fold';
          const isHighlight = highlightHand && highlightHand === hc;
          const colorCls = ACTION_COLORS[action] || ACTION_COLORS.Fold;

          return (
            <div
              key={hc}
              onMouseEnter={() => {
                setHovered({ hc, combos, action: interactive ? (isSelected ? 'No Range' : 'Fora') : action });
                if (interactive && draggingRef.current) {
                  applyToggle(hc, dragModeRef.current);
                }
              }}
              onMouseDown={(e) => {
                if (!interactive) return;
                e.preventDefault();
                draggingRef.current = true;
                dragModeRef.current = !isSelected;
                applyToggle(hc, dragModeRef.current);
              }}
              className={[
                'aspect-square flex items-center justify-center rounded-[2px] border leading-none transition-all',
                compact ? 'text-[8px] sm:text-[9px]' : 'text-[9px] sm:text-[11px]',
                colorCls,
                interactive ? 'cursor-pointer hover:brightness-110' : 'cursor-default',
                isHighlight ? 'ring-2 ring-amber-300 z-10 scale-110 font-extrabold shadow-lg' : '',
              ].join(' ')}
              title={`${hc} (${combos} combos) — ${action}`}
            >
              {hc}
            </div>
          );
        })}
      </div>

      {/* Tooltip / Status bar */}
      <div className="mt-1.5 min-h-[20px] flex items-center justify-between text-[11px] text-slate-400">
        {hovered ? (
          <span>
            Mão: <strong className="text-slate-100">{hovered.hc}</strong> •{' '}
            <strong className="text-slate-100">{hovered.combos}</strong> combos • Ação:{' '}
            <strong className="text-emerald-300">{hovered.action}</strong>
          </span>
        ) : (
          <span>
            {interactive
              ? 'Clique ou arraste nas células para montar o range do vilão.'
              : 'Passe o mouse sobre uma célula para ver combos e ação.'}
          </span>
        )}
        {highlightHand && (
          <span className="text-amber-300 font-semibold">Destaque: {highlightHand}</span>
        )}
      </div>
    </div>
  );
}
