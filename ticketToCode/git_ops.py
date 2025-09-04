import subprocess

def ensure_branch(branch):
    subprocess.check_call(["git","fetch","--all"])
    try:
        subprocess.check_call(["git","switch", branch])
    except subprocess.CalledProcessError:
        subprocess.check_call(["git","switch","-c", branch])

def stage_commit(message):
    subprocess.check_call(["git","add","."])
    changed = subprocess.run(["git","diff","--cached","--quiet"]).returncode != 0
    if changed:
        subprocess.check_call(["git","commit","-m", message])
    return changed
