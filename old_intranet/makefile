HOST=0.0.0.0
PORT=5000
VENV=venv
WORKERS=4


develop:
	@/bin/bash -c "source ../../$(VENV)/bin/activate&&python server.py runserver -d -r -h $(HOST) -p $(PORT)"


prod:
	@/bin/bash -c "source ../../$(VENV)/bin/activate&&gunicorn --daemon --pid="intranet.pid" --error-log ../../errors.log -w $(WORKERS) -b '$(HOST):$(PORT)' -n 'intranet' server:app"&&echo "Serveur activé sur '$(HOST):$(PORT)'"


prod-stop:
	@kill `cat intranet.pid`&&echo "Terminé."


shell:
	@/bin/bash -c "source ../../$(VENV)/bin/activate&&python server.py shell"
