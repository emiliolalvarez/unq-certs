FROM ubuntu:18.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates \
       git \
       curl \
       wget \
       sudo \
       python3 \
       python3-pip \
       python3-dev \
       build-essential \
       libffi-dev \
       libssl-dev \
       openssh-server \
       software-properties-common \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/run/sshd /workspace

# Instalar Go 1.21 (arquitectura detectada)
RUN apt-get remove -y golang-go golang-1.10* 2>/dev/null || true && \
    rm -rf /usr/local/go && \
    arch="$(dpkg --print-architecture)" && \
    case "$arch" in \
      amd64) goarch="amd64" ;; \
      arm64) goarch="arm64" ;; \
      *) echo "Unsupported architecture: $arch"; exit 1 ;; \
    esac && \
    curl -fsSL -o /tmp/go.tgz "https://go.dev/dl/go1.21.0.linux-${goarch}.tar.gz" && \
    tar -C /usr/local -xzf /tmp/go.tgz && \
    rm /tmp/go.tgz && \
    ln -sf /usr/local/go/bin/go /usr/bin/go && \
    ln -sf /usr/local/go/bin/gofmt /usr/bin/gofmt

ENV PATH=/usr/local/go/bin:$PATH
ENV GOROOT=/usr/local/go

# Python tooling for RPC integration tests
RUN pip3 install --no-cache-dir --upgrade pip setuptools wheel \
    && pip3 install --no-cache-dir web3==5.31.4

COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

WORKDIR /workspace

EXPOSE 22

CMD ["/usr/local/bin/docker-entrypoint.sh"]
