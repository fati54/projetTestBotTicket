import os, re, subprocess, pathlib, sys, glob
from dotenv import load_dotenv
from repo_scanner import read_config, list_files, read_ticket, git_root, try_read
from git_ops import ensure_branch, stage_commit
from agent import call_llm, extract_diff
from render import offline_comment
from patch_utils import (
    sanitize_diff,
    paths_from_diff,
    backup_targets,
    apply_git_patch,
    find_rejects,
    build_retry_prompt,
)

def run_offline():
    load_dotenv()
    cfg = read_config()
    ticket_path = os.getenv("TICKET_FILE", "./ticket.yaml")
    if not os.path.exists(ticket_path):
        print(f"[ERREUR] TICKET_FILE introuvable: {ticket_path}. Copiez ticket.example.yaml en ticket.yaml puis éditez.")
        sys.exit(1)

    ticket = read_ticket(ticket_path)
    issue_key = ticket.get("key", "TICKET-LOCAL")
    summary = ticket.get("summary", "Résumé manquant")
    description = ticket.get("description", "")

    root = git_root()
    os.chdir(root)

    safe_summary = re.sub(r"[^a-zA-Z0-9_-]+", "-", summary.lower())[:60].strip("-")
    branch = f"{cfg['branch_prefix']}/{issue_key}-{safe_summary}"
    ensure_branch(branch)

    files = list_files(cfg["file_globs"])
    files_preview = "\n".join(f"- {f}" for f in files[:50])

    small_sources = []
    for f in files:
        txt = try_read(f, max_kb=64)
        if txt:
            small_sources.append((f, txt))
        if len(small_sources) >= 5:
            break
    inline_ctx = "\n".join([f"--- {p} ---\n{t}" for p,t in small_sources])

    prompt = f"""Ticket: {issue_key} — {summary}

Description:
{description}

Contexte repo (échantillon):
{files_preview}

Extraits de code (lecture seule):
{inline_ctx}

Objectif:
1) Expliquer simplement quoi faire.
2) Donner un plan par étapes.
3) Proposer un patch en diff unifié (format `git diff`) minimal mais fonctionnel.

Réponds STRICTEMENT par un unique bloc:
```diff
<diff ici>
```
"""

    llm_out = call_llm(prompt)
    raw_diff = extract_diff(llm_out) or ""
    diff_text = sanitize_diff(raw_diff) if cfg.get("sanitize_patch", True) else (raw_diff or "")

    patch_dir = pathlib.Path(cfg.get("patch_out_dir", "patches"))
    patch_dir.mkdir(parents=True, exist_ok=True)
    patch_path = patch_dir / f"{issue_key}.patch"
    patch_path.write_text(diff_text, encoding="utf-8")

    targets = paths_from_diff(diff_text)
    backups = backup_targets(targets, prefix=cfg.get("backup_prefix","bu_")) if targets else []

    rejects = []
    changed = False
    tests_ok = None
    retries_info = []

    if diff_text.strip():
        mode = (cfg.get("apply") or {}).get("mode", "reject")
        ok = apply_git_patch(str(patch_path), mode=mode, from_path=True)
        rejects = find_rejects(".")

        if rejects and (cfg.get("retry", {}).get("enabled", True)):
            max_attempts = int(cfg.get("retry", {}).get("max_attempts", 2))
            for attempt in range(1, max_attempts+1):
                rej_path = rejects[0]
                target_file = rej_path[:-4] if rej_path.endswith(".rej") else ""
                if not target_file or not os.path.exists(target_file):
                    break
                retry_prompt = build_retry_prompt(rej_path, target_file)
                resp = call_llm(retry_prompt)
                retry_diff = sanitize_diff(extract_diff(resp))
                patch_retry = patch_dir / f"{issue_key}_retry{attempt}.patch"
                patch_retry.write_text(retry_diff, encoding="utf-8")
                ok2 = apply_git_patch(str(patch_retry), mode=mode, from_path=True)
                rejects = find_rejects(".")
                retries_info.append(f"retry#{attempt}: {'OK' if ok2 and not rejects else 'rejets restants'} ({patch_retry})")
                if ok2 and not rejects:
                    break

        if not rejects:
            changed = stage_commit(cfg["commit_template"].format(issue=issue_key, summary=summary))

        if cfg.get("tests", {}).get("command"):
            tests_ok = (subprocess.run(cfg["tests"]["command"], shell=True).returncode == 0)

    out_dir = pathlib.Path(cfg.get("comment_out_dir","comments"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{issue_key}.md"

    exp = plan = ""
    if "### PLAN" in llm_out:
        exp = llm_out.split("### PLAN")[0].replace("### EXPLICATION", "").strip()
    if "```" in llm_out:
        plan = llm_out.split("```")[0].split("### PLAN")[-1].strip()

    report = offline_comment(
        issue_key, exp, plan,
        tests_ok=tests_ok, branch=branch,
        backups=backups, rejects=rejects,
        patch_path=str(patch_path), retries_info=retries_info
    )
    out_path.write_text(report, encoding="utf-8")

    print(f"[OK] Branche locale : {branch}")
    if changed and not rejects:
        print(f"[OK] Commit local : {cfg['commit_template'].format(issue=issue_key, summary=summary)}")
    if rejects:
        print(f"[WARN] Rejets détectés ({len(rejects)}). Voir fichiers .rej et {patch_path}")
    print(f"[OK] Rapport : {out_path.resolve()}")
    print(f"[OK] Patch   : {patch_path.resolve()}")

if __name__ == "__main__":
    run_offline()
