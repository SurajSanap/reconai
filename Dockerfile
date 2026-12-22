FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY reconai/ reconai/
RUN mkdir /state && chown 10001:10001 /state
USER 10001:10001
EXPOSE 8765
HEALTHCHECK --interval=10s --timeout=4s --retries=5 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=3)"]
CMD ["python", "-m", "reconai", "demo", "--container"]
