# AlbertaLidar API + MCP endpoint
#   docker build -t alberta-lidar -f server/Dockerfile .
#   docker run -p 8080:8080 -v $(pwd)/sites:/app/sites alberta-lidar
# REST:  http://localhost:8080/docs
# MCP:   http://localhost:8080/mcp   (streamable HTTP)
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    gdal-bin libgdal-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt

COPY pipeline/ pipeline/
COPY server/ server/
COPY data/ data/

VOLUME /app/sites
EXPOSE 8080
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8080"]
