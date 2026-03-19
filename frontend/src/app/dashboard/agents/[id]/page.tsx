"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { agents, runs, type Agent, type AgentRun } from "@/lib/api";

export default function AgentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const agentId = params.id as string;
  const workspaceId = typeof window !== "undefined" ? localStorage.getItem("workspace_id") || "" : "";

  const [agent, setAgent] = useState<Agent | null>(null);
  const [runList, setRunList] = useState<AgentRun[]>([]);
  const [input, setInput] = useState("");
  const [running, setRunning] = useState(false);

  useEffect(() => {
    if (!workspaceId || !agentId) return;
    agents.get(workspaceId, agentId).then(setAgent);
    runs.list(workspaceId, agentId).then(setRunList);
  }, [workspaceId, agentId]);

  async function handleRun(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    setRunning(true);
    try {
      const run = await runs.create(workspaceId, agentId, { input_text: input });
      setRunList((prev) => [run, ...prev]);
      setInput("");
      // Poll for completion
      pollRun(run.id);
    } finally {
      setRunning(false);
    }
  }

  async function pollRun(runId: string) {
    for (let i = 0; i < 30; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      const updated = await runs.get(workspaceId, agentId, runId);
      setRunList((prev) => prev.map((r) => (r.id === runId ? updated : r)));
      if (updated.status === "completed" || updated.status === "failed") break;
    }
  }

  async function handleDelete() {
    if (!confirm("Delete this agent?")) return;
    await agents.delete(workspaceId, agentId);
    router.push("/dashboard");
  }

  if (!agent) {
    return <div className="animate-pulse text-gray-500">Loading agent...</div>;
  }

  return (
    <div className="mx-auto max-w-4xl">
      {/* Header */}
      <div className="mb-6 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">{agent.name}</h1>
          <p className="mt-1 text-sm text-gray-500">{agent.description || "No description"}</p>
          <div className="mt-2 flex items-center gap-3 text-xs text-gray-400">
            <span className="rounded bg-gray-100 px-2 py-1">{agent.model}</span>
            <span>Temperature: {agent.temperature}</span>
            <span
              className={`rounded-full px-2 py-0.5 font-medium ${
                agent.status === "active" ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-600"
              }`}
            >
              {agent.status}
            </span>
          </div>
        </div>
        <button
          onClick={handleDelete}
          className="rounded-lg border border-red-200 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50"
        >
          Delete
        </button>
      </div>

      {/* System Prompt */}
      <div className="mb-6 rounded-xl border border-gray-200 bg-white p-5">
        <h3 className="mb-2 text-sm font-semibold text-gray-700">System Prompt</h3>
        <pre className="whitespace-pre-wrap text-sm text-gray-600">{agent.system_prompt}</pre>
      </div>

      {/* Run Input */}
      <form onSubmit={handleRun} className="mb-6">
        <div className="flex gap-3">
          <input
            type="text"
            placeholder="Enter a message to run the agent..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className="flex-1 rounded-lg border border-gray-300 px-4 py-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />
          <button
            type="submit"
            disabled={running || !input.trim()}
            className="rounded-lg bg-brand-600 px-6 py-3 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          >
            {running ? "Running..." : "Run"}
          </button>
        </div>
      </form>

      {/* Run History */}
      <h2 className="mb-4 text-lg font-semibold">Run History</h2>
      {runList.length === 0 ? (
        <p className="text-sm text-gray-400">No runs yet. Send a message above to start.</p>
      ) : (
        <div className="space-y-3">
          {runList.map((run) => (
            <div key={run.id} className="rounded-xl border border-gray-200 bg-white p-5">
              <div className="mb-2 flex items-center justify-between">
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    run.status === "completed"
                      ? "bg-green-100 text-green-700"
                      : run.status === "failed"
                        ? "bg-red-100 text-red-700"
                        : run.status === "running"
                          ? "bg-blue-100 text-blue-700"
                          : "bg-gray-100 text-gray-600"
                  }`}
                >
                  {run.status}
                </span>
                <span className="text-xs text-gray-400">
                  {run.duration_ms ? `${run.duration_ms}ms` : "—"}
                </span>
              </div>
              <div className="mb-2">
                <p className="text-xs font-medium text-gray-400">INPUT</p>
                <p className="text-sm">{run.input_text}</p>
              </div>
              {run.output_text && (
                <div>
                  <p className="text-xs font-medium text-gray-400">OUTPUT</p>
                  <pre className="mt-1 whitespace-pre-wrap text-sm text-gray-700">
                    {run.output_text}
                  </pre>
                </div>
              )}
              {run.error && (
                <div>
                  <p className="text-xs font-medium text-red-400">ERROR</p>
                  <p className="text-sm text-red-600">{run.error}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
