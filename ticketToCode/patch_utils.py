import os, re, shutil, pathlib, subprocess, time

def sanitize_diff(raw: str) -> str:
    if not raw:
        return ""
    t = raw.strip()
    t = re.sub(r"^```(?:diff)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    m = re.search(r"(?m)^(---\s|diff --git )", t)
    if m:
        t = t[m.start():]
    t = re.sub(r"(?m)^index\s+.*$", "", t)
    if not t.endswith("\n"):
        t += "\n"
    return t

def paths_from_diff(diff_text: str):
    if not diff_text:
        return []
    files = []
    blocks = re.findall(r"(?m)^---\s+(?:a/)?([^\s]+)\n\+\+\+\s+(?:b/)?([^\s]+)", diff_text)
    for _, newp in blocks:
        if newp and newp != "/dev/null":
            files.append(newp)
    return list(dict.fromkeys(files))

def backup_targets(paths, prefix="bu_"):
    backed = []
    for p in paths:
        if not os.path.exists(p):
            continue
        base = os.path.basename(p)
        dir_ = os.path.dirname(p) or "."
        dst = os.path.join(dir_, f"{prefix}{base}")
        if os.path.exists(dst):
            ts = time.strftime("%Y%m%d-%H%M%S")
            dst = os.path.join(dir_, f"{prefix}{ts}_{base}")
        pathlib.Path(dir_).mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        backed.append(dst)
    return backed

def apply_git_patch(path_or_text: str, mode: str = "reject", from_path: bool = False) -> bool:
    patch_file = path_or_text if from_path else "tmp.patch"
    if not from_path:
        with open(patch_file, "w", encoding="utf-8") as f:
            f.write(path_or_text)
            if not path_or_text.endswith("\n"):
                f.write("\n")
    args = ["git", "apply", "--whitespace=fix", patch_file]
    if mode == "reject":
        args.insert(2, "--reject")
    rc = subprocess.run(args).returncode
    return rc == 0

def find_rejects(start_dir='.'):
    rejs = []
    for root, _, files in os.walk(start_dir):
        for fn in files:
            if fn.endswith('.rej'):
                rejs.append(os.path.join(root, fn))
    return rejs

def build_retry_prompt(rej_file: str, target_file: str) -> str:
    rej = open(rej_file, 'r', encoding='utf-8').read()
    src = open(target_file, 'r', encoding='utf-8', errors='ignore').read() if os.path.exists(target_file) else ''
    return f"""On a tenté d'appliquer ce patch mais certains hunks ont été rejetés.

FICHIER CIBLE ACTUEL ({target_file}) :
---
{src}
---

REJET (.rej) :
---
{rej}
---

Produit UNIQUEMENT un patch git corrigé (bloc unique) qui s'applique proprement au fichier actuel.
```diff
--- a/{target_file}
+++ b/{target_file}
@@
...
```
"""
