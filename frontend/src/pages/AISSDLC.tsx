import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  CircleDashed,
  Play,
  RefreshCw,
  ServerCog,
  ShieldCheck,
  XCircle
} from "lucide-react";
import { useState } from "react";

import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNote,
  Field,
  IconButton,
  Input,
  PageHeader,
  Select
} from "../components/ui";
import {
  cancelWorkflowRun,
  createWorkflowRun,
  listAgentExecutors,
  listWorkflowProfiles,
  getRunHistory,
  getWorkflowRun,
  reviewWorkflowRun
} from "../lib/api";
import type { WorkflowRun } from "../types";

function statusTone(status: string): "neutral" | "good" | "warn" | "bad" | "accent" {
  if (status === "approved" || status === "completed") return "good";
  if (status === "blocked" || status === "failed" || status === "rejected") return "bad";
  if (status === "review_pending") return "warn";
  if (status === "running") return "accent";
  return "neutral";
}

function compactId(value: string) {
  return value.slice(0, 8);
}

function RunCard({
  run,
  reviewing,
  onCancel,
  onReview
}: {
  run: WorkflowRun;
  reviewing: boolean;
  onCancel: (runId: string) => void;
  onReview: (runId: string, action: "approve" | "reject") => void;
}) {
  return (
    <Card>
      <CardHeader
        title={`${run.profile_id} · ${compactId(run.run_id)}`}
        meta={run.workspace}
        action={<Badge tone={statusTone(run.status)}>{run.status.replace(/_/g, " ")}</Badge>}
      />
      <div className="space-y-4 p-4">
        <div className="grid gap-2 md:grid-cols-3">
          {run.stages.map((stage, index) => (
            <div className="rounded-lg border border-line bg-panel2 p-3" key={stage.stage_id}>
              <div className="flex items-center gap-2">
                {stage.status === "completed" ? (
                  <CheckCircle2 className="h-4 w-4 text-good" aria-hidden="true" />
                ) : stage.status === "failed" ? (
                  <XCircle className="h-4 w-4 text-bad" aria-hidden="true" />
                ) : (
                  <CircleDashed className="h-4 w-4 text-muted" aria-hidden="true" />
                )}
                <span className="text-xs font-semibold text-text">
                  {index + 1}. {stage.stage_id.replace(/-/g, " ")}
                </span>
              </div>
              <div className="mt-2 text-xs text-muted">
                {stage.executor_id || stage.status}
              </div>
              {stage.artifact?.summary ? (
                <p className="mt-2 line-clamp-3 text-xs leading-5 text-muted">
                  {stage.artifact.summary}
                </p>
              ) : null}
            </div>
          ))}
        </div>

        {run.gate_decision ? (
          <div className="rounded-lg border border-line bg-canvas p-3">
            <div className="flex flex-wrap items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-accent" aria-hidden="true" />
              <span className="text-sm font-medium text-text">Deterministic release gate</span>
              <Badge tone={statusTone(run.gate_decision.outcome)}>
                {run.gate_decision.outcome.replace(/_/g, " ")}
              </Badge>
            </div>
            <ul className="mt-2 space-y-1 pl-6 text-xs leading-5 text-muted">
              {run.gate_decision.reasons.map((reason) => (
                <li className="list-disc" key={reason}>{reason}</li>
              ))}
            </ul>
          </div>
        ) : null}

        {run.status === "review_pending" ? (
          <div className="flex justify-end gap-2">
            <Button
              disabled={reviewing}
              onClick={() => onReview(run.run_id, "reject")}
              variant="danger"
            >
              Reject
            </Button>
            <Button
              disabled={reviewing}
              onClick={() => onReview(run.run_id, "approve")}
              variant="success"
            >
              Approve release
            </Button>
          </div>
        ) : null}
        {["pending", "running"].includes(run.status) ? (
          <div className="flex justify-end">
            <Button
              disabled={reviewing}
              onClick={() => onCancel(run.run_id)}
              variant="danger"
            >
              Cancel workflow
            </Button>
          </div>
        ) : null}
      </div>
    </Card>
  );
}

