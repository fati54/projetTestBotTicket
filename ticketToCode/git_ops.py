import subprocess

def ensure_branch(branch: str):
    # Tente de switcher; si inexistant, crée
    if subprocess.run(["git","switch",branch]).returncode != 0:
        subprocess.run(["git","switch","-c",branch], check=False)

def stage_commit(msg: str) -> bool:
    subprocess.run(["git","add","-A"], check=False)
    rc = subprocess.run(["git","commit","-m", msg]).returncode
    return rc == 0
