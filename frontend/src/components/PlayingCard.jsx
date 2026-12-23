import React from 'react';

const SUIT_META = {
  s: { symbol: '♠', bg: 'bg-slate-800 border-slate-500 text-slate-100', badge: 'text-slate-100' },
  h: { symbol: '♥', bg: 'bg-red-950/90 border-red-500/80 text-red-100', badge: 'text-red-400' },
  d: { symbol: '♦', bg: 'bg-sky-950/90 border-sky-500/80 text-sky-100', badge: 'text-sky-400' },
  c: { symbol: '♣', bg: 'bg-emerald-950/90 border-emerald-500/80 text-emerald-100', badge: 'text-emerald-400' },
};

const SIZE_CLASSES = {
  mini: 'w-7 h-9 text-xs rounded',
  compact: 'w-10 h-14 text-sm rounded-md',
  normal: 'w-14 h-20 text-lg rounded-lg',
  lg: 'w-16 h-24 text-xl rounded-xl',
};

export function PlayingCard({ card, size = 'normal', dimmed = false, selected = false, onClick }) {
  if (!card || card.length < 2) {
    return (
      <div
        className={`${SIZE_CLASSES[size]} border border-dashed border-slate-600/70 bg-slate-900/40 flex items-center justify-center text-slate-600`}
      >
        ?
      </div>
    );
  }
  const rank = card[0].toUpperCase();
  const suit = card[1].toLowerCase();
  const meta = SUIT_META[suit] || SUIT_META.s;

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={!onClick}
      className={[
        SIZE_CLASSES[size],
        meta.bg,
        'border-2 font-bold flex flex-col items-center justify-between p-1 shadow-md select-none transition-transform',
        onClick ? 'cursor-pointer hover:-translate-y-0.5' : 'cursor-default',
        dimmed ? 'opacity-30' : '',
        selected ? 'ring-2 ring-amber-400 scale-105' : '',
      ].join(' ')}
    >
      <span className="leading-none self-start">{rank}</span>
      <span className={`${meta.badge} leading-none ${size === 'mini' ? 'text-[10px]' : 'text-xl'}`}>
        {meta.symbol}
      </span>
    </button>
  );
}

export function CardRow({ cards = [], size = 'normal', emptySlots = 0 }) {
  const placeholders = Math.max(0, emptySlots - cards.length);
  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      {cards.map((c, idx) => (
        <PlayingCard key={`${c}-${idx}`} card={c} size={size} />
      ))}
      {Array.from({ length: placeholders }).map((_, i) => (
        <PlayingCard key={`empty-${i}`} size={size} />
      ))}
    </div>
  );
}
