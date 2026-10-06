HOST=0.0.0.0
PORT=5001
VENV=venv
WORKERS=2
BSH=/bin/bash -c
MSG=migration

install:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements.txt


develop:
	$(BSH) "export FLASK_DEBUG=1;$(VENV)/bin/flask run --host=$(HOST) --port=$(PORT)"


shell:
	@$(BSH) "$(VENV)/bin/flask shell"


# génère une migration à partir des modèles : make migrate MSG="ajout des pages"
migrate:
	$(VENV)/bin/alembic revision --autogenerate -m "$(MSG)"


upgrade:
	$(VENV)/bin/alembic upgrade head


prod:
	@$(BSH) "$(VENV)/bin/gunicorn --daemon --pid="intranet.pid" --error-log ../errors.log -w $(WORKERS) -b '$(HOST):$(PORT)' -n 'intranet' wsgi:app"&&echo "Serveur activé sur '$(HOST):$(PORT)'"


prod-stop:
	@kill `cat intranet.pid`&&echo "Terminé."
