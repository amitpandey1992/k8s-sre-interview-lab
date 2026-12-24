FROM python:3.11-slim

WORKDIR /app
COPY main.py .

RUN useradd -r -u 10001 appuser
USER 10001

EXPOSE 8080
CMD ["python3", "-u", "main.py"]
