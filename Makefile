dev:
	venv/bin/uvicorn app.main:app --reload --reload-dir app --host 0.0.0.0 --port 8000

run:
	curl -X POST http://localhost:8000/run

health:
	curl http://localhost:8000/health

install:
	venv/bin/python3 -m pip install -r requirements.txt
