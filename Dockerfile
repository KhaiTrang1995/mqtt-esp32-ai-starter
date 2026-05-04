FROM python:3.11-slim

WORKDIR /app

# Cài dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY broker.py simulator.py ./

# Tạo thư mục log
RUN mkdir -p /app/data_logs

# Mặc định chạy subscriber
CMD ["python", "broker.py"]
