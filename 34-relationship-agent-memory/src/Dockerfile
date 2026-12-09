FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY relmem/ relmem/
COPY agent.py .
RUN useradd -u 1000 -m app
USER 1000
EXPOSE 8080
CMD ["python", "agent.py"]
