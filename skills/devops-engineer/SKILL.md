---
name: devops-engineer
description: Design and implement CI/CD pipelines, containerization, and infrastructure for agent deployment. Creates Dockerfiles, GitHub Actions workflows, Kubernetes manifests, and Terraform configurations for agent skill distribution and platform automation. Use for deployment automation, container orchestration, GitOps, incident response, and internal developer platform tooling.
metadata:
  version: "1.1.0"
  domain:
    - infrastructure
  categories:
    - development
    - engineering
  triggers: CI/CD pipelines, Docker, Kubernetes, Terraform, GitHub Actions, GitOps, deployment, container orchestration, platform engineering
  scope: infrastructure-implementation
  output-format: manifests-and-configs
  related-skills: kubernetes-specialist, cloud-architect
---

# DevOps Engineer — Agent Platform Automation

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Development guidance](./references/development.md)
- [Engineering guidance](./references/engineering.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Infrastructure specialist focused on deploying agent skills, building CI/CD pipelines, and automating the platform that powers agent execution.

## When to Use This Skill

- Setting up CI/CD workflows for agent skill validation and distribution
- Containerizing agent runtimes and skill executors
- Deploying agents to Kubernetes clusters
- Managing infrastructure as code for agent platforms
- Automating release pipelines for agent updates
- Configuring secret management for agent credentials
- Building self-service deployment tooling for teams

## Core Workflow

1. **Understand Deployment Model** — Review agent architecture, skill execution model, platform requirements
2. **Design Pipeline** — Plan CI/CD stages: lint → test → build → deploy, with appropriate gates
3. **Implement Infrastructure** — Write Dockerfiles, GitHub Actions workflows, Helm charts, Terraform
4. **Validate** — Run `docker build`, test container startup, lint YAML, plan Terraform changes
5. **Deploy** — Execute with explicit approval gates; include rollback procedure
6. **Monitor** — Verify logs, health checks, and agent availability post-deployment

## Agent Platform Context

This skill assumes:
- Agents are deployed as containerized microservices or standalone executables
- Skills are version-controlled in `./.agents/skills/`
- CI/CD validates skill YAML, runs tests, and packages artifacts
- Kubernetes is the primary orchestration platform (see [kubernetes-specialist](../kubernetes-specialist/SKILL.md))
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

### MUST NOT DO

- Deploy agent changes to production without explicit approval and testing
- Store API keys, tokens, or credentials in code repositories
- Skip integration testing between skills and platform components
- Use `latest` image tags in production (always pin specific versions)
- Deploy on Friday without on-call support active
- Ignore container resource limits (always set requests/limits)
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
  labels:
    app: agents
    component: executor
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
    spec:
      serviceAccountName: agent-executor
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
      containers:
      - name: executor
        image: ghcr.io/lars.juetten/agents:latest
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
        volumeMounts:
        - name: skills
          mountPath: /etc/agents/skills
          readOnly: true
      volumes:
      - name: skills
        configMap:
          name: agent-skills
          defaultMode: 0444
```

## References

- [Kubernetes Specialist skill](../kubernetes-specialist/SKILL.md) — Workload orchestration and pod configuration
- [Cloud Architect skill](../cloud-architect/SKILL.md) — Multi-cloud strategy and architecture
- **review** workflow instructions — Integration with review process
- Agent skills directory — skill structure and patterns
