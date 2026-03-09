# Polymarket NG Clean

A clean-room rebuild with governance-first delivery.

## First-run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
python -m app.db.init_db
uvicorn app.main:app --host 0.0.0.0 --port 3000
```

Open `http://127.0.0.1:3000/`.

## Release discipline

Before shipping any change, run:

```bash
python scripts/governance_audit.py --strict
pytest -q
```
