#!/usr/bin/env python3
"""
Agent local **ultra-minimal** pour traiter un ticket dans **ton repo simple**.

Spécial pour ta structure:
- app.py
- tests/, conftest.py
- ticket.yaml (id, title, description, optional acceptance_criteria)
- patches/ (les diffs générés y seront sauvegardés)

Fonctions:
- Lit `ticket.yaml`
- Crée une branche `feature/<id>`
- Construit un contexte très léger (contenu de app.py, tests/ et ticket.yaml)
- Demande au LLM **local** (API OpenAI-compatible: Ollama/LM Studio) un **plan** + **patch unifié**
- Sauvegarde le patch dans `patches/<id>.diff`, l'applique (option `--no-apply` pour juste prévisualiser)
- Lance `pytest` si présent, commit, push (optionnel)

Usage typique:
  python agent_simple.py --ticket-file ticket.yaml --push false --model qwen2.5-coder:7b

Pré-requis:
  export OPENAI_BASE_URL=http://localhost:11434/v1
  export OPENAI_API_KEY=ollama
  pip install openai pyyaml
"""
from __future__ import annotations
import argparse
import os
import sys
import subprocess
from pathlib import Path
from typing import List
import yaml

# ---------------- utils shell ----------------

def run(cmd: List[str], cwd: Path | None = None, check: bool = True) -> str:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"Cmd failed: {' '.join(cmd)}
STDOUT:
{p.stdout}
STDERR:
{p.stderr}")
    return p.stdout.strip()

# --------------- git helpers --------------

def ensure_clean_repo(repo: Path):
    if run(["git","status","--porcelain"], cwd=repo):
        raise RuntimeError("Repo non clean. Commit/stash avant.")

def create_branch(repo: Path, ticket_id: str, base: str = "origin/main") -> str:
    try: run(["git","fetch","--all"], cwd=repo, check=False)
    except Exception: pass
    base_ref = base.split("/")[-1]
    try: run(["git","checkout", base_ref], cwd=repo)
    except Exception: pass
    try: run(["git","pull","--rebase"], cwd=repo, check=False)
    except Exception: pass
    branch = f"feature/{ticket_id}"
    run(["git","checkout","-b", branch], cwd=repo)
    return branch

def git_commit(repo: Path, msg: str):
    run(["git","add","-A"], cwd=repo)
    run(["git","commit","--allow-empty","-m", msg], cwd=repo)

def git_push(repo: Path, branch: str):
    run(["git","push","-u","origin", branch], cwd=repo)

# --------------- contexte léger --------------

def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""

def build_context(repo: Path) -> dict:
    app = read_text(repo/"app.py")
    conftest = read_text(repo/"conftest.py")
    tests = {}
    for p in sorted((repo/"tests").rglob("*.py")) if (repo/"tests").exists() else []:
        rel = str(p.relative_to(repo))
        tests[rel] = read_text(p)
    extra = {}
    for p in sorted((repo/"ticketToCode").rglob("*")) if (repo/"ticketToCode").exists() else []:
        if p.is_file() and p.stat().st_size < 300_000:
            extra[str(p.relative_to(repo))] = read_text(p)
    return {
        "app.py": app,
        "conftest.py": conftest,
        "tests": tests,
        "ticketToCode": extra,
    }

# --------------- LLM local --------------
class LocalOpenAI:
    def __init__(self, model: str):
        from openai import OpenAI
        base = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENAI_API_BASE") or "http://localhost:11434/v1"
        key = os.getenv("OPENAI_API_KEY", "ollama")
        self.client = OpenAI(base_url=base, api_key=key)
        self.model = model
    def ask(self, system: str, user: str, max_tokens=2200) -> str:
        r = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role":"system","content": system},
                {"role":"user","content": user},
            ],
            temperature=0.2,
            max_tokens=max_tokens,
        )
        return r.choices[0].message.content

SYSTEM = (
    "Tu es un développeur senior. Fournis 1) un plan court 2) un patch unifié entre <patch>...</patch>. "
    "Le patch doit être minimal, cohérent, avec tests si utile."
)

def make_user_prompt(ticket: dict, ctx: dict) -> str:
    import json
    note = {
        "ticket": ticket,
        "repo_excerpt": ctx,
    }
    return (
        "Résous le ticket ci-dessous sur le repo fourni.
"
        "Retourne d'abord un plan (3-5 étapes), puis un patch unifié prêt à appliquer.
"
        "<contexte>
" + json.dumps(note, ensure_ascii=False)[:120000] + "
</contexte>
"
        "<format>
1) Plan
2) <patch>...diff unifié...</patch>
</format>
"
    )

# --------------- patch apply --------------

def apply_patch(repo: Path, diff_text: str):
    patches_dir = repo/"patches"
    patches_dir.mkdir(exist_ok=True)
    tmp = patches_dir/"current.diff"
    tmp.write_text(diff_text)
    run(["patch","-p1","-i", str(tmp)], cwd=repo)

# --------------- tests --------------

def run_pytests(repo: Path) -> str:
    if (repo/"pytest.ini").exists() or (repo/"pyproject.toml").exists() or (repo/"tests").exists():
        out = run(["pytest","-q"], cwd=repo, check=False)
        return out
    return "Aucun test détecté."

# --------------- main --------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket-file", default="ticket.yaml")
    ap.add_argument("--model", default=os.getenv("MODEL","qwen2.5-coder:7b"))
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--push", type=str, default="false")
    ap.add_argument("--no-apply", action="store_true")
    args = ap.parse_args()

    repo = Path(".").resolve()
    ensure_clean_repo(repo)

    # Lire le ticket
    data = yaml.safe_load(Path(args.ticket_file).read_text(encoding="utf-8"))
    ticket_id = str(data.get("id") or data.get("ticket") or data.get("key") or "TCK-LOCAL")
    title = data.get("title") or data.get("summary") or "Ticket local"

    branch = create_branch(repo, ticket_id, base=args.base)

    ctx = build_context(repo)
    client = LocalOpenAI(args.model)
    prompt = make_user_prompt({"id": ticket_id, "title": title, **{k:v for k,v in data.items() if k not in {"id","title"}}}, ctx)

    print(f"[agent] Modèle: {args.model}")
    reply = client.ask(SYSTEM, prompt, max_tokens=3000)

    print("
===== RÉPONSE DU MODÈLE =====
")
    print(reply)

    start = reply.find("<patch>")
    end = reply.find("</patch>")
    if start == -1 or end == -1:
        print("[agent] Pas de patch détecté. Stop.")
        sys.exit(2)
    diff = reply[start+len("<patch>"):end].strip()

    # Sauvegarde le diff
    (repo/"patches").mkdir(exist_ok=True)
    diff_path = repo/"patches"/f"{ticket_id}.diff"
    diff_path.write_text(diff)
    print(f"
[agent] Patch sauvegardé: {diff_path}")

    if not args.no_apply:
        print("[agent] Application du patch...")
        apply_patch(repo, diff)
        print("[agent] Tests...")
        print(run_pytests(repo))
        git_commit(repo, f"{ticket_id}: {title}

Co-authored-by: ai-agent <local@agent>")
        if args.push.lower()=="true":
            git_push(repo, branch)

    print("
[agent] Terminé. Branche:", branch)

if __name__ == "__main__":
    main()

