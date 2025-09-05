run-offline:
	python -m venv .venv && . .venv/bin/activate && pip install -U pip -r requirements.txt && python main_offline.py

# Appliquer le patch généré par l'agent
apply-patch:
	@if [ -z "$$PATCH" ]; then \
		echo "⚠️  Utilisation: make apply-patch PATCH=patches/PROJ-123.patch"; \
		exit 1; \
	fi
	@git apply --reject --whitespace=fix $$PATCH && echo "✅ Patch appliqué avec succès !" || echo "❌ Conflits, voir fichiers .rej"
