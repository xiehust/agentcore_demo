FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm

# Docker engine from Debian (dockerd + containerd + runc). It only works when
# the runtime runs in PRIVILEGED mode; in STANDARD mode dockerd fails to start.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      docker.io libcap2-bin procps ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY tests/ tests/

EXPOSE 8080
CMD ["python", "app.py"]
