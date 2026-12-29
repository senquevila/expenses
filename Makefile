# make run [FRONTEND_PORT=3000] -> Django on 8080 + `next dev` on FRONTEND_PORT
# make run-build                -> `next build` (static export to frontend/package/out) and Django
#                                  alone serves frontend + API on 8080, like the deploy
FRONTEND_PORT ?= 3000
export FRONTEND_PORT  # Django reads it for CORS (backend/expenses_backend/settings.py)

.PHONY: clean clean-backend clean-frontend install install-backend install-frontend run run-backend run-frontend run-build

clean: clean-backend clean-frontend
install: install-backend install-frontend
run:
	$(MAKE) -j2 run-backend run-frontend

clean-backend:
	rm -rf backend/.venv backend/.pytest_cache
	find backend -name __pycache__ -type d -prune -exec rm -rf {} +

clean-frontend:
	rm -rf frontend/package/node_modules frontend/package/.next frontend/package/out

install-backend:
	uv sync --directory backend

install-frontend:
	npm ci --prefix frontend/package

# `next dev` calls the API here (see frontend/package/src/_libs/api/client.ts)
run-backend:
	uv run --directory backend python manage.py runserver 8080

run-frontend:
	cd frontend/package && npx next dev -p $(FRONTEND_PORT)

# NEXT_PUBLIC_API_URL unset so the build calls the API on the same origin (/api/expenses/)
run-build:
	cd frontend/package && NEXT_PUBLIC_API_URL= npx next build
	uv run --directory backend python manage.py runserver 8080
