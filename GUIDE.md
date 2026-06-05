# The Other You — Codex Implementation Guide

This document explains the full build plan for **The Other You**, from architecture to implementation to Hugging Face Spaces deployment. It is written so Codex can generate, refactor, and extend the codebase with minimal ambiguity.

---

## 1. Product Summary

**The Other You** is a playful AI Space with two modes:

- **Debate Mode**: the user enters a topic and the app generates a side-by-side argument for and against it using two different personas.
- **Mirror Mode**: the user writes three sentences about themselves, the system extracts latent traits, inverts them, and generates an alter ego plus optional “bad advisors.”

The app should feel like a **psychological toy**, not a utility chatbot. The main goal is to make users say:

- “That was funny.”
- “That felt weirdly accurate.”
- “I want to try this on myself.”

---

## 2. Primary Goals

The app should satisfy four goals:

1. **Make Codex visibly useful** in the repo by using it for core code, tests, and docs.
2. **Deliver a polished Hugging Face Space** that is fast and easy to demo.
3. **Use a small model well** rather than relying on a large model.
4. **Show a memorable interaction design** through debate, reflection, inversion, and absurd advice.

---

## 3. What Codex Should Generate

Use Codex aggressively for:

- Gradio UI layout.
- Prompt builder functions.
- Mode routing logic.
- Modal client wrapper.
- Session state management.
- Logging helpers.
- Analytics plotting code.
- README and deployment docs.
- Tests for prompt templates and response schemas.

Codex should not only generate toy snippets. It should generate **real production scaffolding** that becomes part of the final repo.

---

## 4. Tech Stack

### Frontend / UI

- **Gradio** for the interactive Space UI.
- Custom CSS for visual identity.
- Tabs or a top-level mode switch.

### Backend / Orchestration

- **Python** for app logic.
- Prompt builder module.
- Session-state management.
- Modal API calls.
- Optional caching.

### Model / Inference

- **Modal** for serverless GPU inference.
- A small instruct model such as Qwen / Mistral Small / Phi-mini.
- Optional LoRA adapter if fine-tuning is used.

### Deployment

- **Hugging Face Spaces** as the public app host.
- Modal for inference endpoint.
- Optional Hugging Face storage for adapter artifacts or dataset snapshots.

### Analytics

- Pandas for logs.
- Plotly for charts.
- CSV export for session data.

---

## 5. Repository Structure

```text
project/
  app.py
  config.py
  prompts.py
  modes/
    debate.py
    mirror.py
    advisors.py
  models/
    client.py
    schemas.py
  analytics/
    logs.py
    plots.py
  utils/
    text.py
    validation.py
  assets/
    styles.css
  tests/
    test_prompts.py
    test_schemas.py
    test_modes.py
  README.md
  requirements.txt
  .gitignore
```

Suggested responsibilities:

- `app.py`: Gradio entrypoint and layout.
- `config.py`: constants, environment variables, mode options.
- `prompts.py`: prompt templates and prompt assembly.
- `modes/`: mode-specific orchestration logic.
- `models/client.py`: Modal request functions.
- `models/schemas.py`: structured response definitions.
- `analytics/`: logging and chart generation.
- `utils/`: small helpers.
- `tests/`: correctness checks.

---

## 6. User Flows

### 6.1 Debate Mode

Flow:

1. User enters a topic.
2. User chooses a persona for each side.
3. User adjusts sliders such as aggression, confidence, rigor, and length.
4. App builds two prompts: one for the **For** side and one for the **Against** side.
5. Both prompts are sent to Modal in parallel.
6. App renders the two answers side by side.
7. Optionally, a judge prompt generates a meta-summary.
8. Interaction is logged.

### 6.2 Mirror Mode

Flow:

1. User writes three sentences about themselves.
2. App extracts latent traits.
3. App inverts those traits.
4. App generates an alter ego based on the inverted profile.
5. Optional bad advisors can be added.
6. App renders the result as a reflective, funny conversation.
7. Interaction is logged.

