FROM python:3.10

WORKDIR /app
ENV PYTHONPATH=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.txt .
COPY requirements-test.txt .
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -r requirements-test.txt

#COPY . .
COPY app.py .
COPY requirements.txt .
COPY start.sh ingest.sh ./
COPY components ./components
COPY config ./config
COPY services ./services
COPY utils ./utils
COPY data ./data
COPY scripts ./scripts
COPY .github ./.github
#COPY tests ./tests

COPY start.sh ingest.sh ./
RUN sed -i 's/\r$//' start.sh
RUN sed -i 's/\r$//' ingest.sh

RUN chmod +x start.sh ingest.sh
CMD ["./start.sh"] 

EXPOSE 5001
