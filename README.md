# The Other You

> a playful identity machine for debate, inversion, and weirdly specific advice

**The Other You** is a psychological toy built as a Hugging Face Gradio Space. It uses a small LLM (Qwen 2.5 7B via Modal) to generate two modes of interaction:

- **Debate Mode** — enter a topic and two AI personas argue for and against it in a multi-round debate.
- **Mirror Mode** — describe yourself in three sentences; the system extracts latent traits, inverts them, and generates an alter ego with optional bad advisors.

---

## Features

- **Multi-round debates** — configurable personas, aggression, rigor, and length sliders per round
- **Neutral judge summaries** — optional meta-summary after each debate
- **Trait extraction & inversion** — automatically derives and flips personality traits from user input
- **Alter ego generation** — builds a reflective mirror persona that talks back
- **Bad advisor toggle** — switches the mirror to give absurd, funny advice instead
- **Session analytics** — Plotly-based mode frequency and latency charts from CSV logs
- **Streaming UI** — Gradio yields intermediate debate results round-by-round
- **Dark brutalist theme** — custom CSS with two-font editorial design

---

## Architecture

```mermaid
flowchart TD
    A[User in Hugging Face Space] --> B[Gradio UI]
    B --> C{Mode Switch}

    C --> D[Debate Mode]
    C --> E[Mirror Mode]

    D --> D1[Topic Input]
    D1 --> D2[Persona Selectors]
    D2 --> D3[Slider Controls]
    D3 --> D4[Prompt Builder]
    D4 --> D5[Modal Inference API]
    D5 --> D6[For Response]
    D5 --> D7[Against Response]
    D7 --> D8[Judge Agent]
    D8 --> D9[Side-by-side Output]
    D9 --> D10[Session Logs]

    E --> E1[3 Sentence Self-Description]
    E1 --> E2[Trait Extraction]
    E2 --> E3[Inversion Engine]
    E3 --> E4[Alter Ego Prompt]
    E4 --> E5[Modal Inference API]
    E5 --> E6[Alter Ego Reply]
    E6 --> E7[Bad Advisor Toggle]
    E7 --> E8[Bad Advisor Prompt]
    E8 --> E9[Modal Inference API]
    E9 --> E10[Mirror Output]
    E10 --> E11[Session Logs]

    D10 --> F[Analytics Jobs]
    E11 --> F
    F --> F1[Plotly Charts]
    F1 --> F2[Insights Panel]

    L[Modal] --> M[GPU Inference]
    L --> N[Optional LoRA Fine-tuning]

    K[Repo] --> B
    M --> D4
    M --> E4
    M --> E8
```

### Sequence flow

