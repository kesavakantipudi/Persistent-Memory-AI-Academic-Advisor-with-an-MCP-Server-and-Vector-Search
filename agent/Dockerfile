FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir requests

COPY app /app/app

CMD ["python", "-m", "app.agent_client", "demo_user", "I want to build a study plan for data science."]
