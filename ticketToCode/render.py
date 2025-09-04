def offline_comment(issue_key, explanation, plan, tests_ok=None, branch=None):
    lines = [f"# Rapport local pour `{issue_key}`"]
    if branch:
        lines += ["", f"- **Branche locale** : `{branch}`"]
    if tests_ok is not None:
        lines += ["", f"- **Tests** : {'OK ✅' if tests_ok else 'ÉCHEC ❌'}"]
    if explanation:
        lines += ["", "## Explication", explanation]
    if plan:
        lines += ["", "## Plan d’action", plan]
    lines += ["", "—", "_Généré en mode offline (pas de PR, pas de commentaire Jira)_"]
    return "\n".join(lines)
