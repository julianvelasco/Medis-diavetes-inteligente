.PHONY: deploy build-up clean logs test

NAMESPACE=empoderamiento

deploy:
	@echo "Desplegando a Kubernetes..."
	kubectl apply -k . --dry-run=client | kubectl apply -f -

build-up:
	docker compose -f ../docker-compose.yml build
	docker compose -f ../docker-compose.yml up -d

clean:
	kubectl delete -f . --ignore-not-found=true

logs-api:
	kubectl logs -n $(NAMESPACE) -l app=api -f --tail=100

logs-frontend:
	kubectl logs -n $(NAMESPACE) -l app=frontend -f --tail=100

test:
	pytest ../empoderamiento_saludable/tests/ -v

status:
	kubectl get pods,svc,ingresses -n $(NAMESPACE) -o wide

scale-api:
	@read -p "Numero de replicas: " replicas; \
	kubectl scale deployment api -n $(NAMESPACE) --replicas=$$replicas

port-forward:
	kubectl port-forward -n $(NAMESPACE) svc/api-svc 8000:8000 & \
	kubectl port-forward -n $(NAMESPACE) svc/frontend-svc 3000:3000