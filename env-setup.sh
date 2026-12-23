#!/usr/bin/env bash
set -euo pipefail

echo "=== [AprendaPoker] Iniciando setup do ambiente ==="
echo "Diretorio atual: $(pwd)"

# 1. Verifica runtimes base
command -v python3 >/dev/null 2>&1 || { echo "ERRO: python3 nao encontrado."; exit 1; }
command -v node >/dev/null 2>&1 || echo "AVISO: node nao encontrado (necessario para frontend Vite/React)."
command -v npm >/dev/null 2>&1 || echo "AVISO: npm nao encontrado."

# 2. Cria e atualiza ambiente virtual Python na raiz (.venv)
if [ ! -d ".venv" ]; then
  echo ">>> Criando virtualenv em .venv..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip --quiet

# 3. Instala dependencias Python (do projeto ou stack base da v1.0 se o repo ainda estiver vazio)
if [ -f "backend/requirements.txt" ]; then
  echo ">>> Instalando dependencias de backend/requirements.txt..."
  pip install -r backend/requirements.txt
elif [ -f "requirements.txt" ]; then
  echo ">>> Instalando dependencias de requirements.txt..."
  pip install -r requirements.txt
else
  echo ">>> Nenhum requirements.txt encontrado ainda. Pre-instalando stack base da v1.0..."
  pip install \
    fastapi \
    "uvicorn[standard]" \
    google-genai \
    python-dotenv \
    python-multipart \
    pytest \
    httpx
fi

# 4. Instala dependencias do Frontend (se ja existir)
if [ -f "frontend/package.json" ]; then
  echo ">>> Instalando dependencias do frontend/..."
  if [ -f "frontend/package-lock.json" ]; then
    (cd frontend && npm ci)
  else
    (cd frontend && npm install)
  fi
elif [ -f "package.json" ]; then
  echo ">>> Instalando dependencias Node na raiz..."
  if [ -f "package-lock.json" ]; then
    npm ci
  else
    npm install
  fi
else
  echo ">>> Nenhum package.json encontrado ainda (sera criado pelo agente na v1.0)."
fi

# 5. Prepara .env local sem sobrescrever configuracoes existentes e sem expor chaves
if [ ! -f ".env" ]; then
  if [ -f ".env.example" ]; then
    cp .env.example .env
    echo ">>> .env criado a partir de .env.example."
  else
    cat <<'EOF' > .env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
EOF
    echo ">>> .env padrao criado (preencha GEMINI_API_KEY via Secrets/variavel de ambiente)."
  fi
fi

# 6. Garante diretorio de dados para SQLite se necessario
mkdir -p data

# 7. Verificacao rapida
echo "=== Verificacao do ambiente ==="
python --version
pytest --version
if command -v node >/dev/null 2>&1; then
  node --version
  npm --version
fi

echo "=== [AprendaPoker] Setup concluido com sucesso ==="
