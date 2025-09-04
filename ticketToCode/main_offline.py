import os, re, subprocess, pathlib, sys
from dotenv import load_dotenv
from repo_scanner import read_config, list_files, read_ticket, git_root
from git_ops import ensure_branch, stage_commit
from agent import call_llm, extract_diff, apply_diff
from render import offline_comment

def run_offline():
    load_dotenv()
    cfg = read_config()
    ticket_path = os.getenv("TICKET_FILE","./ticket.yaml")
    if not os.path.exists(ticket_path):
        print(f"[ERREUR] TICKET_FILE introuvable: {ticket_path}. Copiez ticket.example.yaml en ticket.yaml puis éditez.")
        sys.exit(1)

    ticket = read_ticket(ticket_path)
    issue_key = ticket.get("key","TICKET-LOCAL")
    summary = ticket.get("summary","Résumé manquant")
    description = ticket.get("description","")

    # Toujours travailler à la racine du repo
    root = git_root()
    os.chdir(root)

    # 1) Branche locale
    safe_summary = re.sub(r'[^a-zA-Z0-9_-]+','-', summary.lower())[:40].strip('-')
    branch = f"{cfg['branch_prefix']}/{issue_key}-{safe_summary}"
    ensure_branch(branch)

    # 2) Contexte repo → prompt
    files = list_files(cfg["file_globs"])
    files_preview = "\n".join(f"- {f}" for f in files[:50])

    prompt = f"""
Ticket: {issue_key} — {summary}

Description:
{description}

Contexte repo (échantillon):
{files_preview}

Objectif:
1) Expliquer simplement quoi faire.
2) Donner un plan d'intervention par étapes.
3) Proposer un patch en diff unifié (format `git diff`), minimal mais fonctionnel, incluant tests si possible.

Réponds au format:
### EXPLICATION
...
### PLAN
- ...
### DIFF
```diff
<diff ici>
```
"""

    # 3) Appel LLM
    llm_out = call_llm(prompt)

    # 4) Parse sections
    exp = ""
    plan = ""
    if "### PLAN" in llm_out:
        exp = llm_out.split("### PLAN")[0].replace("### EXPLICATION","").strip()
    if "### DIFF" in llm_out:
        plan = llm_out.split("### PLAN")[1].split("### DIFF")[0].strip()
    diff = extract_diff(llm_out)

    # 5) Appliquer le patch
    ok_apply = False
    if diff:
        ok_apply = apply_diff(diff)

    # 6) Tests éventuels
    tests_ok = None
    if ok_apply and cfg.get("tests",{}).get("command"):
        tests_ok = (subprocess.run(cfg["tests"]["command"], shell=True).returncode == 0)

    # 7) Commit local (pas de push, pas de PR)
    commit_msg = cfg["commit_template"].format(issue=issue_key, summary=summary)
    changed = ok_apply and stage_commit(commit_msg)

    # 8) Générer un commentaire Markdown local
    out_dir = pathlib.Path(cfg.get("comment_out_dir","comments"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{issue_key}.md"
    report = offline_comment(issue_key, exp, plan, tests_ok=tests_ok, branch=branch)
    out_path.write_text(report, encoding="utf-8")

    # 9) Logs console
    print(f"[OK] Branche locale : {branch}")
    if changed:
        print(f"[OK] Commit local : {commit_msg}")
    else:
        print("[INFO] Aucun changement committé (pas de diff ou échec d’application).")
    print(f"[OK] Rapport : {out_path.resolve()}")

if __name__ == "__main__":
    run_offline()
