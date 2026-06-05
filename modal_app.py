from __future__ import annotations

import modal

app = modal.App("the-other-you-qwen")

vllm_image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.4.1-cudnn-devel-ubuntu22.04",
        add_python="3.12",
    )
    .pip_install(
        "vllm>=0.8.0",
        "huggingface-hub[hf_xet]>=0.28.0",
    )
)

MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"

MODE_MAX_TOKENS = {
    "debate_for": 45,
    "debate_against": 45,
    "debate_turn": 40,
    "debate_summary": 80,
    "judge": 60,
    "alter_ego": 50,
    "bad_advisor": 40,
    "traits": 150,
    "mirror_persona": 50,
    "mirror_response": 40,
    "mirror_summary": 80,
}


@app.cls(
    image=vllm_image,
    gpu="A10G",
    scaledown_window=300,
    timeout=600,
    secrets=[modal.Secret.from_name("huggingface-secret", required_keys=["HF_TOKEN"]),
             modal.Secret.from_name('the-other-you-auth')],
)
class QwenEngine:
    @modal.enter()
    def load_model(self):
        from vllm import LLM

        self.engine = LLM(
            model=MODEL_NAME,
            dtype="bfloat16",
            max_model_len=4096,
            enforce_eager=True,
        )

    @modal.method()
    def generate(self, prompt: str, max_tokens: int = 256) -> str:
        from vllm import SamplingParams

        params = SamplingParams(
            max_tokens=max_tokens,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.15,
            stop=["\n\n", "Example:", "Your turn:", "Your argument:", "Your response:", "\n#", "\n*", "\n-", "\n1.", "\n2.", "\n3.", "\n4.", "\n5."],
        )
        
        messages = [
            {"role": "system", "content": "You are debating. Give ONE short point in 2 simple sentences (20-40 words). Use casual language. No markdown, no lists, no explanations."},
            {"role": "user", "content": prompt}
        ]
        
        outputs = self.engine.chat(messages, params)
        text = outputs[0].outputs[0].text.strip()
        
        words = text.split()
        if len(words) > 45:
            text = ' '.join(words[:45])
            if not text.endswith(('.', '!', '?')):
                text += '.'
        
        return text


@app.function(image=vllm_image)
@modal.fastapi_endpoint(method="POST", docs=True)
def infer(payload: dict) -> dict:
    import os

    expected_token = os.environ.get("MODAL_API_KEY", "")
    auth_header = payload.get("_auth", "")
    if expected_token and auth_header != expected_token:
        return {"error": "unauthorized"}, 401

    prompt = payload.get("prompt", "")
    mode = payload.get("mode", "")
    if not prompt:
        return {"error": "prompt is required"}, 400

    max_tokens = MODE_MAX_TOKENS.get(mode, 256)

    try:
        text = QwenEngine().generate.remote(prompt, max_tokens=max_tokens)
    except Exception as e:
        return {"error": str(e)}, 500

    return {"text": text, "model": MODEL_NAME, "mode": mode}