FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1
COPY rag.py /app/rag.py
ENTRYPOINT ["python", "/app/rag.py"]
CMD ["--help"]
