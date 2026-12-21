FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY quick_setup.py .
ENV PORT=8080 DATA_DIR=/app/data
EXPOSE 8080
# Sessions/settings/secrets live in /app/data (mount a volume there)
CMD ["python", "-m", "app.run_all"]
