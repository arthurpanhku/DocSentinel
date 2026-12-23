# AI SSDLC Control Plane

## Purpose

DocSentinel is the system of record and policy boundary for AI-assisted secure
delivery. Claude Code, Codex, and configured model APIs are workers; they do not
own release authorization.

The first production slice is a configurable assurance loop:

```text
Design Risk -> Verification -> Release Decision -> Human Approval
```

These are workflow gates, not a universal claim that every organization has
three, five, or six SDLC phases. Profiles can add, remove, or reorder stages.

## Standards model

The built-in `assurance-loop` profile maps outcomes rather than copying a
standard's table of contents:

| Workflow gate | Reference outcomes |
| --- | --- |
| Design Risk | NIST SSDF PO/PW; OWASP SAMM Design; ISO/IEC 27034 application security management |
| Verification | NIST SSDF PW/RV; OWASP SAMM Verification |
| Release Decision | NIST SSDF PS/PW; SLSA provenance and verification |

NIST SSDF is deliberately treated as a set of practices that can be integrated
into an organization's SDLC. OWASP SAMM provides business functions and
maturity practices. SLSA supplies artifact provenance concepts. The workflow
profile in `workflow_profiles/assurance-loop.yaml` is the executable mapping.

## Trust boundary

```text
Repository / CI evidence
        |
        v
Bounded read-only snapshot
        |
        v
Executor Gateway ---- Claude Code
        |              Codex
        |              Configured API
        v
Schema-valid StageArtifact
        |
        v
EvidenceEnvelope + deterministic GatePolicy
        |
        v
Human release approval
```

Host executors receive a temporary snapshot, not the source workspace. The
snapshot excludes symlinks, common secret files, private-key formats, build
outputs, dependency trees, and files outside the configured workspace roots.
Secret-like assignments in included text are redacted. The snapshot is marked
read-only and deleted after the workflow.

AI stage artifacts are always analysis documents. They never satisfy a required
`test-report`, `sarif`, `sbom-*`, or `slsa-provenance` evidence kind by naming
themselves as one. The repository collector recognizes SARIF, SBOM, JUnit XML,
pytest-json-report and Jest/Vitest JSON. Failed, empty and malformed test
reports block review. Missing required machine evidence produces
`insufficient_evidence`. The collector does not authenticate a report's origin
or bind it to a commit. Use a trusted CI workspace. Provenance verification
is outside this collector.

Claude Code runs in safe mode with only `Read`, `Glob`, and `Grep`. Codex runs
ephemerally with a read-only sandbox and ignored user configuration. Both must
return a `StageArtifact` matching the same JSON Schema. The API executor receives
only bounded, redacted repository context. The API opt-in applies to the
configured API adapter. Host CLIs may send prompts and file content to their
own providers. Only enable them for repositories approved for that use.

## Executor routing

Default preference:

```text
claude-code -> codex -> configured-api
```

Selection is capability-aware. An unavailable executor, missing capability, or
invalid result causes fallback to the next eligible executor. A failed executor is never converted
into an empty or passing assessment.

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/ai-ssdlc/profiles` | List validated workflow profiles |
| `GET /api/v1/ai-ssdlc/executors` | Discover executor availability and capabilities |
| `POST /api/v1/ai-ssdlc/runs` | Start a persisted workflow run |
| `GET /api/v1/ai-ssdlc/runs` | List tenant-scoped runs |
| `GET /api/v1/ai-ssdlc/runs/{id}` | Read stages, artifacts, evidence, and gate decision |
| `POST /api/v1/ai-ssdlc/runs/{id}/cancel` | Cancel a pending or running workflow |
| `POST /api/v1/ai-ssdlc/runs/{id}/review` | Approve or reject a conditional release decision |

Example:

```json
{
  "profile_id": "assurance-loop",
  "workspace": ".",
  "preferred_executors": ["claude-code", "codex", "configured-api"]
}
```

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `AI_SSDLC_EXECUTION_ENABLED` | `true` | Enable explicit workflow submissions |
| `AI_SSDLC_PROFILES_DIR` | `./workflow_profiles` | Workflow profile directory |
| `AI_SSDLC_WORKSPACE_ROOTS` | `.` | Comma-separated allowed workspace roots |
| `AI_SSDLC_EXECUTOR_PREFERENCE` | `claude-code,codex,configured-api` | Default fallback order |
| `AI_SSDLC_EXECUTOR_TIMEOUT_SECONDS` | `900` | Per-stage timeout |
| `AI_SSDLC_MAX_OUTPUT_BYTES` | `2000000` | Per-process output ceiling |
| `AI_SSDLC_CONTEXT_MAX_BYTES` | `120000` | Maximum context sent to an API worker |
| `AI_SSDLC_ALLOW_API_REPOSITORY_CONTEXT` | `false` | Explicitly allow bounded repository context to leave the host |

Production deployments should set explicit absolute workspace roots and run the
service under a dedicated OS identity. A container or stronger sandbox remains
recommended for repositories that are not trusted by the service operator.
Remote API fallback remains unavailable until repository-context transfer is
explicitly enabled. Workflow submissions use paths relative to one of the
configured roots; absolute paths, home expansion, and parent traversal are
rejected before filesystem access. A literal `.` selects the first available
approved root. The roots are shared across the deployment. Isolate deployments
when tenants must have different repository access. Approval requires a
signed-in reviewer with a persistent user ID.
