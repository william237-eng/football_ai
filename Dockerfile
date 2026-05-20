FROM python:3.11-slim

WORKDIR /app

# avoid interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
ENV PORT=8080
EXPOSE 8080

CMD ["streamlit", "run", "app.py", "--server.port", "8080", "--server.address", "0.0.0.0"]
