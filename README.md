# 🏆 QuadraTech

## 📖 Sobre o Projeto

O **QuadraTech** é um sistema web de gestão e agendamento esportivo desenvolvido para instituições de ensino, clubes e centros esportivos. Ele centraliza, em uma única plataforma, a operação que hoje é feita com papel, planilhas e mensagens trocadas em aplicativos de conversa.

### O problema

Em instituições de ensino, a gestão esportiva enfrenta dores recorrentes:

- **Conflitos de reserva** — sem validação automática entre local, usuário e turma.
- **Perda de materiais** — sem rastreabilidade de uso, devolução e avaria.
- **Comunicação fragmentada** — avisos circulam por canais informais, sem registro nem expiração.
- **Ausência de visão consolidada** — a diretoria não tem dashboard nem auditoria.
- **Dependência de conhecimento tácito** — operação depende da memória de pessoas-chave.

### A solução

O QuadraTech centraliza tudo em um único sistema:

- ✅ **Reservas** com validação de conflitos (local, usuário, turma), avulsas, de turma, recorrentes em lote e exceções.
- ✅ **Controle de inventário** com uso transacional, devolução automática, confirmação antecipada e reporte de perda/avaria.
- ✅ **Avisos e ocorrências** com tipo, duração, expiração automática e vínculo opcional a locais.
- ✅ **Dashboard** com métricas diárias e atividades recentes.
- ✅ **Auditoria** de ações críticas via `ActivityLog`.
- ✅ **Perfis de acesso** (ADMIN, DIRECTOR, TEACHER, SUPPORT) com matriz de permissões bem definida.
- ✅ **Relatórios** exportáveis em CSV/XLSX.
- ✅ **Integração com calendários** via `.ics` e assinatura webcal.
- ✅ **Help center** interno para suporte ao usuário.
- ✅ **Notificações** por e-mail transacional.

---

## 🎯 Perfis de Acesso

| Perfil | Descrição | Principais permissões |
|---|---|---|
| **ADMIN** | Responsável técnico e administrativo | Gerencia usuários (incluindo ADMIN/DIRECTOR), papéis, configurações e todo o sistema |
| **DIRECTOR** | Responsável pela operação pedagógica | Gerencia TEACHER/SUPPORT, locais, turmas, materiais, avisos e help center |
| **TEACHER** | Professor (usuário mais frequente) | Cria reservas (de turma, avulsas, exceções), reporta problemas, edita próprio perfil |
| **SUPPORT** | Suporte operacional | Ajuda professores, gerencia manutenção, help center e logs; **não** gerencia usuários |

A matriz completa de permissões está no SRS (Documento 1).

---

## 🛠 Stack Tecnológica

### Backend

| Tecnologia | Versão | Função |
|---|---|---|
| Python | 3.11 | Linguagem |
| Django | 5.2 | Framework web |
| Django REST Framework | 3.17 | API REST |
| SimpleJWT | 5.5 | Autenticação JWT (cookie HttpOnly) |
| drf-spectacular | 0.29 | OpenAPI 3.0 / Swagger |
| PostgreSQL | 15 | Banco de dados |
| Redis | 7 | Cache / broker Celery |
| Celery + Beat | 5.6 | Tasks assíncronas e periódicas |
| MinIO | latest | Object storage (S3-compatible) |
| Mailpit | latest | SMTP de desenvolvimento |
| Sentry SDK | 2.19 | Error tracking |
| Gunicorn | latest | WSGI server |
| django-filter | latest | Filtros de queryset |
| django-cors-headers | 4.9 | CORS |
| python-decouple | 3.8 | Variáveis de ambiente |
| Pillow | 11.1 | Processamento de imagens |
| boto3 + django-storages | latest | Integração MinIO/S3 |

### Frontend

| Tecnologia | Versão | Função |
|---|---|---|
| React | 19 | UI |
| TypeScript | 5 | Tipagem |
| Vite | 6+ | Build tool |
| React Router | 6+ | Roteamento |
| TanStack Query | 5 | Estado servidor / cache |
| Axios | 1.x | Cliente HTTP |
| Tailwind CSS | 4 | Estilização (migração em andamento) |
| Styled Components | 6 | Estilização (páginas legadas) |
| Vitest + RTL | latest | Testes |

### Infraestrutura

