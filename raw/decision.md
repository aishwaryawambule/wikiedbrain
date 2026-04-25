# 🧠 Nexus – Design Decisions Log

This document tracks key architectural and product decisions made at Nexus.

It is used to preserve reasoning behind system design choices so future engineers understand not just what we built, but why.

---

## Decision: Adopt a service-based architecture

### Context
Nexus initially started as a monolithic backend.

As the product scaled, teams began stepping on each other’s changes and deployment cycles slowed down.

### Decision
We moved to a service-based architecture with independent deployment units.

### Why
- improved team autonomy
- reduced deployment conflicts
- allowed scaling critical services independently (auth, payments, notifications)

---

## Decision: Use PostgreSQL as primary database

### Context
We evaluated multiple databases including MongoDB and DynamoDB.

### Decision
We standardized on PostgreSQL.

### Why
- strong consistency guarantees
- better support for relational data (users, teams, permissions)
- mature tooling and ecosystem
- easier debugging and query transparency

---

## Decision: Introduce API Gateway layer

### Context
Initially, clients called services directly, leading to inconsistent routing and security issues.

### Decision
We introduced an API Gateway as the single entry point.

### Why
- centralized authentication
- unified request logging
- simplified client integration
- better rate limiting and security control

---

## Decision: Standardize authentication via JWT

### Context
We previously used session-based authentication across services, which caused scaling issues.

### Decision
We migrated to JWT-based authentication.

### Why
- stateless authentication scales better
- easier cross-service validation
- reduced dependency on shared session storage

---

## Decision: Separate internal tools from core product systems

### Context
Internal admin tools were initially embedded in the main product backend.

### Decision
We separated internal tools into a dedicated service.

### Why
- reduced risk of accidental production impact
- clearer security boundaries
- faster iteration for internal workflows

---

## Decision: Use event-driven architecture for notifications

### Context
Notifications were previously triggered synchronously, causing latency in user flows.

### Decision
We moved notifications to an event-driven system using a message queue.

### Why
- improved API response time
- decoupled notification logic from core services
- allowed retries and failure handling

---

## Decision: Obsidian-style knowledge base for engineering documentation

### Context
Engineering documentation was scattered across Notion, Google Docs, and README files.

### Decision
We standardized on a markdown-based knowledge system compatible with Obsidian and Wikied.

### Why
- version-controlled documentation
- easier LLM integration for internal knowledge assistant
- consistent structure across teams
- improved onboarding experience

---

## Decision: Introduce Wikied as internal knowledge system

### Context
Onboarding new engineers required reading multiple disconnected documents.

### Decision
We adopted Wikied as the company knowledge layer.

### Why
- reduces onboarding time
- keeps documentation continuously updated
- enables structured knowledge retrieval via LLM
- creates a single source of truth for system understanding

---

## Guiding Principle

> Every architectural decision must improve clarity, scalability, or developer velocity — otherwise it is reconsidered.

---

## Notes

- This file is updated whenever a system-level decision is made
- Older decisions are never deleted, only superseded with new context