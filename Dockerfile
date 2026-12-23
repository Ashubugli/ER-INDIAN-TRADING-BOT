FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY triple_ai/ /app/
RUN g++ -O2 -std=c++17 /app/cpp/quant_core.cpp -o /app/quant_core
CMD ["python","run.py"]