- **Docker + Docker Compose** — ambiente reproduzível.
- **GitHub Actions** — CI (lint, tests, build, migrations check).

---

## 🏗 Arquitetura

O QuadraTech é organizado em **serviços Docker** independentes, comunicando-se por rede interna:

```text
┌─────────────────────────────────────────────────────────────┐
│                      Usuário (browser)                      │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP
┌─────────────────────────▼───────────────────────────────────┐
│                  Frontend (React + Vite)                     │
│                      localhost:5173                         │
└─────────────────────────┬───────────────────────────────────┘
                          │ REST (cookies HttpOnly)
┌─────────────────────────▼───────────────────────────────────┐
│                Backend (Django + DRF + Gunicorn)             │
│                      localhost:8000                          │
├──────────────────┬──────────────────┬───────────────────────┤
│    PostgreSQL    │      Redis       │         MinIO         │
│   localhost:5432 │  localhost:6379  │ localhost:9000/9001   │
│                  │                  │                       │
│                  │  Celery Worker   │                       │
│                  │  Celery Beat     │      Mailpit          │
│                  │                  │  localhost:1025/8025  │
└──────────────────┴──────────────────┴───────────────────────┘
```

### Apps Django

| App | Responsabilidade |
|---|---|
| `apps.users` | Autenticação, usuários, papéis, permissões, avatar |
| `apps.venues` | Locais/quadras, tipos, status |
| `apps.classes` | Turnos e turmas |
| `apps.reservations` | Reservas, calendário, recorrência, materiais |
| `apps.materials` | Inventário de materiais |
| `apps.notices` | Avisos e ocorrências |
| `apps.dashboard` | Métricas agregadas |
| `apps.activity_logs` | Auditoria de ações |
| `apps.help_center` | Help center (artigos e categorias) |
| `core` | Authentication (cookie JWT), pagination, exceções, utils |

---

## 📦 Estrutura do Projeto

```text
quadratech/
├── .github/
│   └── workflows/
│       └── ci.yml                 # Pipeline CI (BE + FE)
├── backend/
│   ├── apps/
│   │   ├── activity_logs/
│   │   ├── classes/
│   │   ├── dashboard/
│   │   ├── help_center/
│   │   ├── materials/
│   │   ├── notices/
│   │   ├── reservations/
│   │   ├── users/
│   │   └── venues/
│   ├── config/
│   │   ├── settings.py            # Configurações Django
│   │   ├── urls.py                # Rotas raiz
│   │   ├── celery.py              # Config Celery
│   │   └── views.py               # Health check
│   ├── core/
│   │   ├── authentication.py      # CookieJWTAuthentication
│   │   └── pagination.py          # Paginação padrão
│   ├── services/                  # Serviços de domínio
│   ├── docker-compose.yml         # Stack de dev
│   ├── Dockerfile                 # Imagem Python
│   ├── requirements.txt
│   ├── pyproject.toml             # Config ruff
│   ├── .env.example               # Modelo de variáveis
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/            # UI components
│   │   │   └── ui/                # Button, Input, Modal, etc.
│   │   ├── contexts/              # AuthContext
│   │   ├── hooks/                 # useLogin, useCurrentUser, etc.
│   │   ├── layouts/               # DefaultLayout
│   │   ├── lib/                   # api.ts, pagination.ts, cn.ts
│   │   ├── pages/                 # Páginas (Login, Dashboard, etc.)
│   │   ├── services/              # authService, venuesService
│   │   ├── styles/                # index.css (Tailwind)
│   │   ├── types/                 # Tipos TypeScript
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── postman/                       # Coleção de API
└── README.md
```

---

## 🚀 Como Rodar

### Pré-requisitos

- **Docker Desktop** 4.x+ com **Docker Compose v2** (para backend).
- **Node.js** 20+ e **npm** 10+ (para frontend).
- **Git**.
- **Python 3.11** (opcional — apenas se quiser rodar o backend fora do Docker).

Verifique:

```bash
docker --version         # Docker version 24.x+
docker compose version   # Docker Compose version v2.x+
node --version           # v20.x
npm --version            # 10.x
```

### 1. Clonar o repositório

```bash
git clone https://github.com/SEU_USUARIO/quadratech.git
cd quadratech
```

### 2. Configurar o backend

