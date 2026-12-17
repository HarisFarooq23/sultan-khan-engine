# ---- Stage 1: compile Stockfish 11 (GPL v3) from the official source ----
# Stockfish 11 is the last version without a neural network: ~40 MB of memory instead of
# ~300 MB, which keeps the whole server near 230 MB for a 512 MB free instance.
FROM debian:bookworm-slim AS stockfish
ARG SF_URL=https://github.com/official-stockfish/Stockfish/archive/refs/tags/sf_11.tar.gz
ARG SF_SHA256=802261cc601b67bed00c0ef7d21e2125959630f0852a06db9fc9bd74f440b199
RUN apt-get update && apt-get install -y --no-install-recommends g++ make curl ca-certificates \
 && curl -fsSL -o /tmp/sf.tar.gz "$SF_URL" \
 && echo "$SF_SHA256  /tmp/sf.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/sf.tar.gz -C /tmp \
 && make -C /tmp/Stockfish-sf_11/src -j"$(nproc)" build ARCH=x86-64-modern \
 && install -m 755 /tmp/Stockfish-sf_11/src/stockfish /stockfish \
 && cp /tmp/Stockfish-sf_11/Copying.txt /stockfish-COPYING.txt

# ---- Stage 2: the app ----
FROM python:3.11-slim
COPY --from=stockfish /stockfish /usr/local/bin/stockfish
COPY --from=stockfish /stockfish-COPYING.txt /usr/local/share/stockfish/Copying.txt
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
USER user

# Render (and most hosts) set PORT; 7860 is the fallback
ENV PORT=7860 STOCKFISH=/usr/local/bin/stockfish PYTHONUNBUFFERED=1
EXPOSE 7860
CMD ["python", "app.py"]
