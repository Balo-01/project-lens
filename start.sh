#!/bin/sh
python -m scripts.document_processing.auto_ingest_documents
streamlit run app.py --server.port=5001