```bash
cd backend
cp .env.example .env
```

Os defaults funcionam para desenvolvimento local. Se precisar ajustar, edite o `.env`:

```env
SECRET_KEY=change-me-in-production-please
DEBUG=True
FRONTEND_URL=http://localhost:5173
POSTGRES_DB=quadratech
POSTGRES_USER=quadratech
POSTGRES_PASSWORD=quadratech
POSTGRES_HOST=db
POSTGRES_PORT=5432
REDIS_URL=redis://redis:6379/0
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_BUCKET=quadratech
MINIO_ENDPOINT=http://minio:9000
MINIO_PUBLIC_URL=http://localhost:9000
EMAIL_HOST=mailpit
EMAIL_PORT=1025
```

> ⚠️ Em produção, troque `SECRET_KEY`, `POSTGRES_PASSWORD`, `MINIO_ROOT_PASSWORD` e configure `SENTRY_DSN`.

### 3. Subir o backend com Docker Compose

```bash
docker compose up -d --build
```

Isso vai subir 8 serviços:

| Serviço | Função |
|---|---|
| `db` | PostgreSQL 15 |
| `redis` | Redis 7 (broker Celery + cache) |
| `minio` | Object storage |
| `minio-init` | Cria o bucket quadratech (roda uma vez e sai) |
| `mailpit` | SMTP de desenvolvimento + Web UI |
| `web` | Django + Gunicorn (API em localhost:8000) |
| `worker` | Celery worker |
| `beat` | Celery beat (agenda tasks periódicas) |

Verificar saúde:

```bash
docker compose ps
# Todos devem estar "Up (healthy)" — exceto minio-init que fica "Exited (0)"
```

Acompanhar logs:

```bash
docker compose logs -f web
# Aguarde: "Listening at: http://0.0.0.0:8000 (PID: ...)"
```

### 4. Criar o usuário administrador

Como o `createsuperuser` padrão do Django não preenche todos os campos obrigatórios do modelo `User` (`position`, `telephone`, `role`), use o shell:

```bash
docker compose exec web python manage.py shell -c "
from apps.users.models import User
User.objects.create_superuser(
    email='admin@quadratech.local',
    password='admin123',
    name='Administrador',
    role='ADMIN',
    position='Administrador',
    telephone='11999999999',
)
print('✓ Superuser criado')
"
```

Credenciais criadas:

- **E-mail:** `admin@quadratech.local`
- **Senha:** `admin123`

> ⚠️ Troque a senha em produção. E-mails e telefones devem ser únicos no sistema.

### 5. Configurar e subir o frontend

Em outro terminal:

```bash
cd frontend
cp .env.example .env
# O default VITE_API_URL=http://localhost:8000/api funciona para dev
npm install
npm run dev
```

Saída esperada:

```text
VITE vX.X.X ready in XXX ms
➜ Local: http://localhost:5173/
```

### 6. Acessar o sistema

| Serviço | URL | Credenciais |
|---|---|---|
| Frontend | http://localhost:5173 | admin@quadratech.local / admin123 |
| API (Swagger UI) | http://localhost:8000/api/docs/ | mesmas do frontend |
| API Schema (OpenAPI) | http://localhost:8000/api/schema/ | — |
| Django Admin | http://localhost:8000/admin/ | admin@quadratech.local / admin123 |
| Health Check | http://localhost:8000/api/health/ | — |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |
| Mailpit (Web UI) | http://localhost:8025 | — (captura e-mails) |

### 🔌 Serviços e Portas

| Serviço | Porta | Descrição |
|---|---|---|
| Frontend (Vite) | 5173 | Dev server |
| Backend (Gunicorn) | 8000 | API REST |
| Django Admin | 8000/admin/ | Painel administrativo |
| Swagger UI | 8000/api/docs/ | Documentação interativa |
| Health Check | 8000/api/health/ | Status do sistema |
| PostgreSQL | 5432 | Banco de dados |
| Redis | 6379 | Broker / cache |
| MinIO API | 9000 | S3-compatible |
| MinIO Console | 9001 | Web UI |
| Mailpit SMTP | 1025 | Servidor SMTP |
| Mailpit Web UI | 8025 | Caixa de e-mails capturados |

### 🔑 Credenciais de Desenvolvimento

