---
tags: [architecture, stack, engineering]
---

# 🏗️ Our Tech Stack

If you’re wondering why we use certain tools, this is the place. We try to stay modern but prioritize stability for our users.

## The Frontend
- **Framework:** Next.js (App Router)
- **Styling:** Tailwind CSS
- **State Management:** TanStack Query (React Query)
- **Component Library:** Ant Design (custom themed)

## The Backend
- **Language:** TypeScript / Node.js
- **API:** GraphQL for the dashboard; REST for public endpoints.
- **Database:** PostgreSQL (managed via Supabase)
- **CMS:** Payload CMS for dynamic content and sports directories.

## Infrastructure & DevOps
- **Hosting:** AWS (EKS)
- **Orchestration:** Kubernetes
- **Monitoring:** Prometheus & Grafana
- **Testing:** Jest & React Testing Library (Unit), k6 (Load Testing)

> [!info] Architecture Decision Records (ADRs)
> If you want to see why we chose PostgreSQL over NoSQL, check out the `Decisions/` folder in this vault.

---
**Back to:** [[Start Here]]