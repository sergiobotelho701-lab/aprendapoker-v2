# AprendaPoker v2.0

Plataforma de ensino de Texas Hold'em com **Micro-Aulas Demonstrativas**, **Matrizes de Range 13×13 Interativas**, **Simulador Visual de Monte Carlo (Mão vs. Range)**, **Gerador Procedural de Spots** e **Coach IA Resiliente com Fallback Determinístico Local**.

## Pilares Implementados

1. **Motor Matemático Corrigido (`backend/math_engine.py`)**
   - Avaliação exata 5/6/7 cartas com *card removal* real.
   - **River**: enumeração 100% exata contra cada combo do range do vilão.
   - **Turn**: enumeração exata sobre as 44 cartas restantes (ou MC estratificado ≥ 5.000 runs para ranges enormes).
   - **Flop / Pré-Flop**: Monte Carlo otimizado (5.000–10.000 iterações).
   - **Outs visuais** (`calculate_outs`), **SPR** (`effective_stack_current / current_pot`), **Pot Odds**, **MDF** e **EV do Call**.

2. **Sistema Pedagógico em 6 Módulos + Gerador Procedural (`backend/curriculum.py`, `backend/spot_generator.py`)**
   - Cabeçalhos **100% neutros (sem spoilers)** durante a decisão.
   - Fluxo **Aula Demonstrativa (2 min) → Prática** nos 6 módulos.
   - Matrizes 13×13 completas (21 charts, 169 classes = 1.326 combos cada) em `backend/ranges_data.json`.
   - Pré-flop com peso **70% em mãos de borda/fronteira** e **30% claras**.
   - **24 cenários pós-flop parametrizados** com permutação de naipes e cálculos ao vivo.
   - Modo **Treino Infinito (Drill)** e mini-matriz 13×13 pós-resposta.

3. **Explorador de Ranges & Monte Carlo (`frontend/src/components/ExplorerTab.jsx`)**
   - Visualizador 13×13 responsivo (`6-Max 100bb`, `3-Max 15bb`, `3-Max 10bb`).
   - Simulador Mão vs. Range com presets ou seleção por clique/arrasto na matriz, barra de equidade, distribuição de força, outs visuais e calculadora acoplada de Pot Odds (`+EV`/`-EV`).

4. **Coach IA Resiliente & Laboratório GGPoker (`backend/ai_coach.py`, `backend/hand_parser.py`)**
   - Renderização Markdown real via `react-markdown` (sem `**` crus).
   - **Zero hardcode de modelo**: lê `GEMINI_MODELS` do `.env` + preferências salvas no SQLite via `GET /api/ai/models`.
   - Retry com backoff exponencial (1s, 2.5s) para `503`/`429`, fallback automático para próximo modelo e **Coach Offline Determinístico** em 3 blocos.
   - Parser `.txt` GGPoker com **All-in EV na rua exata** e 4 tags automáticas de leak.

## Como Executar

### Backend (FastAPI)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

### Testes Automatizados
```bash
source .venv/bin/activate
pytest -v
```

### Build de Produção do Frontend
```bash
cd frontend
npm run build
```
