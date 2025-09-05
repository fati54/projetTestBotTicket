# ticketToCode (propre, open‑source, offline)

Automatise: **Ticket → Patch → Application → Tests → Commit → Rapport** (local, via Ollama).
- Génère un **patch .patch** propre (séparé du commentaire).
- Crée des **backups** `bu_<fichier>` avant modification.
- Applique en mode **tolérant** (`git apply --reject`) et liste les `.rej` dans le rapport.
- **Retry automatique**: en cas de `.rej`, renvoie le rejet + source réelle au LLM pour produire un patch corrigé.
- Produit un **rapport Markdown** dans `comments/ISSUE.md`.

## Installation rapide
```bash
cd ticketToCode
cp .env.example .env            # ajuste si besoin
make run-offline
```

## Pré-requis
- Ollama installé et démarré (`ollama serve`) avec un modèle code, par ex.:
```bash
ollama pull qwen2.5-coder:latest
```

## Ticket
Place ton ticket à la **racine du repo** (ex: `../ticket.yaml`) et dans `.env` mets `TICKET_FILE=../ticket.yaml`.

Exemple minimal:
```yaml
key: PROJ-123
summary: Ajouter un log dans main() + tests
description: |
  Modifie app.py pour logger un message INFO "main called: {name}" avant de retourner.
  Si name == "error", lever ValueError("bad name").
  Crée tests/test_app_logger.py pour valider.
  Réponds UNIQUEMENT par un bloc de patch git valide:
  ```diff
  --- a/app.py
  +++ b/app.py
  @@
  ...
  ```
labels: [auto-coder]
```

## Sorties
- `patches/PROJ-123.patch` : patch git pur
- `comments/PROJ-123.md` : explication/plan/état/tests/backups/rejets/retarys
- `bu_<fichier>` : backups des fichiers existants avant modif
- `.rej` : rejets si un hunk ne passe pas
