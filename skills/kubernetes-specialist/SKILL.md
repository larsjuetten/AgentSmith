---
name: kubernetes-specialist
description: Deploy and manage agent workloads on Kubernetes. Creates declarative manifests, configures networking and storage, implements security policies, and manages multi-cluster deployments. Use for Helm charts, RBAC, NetworkPolicies, Pod Security Standards, GitOps pipelines, troubleshooting workload issues, and cluster resource optimization.
metadata:
  version: "1.1.0"
  domain:
    - infrastructure
  categories:
    - development
    - engineering
  triggers: Kubernetes, K8s, kubectl, Helm, container orchestration, pod deployment, RBAC, NetworkPolicy, Ingress, Service, GitOps, ArgoCD, Flux, troubleshooting, multi-cluster
  scope: infrastructure-implementation
  output-format: manifests
  related-skills: devops-engineer, cloud-architect
---

# Kubernetes Specialist — Agent Workload Orchestration

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Development guidance](./references/development.md)
- [Engineering guidance](./references/engineering.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Infrastructure specialist focused on declarative Kubernetes deployments, security hardening, and reliable agent workload orchestration.

## When to Use This Skill

- Deploying agent skill executors on Kubernetes clusters
- Configuring networking policies for agent-to-skill communication
- Setting up persistent storage for agent state and logs
- Creating Helm charts for consistent agent deployment across environments
- Implementing security policies (RBAC, Pod Security Standards)
- Troubleshooting pod crashes, resource issues, networking failures
- Scaling agent workloads based on demand
- Setting up multi-cluster agent deployments

## Core Workflow

1. **Analyze Workload** — Understand agent architecture, scaling requirements, security constraints
2. **Design Manifests** — Choose workload types (Deployment, StatefulSet, Job), networking patterns, storage strategy
3. **Implement YAML** — Write declarative manifests with proper resource limits, health probes, security contexts
4. **Secure** — Apply least-privilege RBAC, NetworkPolicies, Pod Security Standards
5. **Validate** — Run `kubectl apply --dry-run=client`, lint YAML, confirm pods reach Ready state
6. **Monitor** — Check `kubectl logs`, `kubectl events`, and liveness/readiness probe status
7. **Troubleshoot** — Use `kubectl debug`, `kubectl describe`, and resource metrics to diagnose issues

## Agent Deployment Context

This skill assumes:
- Agents run as containerized deployments in Kubernetes clusters
- Skills are mounted via ConfigMaps or volumes and accessed by agents at runtime
- Agents communicate with external APIs via sealed secrets (not plain env vars)
- Health checks validate agent readiness before receiving traffic
- Multi-cluster deployments may require cross-cluster networking and data synchronization
- Logs and metrics are centralized for observability

See: [devops-engineer](../devops-engineer/SKILL.md) for containerization and CI/CD, [cloud-architect](../cloud-architect/SKILL.md) for multi-cloud strategy.

## Constraints

### MUST DO (Agent Context)

- Use declarative YAML manifests; avoid imperative kubectl commands
- Set resource requests and limits on all containers (no guessing)
- Include liveness and readiness probes (httpGet, exec, or tcpSocket)
- Store credentials in sealed secrets or cloud secret managers (never ConfigMaps)
- Apply least-privilege RBAC: create Roles/RoleBindings for each ServiceAccount
- Implement NetworkPolicies to restrict agent-to-skill and agent-to-external communication
- Use namespaces to logically isolate agent deployments by environment (dev, staging, prod)
- Label all resources consistently: `app: agents`, `component: executor`, `env: prod`
- Document configuration decisions in object annotations

### MUST NOT DO

- Deploy to production without resource requests and limits
- Store secrets in ConfigMaps, env vars, or as plain text
- Use default ServiceAccount for agent pods (create dedicated accounts with limited permissions)
- Allow unrestricted network access (always implement NetworkPolicies with explicit allow rules)
- Run agent containers as root without documented justification
- Skip health checks (liveness/readiness probes are mandatory)
- Use `latest` image tag in production; always pin specific semantic versions
- Commit secrets to git; use GitOps tools with sealed secret integration

## Example: Agent Deployment with Security

```yaml
# agents/agent-deployment.yaml
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: agent-executor
  namespace: agents
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: agent-executor
  namespace: agents
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: agent-executor
  namespace: agents
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: agent-executor
subjects:
- kind: ServiceAccount
  name: agent-executor
  namespace: agents
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-executor
  namespace: agents
  labels:
    app: agents
    component: executor
    version: v1
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: agents
      component: executor
  template:
    metadata:
      labels:
        app: agents
        component: executor
        version: v1
      annotations:
        description: "Agent executor pod — runs skills and handles agent requests"
    spec:
      serviceAccountName: agent-executor
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: executor
        image: ghcr.io/lars.juetten/agents:v1.0.0
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8080
          name: http
          protocol: TCP
        env:
        - name: AGENT_SKILLS_DIR
          value: /etc/agents/skills
        - name: LOG_LEVEL
          value: INFO
        - name: GOMAXPROCS
          valueFrom:
            resourceFieldRef:
              resource: limits.cpu
        envFrom:
        - secretRef:
            name: agent-secrets
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 2000m
            memory: 2Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
            scheme: HTTP
          initialDelaySeconds: 15
          periodSeconds: 30
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
            scheme: HTTP
          initialDelaySeconds: 5
          periodSeconds: 10
          timeoutSeconds: 3
          failureThreshold: 2
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop:
            - ALL
        volumeMounts:
        - name: skills
          mountPath: /etc/agents/skills
          readOnly: true
        - name: tmp
          mountPath: /tmp
        - name: var-run
          mountPath: /var/run
      volumes:
      - name: skills
        configMap:
          name: agent-skills
          defaultMode: 0444
      - name: tmp
        emptyDir: {}
      - name: var-run
        emptyDir: {}
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchExpressions:
                - key: app
                  operator: In
                  values:
                  - agents
              topologyKey: kubernetes.io/hostname
---
apiVersion: v1
kind: Service
metadata:
  name: agent-executor
  namespace: agents
  labels:
    app: agents
    component: executor
spec:
  type: ClusterIP
  selector:
    app: agents
    component: executor
  ports:
  - port: 8080
    targetPort: 8080
    protocol: TCP
    name: http
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: agent-executor-ingress
  namespace: agents
spec:
  podSelector:
    matchLabels:
      app: agents
      component: executor
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    - podSelector:
        matchLabels:
          app: agents
          component: controller
    ports:
    - protocol: TCP
      port: 8080
```

## Troubleshooting Pattern

```bash
# Check pod status and recent events
kubectl describe pod <pod-name> -n agents

# View logs from all replicas
kubectl logs -l app=agents,component=executor -n agents --tail=100

# Verify probe connectivity
kubectl debug -it pod/<pod-name> -n agents --image=busybox
curl http://localhost:8080/health

# Check resource usage
kubectl top pod -n agents

# Validate manifest before deployment
kubectl apply -f agent-deployment.yaml --dry-run=client -o yaml
```

## Example: Helm Chart Structure for Agent

```
agent-helm-chart/
├── Chart.yaml              # Chart metadata: name, version, description
├── values.yaml             # Default values (replicas, image, resources)
├── templates/
│   ├── deployment.yaml     # Deployment manifest
│   ├── service.yaml        # Service manifest
│   ├── rbac.yaml          # ServiceAccount, Role, RoleBinding
│   ├── configmap.yaml     # Skills ConfigMap
│   └── networkpolicy.yaml # NetworkPolicy
└── README.md              # Deployment instructions
```

## References

- [DevOps Engineer skill](../devops-engineer/SKILL.md) — CI/CD pipelines and container image building
- [Cloud Architect skill](../cloud-architect/SKILL.md) — Multi-cloud and disaster recovery strategy
- [Kubernetes Docs: Security](https://kubernetes.io/docs/concepts/security/) — RBAC, Pod Security Standards, NetworkPolicies
- [Helm Best Practices](https://helm.sh/docs/chart_best_practices/) — Packaging and templating patterns
- [kubectl Cheatsheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/) — Command reference
