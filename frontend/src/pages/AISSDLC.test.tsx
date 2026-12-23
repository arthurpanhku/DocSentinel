import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppProviders } from "../app/providers";
import AISSDLC from "./AISSDLC";

function json(value: unknown) {
  return new Response(JSON.stringify(value), {
    status: 200,
    headers: { "Content-Type": "application/json" }
  });
}

describe("AI SSDLC control plane", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/profiles")) {
          return Promise.resolve(
            json([
              {
                schema_version: "1.0",
                id: "assurance-loop",
                version: "1.0.0",
                name: "Evidence-driven secure delivery loop",
                description: "Design through release",
                stages: [],
                gate_policy: {
                  version: "1",
                  required_evidence_kinds: [],
                  blocking_severities: ["critical", "high"],
                  require_human_approval: true
                }
              }
            ])
          );
        }
        if (url.endsWith("/executors")) {
          return Promise.resolve(
            json([
              {
                id: "claude-code",
                kind: "local_cli",
                available: true,
                version: "2.1.229",
                capabilities: ["security_reasoning", "structured_output"]
              },
              {
                id: "codex",
                kind: "local_cli",
                available: true,
                version: "0.147.0",
                capabilities: ["security_reasoning", "structured_output"]
              }
            ])
          );
        }
        return Promise.resolve(json([]));
      })
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows the assurance loop and available host executors", async () => {
    render(
      <MemoryRouter>
        <AppProviders>
          <AISSDLC />
        </AppProviders>
      </MemoryRouter>
    );

    expect(
      screen.getByRole("heading", { name: "AI SSDLC Control Plane" })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Start read-only workflow" })
    ).toBeInTheDocument();
    expect(await screen.findByText("claude-code")).toBeInTheDocument();
    expect(await screen.findByText("codex")).toBeInTheDocument();
    expect(
      await screen.findByText("Evidence-driven secure delivery loop")
    ).toBeInTheDocument();
  });
});
