# WEBuilder

WEBuilder is a self-hosted AI website builder with a local FastAPI inference engine, an Express application server, a React/Vite builder UI, PostgreSQL-backed project history, Google OAuth, versioned publishing, failover-aware AI routing, and an infrastructure watchdog for auto-healing deployments.

## Feature Set

- Three local AI modes with no external AI API dependencies:
  - `Agentic`: multi-agent orchestration with layout, logic, style, and validation agents on top of a hybrid Mamba-Transformer backbone.
  - `Regular`: correctness-first transformer mode with deeper reasoning and self-critique loops.
  - `Efficiency`: pruned speed-optimized transformer mode with lightweight validation, also used as the final validation pass in Agentic mode.
- Adaptive Reasoning Machine (ARM) layer for critique, repair, and syntactic validation.
- FastAPI inference API with HTTP streaming and WebSocket streaming.
- Express application layer for auth, projects, releases, deployment, and AI failover routing.
- React builder UI with Monaco code editors, live preview iframe, deployment controls, and admin timeline + diff viewer.
- PostgreSQL-backed users, projects, generations, and release history.
- Primary/backup AI inference topology with watchdog restarts every 10 seconds.
- Railway-friendly deployment setup plus Docker Compose for local orchestration.

## Architecture

```text
                             +----------------------+
                             |   Google OAuth 2.0   |
                             |   (user identity)    |
                             +----------+-----------+
                                        |
                                        v
+------------------+          +---------+----------+          +------------------+
| React / Vite UI  | <------> | Express App Server | <------> | PostgreSQL       |
| Monaco + Preview |  REST/WS | Auth / Projects    |  SQL     | users / projects |
+---------+--------+          | Releases / Deploy   |          | generations      |
          |                   +----+-----------+----+          +------------------+
          |                        |           |
          |                        |           +------------------------+
          |                        |                                    |
          v                        v                                    v
+---------+--------+     +---------+---------+                +---------+---------+
| Self-hosted site |     | AI Primary (FastAPI)|  failover    | AI Backup (FastAPI)|
| deployment root  |     | ARM + local models  | <----------> | ARM + local models |
+------------------+     +---------+---------+                +---------+---------+
                                    ^                                    ^
                                    |                                    |
                                    +-------------+----------------------+
                                                  |
                                         +--------+--------+
                                         | Watchdog Daemon |
                                         | health + restart|
                                         +-----------------+
```

## Repository Layout

```text
.
├── .env.example
├── Procfile
├── README.md
├── docker-compose.yml
├── railway.toml
├── ai-engine/
├── client/
├── infra/
├── migrations/
└── server/
```

## Local Development

### 1. Prerequisites

- Docker and Docker Compose
- Node.js 20+
- Python 3.11+
- PostgreSQL 16+ if running services outside Docker
- Google OAuth credentials for `http://localhost:3000/api/auth/google/callback`

### 2. Environment

Copy `.env.example` to `.env` and fill in:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `JWT_SECRET`
- `DATABASE_URL`
- Deployment target variables for `self_hosted`, `railway_static`, or `netlify_api`

### 3. Start the Stack

```bash
docker compose up --build
```

Services:

- UI: `http://localhost:5173`
- App server: `http://localhost:3000`
- AI primary: `http://localhost:8000`
- AI backup: `http://localhost:8001`

### 4. Manual Local Runs

If you want to run the services without Docker:

```bash
# AI engine
cd ai-engine
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# App server
cd server
npm install
npm run dev

# Frontend
cd client
npm install
npm run dev
```

## Database Migrations

Raw SQL migrations are stored in `/migrations`. The Node server can apply them automatically when `AUTO_MIGRATE=true`.

To run them manually:

```bash
cd server
npm install
npm run migrate
```

## AI Engine Training

The AI engine ships with custom PyTorch backbones and train-from-scratch scripts designed for GPU-capable Railway or other cloud GPU environments.

### Mode Profiles

- `Agentic`: train on coordinated task-splitting, cross-agent merge behavior, validation traces, and business-critical section coverage.
- `Regular`: train on semantic correctness, edge-case review, deployment-safe structure, and self-critique/repair examples.
- `Efficiency`: train on compressed prompts, compact site plans, minimal latency paths, and preservation of conversion-critical sections.

### Build Website Curricula

Synthetic website-building curricula can be generated locally with mode-specific business objectives:

```bash
cd ai-engine
python scripts/build_curriculum.py \
  --config ./configs/training/agentic.json \
  --output-dir ./data/generated
```

Repeat with:

- `./configs/training/regular.json`
- `./configs/training/efficiency.json`

### Training Command

```bash
cd ai-engine
python scripts/train.py \
  --dataset ./data/generated/regular-train.jsonl \
  --val-dataset ./data/generated/regular-val.jsonl \
  --mode regular \
  --epochs 3 \
  --batch-size 8 \
  --device cuda
```

### Monitoring

Training logs include:

- train loss
- validation loss
- token accuracy
- website quality score
- conversion score
- mode compliance score
- GPU memory and utilization when NVML is available
- checkpoint metadata

The training script writes:

- TensorBoard logs to `AI_RUNS_DIR`
- JSONL metrics to `AI_RUNS_DIR/<run>/metrics.jsonl`
- checkpoints to `AI_MODEL_DIR`

Expose metrics during training with:

```bash
tensorboard --logdir ./storage/runs --host 0.0.0.0 --port 6006
```

The FastAPI service also exposes `/training/metrics` so the latest metrics can be queried from dashboards or Railway probes.
It also exposes:

- `/training/profiles`
- `/api/v1/evaluate`

## Deployment Targets

Set `DEPLOY_TARGET` to one of:

- `self_hosted`: copies the published snapshot into the app server deployment root and serves it from `/published/<project-id>/current/`
- `railway_static`: writes the published snapshot into `RAILWAY_STATIC_OUTPUT_DIR`; pair this with a Railway static service or mounted volume
- `netlify_api`: uploads a zip archive directly to Netlify using `NETLIFY_SITE_ID` and `NETLIFY_AUTH_TOKEN`

## Railway Deployment

Recommended Railway layout:

1. Create one Railway service for the app server using `server/Dockerfile`.
2. Create two Railway services for AI inference using `ai-engine/Dockerfile`:
   - primary
   - backup
3. Provision PostgreSQL in Railway.
4. Mount a persistent volume for:
   - `/app/storage/generated`
   - `/app/storage/deployments`
   - `/app/storage/checkpoints`
   - `/app/storage/runs`
5. Configure environment variables from `.env.example`.

Suggested services:

- `webuilder-server`
- `webuilder-ai-primary`
- `webuilder-ai-backup`

Recommended Railway health checks:

- server: `/health`
- ai services: `/health`

## Process Management and Auto-Healing

- Node server uses PM2 via `server/ecosystem.config.cjs`.
- AI services use Supervisor via:
  - `infra/supervisord-primary.conf`
  - `infra/supervisord-backup.conf`
- `infra/watchdog.py` checks service health every 10 seconds and can restart services through Docker, PM2, or Supervisor depending on `WATCHDOG_RESTART_MODE`.

## Testing

### AI engine

```bash
cd ai-engine
pytest
```

### App server

```bash
cd server
npm test
```

## Notes on the Local AI Design

This repository deliberately keeps all inference local and self-contained. The default generation pipeline uses:

- custom neural backbones for prompt encoding and candidate scoring
- ARM reasoning loops for critique + repair
- deterministic site rendering to guarantee valid HTML/CSS/JS output

That gives a working self-hosted builder out of the box while still providing a full train-from-scratch path for the model components.
