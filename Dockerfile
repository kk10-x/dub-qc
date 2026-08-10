# Three stages: compile the C++ SCTE-35 CLI, build the SPA, then assemble a
# single Python image that serves the API + SPA and shells out to the binary.

FROM debian:bookworm-slim AS cpp
RUN apt-get update && apt-get install -y --no-install-recommends g++ cmake make \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /cpp
COPY cpp/ ./
RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build build \
    && cp build/scte35-qc /usr/local/bin/scte35-qc

FROM node:20-slim AS frontend
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
# ffmpeg/ffprobe for real per-media durations on the live path.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/pyproject.toml backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=cpp /usr/local/bin/scte35-qc /usr/local/bin/scte35-qc
COPY --from=frontend /fe/dist ./static
ENV DUBQC_STATIC_DIR=/app/static
ENV DUBQC_SCTE35_BIN=/usr/local/bin/scte35-qc
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
