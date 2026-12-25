# The data service. Built by compose.yaml, one folder up.
FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore --require-hashes --only-binary :all: -r requirements.txt
COPY . .
# A new volume copies its owner from here, so the service can write to it without being root.
RUN mkdir /data && chown 1000:1000 /data
USER 1000:1000
ENV DATA_FOLDER=/data
EXPOSE 8342
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
  CMD ["python3", "-c", "import urllib.request as u; u.urlopen('http://localhost:8342/healthz', timeout=4)"]
CMD ["python3", "serve.py", "--host", "0.0.0.0"]
