# Imagem da API. O modelo entra por volume, só para leitura.
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS montagem
WORKDIR /app
COPY requisitos/api.txt .
RUN pip install --no-cache-dir --require-hashes --prefix=/instalado -r api.txt
COPY pyproject.toml README.md LICENSE ./
COPY verbete ./verbete
RUN pip install --no-cache-dir --no-deps --prefix=/instalado .

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 VERBETE_MODELO=/modelo
# O pip não é usado em execução e só aumentaria a superfície de ataque.
RUN pip uninstall --yes pip && useradd --system --uid 10001 --no-create-home verbete
COPY --from=montagem /instalado /usr/local
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/ready', timeout=2)"]
CMD ["uvicorn", "verbete.interface.api:app_do_ambiente", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-server-header", "--no-proxy-headers", "--no-access-log"]
