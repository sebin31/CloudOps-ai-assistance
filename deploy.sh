#!/bin/bash
cd /home/ubuntu/CloudOps-ai-assistance || exit 1

OLD_B=$(docker inspect -f '{{.Image}}' cloudops-backend 2>/dev/null)
OLD_F=$(docker inspect -f '{{.Image}}' cloudops-frontend 2>/dev/null)

docker compose -f docker-compose.prod.yml pull || exit 1
docker compose -f docker-compose.prod.yml up -d --remove-orphans
sleep 15

if curl -fsS http://localhost:8080/ >/dev/null && [ "$(docker inspect -f '{{.State.Running}}' cloudops-backend)" = "true" ]; then
  echo "Deploy OK"
  exit 0
fi

echo "Health check failed, rolling back"
if [ -n "$OLD_B" ] && [ -n "$OLD_F" ]; then
  docker tag "$OLD_B" ghcr.io/sebin31/cloudops-ai-backend:latest
  docker tag "$OLD_F" ghcr.io/sebin31/cloudops-ai-frontend:latest
  docker compose -f docker-compose.prod.yml up -d --force-recreate
  sleep 10
  if curl -fsS http://localhost:8080/ >/dev/null; then echo "Rollback OK"; else echo "Rollback FAILED"; fi
else
  echo "No previous images to roll back to"
fi
exit 1
