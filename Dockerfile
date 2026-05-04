FROM python:3.11-slim

# Create a non-root user and group
RUN groupadd -r botuser && useradd -r -g botuser botuser

# Install system dependencies required for python-magic and PyMuPDF
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Set up the application directory
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Change ownership to the non-root user
RUN chown -R botuser:botuser /app

# Switch to the non-root user
USER botuser

# Prevent writing pyc files to disk (read-only filesystem consideration)
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Command to run the bot
CMD ["python", "bot.py"]
