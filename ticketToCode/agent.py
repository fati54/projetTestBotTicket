import os, re, requests

SYSTEM = (
    "Tu es un assistant de dev. "
    "Tu renvoies STRICTEMENT un unique bloc de patch git valide entre ```diff et ```."
)

def call_llm(prompt: str) -> str:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    model = os.getenv("MODEL_NAME", "qwen2.5-coder:latest")
    final_prompt = f"""{SYSTEM}

Consignes:
- Réponds STRICTEMENT par UN SEUL bloc:
```diff
<patch ici>
```
- Pas de texte avant/après.
- Patch git unifié avec entêtes --- a/ et +++ b/.

Demande:
{prompt}
"""
    r = requests.post(
        f"{host}/api/generate",
        json={"model": model, "prompt": final_prompt, "stream": False},
        timeout=180,
    )
    r.raise_for_status()
    return r.json().get("response", "")

def extract_diff(text: str) -> str:
    m = re.search(r"```diff(.*?)```", text, re.S)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"(?m)(---\s+a/|diff\s+--git\s)", text)
    return text[m2.start():].strip() if m2 else ""
