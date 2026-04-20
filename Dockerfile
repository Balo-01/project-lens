FROM python:3.10-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       postgresql-client \
       g++ \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.txt .

RUN pip install --no-cache-dir -r requirements.txt

#COPY . .
COPY app.py .
COPY requirements.txt .
COPY start.sh ingest.sh ./
COPY components ./components
COPY config ./config
COPY services ./services
COPY utils ./utils
COPY data ./data

COPY start.sh ingest.sh ./
RUN sed -i 's/\r$//' start.sh
RUN sed -i 's/\r$//' ingest.sh

RUN chmod +x start.sh ingest.sh
CMD ["./start.sh"] 

EXPOSE 5001
