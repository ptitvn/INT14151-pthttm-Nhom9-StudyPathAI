FROM node:22-alpine AS ui
WORKDIR /ui
COPY package*.json main.jsx ./
RUN npm ci && npm run build
FROM python:3.12-slim
WORKDIR /app
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY data data
COPY static static
COPY --from=ui /ui/static/ static/
RUN python train.py && useradd -m study
USER study
EXPOSE 8000
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","8000"]
