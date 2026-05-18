# timestamp-collector

A lightweight timestamp collection service consisting of two components:

- **API** — a FastAPI service that exposes collected timestamps over HTTP
- **Job** — a Python CronJob that writes a UTC timestamp to a shared SQLite database every minute

Both components run as containers in a local Kubernetes cluster (Minikube) and share a single SQLite database via a `PersistentVolume` backed by the Minikube host filesystem.

```
┌─────────────────────────────────────────────────────────┐
│                   Minikube cluster                       │
│                                                         │
│  ┌──────────────┐   PVC    ┌──────────────────────┐    │
│  │ CronJob      │◄────────►│  PersistentVolume    │    │
│  │ (every 1 min)│  SQLite  │  /minikube-host/     │    │
│  └──────────────┘          │  database/           │    │
│                            └──────────┬───────────┘    │
│  ┌──────────────┐   PVC              │                 │
│  │ Deployment   │◄───────────────────┘                 │
│  │ (FastAPI)    │                                       │
│  └──────┬───────┘                                       │
│         │ ClusterIP                                     │
│  ┌──────▼───────┐                                       │
│  │    Ingress   │ timestamps.local                      │
│  └──────────────┘                                       │
└─────────────────────────────────────────────────────────┘
```

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Repository Layout](#repository-layout)
3. [How to Deploy](#how-to-deploy)
   - [Option A — One-shot script (recommended)](#option-a--one-shot-script-recommended)
   - [Option B — Step-by-step](#option-b--step-by-step)
   - [Docker Compose (API only, no Kubernetes)](#docker-compose-api-only-no-kubernetes)
4. [How to cURL the Service](#how-to-curl-the-service)
5. [Interactive API Docs](#interactive-api-docs)
6. [Assumptions](#assumptions)
7. [Production Hardening — What Would Come Next](#production-hardening--what-would-come-next)
8. [LLM-Based Tools Used](#llm-based-tools-used)

---

## Prerequisites

| Tool | Minimum version | Notes |
|---|---|---|
| `minikube` | 1.38.1 | `brew install minikube` or download from [minikube.sigs.k8s.io](https://minikube.sigs.k8s.io) |
| `kubectl` | 1.36.1 | Bundled with Docker Desktop or `brew install kubectl` |
| `docker` | any recent | Required to build images |
| `python` | 3.14 | Required only if rebuilding wheels locally |
| `uv` | any recent | Python package manager — `pip install uv` |
| `sudo` access | — | Needed to write the `timestamps.local` entry to `/etc/hosts` |

---

## Repository Layout

```
timestamp-collector/
├── build-and-deploy          # One-shot setup script (Minikube + build + deploy)
├── database/
│   └── database.db           # SQLite file (mounted into the cluster)
├── k8s/
│   └── resources.yaml        # All Kubernetes manifests (Namespace, PV, PVC, Deployment, CronJob, Ingress)
├── api/                      # FastAPI service
│   ├── src/timestamps_api/
│   │   ├── main.py           # FastAPI app & router
│   │   ├── models/           # SQLModel ORM model
│   │   ├── db/               # SQLAlchemy engine setup
│   │   └── core/config.py    # Pydantic settings (reads env vars / .env)
│   ├── dockersetup/
│   │   ├── Dockerfile
│   │   └── docker-compose.yml
│   ├── package-and-build     # Full build from source (uv sync → wheel → Docker image)
│   ├── build-api             # Docker-only build (needs a pre-built wheel in ./dist)
│   └── .env-example
└── job/                      # Timestamp writer CronJob
    ├── src/timestamps_job/
    │   └── main.py           # Inserts UTC timestamp into SQLite every run
    ├── dockersetup/
    │   └── Dockerfile
    ├── package-and-build     # Full build from source
    ├── build-job             # Docker-only build
    └── .env-example
```

---

## How to Deploy

### Option A — One-shot script (recommended)

The `build-and-deploy` script at the repository root does everything: pre-flight checks, cluster teardown/restart, image builds, image loading, manifest application, and `/etc/hosts` registration.

```bash
# Clone the repository
git clone <repo-url>
cd timestamp-collector

# Make scripts executable (if not already)
chmod +x build-and-deploy api/build-api api/package-and-build job/build-job job/package-and-build

# (Optional) override resource defaults
export MINIKUBE_CPUS=4
export MINIKUBE_MEMORY=4GB

# Run
./build-and-deploy
```

The script will print the final endpoint when done:

```
[OK]    ==========================================
[OK]     Setup complete!
[OK]     API: https://timestamps.local
[OK]    ==========================================
```

> **Note:** the script uses `sudo` to update `/etc/hosts`. You will be prompted for your password.

---

### Option B — Step-by-step

If you prefer to run each phase manually:

#### 1. Build the Python wheels and Docker images

```bash
# API
cd api
./package-and-build   # runs uv sync, uv build, then docker build
cd ..

# Job
cd job
./package-and-build
cd ..
```

This produces two local Docker images: `timestamps-api:0.1.0` and `timestamps-job:0.1.0`.

#### 2. Start Minikube with the database volume mount

```bash
minikube start \
  --cpus 2 \
  --memory 2GB \
  --mount \
  --mount-string "./database/:/minikube-host/database/"
```

#### 3. Enable the NGINX Ingress addon

```bash
minikube addons enable ingress
```

#### 4. Load the Docker images into Minikube

```bash
minikube image load timestamps-api:0.1.0
minikube image load timestamps-job:0.1.0
```

#### 5. Register the local hostname

```bash
MINIKUBE_IP=$(minikube ip)
echo "${MINIKUBE_IP} timestamps.local" | sudo tee -a /etc/hosts
```

#### 6. Apply the Kubernetes manifests

```bash
kubectl apply -f k8s/resources.yaml
```

#### 7. Verify everything is running

```bash
kubectl get all -n timestamps
```

Expected output (the CronJob Pod will appear briefly every minute):

```
NAME                                 READY   STATUS    RESTARTS   AGE
pod/timestamps-api-<hash>-<hash>     1/1     Running   0          2m

NAME                        TYPE        CLUSTER-IP   EXTERNAL-IP   PORT(S)    AGE
service/timestamps-service  ClusterIP   10.x.x.x     <none>        8000/TCP   2m

NAME                            READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/timestamps-api  1/1     1            1           2m

NAME                             SCHEDULE      SUSPEND   ACTIVE   LAST SCHEDULE   AGE
cronjob.batch/timestamp-writer   */1 * * * *   False     0        45s             2m
```

---

### Docker Compose (API only, no Kubernetes)

For quick local testing of the API without Kubernetes:

```bash
cd api

# Copy and edit the env file
cp .env-example .env
# Edit .env:
#   DB_NAME=database.db
#   DB_PATH=/path/to/your/database/directory/

# Build the image first (if not done already)
./package-and-build

# Start the service
IMAGE_TAG=0.1.0 \
API_PORT=8000 \
DB_NAME=database.db \
DB_PATH=/absolute/path/to/database/ \
VOL_PATH=/absolute/path/to/database/ \
docker compose -f dockersetup/docker-compose.yml up
```

The API will be available at `http://localhost:8000`.

---

## How to cURL the Service

### Get the 10 most recent timestamps (default)

```bash
curl http://timestamps.local/timestamps/
```

### Get a specific number of timestamps

```bash
# Return the 5 most recent timestamps
curl "http://timestamps.local/timestamps/?number=5"

# Return the 50 most recent timestamps
curl "http://timestamps.local/timestamps/?number=50"
```

### Example response

```json
[
  {
    "id": 42,
    "timestamp": "2026-05-18T22:01:00.123456+00:00"
  },
  {
    "id": 41,
    "timestamp": "2026-05-18T22:00:00.098765+00:00"
  },
  ...
]
```

Timestamps are returned in descending order (most recent first). Each entry contains:

| Field | Type | Description |
|---|---|---|
| `id` | integer | Auto-incremented primary key |
| `timestamp` | ISO 8601 datetime | UTC timestamp of when the CronJob ran |

### Health / readiness

The liveness and readiness probes both hit `/docs`. You can use this as a quick health check:

```bash
curl -o /dev/null -s -w "%{http_code}\n" http://timestamps.local/docs
# Expected: 200
```

---

## Interactive API Docs

FastAPI automatically generates OpenAPI documentation. Once the service is running, open in a browser:

```
http://timestamps.local/docs        # Swagger UI
http://timestamps.local/redoc       # ReDoc
```

---

## Assumptions

1. **Local-only deployment.** The target environment is a single developer machine running Minikube. No cloud provider, registry, or remote cluster is assumed.

2. **SQLite as the shared store.** SQLite is used intentionally for simplicity. The `database/database.db` file on the host is mounted into both the API Deployment and the CronJob via a `PersistentVolume` backed by the Minikube host path `/minikube-host/database/`.

3. **Single API replica.** The Deployment is fixed at `replicas: 1` and uses the `Recreate` strategy. This is a deliberate trade-off: SQLite's `ReadWriteOnce` PVC access mode means multiple pods simultaneously mounting the same volume would cause `Multi-Attach` errors.

4. **No TLS in the default configuration.** The Ingress manifest includes commented-out TLS blocks (including instructions for creating a TLS Secret) but TLS is disabled for local development convenience. HTTPS is the assumed production default.

5. **Python 3.14 required.** Both components target Python 3.14. The `package-and-build` scripts exit early if `python3.14` is not found on `PATH`.

6. **`uv` is available.** The build scripts use `uv sync` and `uv build`. If `uv` is not installed, run `pip install uv` first.

7. **The `database/` directory is pre-created.** The `build-and-deploy` script mounts `./database/` into Minikube. The SQLite file itself is created on first connection by the API's startup event (`SQLModel.metadata.create_all(engine)`).

8. **The CronJob runs at `*/1 * * * *`.** One timestamp is inserted per minute. The `activeDeadlineSeconds: 55` ensures a slow-running job does not overlap with the next scheduled run.

9. **No authentication on the API.** The `/timestamps/` endpoint is open. The assumption is that access control is handled at the network/ingress layer in a real environment.

---

## Production Hardening — What Would Come Next

### Replace SQLite with a proper database

SQLite's `ReadWriteOnce` constraint limits the API to a single pod and prevents horizontal scaling. Replacing it with **PostgreSQL** (or another networked RDBMS) would allow:

- Multiple API replicas behind a load balancer
- The CronJob to connect to the same database independently
- Standard connection pooling (e.g. via PgBouncer or SQLAlchemy pool settings)

### TLS / HTTPS

The Ingress manifest already has commented-out TLS configuration. For production:

1. Provision a real certificate (e.g. via [cert-manager](https://cert-manager.io/) with Let's Encrypt).
2. Uncomment the `tls:` block in `k8s/resources.yaml`.
3. Create the TLS Secret as shown in the comment in `resources.yaml`.

### Push images to a container registry

Currently images are loaded into Minikube directly via `minikube image load`. For a real cluster (EKS, GKE, AKS, etc.) images need to be pushed to a registry and the Deployment updated with the full registry path:

```yaml
image: your-registry.example.com/timestamps-api:0.1.0
imagePullPolicy: Always
```

A CI/CD pipeline (GitHub Actions, GitLab CI, etc.) would handle building, tagging, and pushing on every merge to `main`.

### Secrets management

Environment variables like `DB_NAME` and `DB_PATH` are currently managed via ConfigMap (non-sensitive) and `.env` files (local). In production:

- Use Kubernetes **Secrets** (or an external secrets manager such as HashiCorp Vault or AWS Secrets Manager) for any credentials.
- Do not commit `.env` files to version control.

### Horizontal Pod Autoscaler (HPA)

Once SQLite is replaced with a networked database, add an HPA to scale the API based on CPU/memory or custom metrics (e.g. requests per second).

### Observability

- **Structured logging** — replace `print()` in the Job with a proper logger emitting JSON (e.g. `structlog`).
- **Metrics** — expose a `/metrics` endpoint from the API (via `prometheus-fastapi-instrumentator`) and scrape it with Prometheus.
- **Distributed tracing** — add OpenTelemetry instrumentation.
- **Alerting** — alert on CronJob failures (`failedJobsHistoryLimit` is already set to 3; this integrates naturally with Prometheus Alertmanager).

### Resource tuning and PodDisruptionBudgets

The current resource requests/limits are conservative estimates. Profile under realistic load, then set tighter values. Add a `PodDisruptionBudget` to guarantee availability during node maintenance.

### Network Policies

Add Kubernetes `NetworkPolicy` resources to restrict traffic so only the Ingress controller can reach the API, and the API and Job can only reach the database.

### Liveness / readiness probes

The current probes hit `/docs`, which is convenient but loads the full Swagger UI. Replace with a dedicated lightweight `/health` endpoint that returns `200 OK` quickly and, if needed, checks the database connection.

### CronJob reliability

For mission-critical data collection at higher frequency, consider replacing the Kubernetes CronJob with a persistent worker (e.g. Celery + Redis, or a simple `asyncio` loop inside the API itself) to avoid the cold-start overhead of spinning up a new Pod each minute.

---

## LLM-Based Tools Used

**Claude (Anthropic)** was used during the development of this project. Specifically:

- **Boilerplate acceleration** — initial scaffolding for the FastAPI application structure (routers, dependency injection pattern with `Depends`, `SQLModel` integration) was drafted with Claude's assistance and then reviewed and adapted.
- **Kubernetes manifest review** — the `resources.yaml` file was iteratively reviewed with Claude to catch configuration issues such as the `Multi-Attach` constraint with `ReadWriteOnce` PVCs and the implications of `replicas: 1` with SQLite, the correct `volumeBindingMode: WaitForFirstConsumer` for local storage, and seccomp / non-root security contexts.
- **Shell script logic** — the `build-and-deploy` script's version comparison function (`version_gte` using `sort -V`) and pre-flight check pattern were suggested by Claude and then verified manually.
- **Documentation** — this README was produced with Claude's assistance based on a full read of the source code, scripts, and Kubernetes manifests.

Claude was used as a high-bandwidth sounding board and draft generator; all output was reviewed, tested, and corrected by the developer before being committed.
