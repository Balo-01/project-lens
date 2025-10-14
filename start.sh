#!/bin/sh

until PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" -c '\q'; do
  >&2 echo "Postgres is unavailable - sleeping"
  sleep 1
done

>&2 echo "Postgres is up - continuing"

truncate -s 0 logs/openai_monitor.log
>&2 echo "Emptying openai_monitor.log"

python -m scripts.document_processing.auto_ingest_documents
streamlit run app.py --server.port=5001