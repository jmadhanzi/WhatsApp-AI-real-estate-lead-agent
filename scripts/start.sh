#!/bin/bash

# WhatsApp AI Real Estate Lead Agent - Startup Script

echo "Starting WhatsApp AI Real Estate Lead Agent..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "Error: .env file not found!"
    echo "Please copy .env.example to .env and configure it."
    exit 1
fi

# Start with Docker Compose
if command -v docker-compose &> /dev/null; then
    echo "Starting services with Docker Compose..."
    docker-compose up -d

    echo ""
    echo "Services started successfully!"
    echo ""
    echo "Application: http://localhost:8000"
    echo "API Docs: http://localhost:8000/docs"
    echo "Flower (Celery): http://localhost:5555"
    echo ""
    echo "To view logs: docker-compose logs -f"
    echo "To stop: docker-compose down"
else
    echo "Error: docker-compose not found!"
    echo "Please install Docker and Docker Compose first."
    exit 1
fi
