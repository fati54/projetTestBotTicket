import subprocess, os, glob, yaml

def git_root():
    return subprocess.check_output(["git","rev-parse","--show-toplevel"]).decode().strip()

def list_files(patterns):
    root = git_root()
    files = []
    for p in patterns:
        files += glob.glob(os.path.join(root, p), recursive=True)
    return [f for f in files if os.path.isfile(f)]

def read_config():
    with open("config.yaml", "r") as f:
        return yaml.safe_load(f)

def read_ticket(path):
    with open(path, "r") as f:
        return yaml.safe_load(f)
