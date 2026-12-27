# The netdrift tool image: a small, non-root, read-only-friendly container that runs the CLI.
FROM python:3.13-slim

# git is needed for the backup store; nothing else.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[measure]" \
    && useradd --system --no-create-home --uid 10001 netdrift

# The image runs as a non-root user with no home; give matplotlib (the measure extra) a writable cache dir.
ENV MPLCONFIGDIR=/tmp/matplotlib

USER 10001
WORKDIR /work
ENTRYPOINT ["netdrift"]
CMD ["--help"]
