FROM python:3.10

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY start.sh .
RUN sed -i 's/\r$//' start.sh

RUN chmod +x start.sh
CMD ["./start.sh"] 

EXPOSE 5001