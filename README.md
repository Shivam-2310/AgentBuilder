# Agent Builder

**Build production-ready AI agents through natural conversation — no code required.**

An open-source, full-stack platform for creating, customizing, and deploying intelligent chatbots. Describe your use case to the AI orchestrator, upload your documents or database, and deploy a fully functional agent to a shareable URL in minutes.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Supported Agent Types](#supported-agent-types)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Environment Variables](#environment-variables)
  - [Local Development](#local-development)
  - [Docker Deployment](#docker-deployment)
- [API Reference](#api-reference)
- [Plugin System](#plugin-system)
- [Testing](#testing)
- [Design System](#design-system)
- [License](#license)

---

## Overview

Agent Builder replaces weeks of engineering work with a conversational interface. Instead of writing code, configuring vector databases, tuning prompts, and building frontend chat UIs manually, you simply **describe what you need** to the AI orchestrator. It asks smart follow-up questions, collects requirements, creates the agent, and deploys it — all automatically.

### How It Works

1. **Chat with the Orchestrator** — Describe your use case ("I need a chatbot for our HR policy documents")
2. **Answer a Few Questions** — The AI asks about audience, response style, citations, etc.
3. **Upload Your Files** — PDFs for RAG, SQLite databases for NL2SQL
4. **Build & Deploy** — One click builds the agent and deploys it to a public URL
5. **Share** — Send the URL to your users; they can start chatting immediately

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        USER BROWSER                          │
│  ┌──────────┐  ┌───────────┐  ┌──────────┐  ┌───────────┐  │
│  │ Landing  │  │ Dashboard │  │  Agent   │  │  Public   │  │
│  │  Page    │  │           │  │ Builder  │  │ Chat URL  │  │
│  └────┬─────┘  └─────┬─────┘  └────┬─────┘  └─────┬─────┘  │
│       │              │             │              │         │
└───────┼──────────────┼─────────────┼──────────────┼─────────┘
        │              │             │              │
   ┌────▼──────────────▼─────────────▼──────────────▼─────┐
   │                  NGINX REVERSE PROXY                  │
   │         / → Static SPA    /api/ → Backend             │
   └──────────────────────┬───────────────────────────────┘
                          │
   ┌──────────────────────▼───────────────────────────────┐
   │                 FASTAPI BACKEND                       │
   │                                                       │
   │  ┌──────────┐  ┌───────────┐  ┌──────────────────┐   │
   │  │  Auth    │  │   Agent   │  │   Orchestrator   │   │
   │  │ Service  │  │  Service  │  │   (Conversation) │   │
   │  └──────────┘  └───────────┘  └──────────────────┘   │
   │                                                       │
   │  ┌───────────────────────────────────────────────┐    │
   │  │              PLUGIN SYSTEM                     │    │
   │  │  ┌─────────────┐          ┌────────────────┐  │    │
   │  │  │ RAG Plugin  │          │ NL2SQL Plugin  │  │    │
   │  │  │ - PDF/DOCX  │          │ - SQLite .db   │  │    │
   │  │  │ - Chunking   │          │ - Schema detect│  │    │
   │  │  │ - Embeddings │          │ - SQL gen      │  │    │
   │  │  │ - ChromaDB   │          │ - Read-only    │  │    │
   │  │  └─────────────┘          └────────────────┘  │    │
   │  └───────────────────────────────────────────────┘    │
   │                                                       │
   │  ┌───────────────────────────────────────────────┐    │
   │  │          INFRASTRUCTURE LAYER                  │    │
   │  │  LLM      │ Embeddings │ Vector DB │ Storage  │    │
   │  │  DeepSeek │ Sentence-  │ ChromaDB  │ Local FS │    │
   │  │  OpenAI   │ Transformers│          │         │    │
   │  └───────────────────────────────────────────────┘    │
   │                                                       │
   │  ┌───────────────────────────────────────────────┐    │
   │  │              DATA LAYER                        │    │
   │  │  SQLAlchemy (async) + SQLite + aiosqlite      │    │
   │  │  Per-agent SQLite DBs for chat history/state   │    │
   │  └───────────────────────────────────────────────┘    │
   └───────────────────────────────────────────────────────┘
```

### Data Flow

```
User Chat → Orchestrator Service → LLM (DeepSeek/OpenAI)
     │              │
     │        Slot Filling (typed: boolean, select, text, file)
     │              │
     ▼              ▼
Agent Created → Build Pipeline → Plugin Steps Execute
     │              │
     │    ┌─────────┴──────────┐
     │    │  RAG:              │  NL2SQL:
     │    │  Load docs →       │  Validate DB →
     │    │  Chunk →           │  Discover schema →
     │    │  Embed →           │  Generate SQL config →
     │    │  Index ChromaDB    │  Provision →
     │    │                    │  Activate
     │    └─────────┬──────────┘
     │              │
     ▼              ▼
Public Chat ← Chat Service ← SSE Streaming ← LLM + Retrieval
```

---

## Features

### Agent Builder (Orchestrator Chat)
- **Conversational creation** — Describe your needs in natural language; the AI guides you
- **Smart slot-filling** — Typed question flow (boolean, select, text, file upload)
- **Type-aware answer parsing** — User responses are parsed to correct types (booleans, selections, text)
- **File upload during chat** — Attach PDFs or database files directly in the conversation
- **One-click creation** — Agent is automatically created in the database when confirmed

### Dashboard
- **Agent management** — List, search, filter by type/status
- **Quick actions** — Enable/disable, delete, clone agents
- **Status overview** — Total, active, draft counts at a glance

### Agent Detail Page
- **Overview** — Provider, model, template, public URL
- **Knowledge tab** — Drag-and-drop file upload, context-aware by agent type
  - RAG: PDF, DOCX, TXT, CSV with document table
  - NL2SQL: .db, .sqlite with database card view
- **Branding tab** — Customize name, colors, welcome message, dark mode
- **Build Logs tab** — Real-time build pipeline progress with per-step logs
- **Test Chat tab** — Test your deployed agent inline
- **Analytics tab** — Conversations, messages, tokens, errors, response time

### Plugin System
- **Extensible architecture** — Add new agent types by implementing the `AgentPlugin` interface
- **Auto-discovery** — Plugins are detected at startup; no registration needed
- **Per-plugin build pipelines** — Each agent type defines its own build steps
- **Per-plugin slot questions** — Custom conversational flow for each agent type

### Deployment
- **Public URL** — Each agent gets its own `/agents/{slug}` chat interface
- **SSE streaming** — Real-time token-by-token responses
- **Branded chat UI** — Fully customizable colors, fonts, welcome messages
- **Multiple templates** — Minimal, Modern SaaS, Enterprise, AI Assistant, Support

### Security
- **JWT authentication** — Access + refresh token rotation
- **Password hashing** — bcrypt with salt
- **API key encryption** — Fernet (symmetric) encryption for provider keys
- **Agent isolation** — Users can only access their own agents
- **Read-only SQL enforcement** — NL2SQL agents only execute SELECT queries
- **Table allowlisting** — Restrict query access to specific database tables

---

## Supported Agent Types

### RAG Chatbot (Retrieval-Augmented Generation)

**Use case:** Knowledge base Q&A over documents

| Feature | Detail |
|---|---|
| **Input** | PDF, DOCX, TXT, CSV files |
| **Processing** | Document loading → Chunking → Embedding → ChromaDB indexing |
| **Chat** | User question → Embed query → Vector search → LLM with context |
| **Citations** | Source filename and relevance score included in responses |
| **Config** | Chunk size/overlap, top-K, temperature, embedding model |

### NL2SQL Agent

**Use case:** Natural language database queries

| Feature | Detail |
|---|---|
| **Input** | SQLite database (.db, .sqlite, .sqlite3) |
| **Processing** | Schema discovery → Table selection → Config generation |
| **Chat** | User question → LLM generates SQL → Execute read-only → LLM formats results |
| **Safety** | SELECT-only, table allowlisting, row limits |
| **Config** | Max query rows, temperature, read-only mode |

---

## Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **FastAPI** | Async web framework, auto-generated OpenAPI docs |
| **SQLAlchemy 2.0** | Async ORM with aiosqlite |
| **Pydantic v2** | Request/response validation, plugin schemas |
| **DeepSeek API** | Primary LLM provider (OpenAI-compatible) |
| **OpenAI API** | Alternative LLM provider |
| **ChromaDB** | Vector database for RAG embeddings |
| **Sentence-Transformers** | Local embedding generation (all-MiniLM-L6-v2) |
| **python-jose** | JWT token creation and validation |
| **bcrypt** | Password hashing |

### Frontend
| Technology | Purpose |
|---|---|
| **React 19** | UI framework |
| **React Router 7** | Client-side routing |
| **Vite 6** | Build tool and dev server |
| **Lucide React** | Icon library |
| **CSS (BEM)** | Component-scoped styling with CSS variables |

### Infrastructure
| Technology | Purpose |
|---|---|
| **Docker Compose** | Multi-service orchestration |
| **Nginx** | Reverse proxy, static assets, API gateway |
| **SQLite** | Lightweight database (main DB + per-agent chat DBs) |

---

## Project Structure

```
agent-builder/
├── README.md
├── docker-compose.yml
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml                    # Python dependencies
│   ├── main.py                           # Uvicorn entry point
│   └── app/
│       ├── main.py                       # FastAPI app, CORS, routes
│       ├── config.py                     # Settings (env vars, paths)
│       ├── database.py                   # Async SQLAlchemy engine
│       ├── dependencies.py               # JWT auth dependency
│       │
│       ├── models/                       # SQLAlchemy ORM models
│       │   ├── agent.py                  # Agent entity
│       │   ├── user.py                   # User account
│       │   ├── branding.py               # Branding config
│       │   ├── runtime_config.py         # Technical settings
│       │   ├── knowledge_base.py         # KB + Document
│       │   ├── build_job.py              # BuildJob + BuildStep
│       │   ├── conversation.py           # Conversation metadata
│       │   ├── provider.py               # ProviderConfig + ApiKey
│       │   └── analytics.py              # AnalyticsEvent
│       │
│       ├── schemas/                      # Pydantic request/response schemas
│       │   ├── agent.py                  # Agent CRUD schemas
│       │   ├── user.py                   # Auth + profile schemas
│       │   ├── branding.py               # Branding schemas
│       │   ├── build.py                  # Build schemas
│       │   ├── orchestrator.py           # Chat schemas
│       │   └── plugin.py                 # Plugin schemas
│       │
│       ├── repositories/                 # Data access layer
│       │   ├── base.py                   # Generic CRUD repository
│       │   ├── agent_repository.py       # Agent queries + search
│       │   ├── knowledge_repository.py   # KB + Document access
│       │   ├── build_repository.py       # Build job access
│       │   ├── provider_repository.py    # Provider + API key access
│       │   ├── branding_repository.py    # Branding access
│       │   ├── conversation_repository.py # Conversation access
│       │   └── analytics_repository.py   # Analytics aggregation
│       │
│       ├── services/                     # Business logic layer
│       │   ├── auth.py                   # Password hashing, JWT, user CRUD
│       │   ├── agent_service.py          # Agent lifecycle management
│       │   ├── orchestrator_service.py   # Conversational agent builder
│       │   ├── chat_service.py           # SSE streaming, RAG/NL2SQL
│       │   ├── build_service.py          # Build pipeline orchestration
│       │   ├── knowledge_service.py      # Document upload + storage
│       │   ├── branding_service.py       # Branding CRUD
│       │   ├── provider_service.py       # Provider + API key management
│       │   └── export_service.py         # Agent export/import
│       │
│       ├── routers/                      # API route handlers
│       │   ├── auth.py                   # /auth (register, login, refresh)
│       │   ├── users.py                  # /users (profile CRUD)
│       │   ├── agents.py                 # /agents (CRUD, clone, disable/enable)
│       │   ├── orchestrator.py           # /orchestrator (SSE chat)
│       │   ├── build.py                  # /agents/{id}/build (trigger, list)
│       │   ├── knowledge.py             # /agents/{id}/knowledge (documents)
│       │   ├── branding.py              # /agents/{id}/branding (get, update)
│       │   ├── analytics.py             # /agents/{id}/analytics (stats)
│       │   ├── providers.py             # /providers (manage API keys)
│       │   ├── plugins.py               # /plugins (list available types)
│       │   └── public.py                # /public/agents/{slug} (no-auth chat)
│       │
│       ├── plugins/                      # Extensible agent type system
│       │   ├── base.py                   # AgentPlugin abstract class
│       │   ├── registry.py               # Auto-discovery + singleton registry
│       │   ├── rag/
│       │   │   ├── plugin.py             # RAG build pipeline
│       │   │   ├── schema.py             # RAGConfigSchema
│       │   │   └── questions.py          # Slot-filling questions
│       │   └── nl2sql/
│       │       ├── plugin.py             # NL2SQL build pipeline
│       │       ├── schema.py             # NL2SQLConfigSchema
│       │       └── questions.py          # Slot-filling questions
│       │
│       ├── domain/                       # Domain logic (framework-agnostic)
│       │   ├── agent_lifecycle.py        # State machine (draft→building→active)
│       │   └── slug_generator.py         # URL-safe slug generation
│       │
│       ├── infrastructure/               # Abstractions over external services
│       │   ├── llm/                      # LLM provider abstraction
│       │   │   ├── base.py               # BaseLLMProvider, LLMResponse
│       │   │   ├── deepseek.py           # DeepSeek API client
│       │   │   ├── openai.py             # OpenAI API client
│       │   │   └── factory.py            # Provider factory + API key resolution
│       │   ├── embeddings/               # Embedding provider abstraction
│       │   │   ├── base.py               # BaseEmbeddingProvider
│       │   │   ├── local.py              # Sentence-Transformers (all-MiniLM-L6-v2)
│       │   │   └── factory.py            # Embedding factory
│       │   ├── vector_store/             # Vector database abstraction
│       │   │   ├── base.py               # BaseVectorStore, VectorDocument
│       │   │   ├── chroma.py              # ChromaDB implementation
│       │   │   └── factory.py            # Vector store factory
│       │   ├── storage/                  # File storage abstraction
│       │   │   ├── base.py               # BaseStorage, StoredFile
│       │   │   ├── local.py              # Local filesystem storage
│       │   │   └── factory.py            # Storage factory
│       │   └── document_loader/          # Document parsing
│       │       ├── base.py               # BaseDocumentLoader
│       │       ├── pdf.py                # PDF (pdfplumber)
│       │       ├── docx_loader.py        # DOCX (python-docx)
│       │       ├── txt.py                # Plain text
│       │       ├── csv_loader.py         # CSV
│       │       └── factory.py            # Loader factory (by MIME type)
│       │
│       └── crews/                        # CrewAI integration (future)
│           ├── base.py
│           ├── base_rag.py
│           ├── base_nl2sql.py
│           ├── crew_factory.py
│           └── tool_registry.py
│
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf                       # Nginx config (SPA + API proxy)
│   ├── package.json
│   ├── .env.example
│   └── src/
│       ├── main.jsx                     # React entry point
│       ├── App.jsx                      # Router + auth provider
│       ├── index.css                    # Global design system (CSS variables)
│       ├── App.css
│       ├── services/                    # API client layer
│       │   ├── api.js                   # Base client (auth, refresh, error handling)
│       │   ├── agents.js               # Agent CRUD + knowledge + build
│       │   ├── auth.js                  # Auth API
│       │   ├── chat.js                  # Public chat SSE
│       │   ├── orchestrator.js          # Orchestrator chat SSE
│       │   ├── providers.js             # Provider management
│       │   └── plugins.js               # Plugin listing
│       ├── contexts/
│       │   └── AuthContext.jsx           # Auth state management
│       ├── components/
│       │   ├── Layout/
│       │   │   ├── DashboardLayout.jsx   # Sidebar + main content
│       │   │   └── DashboardLayout.css
│       │   ├── Navbar/
│       │   │   ├── Navbar.jsx            # Public navbar
│       │   │   └── Navbar.css
│       │   └── ProtectedRoute/
│       │       └── ProtectedRoute.jsx    # Auth guard wrapper
│       └── pages/
│           ├── Landing/                  # Marketing landing page
│           ├── Auth/                     # Login + Register
│           ├── Dashboard/               # Agent list + stats
│           ├── Orchestrator/            # Conversational agent builder
│           ├── AgentDetail/             # Agent tabs (knowledge, branding, build...)
│           ├── Providers/               # LLM API key management
│           ├── Analytics/               # Cross-agent analytics
│           ├── Profile/                 # User profile settings
│           └── PublicAgent/            # Deployed agent chat interface
```

---

## Getting Started

### Prerequisites

- **Python 3.12+**
- **Node.js 22+** (for frontend development)
- **Docker** (optional, for containerized deployment)
- **DeepSeek API key** or **OpenAI API key** (for LLM access)

### Environment Variables

Create `backend/.env`:

```env
# Required — at least one LLM provider
DEEPSEEK_API_KEY=sk-your-deepseek-key
OPENAI_API_KEY=sk-your-openai-key       # optional

# Security
SECRET_KEY=your-production-secret-key   # change in production!

# Frontend URL for CORS
FRONTEND_URL=http://localhost:5173

# Optional overrides
# DATABASE_URL=sqlite+aiosqlite:///./agent_builder.db
# UPLOADS_DIR=./uploads
# CHROMA_DATA_DIR=./chroma_data
```

Create `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000/api/v1
```

### Local Development

#### Backend

```bash
cd backend

# Install dependencies (requires uv)
uv sync

# Run the server
uv run uvicorn app.main:app --reload --port 8000
```

The API is available at `http://localhost:8000/api/v1`.  
Interactive docs at `http://localhost:8000/docs`.

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The app is available at `http://localhost:5173`.

### Docker Deployment

```bash
# Set environment variables
export DEEPSEEK_API_KEY=sk-your-key
export SECRET_KEY=your-secret-key

# Build and start
docker compose up -d

# Check status
docker compose ps

# View logs
docker compose logs -f backend
```

The app is available at `http://localhost`.  
- Frontend served by Nginx on port 80
- Backend API proxied through Nginx at `/api/`
- Health check: `GET /api/v1/health`

---

## API Reference

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Create a user account |
| `POST` | `/api/v1/auth/login` | Get access + refresh tokens |
| `POST` | `/api/v1/auth/refresh` | Refresh an expired access token |

### Users

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/users/me` | Get current user profile |
| `PATCH` | `/api/v1/users/me` | Update profile |
| `POST` | `/api/v1/users/me/change-password` | Change password |
| `DELETE` | `/api/v1/users/me` | Deactivate account |

### Agents

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/agents` | List user's agents (search, filter, paginate) |
| `POST` | `/api/v1/agents` | Create a new agent |
| `GET` | `/api/v1/agents/{id}` | Get agent with branding, config, KB |
| `PATCH` | `/api/v1/agents/{id}` | Update agent metadata |
| `DELETE` | `/api/v1/agents/{id}` | Delete agent |
| `POST` | `/api/v1/agents/{id}/clone` | Clone an agent |
| `POST` | `/api/v1/agents/{id}/disable` | Disable active agent |
| `POST` | `/api/v1/agents/{id}/enable` | Re-enable disabled agent |
| `GET` | `/api/v1/agents/{id}/export` | Export agent config as JSON |
| `POST` | `/api/v1/agents/import` | Import agent from JSON |

### Knowledge Base

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/agents/{id}/knowledge` | Get KB status and stats |
| `GET` | `/api/v1/agents/{id}/knowledge/documents` | List uploaded documents |
| `POST` | `/api/v1/agents/{id}/knowledge/documents` | Upload a document (multipart) |
| `DELETE` | `/api/v1/agents/{id}/knowledge/documents/{docId}` | Delete a document |
| `POST` | `/api/v1/agents/{id}/knowledge/reindex` | Re-index all documents |

### Branding

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/agents/{id}/branding` | Get branding config |
| `PUT` | `/api/v1/agents/{id}/branding` | Update branding config |

### Build

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/agents/{id}/build` | Trigger a build |
| `GET` | `/api/v1/agents/{id}/build/jobs` | List build jobs |
| `GET` | `/api/v1/agents/{id}/build/jobs/{jobId}` | Get build job with step details |

### Analytics

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/agents/{id}/analytics/overview` | Agent statistics |
| `GET` | `/api/v1/agents/{id}/analytics/usage` | Daily usage over time |

### Orchestrator

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/orchestrator/chat` | SSE chat with the agent builder |
| `GET` | `/api/v1/orchestrator/sessions/{id}` | Get session history + collected state |

### Providers

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/providers` | List configured providers |
| `POST` | `/api/v1/providers` | Add a provider with API key |
| `DELETE` | `/api/v1/providers/{id}` | Remove a provider |
| `POST` | `/api/v1/providers/test` | Test provider connection |

### Plugins

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/plugins` | List available agent type plugins |

### Public (No Auth)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/public/agents/{slug}` | Get agent info for chat UI |
| `POST` | `/api/v1/public/agents/{slug}/chat` | SSE streaming chat |

---

## Plugin System

Agent Builder uses a plugin architecture that makes adding new agent types straightforward.

### Creating a New Plugin

1. Create a directory: `backend/app/plugins/myagent/`
2. Add required files:
   ```
   myagent/
   ├── __init__.py          # Empty
   ├── plugin.py             # MyAgentPlugin class
   ├── schema.py             # MyAgentConfigSchema
   └── questions.py          # Slot-filling questions
   ```
3. Implement the `AgentPlugin` abstract class:

```python
from app.plugins.base import AgentPlugin

class MyAgentPlugin(AgentPlugin):
    @property
    def plugin_id(self) -> str:
        return "myagent"

    @property
    def display_name(self) -> str:
        return "My Custom Agent"

    # ... implement all abstract methods
```

4. Restart the server — the plugin is auto-discovered

### Key Interfaces

| Method | Purpose |
|---|---|
| `get_slot_questions(collected)` | Return next question(s) for conversational filling |
| `validate_slots(collected)` | Validate collected requirements |
| `get_build_steps()` | Define the build pipeline steps |
| `execute_build_step(name, agent, context)` | Execute one build step |
| `generate_runtime_config(collected, agent)` | Auto-generate technical settings |

### Question Types

| Type | User Input Example | Parsed Value |
|---|---|---|
| `text` | "HR employee handbook" | `"HR employee handbook"` |
| `boolean` | "YES CITATIOS REQUIRED" | `True` |
| `select` | "concise" | `"Concise & Direct"` |
| `file_upload` | (file attachment) | Raw filename |

---

## Testing

### Backend

```bash
cd backend

# Run all tests
uv run pytest -v

# Run specific test file
uv run pytest tests/test_agents.py -v

# Run with coverage
uv run pytest --cov=app --cov-report=term-missing
```

### Frontend

```bash
cd frontend

# Type check
npx tsc --noEmit

# Build check
npm run build
```

---

## Design System

The frontend follows a clean, minimalist design inspired by Apple, Sarvam, and Tesla design languages.

### Design Tokens

```css
/* Colors — warm, refined palette */
--color-primary: #5856d6;       /* Indigo-violet accent */
--color-bg: #f5f5f7;            /* Light gray background */
--color-surface: #ffffff;        /* Card/surface white */
--color-text: #1d1d1f;          /* Near-black text */
--color-text-secondary: #86868b; /* Medium gray */
--color-success: #34c759;       /* Green */
--color-warning: #ff9500;       /* Orange */
--color-error: #ff3b30;         /* Red */

/* Shadows — soft, multi-layered */
--shadow-xs: 0 1px 2px rgba(0,0,0,0.04);
--shadow-sm: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.06);
--shadow-md: 0 4px 6px rgba(0,0,0,0.04), 0 2px 4px rgba(0,0,0,0.06);
--shadow-lg: 0 10px 15px rgba(0,0,0,0.04), 0 4px 6px rgba(0,0,0,0.05);

/* Typography — Inter (Apple's choice) */
--font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
```

### Key Principles
- **Generous whitespace** — Cards and sections have ample padding
- **Soft shadows** — Depth without heavy borders
- **Frosted glass** — Subtle backdrop-blur effects
- **Gradient accents** — Used sparingly on CTAs and avatars
- **Smooth animations** — Cubic-bezier easing on all transitions
- **Consistent rounding** — 12-24px border radius throughout

---

## License

This project is provided for educational and demonstration purposes. All rights reserved.

---

*Built with FastAPI, React, ChromaDB, and LLMs.*