| Serviço | Usuário | Senha |
|---|---|---|
| Django Admin (superuser) | admin@quadratech.local | admin123 |
| MinIO Console | minioadmin | minioadmin |
| PostgreSQL | quadratech | quadratech |

> ⚠️ Essas credenciais são apenas para desenvolvimento. Nunca use em produção.

---

## 🧪 Como Rodar Testes

### Backend (Docker)

```bash
# Todos os testes
docker compose exec web python manage.py test

# Só um app
docker compose exec web python manage.py test apps.users

# Só uma subpasta
docker compose exec web python manage.py test apps.users.tests.views
```

### Backend (local — fora do Docker)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py test
```

Requer PostgreSQL e Redis rodando localmente.

### Frontend

```bash
cd frontend
npm test               # Rodar uma vez
npm run test:watch     # Modo watch (desenvolvimento)
```

### Lint

```bash
# Backend (ruff)
cd backend
pip install ruff==0.7.4
ruff check .

# Frontend (eslint)
cd frontend
npm run lint
```

### CI

O pipeline roda automaticamente em todo push para `main` ou `develop` e em todo PR, com 7 jobs:

1. Backend · Lint (ruff)
2. Backend · Migrations check
3. Backend · Tests (com PostgreSQL e Redis)
4. Backend · Docker build
5. Frontend · Lint
6. Frontend · Tests
7. Frontend · Build

Ver histórico em: https://github.com/Enzo1rocha/quadratech/actions

---

## 📚 Documentação

O projeto tem três documentos que contam a história completa:

| Documento | Conteúdo |
|---|---|
| SRS v1.0 | Especificação de Requisitos de Software (RF, RN, RNF, CA, modelo de dados, contratos de API) |
| Escopo e Objetivos v1.0 | Problema, objetivos, entregáveis, premissas, restrições, roadmap |
| Texto Longo do Projeto v1.0 | Narrativa executiva e técnica — a história do projeto |

Os documentos vivem em `docs/` no repositório (formato Markdown) e no Google Drive do autor (formato `.docx`).

---

## 🐛 Troubleshooting

### The "version" is obsolete no docker compose

**Causa:** docker-compose v2+ ignora a linha `version: '3.9'`.

**Fix:** remova a linha `version` do `docker-compose.yml`.

### The "XXX" variable is not set no docker compose

**Causa:** alguma linha do `.env` tem `$VARIABLE` (que é interpretado como interpolação).

**Fix:** escape com `$$` (ex.: `SOME_VAR=valor$$literal`) ou remova o `$`.

### createsuperuser falha com IntegrityError

**Causa:** `createsuperuser` não preenche `position`, `telephone` e `role` (obrigatórios no modelo `User`).

**Fix:** use o shell do Django (seção Criar o usuário administrador acima).

### Frontend não conecta na API (CORS)

**Causa:** `FRONTEND_URL` no `.env` do backend precisa ser exatamente a URL do frontend (incluindo porta).

**Fix:** verifique `FRONTEND_URL=http://localhost:5173` no `backend/.env`.

### Login retorna 401 mesmo com credenciais corretas

**Causa:** cookies não estão sendo enviados. O backend usa `CookieJWTAuthentication`, que lê o cookie `access_token`.

**Fix:** confirme `withCredentials: true` no Axios do frontend (já configurado em `lib/api.ts`).

### MinIO não cria o bucket

**Causa:** `minio-init` falhou antes do MinIO ficar pronto.

**Fix:**

```bash
docker compose logs minio-init
# Se "connection refused", aguarde o healthcheck e rode:
docker compose up -d minio minio-init
```

### ALLOWED_HOSTS rejeita o host

**Causa:** `settings.py` tem `ALLOWED_HOSTS = []` (hardcoded). Isso funciona para localhost, mas não para IPs/domínios externos.

**Fix:** em produção, ajuste `ALLOWED_HOSTS` no `settings.py` ou passe via env.

### Testes falham com "redis error" no health check

**Causa:** ambiente de teste não tem Redis. O `HealthCheckTests` precisa do cache.

**Fix:** já configurado `LocMemCache` em modo de teste (bloco `if TESTING` no `settings.py`).

## v1.0 (em desenvolvimento)

## 👤 Autor

**Enzo** — desenvolvimento, arquitetura, documentação.