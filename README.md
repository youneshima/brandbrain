# 🧠 Cognitive Brand Brain

An active reasoning agent that ingests brand documents, builds a "Brand Soul," and answers questions by iteratively searching and refining queries across **Supermemory** (vector/memory store) and **OneRouter** (LLM routing).

Unlike passive RAG chatbots, this system "thinks" before answering: it classifies intent, searches parallel retrieval paths (narrative chunks + distilled memories), and refines its search queries if confidence is low.

## ⚡ Key Features

- **Dual-Layer Retrieval**: Searches Supermemory **v3** (text chunks) and **v4** (distilled memories) in parallel.
- **Active Reasoning Loop**: 
  - If retrieval score < threshold, it refines the query and searches again (up to `MAX_HOPS`).
  - Automatically handles 429 Rate Limits with exponential backoff.
- **Brand Soul**: Generates a system prompt personality from your documents to ensure on-brand tone.
- **Full Stack**: Python FastAPI backend + React/Vite frontend.

## 🛠️ Architecture

```mermaid
graph TD
    User[User] -->|Chat| API[FastAPI Backend]
    API -->|1. Classify Intent| OR[OneRouter LLM]
    API -->|2. Search| SM[Supermemory v3/v4]
    
    subgraph "Reasoning Loop"
        SM -->|3. Check Score| Check{Score > Threshold?}
        Check -->|No| Refine[Refine Query]
        Refine -->|New Query| SM
        Check -->|Yes| Synth[Synthesize Answer]
    end
    
    Synth -->|Brand Soul Context| User
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- API Keys for **Supermemory** and **OneRouter**

### 1. Backend Setup

```bash
# Clone and enter directory
git clone <your-repo-url>
cd brand-brain

# Environment
cp .env.example .env
# Edit .env and add your SUPERMEMORY_API_KEY and ONEROUTER_API_KEY

# Install & Run
python -m venv .venv
.venv/Scripts/activate  # or source .venv/bin/activate on Mac/Linux
pip install -r requirements.txt
uvicorn main:app --reload
```
Backend runs at: `http://localhost:8000`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```
Frontend runs at: `http://localhost:5173`

## ⚙️ Configuration

Tune the "brain" in `config.py`:

| Parameter | Default | Effect |
|-----------|---------|--------|
| `SIMILARITY_THRESHOLD` | `0.65` | Higher = more strict (triggers more refinement hops) |
| `MAX_HOPS` | `3` | Max number of search refinement loops (increases latency/cost) |
| `DEFAULT_MODEL` | `gpt-5.2` | Main LLM for synthesis |
| `REFINEMENT_MODEL` | `gpt-5-mini` | Cheaper LLM for internal reasoning tasks |

## 📂 Structure

- `services/reasoning_engine.py`: The core "brain" logic (hop loop).
- `services/supermemory_client.py`: Handles v3/v4 ingestion and retrieval.
- `services/onerouter_client.py`: LLM interactions with retry logic.
- `frontend/`: Minimal React UI for uploading docs & chatting.
