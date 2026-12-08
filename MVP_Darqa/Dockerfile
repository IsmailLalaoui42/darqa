FROM python:3.12-slim
WORKDIR /app
COPY darqa ./darqa
COPY static ./static
COPY app.py .
RUN useradd --create-home --uid 10001 darqa
USER darqa
ENV HOST=0.0.0.0 PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=3)"
CMD ["python", "app.py"]
