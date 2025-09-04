import os, re, subprocess

SYSTEM = "Tu es un assistant de dev. Tu proposes un plan concis, puis un patch en diff unifié."

def call_llm(prompt):
    model = os.getenv("MODEL_NAME","qwen2.5-coder:latest")
    if os.getenv("OLLAMA_HOST"):
        import requests
        r = requests.post(os.getenv("OLLAMA_HOST")+"/api/generate", json={"model": model, "prompt": prompt, "stream": False})
        r.raise_for_status()
        return r.json()["response"]
    else:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role":"system","content":SYSTEM},{"role":"user","content":prompt}],
            temperature=0.2,
        )
        return resp.choices[0].message.content

def extract_diff(llm_text):
    m = re.search(r"```diff(.*?)```", llm_text, re.S)
    return m.group(1).strip() if m else None

def apply_diff(diff_text):
    with open("tmp.patch","w", encoding="utf-8") as f: 
        f.write(diff_text + "\n")
    return subprocess.run(["git","apply","--whitespace=fix","tmp.patch"]).returncode == 0
