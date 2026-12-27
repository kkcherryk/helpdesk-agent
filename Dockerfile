FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 MODEL_CACHE=/srv/.cache/onnx CHROMA_DIR=/srv/chroma
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY policies policies
# Download the embedding model now, so the first start is fast and works offline.
RUN python -c "from app.rag import PolicyIndex; PolicyIndex()" \
 && useradd --no-create-home agent && chown -R agent /srv
USER agent
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
