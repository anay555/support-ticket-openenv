FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PORT=7860

RUN useradd -m -u 1000 user
WORKDIR $HOME/app

COPY --chown=user:user . $HOME/app

USER user
RUN pip install --upgrade pip && pip install --user .

EXPOSE 7860

CMD ["sh", "-c", "uvicorn support_ticket_env.api.server:app --host 0.0.0.0 --port ${PORT:-7860}"]
