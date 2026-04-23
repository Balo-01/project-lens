.PHONY: build-streamlit frontend-install setup start stop ingest

# Build the Streamlit service image.
build-streamlit:
	docker compose build streamlit

# Install frontend dependencies into the Docker node_modules volume.
frontend-install:
	docker compose run --rm frontend bun install

# Prepare the local Docker environment for first-time use.
setup: build-streamlit frontend-install

# Start the Docker services.
start:
	docker compose up

# Stop and remove the Docker services.
stop:
	docker compose down

# Re-ingest documents into the app's retrieval/index pipeline.
ingest:
	docker compose exec streamlit ./ingest.sh