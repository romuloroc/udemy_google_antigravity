FROM python:3.11-slim

WORKDIR /app_root

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire app folder into working directory
COPY . .

# Environment variable for port (can be overridden)
ENV APP_PORT=8000

# Command
# Note: we are in /app_root, and our code is in /app_root/app
# so uvicorn app.main:app works if pythonpath includes /app_root.
# Python defaults include current dir.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${APP_PORT}"]
