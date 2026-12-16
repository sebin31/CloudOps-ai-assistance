# CloudOps AI Assistant

A lightweight AI chatbot built with Python, FastAPI, Ollama and Qwen 2.5 1.5B. It answers questions on cloud computing, Linux, programming and DevOps, and it runs without paid API credits.

The project also includes the full delivery setup around it: containers, CI/CD, Terraform and monitoring on AWS.

## Features

- AI-powered conversations with context
- AWS, Azure, Linux, Docker and DevOps guidance
- Responsive web interface
- Local AI inference, no paid API
- Automated CI/CD with health check and rollback
- Prometheus and Grafana monitoring

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript, Nginx |
| Backend | Python, FastAPI |
| AI | Ollama, Qwen 2.5 1.5B |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions, GHCR, Trivy, Ruff, Pytest |
| Cloud | AWS EC2, IAM, SSM, GitHub OIDC |
| Infrastructure as code | Terraform |
| Monitoring | Prometheus, Grafana, node-exporter, cAdvisor |

## Architecture

Browser → Nginx frontend (Docker) → FastAPI backend (Docker) → Ollama → Qwen 2.5 1.5B

Everything runs on a single EC2 instance (t3.large, Ubuntu 24.04, ap-south-1).

## Project Structure

```text
CloudOps-ai-assistance/
├── backend/
├── frontend/
├── monitoring/
├── terraform/
├── docs/                     # screenshots
├── .github/workflows/        # ci.yml, cd.yml
├── docker-compose.yml        # local build
├── docker-compose.prod.yml   # production, GHCR images
├── docker-compose.monitoring.yml
├── deploy.sh
└── README.md
```

## CI/CD Pipeline

**CI** runs on every push and pull request: Ruff, Pytest, Docker build, Trivy scan, then publish to GitHub Container Registry. A separate Gitleaks job scans the full git history for leaked secrets.

**CD** runs after CI passes on `main`. GitHub gets temporary AWS credentials through OIDC, so no keys are stored. It then runs `deploy.sh` on the instance through SSM, which pulls the new images, restarts the containers and checks that the backend reports healthy and the site loads. If the check fails, it goes back to the previous images and the run is marked failed.

Both containers have Docker healthchecks, and the frontend only starts once the backend is healthy.

![Container health](docs/healthcheck.png)

## Infrastructure

The existing EC2 instance is imported into Terraform (`terraform/`), and `terraform plan` shows no changes. Terraform uses a read-only IAM user, and state files are not committed.

## Monitoring

`docker-compose.monitoring.yml` starts Prometheus, Grafana, node-exporter and cAdvisor. Their ports are bound to localhost and reached through an SSH tunnel.

## Server setup (Ansible)

`ansible/playbook.yml` describes the server's setup: Ollama bound to the Docker bridge, the repo, the model, the monitoring stack and image cleanup. It's safe to run more than once. On the server:

    sudo apt install -y ansible-core
    ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --check --diff
    ansible-playbook -i ansible/inventory.ini ansible/playbook.yml

## Live Server Checks

The assistant can answer questions about the server it runs on. For messages like "Is my server healthy?" or "How much disk space is left on my server?", the backend reads four read-only checks from Prometheus (container status, CPU and memory, disk, alerts) and passes the numbers to the model. The real values are also shown below the answer. It never runs commands, and general questions still go straight to the model.

![Live server checks](docs/live-checks.png)

## Screenshots

### The app
![App](docs/app.png)

### CI/CD
![Workflow runs](docs/workflows.png)
![Successful deploy](docs/cd-success.png)

### Rollback test
A deliberately failing health check, followed by an automatic rollback.

![Rollback log](docs/rollback-log.png)

### Terraform
![terraform plan](docs/terraform-plan.png)

### Monitoring
![Server dashboard](docs/grafana-node.png)
![Container dashboard](docs/grafana-containers.png)

## Prerequisites

Python 3.10+, Git and Ollama.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/sebin31/CloudOps-ai-assistance.git
cd CloudOps-ai-assistance
```

### 2. Create a virtual environment

```powershell
python -m venv venv
```

### 3. Activate the virtual environment

```powershell
venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
pip install -r backend/requirements.txt
```

### 5. Download the AI model

```powershell
ollama pull qwen2.5:1.5b
```

### 6. Start the backend

```powershell
cd backend
uvicorn main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### 7. Start the frontend

Open another terminal:

```powershell
cd frontend
python -m http.server 5500
```

Frontend: http://127.0.0.1:5500

## Cost

One instance, stopped when not in use, to stay near $5 a month.

## Future Improvements

- Read-only agent tools (container status, logs, server health)
- Jenkinsfile as an alternative pipeline

## Author

Sebin Stanley