export default function AISSDLC() {
  const queryClient = useQueryClient();
  const [workspace, setWorkspace] = useState(".");
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState("");
  const pageSize = 20;
  const [profileId, setProfileId] = useState("assurance-loop");
  const profiles = useQuery({ queryKey: ["ai-ssdlc", "profiles"], queryFn: listWorkflowProfiles });
  const executors = useQuery({ queryKey: ["ai-ssdlc", "executors"], queryFn: listAgentExecutors });
  const runs = useQuery({
    queryKey: ["ai-ssdlc", "runs", "history", offset],
    queryFn: () => getRunHistory(offset, pageSize),
    refetchInterval: (query) =>
      query.state.data?.items?.some((run) => ["pending", "running"].includes(run.status))
        ? 2_000
        : 10_000
  });
  const detail = useQuery({
    queryKey: ["ai-ssdlc", "runs", "detail", selected],
    queryFn: () => getWorkflowRun(selected),
    enabled: Boolean(selected),
    refetchInterval: ({ state }) =>
      state.data && ["pending", "running", "review_pending"].includes(state.data.status)
        ? 2_000 : false
  });
  const start = useMutation({
    mutationFn: createWorkflowRun,
    onSuccess: (run) => {
      setOffset(0);
      setSelected(run.run_id);
      void queryClient.invalidateQueries({ queryKey: ["ai-ssdlc", "runs"] });
    }
  });
  const review = useMutation({
    mutationFn: ({ runId, action }: { runId: string; action: "approve" | "reject" }) =>
      reviewWorkflowRun(runId, action),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["ai-ssdlc", "runs"] })
  });
  const cancel = useMutation({
    mutationFn: cancelWorkflowRun,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["ai-ssdlc", "runs"] })
  });
  const error = profiles.error || executors.error || runs.error || detail.error || start.error || review.error || cancel.error;

  return (
    <div className="space-y-5">
      <PageHeader
        title="AI SSDLC Control Plane"
        description="Run standards-mapped assurance gates through Claude Code, Codex, or the configured API. Agent output is evidence; deterministic policy and human approval control release."
        actions={
          <IconButton
            label="Refresh control plane"
            onClick={() => {
              void profiles.refetch();
              void executors.refetch();
              void runs.refetch();
              if (selected) void detail.refetch();
            }}
          >
            <RefreshCw aria-hidden="true" />
          </IconButton>
        }
      />

      <ErrorNote message={error instanceof Error ? error.message : null} />

      <div className="grid gap-4 xl:grid-cols-[0.9fr_1.6fr]">
        <Card>
          <CardHeader title="Start assurance loop" meta="Design Risk → Verification → Release Decision" />
          <form
            className="space-y-4 p-4"
            onSubmit={(event) => {
              event.preventDefault();
              start.mutate({ profileId, workspace });
            }}
          >
            <Field label="Workflow profile">
              <Select value={profileId} onChange={(event) => setProfileId(event.target.value)}>
                {(profiles.data || []).map((profile) => (
                  <option key={profile.id} value={profile.id}>{profile.name}</option>
                ))}
              </Select>
            </Field>
            <Field label="Workspace path relative to an approved root">
              <Input value={workspace} onChange={(event) => setWorkspace(event.target.value)} />
            </Field>
            <Button className="w-full" disabled={start.isPending || !workspace.trim()} type="submit">
              <Play className="h-4 w-4" aria-hidden="true" />
              {start.isPending ? "Starting…" : "Start read-only workflow"}
            </Button>
          </form>
        </Card>

        <Card>
          <CardHeader title="Executor gateway" meta="Capability-aware fallback order" />
          <div className="grid gap-3 p-4 md:grid-cols-3">
            {(executors.data || []).map((executor, index) => (
              <div className="rounded-lg border border-line bg-panel2 p-3" key={executor.id}>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <ServerCog className="h-4 w-4 text-accent" aria-hidden="true" />
                    <span className="text-sm font-medium text-text">{executor.id}</span>
                  </div>
                  <Badge tone={executor.available ? "good" : "bad"}>
                    {executor.available ? `Ready · ${index + 1}` : "Unavailable"}
                  </Badge>
                </div>
                <div className="mt-2 text-xs text-muted">{executor.version || executor.reason || executor.kind}</div>
                <div className="mt-3 flex flex-wrap gap-1">
                  {(executor.capabilities || []).map((capability: string) => (
                    <Badge key={capability}>{capability.replace(/_/g, " ")}</Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="space-y-4">
        <Card>
          <CardHeader title="Run history" />
          <div className="space-y-2 p-4">
            {runs.isLoading && <p role="status">Loading runs…</p>}
            <div className="max-h-72 space-y-2 overflow-y-auto">
            {runs.data?.items?.map((item) => (
              <button type="button" key={item.run_id} aria-pressed={selected === item.run_id}
                className="flex w-full items-center justify-between gap-3 rounded border border-line p-3 text-left hover:bg-panel2"
                onClick={() => setSelected(item.run_id)}>
                <span>{item.profile_id} · {compactId(item.run_id)}</span>
                <Badge tone={statusTone(item.status)}>{item.status.replace(/_/g, " ")}</Badge>
              </button>
            ))}
            </div>
            {runs.data?.items?.length === 0 && <EmptyState title="No runs on this page" />}
            <div className="flex items-center gap-3">
              <Button disabled={offset === 0} onClick={() => { setSelected(""); setOffset(offset - pageSize); }}>Previous</Button>
              <span>Page {offset / pageSize + 1}</span>
              <Button disabled={!runs.data?.has_more} onClick={() => { setSelected(""); setOffset(offset + pageSize); }}>Next</Button>
            </div>
          </div>
        </Card>
        {selected && detail.isLoading && <p role="status">Loading run details…</p>}
        {detail.data && (
            <RunCard
              key={detail.data.run_id}
              run={detail.data}
              reviewing={review.isPending || cancel.isPending}
              onCancel={(runId) => cancel.mutate(runId)}
              onReview={(runId, action) => review.mutate({ runId, action })}
            />
        )}
      </div>
    </div>
  );
}
