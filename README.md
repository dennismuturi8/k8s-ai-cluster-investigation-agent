# AI Kubernetes Troubleshooting Agent

An on-demand, AI-powered Kubernetes cluster investigation and root cause analysis tool. Point it at a broken cluster, click **Investigate**, and let the agent inspect your pods, logs, events, deployments, and networking — then get an AI-generated root cause diagnosis with suggested fixes delivered straight to the browser.

---

## Table of Contents

1. [What This Project Does](#1-what-this-project-does)
2. [Architecture Overview](#2-architecture-overview)
3. [Project Structure](#3-project-structure)
4. [Prerequisites](#4-prerequisites)
5. [Setting Up InsForge](#5-setting-up-insforge)
6. [Getting an OpenRouter API Key](#6-getting-an-openrouter-api-key)
7. [Environment Variables Reference](#7-environment-variables-reference)
8. [Running the Project Locally (Development)](#8-running-the-project-locally-development)
9. [Running the Project with Docker](#9-running-the-project-with-docker)
10. [Accessing the Application](#10-accessing-the-application)
11. [How an Investigation Works](#11-how-an-investigation-works)
12. [Troubleshooting Common Setup Issues](#12-troubleshooting-common-setup-issues)
13. [Implementation Phases](#13-implementation-phases)

---

## 1. What This Project Does

When a Kubernetes cluster starts misbehaving — pods crashing, services unreachable, deployments stuck — the usual debugging process requires running many `kubectl` commands, reading through logs, correlating events, and then figuring out what it all means. This tool automates that entire process.

You open the web UI, select a cluster (or use the currently configured one), and trigger an investigation. The backend then:

- Inspects running and failed pods
- Reads container logs
- Analyses Kubernetes events
- Checks deployments and replica sets
- Verifies networking and service connectivity
- Sends all gathered context to an LLM via OpenRouter for reasoning

The frontend displays each step as it completes in real time (via InsForge realtime subscriptions), and finally presents the AI's root cause analysis and suggested remediation steps.

---

## 2. Architecture Overview

```
┌─────────────────────────────────┐
│       Browser (Next.js UI)      │
│  - Auth via InsForge            │
│  - Live progress updates        │
│  - Diagnosis card + history     │
└────────────┬────────────────────┘
             │ HTTP (REST)
             ▼
┌─────────────────────────────────┐
│     FastAPI Backend (Python)    │
│  - Orchestrates investigation   │
│  - Kubernetes inspection layer  │
│  - Calls LLM via OpenRouter     │
│  - Publishes realtime steps     │
└──────────┬──────────────────────┘
           │
     ┌─────┴───────┐
     ▼             ▼
┌─────────┐  ┌──────────────┐
│  kubectl │  │  OpenRouter  │
│  / k8s  │  │  (LLM API)   │
│  cluster │  └──────────────┘
└─────────┘
             ▲
┌────────────┴────────────────────┐
│       InsForge (Backend-as-a-   │
│       Service)                  │
│  - User authentication          │
│  - Investigation history (DB)   │
│  - Realtime progress channels   │
└─────────────────────────────────┘
```

**Key Technologies:**

| Layer | Technology |
|---|---|
| Frontend UI | Next.js 14 (App Router), TypeScript, Tailwind CSS |
| Backend API | FastAPI (Python), Uvicorn |
| Auth & Realtime | InsForge SDK (`@insforge/sdk`) |
| LLM Inference | OpenRouter API |
| Containerisation | Docker, Docker Compose |

---

## 3. Project Structure

```
ai-kubernetes-agent/
├── backend/
│   ├── ai/                    # LLM reasoning layer
│   │   ├── llm_client.py      # OpenRouter HTTP client
│   │   ├── prompt_builder.py  # Builds prompts from k8s context
│   │   ├── response_parser.py # Parses LLM JSON responses
│   │   └── root_cause_analyzer.py
│   ├── api/                   # FastAPI route handlers
│   ├── core/
│   │   └── config.py          # App settings (loaded from .env)
│   ├── kubernetes/            # Kubernetes inspection layer
│   ├── models/
│   │   └── investigation.py   # Pydantic request/response models
│   ├── services/              # Business logic orchestration
│   ├── main.py                # FastAPI application entry point
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile
│   └── .env.example           # Copy this to .env and fill in values
│
├── frontend/
│   ├── app/                   # Next.js App Router pages
│   ├── components/
│   │   ├── AuthScreen.tsx     # Login / sign-up / OTP verification
│   │   ├── ClusterSelector.tsx
│   │   ├── DiagnosisCard.tsx  # AI result display
│   │   ├── HistoryTable.tsx   # Past investigations
│   │   └── ProgressPanel.tsx  # Live step-by-step progress
│   ├── hooks/
│   │   ├── useAuth.ts         # InsForge auth hook
│   │   ├── useClusters.ts
│   │   ├── useHistory.ts
│   │   ├── useInvestigation.ts # Full investigation orchestration
│   │   └── useHealth.ts
│   ├── lib/
│   │   ├── config.ts          # API base URL helper
│   │   └── insforge.ts        # Shared InsForge client instance
│   ├── types/
│   │   └── index.ts           # TypeScript type definitions
│   ├── next.config.mjs        # Next.js config + API rewrites
│   ├── Dockerfile
│   └── .env.example           # Copy this to .env.local and fill in values
│
├── docker-compose.yml
└── README.md
```

---

## 4. Prerequisites

Before you begin, make sure you have the following installed on your machine. Each item below links to its official installation page.

### Required for local development

| Tool | Minimum Version | Purpose |
|---|---|---|
| [Node.js](https://nodejs.org/) | 20.x LTS | Runs the Next.js frontend |
| [Python](https://www.python.org/downloads/) | 3.12+ | Runs the FastAPI backend |
| [kubectl](https://kubernetes.io/docs/tasks/tools/) | Any recent | Lets the backend interact with your cluster |

### Required for Docker-based setup (easier option)

| Tool | Notes |
|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Installs both Docker and Docker Compose |

### You also need

- An **InsForge account** (free) — for authentication and realtime features. Setup instructions are in [Section 5](#5-setting-up-insforge).
- An **OpenRouter API key** — to power the AI reasoning engine. Instructions are in [Section 6](#6-getting-an-openrouter-api-key).
- A **running Kubernetes cluster** with a valid `~/.kube/config` file on the machine running the backend. This can be a local cluster (KinD, Minikube, k3s) or a remote one (AWS EKS, GKE, AKS, etc.).

---

## 5. Setting Up InsForge

InsForge is the backend-as-a-service platform this project uses for user authentication, the investigation history database, and real-time progress streaming. Think of it as an alternative to Supabase — you get a project URL and an anonymous key, and the SDK handles the rest.

### Step 1 — Create an InsForge account

Go to [https://insforge.app](https://insforge.app) and sign up for a free account.

### Step 2 — Create a new project

After logging in, click **New Project**. Give it a name like `ai-kubernetes-agent`. InsForge will provision a project for you.

### Step 3 — Collect your project credentials

Once the project is ready, open the project dashboard. Click the gear/settings icon in the top breadcrumb bar (next to your project name, e.g. `Personal Org / DKM / Main`) to open **Project Settings**, then select the **General** tab on the left. You are looking for two values on that page:

| Value | What it looks like | Where on the General tab |
|---|---|---|
| **Project URL** | `https://xxxxxxxxxxxx.us-east.insforge.app/` | "Project URL" field |
| **API Key** (used as the anon key) | `ik_xxxxxxxxxxxxxxxxxxxx` | "API Key" field, with a copy icon next to it |

> **Note:** Older versions of the InsForge dashboard exposed this under **Settings → API** and called it the "Anonymous (anon) key" (`anon_...`). In current versions it's just labeled **API Key** and prefixed `ik_` instead of `anon_`, but it's the same credential — use it as the `NEXT_PUBLIC_INSFORGE_ANON_KEY` value below. The dashboard notes this key "has full access control to your project" — it's safe to use here since the frontend only calls it in the browser through the SDK, but avoid exposing it anywhere else unnecessarily.

Copy both of these — you will need them in a moment.

### Step 4 — Set up the auth tables

InsForge handles user authentication automatically when you use `insforge.auth.signUp()` and `insforge.auth.signInWithPassword()`. No extra configuration is needed for basic email/password authentication.

If you want to enable **email verification** (OTP-based), check the InsForge dashboard under **Authentication → Settings** and toggle email confirmation on or off depending on your preference.

### Step 5 — Create the investigations table (optional but recommended)

The frontend can save completed investigations to InsForge's database for history browsing. To enable this, open the **Table Editor** or **SQL Editor** in your InsForge project dashboard and create a table called `investigations` with at least the following columns:

```sql
create table investigations (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid references auth.users(id),
  namespace   text,
  cluster     text,
  diagnosis   jsonb,
  created_at  timestamptz default now()
);
```

> **Note:** If you skip this step, the investigation itself still works — you just won't see a history list.

### Step 6 — Add your InsForge credentials to the frontend environment file

Open `frontend/.env.local` (you will create this file in the next section) and set:

```env
NEXT_PUBLIC_INSFORGE_URL=https://YOUR_PROJECT_ID.us-east.insforge.app
NEXT_PUBLIC_INSFORGE_ANON_KEY=ik_YOUR_API_KEY_HERE
```

---

## 6. Getting an OpenRouter API Key

OpenRouter is a unified API gateway that gives you access to dozens of LLM models (GPT-4o, Claude, Gemini, Llama, etc.) through a single endpoint and billing account.

### Step 1 — Create an OpenRouter account

Go to [https://openrouter.ai](https://openrouter.ai) and sign up. You can sign in with Google or GitHub.

### Step 2 — Add credits (optional for free models)

Some models on OpenRouter are completely free (e.g., certain Llama variants). If you want to use GPT-4o or Claude (which cost per token), click your avatar in the top-right corner, go to **Credits**, and add a small amount like $5. This is more than enough for testing.

### Step 3 — Generate an API key

1. Click your avatar → **API Keys**
2. Click **Create Key**
3. Give it a name like `k8s-agent-dev`
4. Click **Create**
5. Copy the key immediately — it will only be shown once. It looks like: `sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

### Step 4 — Choose a model (optional)

The default model configured in this project is `openai/gpt-4o`. You can change it to any model listed at [https://openrouter.ai/models](https://openrouter.ai/models).

Some good free or cheap alternatives:
- `meta-llama/llama-3.1-8b-instruct:free` — fast and free
- `google/gemini-flash-1.5` — cheap and capable
- `anthropic/claude-3-haiku` — good balance of speed and reasoning

### Step 5 — Add your OpenRouter key to the backend environment file

In `backend/.env`, set:

```env
OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
OPENROUTER_MODEL=openai/gpt-4o
```

---

## 7. Environment Variables Reference

### Backend: `backend/.env`

Copy `backend/.env.example` to `backend/.env` and fill in the values below.

```env
# ── Application ──────────────────────────────────────────────
ENVIRONMENT=development
DEBUG=true

# ── AI via OpenRouter ─────────────────────────────────────────
# Get your key at https://openrouter.ai → API Keys
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# The LLM model to use. Browse available models at https://openrouter.ai/models
OPENROUTER_MODEL=openai/gpt-4o

# ── Kubernetes ───────────────────────────────────────────────
# Absolute path to the kubeconfig file to investigate. Only consumed by
# Docker Compose (see Section 9) to decide which file to bind-mount into the
# backend container — the Python app itself does not read this var; local
# `uvicorn` runs always use your normal kubectl config resolution instead.
# Must be an absolute path — `~` is not expanded by Docker Compose.
KUBECONFIG_PATH=/home/youruser/.kube/config
```

**Variable breakdown:**

| Variable | Required | Description |
|---|---|---|
| `ENVIRONMENT` | No | `development` or `production`. Controls log verbosity and error detail. |
| `DEBUG` | No | `true` enables verbose output. Set to `false` in production. |
| `OPENROUTER_API_KEY` | **Yes** (Phase 3+) | Your OpenRouter API key. Without this, the AI step will not work. |
| `OPENROUTER_MODEL` | No | Which LLM model to call. Defaults to `openai/gpt-4o`. |
| `KUBECONFIG_PATH` | No (Docker only) | Absolute path to the kubeconfig file Docker should mount. Ignored by local `uvicorn` runs. Switch clusters by changing this one value — see [Section 9, Step 5](#9-running-the-project-with-docker). |

---

### Frontend: `frontend/.env.local`

Copy `frontend/.env.example` to `frontend/.env.local` and add the InsForge values.

```env
# ── Backend API ───────────────────────────────────────────────
# Where the FastAPI backend is reachable FROM THE BROWSER.
# In local development, this is almost always http://localhost:8000.
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000

# ── InsForge ─────────────────────────────────────────────────
# Your InsForge project URL (from the InsForge dashboard → gear icon → Project Settings → General)
NEXT_PUBLIC_INSFORGE_URL=https://YOUR_PROJECT_ID.us-east.insforge.app

# Your InsForge API key, labeled "API Key" on the General tab (same page as above)
NEXT_PUBLIC_INSFORGE_ANON_KEY=ik_YOUR_API_KEY_HERE
```

**Variable breakdown:**

| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | **Yes** | The URL of the FastAPI backend, as seen from the user's browser. |
| `NEXT_PUBLIC_INSFORGE_URL` | **Yes** | Your InsForge project URL. Used for auth and realtime. |
| `NEXT_PUBLIC_INSFORGE_ANON_KEY` | **Yes** | InsForge API key, found on the dashboard's Project Settings → General tab (labeled "API Key", prefixed `ik_`). Despite the env var name, this is the same credential older InsForge docs called the "anon key". |

> **Important:** Any variable starting with `NEXT_PUBLIC_` is embedded into the JavaScript bundle at build time and therefore visible to end users. Never put secret keys (like `OPENROUTER_API_KEY`) in frontend environment files. Keep secrets in the backend `.env` only.

---

## 8. Running the Project Locally (Development)

Local development gives you hot reload for both the frontend and backend, making it the best option when actively writing code.

### Step 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-kubernetes-agent.git
cd ai-kubernetes-agent
```

### Step 2 — Set up the backend

```bash
# Move into the backend folder
cd backend

# Create a Python virtual environment
python -m venv .venv

# Activate the virtual environment
# On Linux/macOS:
source .venv/bin/activate
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Copy the example environment file
cp .env.example .env
```

Now open `backend/.env` in any text editor and fill in your values as described in [Section 7](#7-environment-variables-reference).

Start the backend server:

```bash
uvicorn main:app --reload --port 8000
```

You should see output like:

```
INFO:     Started server process [xxxxx]
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process using statreload
```

The `--reload` flag means the server will automatically restart whenever you save a Python file.

Leave this terminal window open and open a new terminal for the next step.

### Step 3 — Set up the frontend

```bash
# From the repo root, move into the frontend folder
cd frontend

# Install Node.js dependencies
npm install

# Copy the example environment file
cp .env.example .env.local
```

Open `frontend/.env.local` in a text editor and fill in all three environment variables as described in [Section 7](#7-environment-variables-reference). The file should end up looking like:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_INSFORGE_URL=https://xxxxxxxxxxxx.us-east.insforge.app
NEXT_PUBLIC_INSFORGE_ANON_KEY=anon_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Start the development server:

```bash
npm run dev
```

You should see:

```
▲ Next.js 14.x.x
- Local:        http://localhost:3000
- Ready in 2.5s
```

### Step 4 — Open the app

Open your browser and go to **http://localhost:3000**. You should see the login screen.

---

## 9. Running the Project with Docker

Docker Compose spins up both the backend and frontend with a single command. This is the easiest way to run the project if you just want to use it rather than develop it.

### Step 1 — Prepare the backend environment file

The Docker Compose setup reads the backend variables from `backend/.env`. Create it from the example:

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and fill in your values (see [Section 7](#7-environment-variables-reference)).

### Step 2 — Update the Docker Compose file for your network

Open `docker-compose.yml` and find this line in the `frontend` service:

```yaml
NEXT_PUBLIC_API_BASE_URL: http://192.168.0.111:8000
```

Replace `192.168.0.111` with **your machine's actual local IP address**. This is necessary because `NEXT_PUBLIC_*` variables are baked into the Next.js bundle at build time — the browser needs to be able to reach the backend on this address.

To find your local IP:
- **Linux/macOS:** Run `ip route get 1` or `hostname -I` in a terminal
- **Windows:** Run `ipconfig` in Command Prompt and look for "IPv4 Address"

Example update:

```yaml
NEXT_PUBLIC_API_BASE_URL: http://192.168.1.50:8000
```

### Step 3 — Add InsForge credentials

The `NEXT_PUBLIC_INSFORGE_*` variables also need to be baked in at build time. `docker-compose.yml` already references them via variable substitution:

```yaml
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_API_BASE_URL: http://YOUR_LOCAL_IP:8000
        NEXT_PUBLIC_INSFORGE_URL: ${NEXT_PUBLIC_INSFORGE_URL}
        NEXT_PUBLIC_INSFORGE_ANON_KEY: ${NEXT_PUBLIC_INSFORGE_ANON_KEY}
```

Add the actual values to `backend/.env` (yes, the backend one — it doubles as the source file for Compose's variable substitution):

```env
NEXT_PUBLIC_INSFORGE_URL=https://YOUR_PROJECT_ID.us-east.insforge.app
NEXT_PUBLIC_INSFORGE_ANON_KEY=ik_YOUR_API_KEY_HERE
```

> **Note:** `env_file: ./backend/.env` on the `backend` service only injects vars into that container at runtime — it does not feed Compose's own `${...}` interpolation. That's a separate mechanism, which is why every `docker compose` command in this section must be run with `--env-file backend/.env` (see Step 6).
>
> `backend/.env` is committed to this repo in its current state — treat it as containing live secrets, not just placeholders, and be careful about pushing it anywhere public.

### Step 4 — Make sure Docker is running

Open Docker Desktop and confirm it shows "Engine running". On Linux, run:

```bash
docker info
```

If you get an error, start the Docker daemon with `sudo systemctl start docker`.

### Step 5 — Mount your kubeconfig

The backend needs access to a kubeconfig file to talk to your cluster. `docker-compose.yml` bind-mounts whichever file `KUBECONFIG_PATH` (in `backend/.env`) points at:

```yaml
volumes:
  - ${KUBECONFIG_PATH:-${HOME}/.kube/config}:/root/.kube/config:ro
```

If `KUBECONFIG_PATH` is unset, it falls back to your default `~/.kube/config`. To point the whole stack at a **different** cluster later, just change `KUBECONFIG_PATH` in `backend/.env` to that cluster's kubeconfig file and recreate the backend container — nothing else needs to change:

```bash
docker compose --env-file backend/.env up -d --force-recreate backend
```

Make sure the file you're pointing at exists and is valid:

```bash
kubectl --kubeconfig "$KUBECONFIG_PATH" get nodes
```

If it does not exist, set up a cluster first (for a local kind cluster, run `kind create cluster`).

> **Local kind clusters specifically:** kind publishes its API server on `127.0.0.1:<port>`, which is only reachable from your host, not from a sibling container. `backend/docker-entrypoint.sh` detects a `kind-*` context at container startup and rewrites the server address to the control-plane container's internal Docker hostname instead — this requires the `kind` Docker network to already exist, which it will as long as you've run `kind create cluster` at least once. Non-kind contexts (remote clusters, etc.) are left untouched since they're already reachable normally.
>
> This means **`docker compose up` will fail to start** ("network kind declared as external, but could not be found") if no kind cluster has ever been created on this machine. Run `kind create cluster` first, or point `KUBECONFIG_PATH` at a non-kind cluster instead.

### Step 6 — Build and start all services

From the repository root (the folder containing `docker-compose.yml`):

```bash
docker compose --env-file backend/.env up --build
```

The `--env-file backend/.env` flag is required — without it, Compose won't find `NEXT_PUBLIC_INSFORGE_URL` / `NEXT_PUBLIC_INSFORGE_ANON_KEY` for the frontend build args and they'll come through empty, breaking auth in the built image (silently — the build won't fail, it'll just produce a broken bundle).

The first run will take a few minutes as Docker downloads base images and installs dependencies. Subsequent runs are much faster.

You should eventually see both services report that they are ready:

```
ai-k8s-backend   | INFO:     Uvicorn running on http://0.0.0.0:8000
ai-k8s-frontend  | ▲ Next.js - ready on http://0.0.0.0:3000
```

To run in the background (detached mode):

```bash
docker compose --env-file backend/.env up --build -d
```

To stop the services:

```bash
docker compose down
```

---

## 10. Accessing the Application

Once both the backend and frontend are running (via either local dev or Docker), open your browser:

| Service | URL | Notes |
|---|---|---|
| **Frontend UI** | http://localhost:3000 | Main web interface |
| **Backend API** | http://localhost:8000 | FastAPI server |
| **API Docs (Swagger)** | http://localhost:8000/docs | Interactive API documentation |
| **API Docs (Redoc)** | http://localhost:8000/redoc | Alternative API docs |
| **Health Check** | http://localhost:8000/health | Returns `{"status": "ok"}` if the backend is up |

### First time setup

1. Go to **http://localhost:3000**
2. You will see the **Auth Screen**. Click **Sign Up** and create an account using your email and password.
3. If email verification is enabled in InsForge, check your inbox for an OTP code and enter it when prompted.
4. Once logged in, you will be taken to the main dashboard.

---

## 11. How an Investigation Works

When you click the **Investigate** button, the following sequence runs:

1. **Frontend** sends a `POST /investigate` request to the FastAPI backend, including the target namespace and cluster name.

2. **Backend** begins the Kubernetes inspection phase, working through these steps in order:
   - **Pods** — lists all pods and their statuses (Running, Pending, CrashLoopBackOff, etc.)
   - **Logs** — reads the last N lines of logs from failed or restarting containers
   - **Events** — fetches cluster events sorted by time (Warnings take priority)
   - **Deployments** — checks replica counts, rollout status, and image pull issues
   - **Networking** — verifies service endpoints and checks for connectivity problems

3. **Realtime updates** — as each step completes, the backend publishes a status update to an InsForge realtime channel. The frontend is subscribed to this channel and updates the progress panel live.

4. **AI Reasoning** — once all data is gathered, the backend constructs a detailed prompt and sends it to the LLM via OpenRouter. The LLM returns a structured JSON response containing:
   - Root cause summary
   - Severity level
   - Affected components
   - Step-by-step remediation commands

5. **Result saved** — the diagnosis is saved to the InsForge database under your user account.

6. **Diagnosis displayed** — the frontend renders the `DiagnosisCard` with the full analysis and suggested fixes.

---

## 12. Troubleshooting Common Setup Issues

### The frontend shows a blank screen or "Cannot connect to backend"

- Make sure the FastAPI backend is running on port 8000.
- Check that `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` matches where the backend is running.
- In Docker: make sure you updated the IP address in `docker-compose.yml` to your real local IP (not `localhost` — Docker containers cannot resolve each other's `localhost`).

### Login fails with "Invalid credentials" even for a new account

- Check that your InsForge credentials are correct — grab them from the dashboard's gear icon → Project Settings → General tab (Project URL and API Key fields). For local dev, these live in `frontend/.env.local` (`NEXT_PUBLIC_INSFORGE_URL` / `NEXT_PUBLIC_INSFORGE_ANON_KEY`). For Docker, they live in `backend/.env` instead (see [Section 9, Step 3](#9-running-the-project-with-docker)).
- These values are baked into the Next.js bundle at build time. If you change them after already running `npm run build` or `docker compose up --build`, you must rebuild:
  ```bash
  # Local dev: just restart npm run dev (it reloads automatically)
  # Docker:
  docker compose down
  docker compose --env-file backend/.env up --build
  ```

### Email verification OTP never arrives

- Check your spam folder.
- In InsForge dashboard → Authentication → Settings, you can disable email confirmation for development.

### The AI step completes but the diagnosis says "no analysis available"

- Your `OPENROUTER_API_KEY` may be missing or invalid. Check `backend/.env`.
- You may have run out of OpenRouter credits. Log in at [openrouter.ai](https://openrouter.ai) and check your balance.
- The model specified in `OPENROUTER_MODEL` may not be available. Try switching to a free model like `meta-llama/llama-3.1-8b-instruct:free`.

### The backend says "Unable to connect to Kubernetes cluster"

- Make sure your kubeconfig exists and points to a reachable cluster.
- Run `kubectl get nodes` to confirm your local kubectl can connect.
- In Docker: confirm `KUBECONFIG_PATH` in `backend/.env` is an absolute path to a valid kubeconfig file (see [Section 9, Step 5](#9-running-the-project-with-docker)).
- In Docker with a **local kind cluster**: if you get connection-refused errors on `127.0.0.1:<port>` from inside the container, the `kind` Docker network probably doesn't exist yet — run `kind create cluster` at least once, then recreate the backend container.
- If using a remote cluster, make sure the machine running the backend has network access to the cluster API server.

### `npm install` fails with permission errors on Linux

```bash
# Fix npm global permissions
mkdir -p ~/.npm-global
npm config set prefix '~/.npm-global'
echo 'export PATH=~/.npm-global/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
```

### `pip install` fails with "externally managed environment" error on Ubuntu 24+

```bash
pip install -r requirements.txt --break-system-packages
# OR use a virtual environment (recommended):
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

---

## 13. Implementation Phases

This project is built in phases. Here is what is done and what is coming:

| Phase | Description | Status |
|---|---|---|
| **Phase 1** | Project foundation: FastAPI backend, Next.js frontend, Docker setup, InsForge auth integration | ✅ Complete |
| **Phase 2** | Kubernetes investigation layer: real `kubectl` commands, pod/log/event/deployment/network inspection | 🔄 In progress |
| **Phase 3** | AI reasoning integration: OpenRouter LLM calls, prompt engineering, structured response parsing | 🔄 In progress |
| **Phase 4** | Full end-to-end flow: realtime step updates via InsForge, history persistence, cluster selector | 🔄 In progress |

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

---

## License

MIT License — see [LICENSE](./LICENSE) for details.