---

## 7. Core Modules

### 7.1 `prompts.py`

This file should contain all prompt templates.

Required prompt types:

- Debate For persona prompt.
- Debate Against persona prompt.
- Judge prompt.
- Trait extraction prompt.
- Trait inversion prompt.
- Alter ego prompt.
- Bad advisor prompt.

Prompt rules:

- Keep prompts short and structured.
- Use explicit output formats when possible.
- Prefer JSON outputs for extraction tasks.
- Keep debate responses readable and visibly distinct.

### 7.2 `models/client.py`

This file should handle all calls to Modal.

Expected functions:

- `generate_text(prompt, mode, params)`
- `generate_for_debate(topic, persona, params)`
- `generate_against_debate(topic, persona, params)`
- `extract_traits(text)`
- `generate_alter_ego(traits)`
- `generate_bad_advisor(text, advisor_type)`

Requirements:

- Support timeout handling.
- Support retries.
- Return structured data where possible.
- Keep transport details isolated from business logic.

### 7.3 `modes/debate.py`

This should orchestrate Debate Mode.

Responsibilities:

- Validate inputs.
- Build prompts.
- Call model endpoints in parallel.
- Collect outputs.
- Optionally run the judge.
- Return data ready for UI rendering.

### 7.4 `modes/mirror.py`

This should orchestrate Mirror Mode.

Responsibilities:

- Validate the three-sentence input.
- Extract traits.
- Apply inversion logic.
- Build alter ego prompt.
- Optionally invoke bad advisors.
- Return a structured response object.

### 7.5 `analytics/logs.py`

This file should manage session logging.

Store fields such as:

- Timestamp.
- Mode.
- Persona choices.
- Slider values.
- Model latency.
- Prompt lengths.
- Output lengths.
- Optional click or toggle states.

### 7.6 `analytics/plots.py`

This file should generate charts from logs.

Suggested charts:

- Persona frequency bar chart.
- Latency line chart.
- Inversion depth vs output length scatter chart.
- Trait frequency histogram.
- Radar chart for user profile versus alter ego.

---

## 8. Modal Inference Strategy

Use Modal as the main LLM backend.

### Why Modal

- Serverless GPU access.
- Python-native workflows.
- Good for temporary hackathon workloads.
- Scale to zero when idle.
- Suitable for serving one small model well.

### Modal usage pattern

Use Modal for:

- Live inference.
- Optional LoRA fine-tuning.
- Batch analytics jobs.

Avoid using Modal for:

- UI rendering.
- Heavy frontend state.
- Anything that can run locally in the Space.

---

## 9. Model Strategy

### Recommended base model

Use one small instruct model for all modes.

Best fit:

- A small Qwen or Mistral class model.
- Target range: about 2B to 4B parameters.
- Strong instruction following and roleplay behavior.

### Why a small model

- Faster responses.
- Lower cost.
- Better fit for hackathon constraints.
- Easier to deploy.

### Model behavior goals

The model should be good at:

- Persona consistency.
- Concise debate answers.
- JSON extraction.
- Character voice.
- Short reflective responses.

---

## 10. Fine-Tuning Strategy

Fine-tuning is optional, but if done, keep it narrow.

### Fine-tune only if

- Trait extraction is unreliable.
- Persona voice separation is weak.
- You have enough quality examples.

### Do not fine-tune for

- General intelligence.
- Broad knowledge.
- Big parameter jumps.

### Best fine-tuning target in this project

The strongest fine-tuning use case is **Mirror Mode trait extraction and inversion consistency**.

This is better than trying to improve every output style at once.

### Data format

Use JSONL examples like:

