FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    NODE_ENV=production

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY wa_bridge/package.json ./wa_bridge/
RUN cd wa_bridge && npm install --omit=dev

COPY . .

EXPOSE 8787

CMD ["bash", "-c", "(cd wa_bridge && node bridge.js &) ; python -u bot.py"]
