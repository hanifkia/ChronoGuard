# Deployment

## Local

```bash  
make install  
make run            # API at http://localhost:8000  (/docs for OpenAPI)  
```

## Docker

```bash  
make docker  
# or:  
docker compose -f docker/docker-compose.yml up --build  
```

The container runs `tsmonitor-api` (uvicorn) on port **8000** and ships with a
`/health` healthcheck used by Compose.

## Configuration

Mount a custom YAML to override defaults:

```yaml  
# docker/docker-compose.yml (snippet)  
    volumes:  
      - ../configs/default.yaml:/app/configs/default.yaml:ro  
```

Then point loading code to that path via `load_config("configs/default.yaml")`.

## Production notes

- **Stateless API** — scale horizontally behind a load balancer.
- **Observability** — `/health` for liveness; pipe alerts from `/alerts` to your
  incident system (Slack/PagerDuty) via a thin adapter in the Infrastructure layer.
- **Scaling to thousands of series** — run profiling/drift jobs as batch workers;
  the Application layer functions are pure and parallel-safe (e.g. with
  `concurrent.futures` or a task queue like Celery/RQ).
- **CI/CD** — `.github/workflows/ci.yml` runs ruff, mypy and a smoke test on every push.

## Health & monitoring

| Probe | Endpoint |
|-------|----------|
| Liveness | `GET /health` |
| Active alerts | `GET /alerts` |