```mermaid
sequenceDiagram
    autonumber

    actor User
    participant UI as Hugging Face Space / Gradio UI
    participant Orchestrator as Python Orchestrator
    participant Prompt as Prompt Builder
    participant Modal as Modal LLM Endpoint
    participant Store as Session Log / Analytics

    User->>UI: Open app and choose mode
    UI->>Orchestrator: Send mode + inputs

    alt Debate Mode
        Orchestrator->>Prompt: Build For/Against prompts
        Prompt-->>Orchestrator: Persona-specific prompt payloads

        par Parallel generation
            Orchestrator->>Modal: Generate For response
            Orchestrator->>Modal: Generate Against response
        end

        Modal-->>Orchestrator: For response
        Modal-->>Orchestrator: Against response

        opt Judge summary
            Orchestrator->>Prompt: Build judge prompt
            Prompt-->>Orchestrator: Judge payload
            Orchestrator->>Modal: Generate judge summary
            Modal-->>Orchestrator: Judge response
        end

        Orchestrator->>Store: Log topic, personas, outputs, latency
        Orchestrator-->>UI: Render side-by-side debate
        UI-->>User: Show debate result

    else Mirror Mode
        Orchestrator->>Prompt: Build trait extraction prompt
        Prompt-->>Orchestrator: Extraction payload
        Orchestrator->>Modal: Extract traits
        Modal-->>Orchestrator: Trait JSON

        Orchestrator->>Orchestrator: Invert traits
        Orchestrator->>Prompt: Build alter-ego prompt
        Prompt-->>Orchestrator: Alter-ego payload
        Orchestrator->>Modal: Generate alter-ego reply
        Modal-->>Orchestrator: Alter-ego response

        opt Bad Advisor enabled
            Orchestrator->>Prompt: Build bad-advisor prompt
            Prompt-->>Orchestrator: Advisor payload
            Orchestrator->>Modal: Generate bad-advisor reply
            Modal-->>Orchestrator: Advisor response
        end

        Orchestrator->>Store: Log traits, inversion depth, outputs
        Orchestrator-->>UI: Render mirror output
        UI-->>User: Show alter ego and advisor
    end
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend / UI | Gradio |
| CSS | Custom dark brutalist theme (Fraunces + Fragment Mono) |
| Inference | Modal (serverless GPU) |
| Model | Qwen/Qwen2.5-7B-Instruct |
| Prompts | Python prompt builder functions |
| Schemas | Pydantic |
| Logging | Pandas (CSV) |
| Analytics | Plotly |
| Deployment | Hugging Face Spaces |

---

## Project Structure

```
project/
  app.py                   # Gradio entrypoint
  config.py                # Constants, env vars, CSS loader
  prompts.py               # Prompt templates and assembly
  modal_app.py             # Modal serverless GPU app (vLLM)
  ui.py                    # Gradio UI layout and rendering
  styles.css               # Custom dark editorial stylesheet

  modes/
    debate.py              # Debate mode orchestration (streaming + blocking)
    mirror.py              # Mirror mode orchestration (traits, inversion, chat)

  models/
    client.py              # Model client (Modal remote + local fallback)
    schemas.py             # Pydantic response schemas

  analytics/
    logs.py                # CSV session logging
    plots.py               # Plotly chart generation

  utils/
    text.py                # Text helpers, inversion map, excerpting
    validation.py          # Input validation

  tests/                   # (planned)
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- A Modal account and API key (for GPU inference)

### Installation

```bash
# Clone the repo
git clone https://github.com/yourusername/the-other-you
cd the-other-you

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Copy `.env` and fill in your Modal credentials:

```env
MODAL_ENDPOINT_URL=https://your-modal-endpoint.modal.run
MODAL_API_KEY=your-api-key
MODEL_NAME=Qwen/Qwen2.5-7B-Instruct
USE_CACHE=true
```

### Run locally

```bash
python app.py
```

The app will start on `http://localhost:7860`. Without a configured Modal endpoint,
`ModelClient` falls back to a local demo mode that generates plausible-looking
placeholder responses.

### Deploy Modal endpoint

```bash
pip install modal
modal deploy modal_app.py
```

The endpoint URL is printed after deployment. Set it as `MODAL_ENDPOINT_URL` in `.env`.

---

## Usage

### Debate Mode

1. Enter a topic (e.g. "Cities are better than villages")
2. Choose personas for the FOR and AGAINST sides
3. Adjust sliders: aggression, rigor, max rounds, output length
4. Click **Launch Debate**
5. Watch the multi-round exchange stream in, then read the judge summary

### Mirror Mode

1. Write exactly three sentences describing yourself
2. Toggle inversion depth, trait reveal, and bad advisor
3. Click **Start Mirror Session**
4. Chat with your alter ego — it responds based on your extracted traits
5. Toggle **Bad Advisor** mid-session for absurd advice
6. Click **End Session** to get a reflective summary

---

## Configuration

All configuration lives in `config.py` and `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `MODAL_ENDPOINT_URL` | `""` | Modal FastAPI endpoint URL |
| `MODAL_API_KEY` | `""` | Auth token for Modal endpoint |
| `MODEL_NAME` | `"local-demo"` | Model identifier |
| `USE_CACHE` | `true` | Fall back to local demo on remote failure |
| `DEBUG` | `false` | Enable debug output |

---

## Modal Deployment

The `modal_app.py` deploys a vLLM-powered inference server on Modal using an A10G GPU with Qwen 2.5 7B Instruct. Key details:

- **GPU**: A10G (scaledown after 5 min idle)
- **Framework**: vLLM with eager mode
- **Max tokens**: per-mode limits in `MODE_MAX_TOKENS` (40–150 tokens)
- **Auth**: Bearer token via Modal secrets
- **Endpoint**: FastAPI with auto-generated docs at `/docs`

To customize the model or parameters, edit `modal_app.py`:

```python
MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
gpu="A10G"
scaledown_window=300
```

---

## License

MIT
