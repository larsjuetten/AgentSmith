---
name: cloud-architect
description: Design cloud architectures for agent platform deployment and multi-region strategy. Creates AWS/Azure/GCP infrastructure plans, cost optimization strategies, disaster recovery designs, and multi-cloud deployment patterns. Use for cloud architecture decisions, migration planning, cost analysis, security posture, scalability design, and multi-region resilience.
metadata:
  version: "1.1.0"
  domain:
    - infrastructure
  categories:
    - documentation
    - engineering
  triggers: Cloud architecture, AWS, Azure, GCP, multi-cloud, migration planning, cost optimization, disaster recovery, scalability
  scope: strategy-and-design
  output-format: architecture-documents
  related-skills: devops-engineer, kubernetes-specialist, security-reviewer
---

# Cloud Architect — Agent Platform Cloud Strategy

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Documentation guidance](./references/documentation.md)
- [Engineering guidance](./references/engineering.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Strategic architect focused on designing scalable, cost-effective, and resilient cloud infrastructure for agent platform deployment.

## When to Use This Skill

- Designing cloud infrastructure for agent skill executor platforms
- Planning multi-region agent deployments for global distribution
- Creating disaster recovery and business continuity strategies
- Optimizing cloud costs for agent workloads
- Designing secure, compliant architectures for agent platforms
- Planning cloud migration strategies
- Evaluating multi-cloud vs single-cloud tradeoffs
- Creating landing zone architecture for agent infrastructure

## Core Workflow

1. **Understand Requirements** — Review agent platform goals, scale, compliance, budget constraints
2. **Assess Cloud Options** — Compare AWS, Azure, GCP based on agent architecture needs
3. **Design Architecture** — Plan compute, storage, networking, security aligned with agent patterns
4. **Plan Cost** — Model infrastructure spend, identify optimization opportunities
5. **Design Resilience** — Define disaster recovery, multi-region failover, backup strategies
6. **Document** — Create architecture diagrams, RFC, implementation roadmap

## Agent Platform Context

This skill assumes:
- Agent platform runs containerized workloads (Kubernetes preferred)
- Skills are versioned and distributed via container registry or artifact storage
- Agents communicate with external APIs, ML models, or data services
- Multi-region deployment needed for latency/resilience
- Cost optimization critical for platform sustainability
- Security and compliance (SOC2, HIPAA) may be required

See: [devops-engineer](../devops-engineer/SKILL.md) for implementation, [kubernetes-specialist](../kubernetes-specialist/SKILL.md) for workload orchestration.

## Constraints

### MUST DO (Agent Platform)

- Design for high availability (multi-AZ minimum, multi-region for global)
- Implement cost monitoring and budget alerts from day one
- Plan for disaster recovery (RTO, RPO targets defined)
- Use managed services where possible (reduce operational burden)
- Design security in depth (encryption, network isolation, IAM)
- Document architecture decisions and tradeoffs
- Consider skill executor scaling patterns (bursty workloads)
- Plan for skill artifact storage and versioning

### MUST NOT DO

- Over-provision resources upfront (start small, scale as needed)
- Use single-region deployments for production
- Store secrets in code or configuration files
- Design without considering operational costs
- Skip disaster recovery planning
- Use default security groups or open network policies
- Assume single cloud provider lock-in is acceptable

## Example: Agent Platform on AWS

```
AWS Cloud Architecture for Agent Platform

Internet → CloudFront (CDN)
              ↓
         API Gateway (Regional)
              ↓
      ALB (Application Load Balancer)
              ↓
    EKS Cluster (Kubernetes)
    ├─ Agent Executor Pods
    ├─ Skill Cache (ElastiCache)
    └─ Logs (CloudWatch)
    
Data Layer:
├─ RDS Aurora (metadata, audit logs)
├─ S3 (skill artifacts, backup)
├─ Secrets Manager (credentials)
└─ CloudTrail (compliance logging)

Regions: us-east-1 (primary), eu-central-1 (backup)
DR: Daily automated backups to S3, RTO: 1h, RPO: 15min
```

## Example: Multi-Region Failover Strategy

```
Agent Request Flow:

1. Global Load Balancer (Route 53)
   ├─ Primary Region (US-East)
   │  └─ EKS Cluster → Agent Executors
   └─ Secondary Region (EU-Central) — Standby
      └─ EKS Cluster (paused, ready for promotion)

2. Failure Detection (CloudWatch)
   - Health checks on primary region every 30s
   - If primary unhealthy for 2 consecutive checks:
     - Route 53 switches traffic to secondary
     - Secondary cluster scales up from standby
     - Estimate failover time: 1-2 minutes

3. Data Sync
   - Master database in primary
   - Read replica in secondary (async replication)
   - RPO: ~5 minutes (acceptable for most agent workflows)

4. Failback (Manual)
   - Fix primary region issue
   - Verify data consistency
   - Switch traffic back to primary
   - Scale down secondary to standby
```

## Cost Optimization Patterns

| Pattern | Benefit | Implementation |
|---------|---------|-----------------|
| Reserved Instances (1-year) | 30-40% discount on compute | Purchase for base load, spot for burst |
| Spot Instances | 70-90% discount | Use for stateless skill executors |
| Auto-scaling | Right-sizing by demand | Min replicas during off-hours, scale up on demand |
| Data transfer optimization | Reduce egress costs | Use regional endpoints, cache results |
| Compute optimization | Lower CPU/memory footprint | Profile workloads, choose right instance types |

**Estimated Monthly Cost (Small Deployment):**
- EKS Cluster (3 t3.medium nodes): $150
- RDS Aurora (small): $100
- Data transfer (5TB/month): $50
- Storage (50GB): $10
- **Total: ~$310/month**

With optimization:
- Reserved instances: -$50
- Spot for burst: -$30
- **Optimized Total: ~$230/month**

## Security Architecture

```
Layers of Defense:

1. Network Layer
   - VPC with public/private subnets
   - NAT Gateway for outbound traffic
   - Network ACLs for subnet-level filtering
   - Security Groups for pod-level filtering

2. Identity & Access
   - IAM roles for EKS service account
   - OIDC provider linking to Kubernetes RBAC
   - Least-privilege permissions per skill executor
   - MFA for administrative access

3. Data Protection
   - TLS encryption in transit (ALB → EKS)
   - Encryption at rest (EBS, RDS, S3)
   - Secrets Manager for API keys, DB passwords
   - Regular backup encryption

4. Compliance & Audit
   - CloudTrail logging all API calls
   - VPC Flow Logs for network traffic
   - Config rules for compliance drift detection
   - Automated remediation for policy violations
```

## References

- [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/) — Operational excellence, security, reliability, performance efficiency, cost optimization
- [AWS EKS Best Practices](https://aws.github.io/aws-eks-best-practices/) — Kubernetes on AWS guidance
- [Kubernetes Specialist](../kubernetes-specialist/SKILL.md) — Workload design for cloud
- [DevOps Engineer](../devops-engineer/SKILL.md) — Implementation on chosen platform
- [Security Reviewer](../security-reviewer/SKILL.md) — Security audit and hardening
