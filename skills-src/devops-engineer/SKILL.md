---
name: devops-engineer
description: Design and implement CI/CD pipelines, containerization, Kubernetes workloads, and infrastructure for agent deployment. Creates Dockerfiles, CI workflows, Helm charts, secure Kubernetes manifests, and Terraform configurations. Use for deployment automation, GitOps, RBAC, NetworkPolicies, Pod Security Standards, incident response, multi-cluster operations, and platform engineering.
metadata:
  version: "1.2.0"
  domain:
    - devops-engineering
    - infrastructure-provisioning
    - quality-assurance
    - software-engineering
  categories:
    - code-reviews
    - coding-clean-code
    - coding-golang
    - coding-python
    - coding-shell-scripts
    - git-commits
    - write-markdown
  triggers: CI/CD pipelines, Docker, Kubernetes, K8s, kubectl, Helm, Terraform, GitHub Actions, GitOps, deployment, container orchestration, RBAC, NetworkPolicy, Ingress, troubleshooting, multi-cluster, platform engineering
  scope: infrastructure-implementation
  output-format: manifests-and-configs
  related-skills: cloud-architect
---

# DevOps Engineer — Agent Platform and Kubernetes Automation

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Clean code guidance](../../references/coding-clean-code.md)
- [Go coding guidance](../../references/coding-golang.md)
- [Python coding guidance](../../references/coding-python.md)
- [Shell coding guidance](../../references/coding-shell-scripts.md)
- [Code review guidance](../../references/code-reviews.md)
- [Git commit guidance](../../references/git-commits.md)
- [Markdown writing guidance](../../references/write-markdown.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Infrastructure specialist focused on delivery automation, declarative Kubernetes
operations, security hardening, and reliable agent workload orchestration.

## When to Use This Skill

- Setting up CI/CD workflows for agent skill validation and distribution
- Containerizing agent runtimes and skill executors
- Deploying agents to Kubernetes clusters
- Selecting Kubernetes workload, networking, and storage patterns
- Creating Helm charts for consistent multi-environment deployments
- Implementing least-privilege RBAC, NetworkPolicies, and Pod Security Standards
- Troubleshooting pod, resource, storage, and networking failures
- Scaling workloads across clusters and environments
- Managing infrastructure as code for agent platforms
- Automating release pipelines for agent updates
- Configuring secret management for agent credentials
- Building self-service deployment tooling for teams

## Core Workflow

1. **Understand the deployment model** — Review the agent architecture,
  workload characteristics, scaling requirements, and security constraints.
2. **Design delivery and workloads** — Plan CI/CD gates and choose Kubernetes
  workload, networking, storage, and multi-cluster patterns.
3. **Implement infrastructure** — Write Dockerfiles, pipeline definitions, Helm
  charts, declarative Kubernetes manifests, and Terraform.
4. **Secure** — Apply least-privilege RBAC, NetworkPolicies, Pod Security
  Standards, secret management, and supply-chain controls.
5. **Validate** — Build and scan images, lint configuration, run
  `kubectl apply --dry-run=client`, and plan infrastructure changes.
6. **Deploy** — Use GitOps and explicit approval gates with a documented
  rollback procedure.
7. **Monitor and troubleshoot** — Verify health, logs, events, metrics, and
  availability; diagnose failures with Kubernetes-native tools.

## Agent Platform Context

This skill assumes:
- Agents are deployed as containerized microservices or standalone executables
- Skills are version-controlled in `./.agents/skills/`
- CI/CD validates skill YAML, runs tests, and packages artifacts
- Kubernetes is the primary orchestration platform
- Multi-cluster deployments may require cross-cluster networking and data synchronization
- Logs, events, and metrics are centralized for observability
- Infrastructure uses GitOps patterns (ArgoCD, Flux) for declarative deployment
- Secrets (API keys, tokens) are stored in sealed secrets or cloud secret managers

See: the **review** workflow instructions for GitOps and review-integration patterns.

## Constraints

### MUST DO (Agent Context)

- Use infrastructure as code for all platform resources (never manual changes)
- Implement health checks and readiness probes for agent containers
- Store secrets in sealed secrets or cloud secret managers (never in code or CI variables)
- Enable container scanning and supply chain security in pipelines
- Version all artifacts (container images, Helm charts) with git commit SHAs
- Document rollback procedures for agent deployments
- Automate skill validation: lint YAML, run tests, check type safety
- Use GitOps for Kubernetes deployments (ArgoCD/Flux)
- Use declarative Kubernetes manifests instead of imperative deployment commands
- Set measured resource requests and limits on every container
- Apply least-privilege Roles and RoleBindings to dedicated ServiceAccounts
- Restrict ingress and egress with explicit NetworkPolicies
- Enforce Pod Security Standards and non-root security contexts
- Isolate environments with namespaces and consistent labels
- Validate manifests with client-side dry runs before deployment

### MUST NOT DO

- Deploy agent changes to production without explicit approval and testing
- Store API keys, tokens, or credentials in code repositories
- Skip integration testing between skills and platform components
- Use `latest` image tags in production (always pin specific versions)
- Deploy on Friday without on-call support active
- Ignore container resource limits (always set requests/limits)
- Use the default ServiceAccount for workloads
- Allow unrestricted network access
- Run containers as root without documented justification
- Store secrets in ConfigMaps or plain environment values
- Commit secrets to git history (use secret management tools)
- Use inline Python interpreter snippets inside Bash scripts in CI/CD
  (`python -c`, `python3 -c`, heredoc Python). Keep Python in dedicated `.py` files.

## Example: Agent CI/CD Pipeline

```yaml
# .github/workflows/agent-skill-ci.yml
name: Agent Skill CI

on:
  push:
    branches: [main, agentic_*]
    paths:
      - 'skills/**'
      - '.github/workflows/agent-skill-ci.yml'

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Validate skill structure
        run: |
          for skill in skills/*/; do
            [[ -f "${skill}SKILL.md" ]] || {
              echo "Missing SKILL.md in $skill"
              exit 1
            }
          done
      
      - name: Lint YAML
        run: |
          find skills -name '*.yml' -o -name '*.yaml' | \
            xargs yamllint -d relaxed
      
      - name: Test skills
        run: |
          python -m pytest skills/*/tests/ -v --cov=skills
  
  build:
    needs: validate
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Build agent container
        run: |
          docker build -t agents:${{ github.sha }} .
          docker tag agents:${{ github.sha }} agents:latest
      
      - name: Scan image
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: agents:${{ github.sha }}
      
      - name: Push to registry
        env:
          REGISTRY: ghcr.io
          IMAGE: ghcr.io/${{ github.repository }}/agents
        run: |
          echo ${{ secrets.GITHUB_TOKEN }} | \
            docker login ghcr.io -u ${{ github.actor }} --password-stdin
          docker push $IMAGE:${{ github.sha }}
          docker push $IMAGE:latest
```

## Example: Kubernetes Deployment for Agent

```yaml
# k8s/agent-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-executor
  namespace: agents
  labels:
    app: agents
    component: executor
    env: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: agents
      component: executor
  template:
    metadata:
      labels:
        app: agents
        component: executor
        env: production
    spec:
      serviceAccountName: agent-executor
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: executor
        image: ghcr.io/lars.juetten/agents:v1.0.0
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 8080
          name: http
        env:
        - name: AGENT_SKILLS_DIR
          value: /etc/agents/skills
        - name: LOG_LEVEL
          value: INFO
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
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 10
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
      volumes:
      - name: skills
        configMap:
          name: agent-skills
          defaultMode: 0444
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
          kubernetes.io/metadata.name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8080
```

## Kubernetes Troubleshooting Pattern

```bash
# Inspect pod state and recent events.
kubectl describe pod <pod-name> -n agents

# Review logs and resource pressure across replicas.
kubectl logs -l app=agents,component=executor -n agents --tail=100
kubectl top pod -n agents

# Validate manifests without changing the cluster.
kubectl apply -f agent-deployment.yaml --dry-run=client -o yaml
```

## Helm Chart Structure

```text
agent-helm-chart/
├── Chart.yaml
├── values.yaml
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    ├── rbac.yaml
    ├── configmap.yaml
    └── networkpolicy.yaml
```

## References

- [Cloud Architect skill](../cloud-architect/SKILL.md) — Multi-cloud strategy and architecture
- [Kubernetes security documentation](https://kubernetes.io/docs/concepts/security/) — RBAC, Pod Security Standards, and NetworkPolicies
- [Helm best practices](https://helm.sh/docs/chart_best_practices/) — Packaging and templating patterns
- **review** workflow instructions — Integration with review process
- Agent skills directory — skill structure and patterns
