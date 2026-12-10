FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g opencode-ai@1.19.6
RUN useradd -m -u 1000 agent && mkdir /workspace && chown agent /workspace
USER agent
WORKDIR /workspace
ENV HOME=/home/agent
EXPOSE 4096
CMD ["opencode", "web", "--hostname", "0.0.0.0", "--port", "4096"]
