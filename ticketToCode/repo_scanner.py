import glob, os, subprocess, yaml

def git_root() -> str:
    return subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()

def list_files(patterns):
    files = []
    for pat in patterns:
        files.extend(glob.glob(pat, recursive=True))
    return files

def read_config():
    return yaml.safe_load(open("config.yaml", "r"))

def read_ticket(path):
    return yaml.safe_load(open(path, "r"))

def try_read(path, max_kb=64):
    if not os.path.exists(path): return ""
    try:
        data = open(path, "r", encoding="utf-8").read()
        if len(data.encode("utf-8")) <= max_kb*1024:
            return data
    except Exception:
        return ""
    return ""
