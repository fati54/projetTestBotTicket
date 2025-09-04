# ticketToCode (offline)

Agent local qui prend un ticket (collé à la main en YAML), crée une **branche Git**, génère un **plan + diff**, applique le patch, lance les **tests**, fait un **commit local**, et produit un **rapport Markdown** à coller dans Jira.

## Installation rapide
1) Place ce dossier **à la racine** de ton repo Git.
2) Copie `.env.example` en `.env` et remplis soit `OPENAI_API_KEY`, soit `OLLAMA_HOST` + `MODEL_NAME`.
3) Copie `ticket.example.yaml` en `ticket.yaml` puis édite le ticket.
4) Lance :
```bash
make run-offline
```
Au premier run, l'environnement virtuel s'installe, puis l'agent tourne.

## Sorties
- Branche locale : `feature/<ISSUE>-<resume>`
- Commit local (pas de push)
- Rapport : `comments/<ISSUE>.md`

## Remarques
- Le modèle doit renvoyer un **diff git** valide. Si ça échoue, relance avec un ticket plus précis.
- Tu peux passer à un **mode dry-run** en commentant l'appel `apply_diff` et en écrivant simplement `tmp.patch`.
