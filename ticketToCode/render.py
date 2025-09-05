def offline_comment(
    issue_key,
    explanation,
    plan,
    tests_ok=None,
    branch=None,
    backups=None,
    rejects=None,
    patch_path=None,
    retries_info=None,
):
    lines = [f"# Rapport local pour `{issue_key}`"]
    if branch:
        lines += ["", f"- **Branche locale** : `{branch}`"]
    if tests_ok is not None:
        lines += ["", f"- **Tests** : {'OK ✅' if tests_ok else 'ÉCHEC ❌'}"]
    if patch_path:
        lines += ["", "## Patch généré", f"- `{patch_path}`"]
    if backups:
        lines += ["", "## Backups créés", *[f"- `{p}`" for p in backups]]
    if rejects is not None:
        if rejects:
            lines += ["", "## Application du patch", f"- Partielle ⚠️ ({len(rejects)} rejet(s))", "_Voir les fichiers `.rej` pour les détails._"]
        else:
            lines += ["", "## Application du patch", "- Complète ✅ (aucun rejet)"]
    if retries_info:
        lines += ["", "## Retrys", *[f"- {x}" for x in retries_info]]
    if explanation:
        lines += ["", "## Explication", explanation]
    if plan:
        lines += ["", "## Plan d’action", plan]
    lines += ["", "—", "_Généré en mode offline (pas de PR, pas de commentaire Jira)_"]
    return "\n".join(lines)
