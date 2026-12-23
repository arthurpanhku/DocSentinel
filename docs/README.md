# Design and Specification Index | 设计与规范文档目录

This directory holds **executable design and specification** artifacts that accompany the PRD for development, integration, and operations.

本目录存放与 PRD（产品需求文档）配套的**可执行设计与规范**，供开发、集成与运维使用。

**PRD Location**: [`../SPEC.md`](../SPEC.md)

**Brand Asset**: [`images/docsentinel-mascot.png`](./images/docsentinel-mascot.png) is the README mascot logo used across the project documentation.

**品牌资产**：[`images/docsentinel-mascot.png`](./images/docsentinel-mascot.png) 是项目文档统一使用的 README 吉祥物 logo。

---

## Document List | 文档列表

| ID     | Document                                                                             | Purpose                                                                          | Timing               |
| :----- | :----------------------------------------------------------------------------------- | :------------------------------------------------------------------------------- | :------------------- |
| **01** | [Architecture and Tech Stack](./01-architecture-and-tech-stack.md)                   | Technology choices (LangGraph, LangChain), architecture, interfaces, data flow. | Start / Design Phase |
| **02** | [Generated API Contract](./openapi.json)                                               | Authoritative REST API contract exported from FastAPI.                          | Every API change     |
| **02A** | [Historical API Draft](./02-api-specification.yaml)                                  | Deprecated design draft retained for traceability.                              | Reference only       |
| **03** | [Assessment Report and Skill Contract](./03-assessment-report-and-skill-contract.md) | JSON Schemas for SSDLC phase reports and phase-specific Skills.                 | Pre-Development      |
| **04** | [Integration Guide](./04-integration-guide.md)                                       | AAD, ServiceNow, SAST/DAST tool configuration and mapping.                     | Integration Phase    |
| **05** | [Deployment Runbook](./05-deployment-runbook.md)                                     | Deployment, config reference, ops.                                               | Pre-Release          |
| **06** | [Agent Integration (MCP + A2A)](./06-agent-integration.md)                           | Local/remote MCP and A2A agent integration.                                     | Integration Phase    |
| **08** | [Enterprise Trust Foundation](./08-enterprise-trust-foundation.md)                   | Tenant isolation, durable tasks, evidence gates, SLSA, and rollback.             | v5 Foundation        |
| **09** | [AI SSDLC Control Plane](./09-ai-ssdlc-control-plane.md)                             | Configurable standards profiles, host/API executors, and assurance loop.          | v5 Control Plane     |
| **RFC-001** | [Product Trust Contract](./rfcs/001-product-trust-contract.md)                  | Evidence, human-review, data-boundary, and release guarantees for v5.            | v5 Foundation        |
| **ADR-001** | [Modular Monolith](./adr/001-modular-monolith.md)                               | Target backend module and persistence architecture.                              | v5 Foundation        |
| **ADR-002** | [Evidence Model](./adr/002-evidence-model.md)                                   | Control-level conclusions, evidence locators, and review decisions.              | v5 Foundation        |
| **ADR-003** | [Frontend Design System](./adr/003-frontend-design-system.md)                   | Console layout, interaction, component, and accessibility rules.                 | v5 Foundation        |
| **ADR-004** | [Agent Interoperability](./adr/004-agent-interoperability.md)                   | MCP/A2A roles, shared task boundary, and remote access policy.                    | v5 Phase 1           |

---

## Default Tech Stack | 技术栈默认假设

Aligned with PRD and current implementation:

-   **Language**: Python 3.11+
-   **Web/API**: FastAPI + MCP (stdio/Streamable HTTP) + A2A 1.0
-   **Agent Orchestration**: LangGraph (stateful graph-based workflows with SSDLC routing)
-   **LLM Framework**: LangChain (unified LLM abstraction, prompts, tools, RAG)
-   **SSDLC Workflow**: Configurable, standards-mapped gates; built-in Design Risk → Verification → Release Decision loop
-   **Vector DB**: Chroma + LightRAG (hybrid vector/graph retrieval)
-   **Parsing**: Docling (primary) + PyMuPDF, python-docx, openpyxl (legacy fallback)
-   **LLM Providers**: OpenAI / Ollama (via LangChain)

*See [01-architecture-and-tech-stack.md](./01-architecture-and-tech-stack.md) for details.*

---

## How to Use | 使用方式

1.  **Start with 01**: Confirm stack and architecture (LangGraph + LangChain).
2.  **Generate contracts**: Run `python scripts/export_contracts.py`; committed
    `openapi.json` and all files under `schemas/` are generated artifacts.
3.  **Generate frontend types**: Run `npm run api:generate --prefix frontend`.
4.  **Refine 04/05**: Update when integrating with real environments (AAD, ServiceNow, SAST/DAST tools).

### Directory Structure

```text
docs/
├── README.md
├── 01-architecture-and-tech-stack.md
├── openapi.json
├── 02-api-specification.yaml (deprecated)
├── 03-assessment-report-and-skill-contract.md
├── 04-integration-guide.md
├── 05-deployment-runbook.md
├── 06-agent-integration.md
├── 08-enterprise-trust-foundation.md
├── 09-ai-ssdlc-control-plane.md
└── schemas/
    ├── assessment-report.json
    ├── evidence-envelope.json
    └── gate-decision.json
```
