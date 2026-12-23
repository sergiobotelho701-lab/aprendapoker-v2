import React, { useState } from 'react';
import { BookOpenCheck, Cpu, AlertTriangle, FlaskConical } from 'lucide-react';
import { TrackTab } from './components/TrackTab.jsx';
import { ExplorerTab } from './components/ExplorerTab.jsx';
import { MistakesTab } from './components/MistakesTab.jsx';
import { LabTab } from './components/LabTab.jsx';

const TABS = [
  { id: 'track', label: 'Trilha', icon: BookOpenCheck },
  { id: 'explorer', label: 'Explorador (Ranges & MC)', icon: Cpu },
  { id: 'mistakes', label: 'Revisar Erros', icon: AlertTriangle },
  { id: 'lab', label: 'Laboratório', icon: FlaskConical },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('track');

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 bg-slate-950/95 backdrop-blur border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-600 flex items-center justify-center font-black text-white shadow">
              ♠
            </div>
            <div>
              <h1 className="text-base font-extrabold tracking-tight leading-none">
                AprendaPoker <span className="text-emerald-400">v2.0</span>
              </h1>
              <p className="text-[10px] text-slate-400">Matrizes 13×13 • Monte Carlo • Coach IA Resiliente</p>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5">
            {TABS.map(({ id, label, icon: Icon }) => {
              const active = activeTab === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setActiveTab(id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
                    active
                      ? 'bg-emerald-600 border-emerald-400 text-white shadow'
                      : 'bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-5">
        {activeTab === 'track' && <TrackTab />}
        {activeTab === 'explorer' && <ExplorerTab />}
        {activeTab === 'mistakes' && <MistakesTab />}
        {activeTab === 'lab' && <LabTab />}
      </main>
    </div>
  );
}
