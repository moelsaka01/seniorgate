FROM python:latest
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt && useradd app
USER app
EXPOSE 8000
CMD ["python", "app.py"]
