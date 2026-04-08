FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PORT=7860

RUN useradd -m -u 1000 user
WORKDIR $HOME/app

COPY . $HOME/app

RUN rm -rf build dist *.egg-info && \
    python -m pip install --upgrade pip && \
    python -m pip install . && \
    chown -R user:user $HOME/app

USER user

EXPOSE 7860

CMD ["sh", "-c", "uvicorn support_ticket_env.api.server:app --host 0.0.0.0 --port ${PORT:-7860}"]
