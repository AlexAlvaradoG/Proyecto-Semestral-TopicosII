FROM python:3.12-slim

WORKDIR /app

COPY ingestor/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY refresh_open_meteo_data.py .

CMD ["python", "refresh_open_meteo_data.py", "--loop", "--interval-seconds", "3600"]
