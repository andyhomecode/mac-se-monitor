# The display service. Built by compose.yaml, one folder up.
FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt
COPY . .
# Apple's 1984 fonts and icons aren't in the repo. Get them, unless they came along with the files.
RUN test -f data/fonts.npz -a -f data/icons.npz || python3 getfonts.py
# A new volume copies its owner from here, so the service can write to it without being root.
RUN mkdir /keep && chown 1000:1000 /keep
USER 1000:1000
EXPOSE 8343
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD ["python3", "-c", "import urllib.request as u; u.urlopen('http://localhost:8343/healthz', timeout=4)"]
CMD ["python3", "serve.py", "--host", "0.0.0.0"]
