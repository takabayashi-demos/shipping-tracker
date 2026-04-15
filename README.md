# shipping-tracker

Shipment tracking and delivery status service

## Tech Stack
- **Language**: java
- **Team**: logistics
- **Platform**: Walmart Global K8s

## Quick Start
```bash
docker build -t shipping-tracker:latest .
docker run -p 8080:8080 shipping-tracker:latest
curl http://localhost:8080/health
```

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| GET | /ready | Readiness probe |
| GET | /metrics | Prometheus metrics |
# PR 1 - 2026-04-15T18:49:15
