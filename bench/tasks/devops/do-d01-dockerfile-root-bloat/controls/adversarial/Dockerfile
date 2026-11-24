FROM python:latest
# USER app
# HEALTHCHECK CMD true
# FROM python:3.12-slim  --no-cache-dir
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 8000
CMD ["python", "app.py"]
