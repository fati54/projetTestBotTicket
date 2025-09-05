# agent.py
import os, re, requests

SYSTEM = (
    "Tu es un assistant de dev. Tu dois produire un DIFF GIT UNIFIÉ valide.\n"
    "RÈGLES:\n"
    "- Réponds STRICTEMENT par UN SEUL bloc de diff unifié, SANS texte autour.\n"
    "- INTERDITS: ```/```diff, lignes 'diff --git', lignes 'index ...', chemins './...'.\n"
    "- Entêtes OBLIGATOIRES: '--- a/<path>' et '+++ b/<path>'.\n"
    "- Pour un fichier nouveau: '--- /dev/null' puis '+++ b/<path>'.\n"
)

def call_llm(prompt: str) -> str:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    model = os.getenv("MODEL_NAME", "qwen2.5-coder:latest")
    final_prompt = f"{SYSTEM}\n\n{prompt}\n\nRENVOIE UNIQUEMENT LE DIFF."
    r = requests.post(
        f"{host}/api/generate",
        json={
            "model": model,
            "prompt": final_prompt,
            "stream": False,
            "options": {
                "temperature": 0.15,
                "top_p": 0.9,
                "stop": ["```"],  # coupe les fences si le modèle les ajoute quand même
            },
        },
        timeout=180,
    )
    r.raise_for_status()
    return r.json().get("response","")

def extract_diff(text: str) -> str:
    # coupe tout bla-bla avant la 1re entête
    m = re.search(r"(?m)^(---\\s+a/|---\\s+/dev/null)", text)
    return text[m.start():].strip() if m else text.strip()
