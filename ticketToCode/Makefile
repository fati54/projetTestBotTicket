run-offline:
	python -m venv .venv && . .venv/bin/activate && pip install -U pip -r requirements.txt && python main_offline.py

fmt:
	black . && ruff check --fix .

test:
	pytest -q
