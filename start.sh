#!/bin/sh
python -m scripts.document_processing.embedding_documents
streamlit run app.py --server.port=5001