```json
{
  "input": "I like structure, but I procrastinate under pressure. I care about precision. I avoid conflict.",
  "traits": {
    "values": ["structure", "precision"],
    "tone": "careful",
    "fears": ["conflict", "failure under pressure"]
  },
  "inverted_traits": {
    "values": ["spontaneity", "chaos"],
    "tone": "bold",
    "fears": ["boredom", "over-control"]
  }
}
```

### Fine-tuning approach

Use LoRA or QLoRA on a small model.

Recipe:

- Start from a good instruct model.
- Convert data to instruction chat format.
- Train adapters only.
- Evaluate on a small held-out set.
- Keep the adapter versioned.

### Fine-tuning objective

The goal is not perfection. The goal is:

- Better structured outputs.
- Better voice separation.
- Better user delight.

---

## 11. Deployment Plan for Hugging Face Spaces

### 11.1 Space type

Use a **Gradio Space**.

### 11.2 Environment variables

Recommended env vars:

- `MODAL_ENDPOINT_URL`
- `MODAL_API_KEY`
- `MODEL_NAME`
- `USE_CACHE`
- `DEBUG`

### 11.3 Requirements file

Include at least:

- `gradio`
- `requests` or `httpx`
- `pydantic`
- `pandas`
- `plotly`
- `numpy`
- any Modal client libs you need

### 11.4 Startup flow

On Space startup:

1. Load CSS.
2. Initialize state.
3. Prepare model client.
4. Render mode switch UI.
5. Lazy-load analytics if needed.

### 11.5 Space behavior

The Space should:

- Stay responsive.
- Show loading states.
- Handle retries gracefully.
- Avoid blocking the UI for long GPU calls.

### 11.6 Deployment checklist

- Confirm Modal endpoint is reachable.
- Confirm prompts return valid structured output.
- Confirm both modes work independently.
- Confirm judge and advisors do not break UI.
- Confirm logs are saved correctly.

---

## 12. UI Layout

### Main layout

- Header with app title.
- Mode selector.
- Primary input panel.
- Output panel.
- Advanced settings accordion.
- Optional analytics tab.

### Debate layout

- Left column: For side.
- Right column: Against side.
- Bottom: judge summary.

### Mirror layout

- Input box for three sentences.
- Trait reveal toggle.
- Inversion depth slider.
- Bad advisor toggle.
- Output cards for alter ego and advisor.

---

## 13. Testing Plan

Tests should validate both code and behavior.

### Unit tests

- Prompt format tests.
- Schema validation tests.
- Mode routing tests.
- Trait inversion helper tests.

### Behavioral tests

- Debate responses are different across personas.
- Mirror extraction returns structured data.
- Bad advisor is enabled only when toggled.

### Regression tests

- Prompts do not break after refactoring.
- JSON outputs remain parseable.
- Modal API contract remains stable.

---

## 14. Performance Priorities

Prioritize these in order:

1. Fast first token.
2. Stable structured output.
3. Good persona separation.
4. Clean UI rendering.
5. Analytics as a bonus.

If something must be cut, cut analytics before cutting the main interaction modes.

---

## 15. What Wins the Hackathon

The strongest version of this project will show:

- Clear Codex usage in the repo.
- A small model that feels surprisingly alive.
- A polished Space experience.
- A concept that is easy to demo in under one minute.
- One memorable twist: the alter ego + bad advisor combination.

That combination is more important than large-scale fine-tuning.

---

## 16. Implementation Order

Recommended build order:

1. Build the Gradio shell.
2. Add Debate Mode with one base model call.
3. Add Mirror Mode with trait extraction.
4. Add prompt builders and structured outputs.
5. Add Modal backend.
6. Add judge and bad advisor logic.
7. Add logging.
8. Add analytics charts.
9. Polish CSS and README.
10. Add tests and deployment notes.

---

## 17. Final Build Principle

Make the app feel like a small experiment in identity and argument, not a standard chatbot.

The winning formula is:

- **Play**.
- **Reveal**.
- **Weirdness**.

If all three are present, the app will feel unique.