"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getSupabase } from "@/lib/supabase";
import {
  APPROVAL_STAGE_LABELS,
  PROJECT_STATUS_TO_STAGE,
  STAGES,
  STAGE_LABELS,
  decideApproval,
} from "@/lib/nexora";

type Approval = {
  id: string;
  stage: string;
  status: "pending" | "approved" | "rejected";
  feedback: string | null;
  created_at: string;
};

type Screen = {
  id: string;
  name: string;
  kind: string;
  spec: { visual_prompt?: string } | null;
  status: string;
};

type Run = {
  id: string;
  agent: string;
  status: string;
  error: string | null;
  started_at: string;
};

const AGENT_LABELS: Record<string, string> = {
  nexora_core: "NEXORA CORE",
  ux_architect: "UX ARCHITECT",
  art_director: "ART DIRECTOR",
  ui_designer: "UI DESIGNER",
  design_system: "DESIGN SYSTEM",
  frontend_engineer: "FRONTEND ENGINEER",
  qa_specialist: "QA SPECIALIST",
  creative_lab: "CREATIVE LAB",
  delivery_manager: "DELIVERY MANAGER",
};

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [status, setStatus] = useState<string>("draft");
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [screens, setScreens] = useState<Screen[]>([]);
  const [runs, setRuns] = useState<Run[]>([]);
  const [feedback, setFeedback] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const supabase = getSupabase();
    const [{ data: project }, { data: appr }, { data: scr }, { data: rn }] = await Promise.all([
      supabase.from("projects").select("status").eq("id", projectId).single(),
      supabase.from("approvals").select("*").eq("project_id", projectId).order("created_at", { ascending: false }),
      supabase.from("screens").select("id, name, kind, spec, status").eq("project_id", projectId).order("order_index"),
      supabase.from("workflow_runs").select("id, agent, status, error, started_at").eq("project_id", projectId).order("started_at", { ascending: false }).limit(20),
    ]);
    if (project) setStatus(project.status);
    setApprovals((appr as Approval[]) ?? []);
    setScreens((scr as Screen[]) ?? []);
    setRuns((rn as Run[]) ?? []);
  }, [projectId]);

  useEffect(() => {
    refresh().catch((e) => setError(String((e as Error).message ?? e)));
    const supabase = getSupabase();
    const channel = supabase
      .channel(`project-${projectId}`)
      .on("postgres_changes", { event: "*", schema: "public", table: "approvals", filter: `project_id=eq.${projectId}` }, () => refresh())
      .on("postgres_changes", { event: "*", schema: "public", table: "workflow_runs", filter: `project_id=eq.${projectId}` }, () => refresh())
      .subscribe();
    return () => {
      supabase.removeChannel(channel);
    };
  }, [projectId, refresh]);

  async function decide(approval: Approval, decision: "approved" | "rejected") {
    setBusy(approval.id);
    setError(null);
    try {
      await decideApproval({
        approvalId: approval.id,
        decision,
        feedback: feedback[approval.id] || undefined,
      });
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  const currentStage = PROJECT_STATUS_TO_STAGE[status] ?? "draft";

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Suivi de conception</h1>
        <p className="text-sm text-nexora-muted">Statut : {status}</p>
      </div>
      {error && <p className="card text-sm text-red-400">{error}</p>}

      <section className="card">
        <h2 className="mb-4 text-lg font-semibold">Pipeline</h2>
        <ol className="space-y-2">
          {STAGES.map((s) => {
            const reached = STAGES.findIndex((x) => x.key === currentStage);
            const idx = STAGES.findIndex((x) => x.key === s.key);
            const done = currentStage === "done" || (reached >= 0 && idx < reached);
            const active = s.key === currentStage;
            return (
              <li key={s.key} className="flex items-center gap-3 text-sm">
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-full border text-xs ${
                    done
                      ? "border-nexora-accent text-nexora-accent"
                      : active
                        ? "border-nexora-primary text-nexora-primary"
                        : "border-nexora-border text-nexora-muted"
                  }`}
                >
                  {done ? "✓" : idx + 1}
                </span>
                <span className={active ? "font-semibold text-nexora-text" : done ? "text-nexora-text" : "text-nexora-muted"}>
                  {s.label}
                  <span className="ml-2 text-xs text-nexora-muted">{AGENT_LABELS[s.agent]}</span>
                </span>
              </li>
            );
          })}
        </ol>
      </section>

      <section>
        <h2 className="mb-4 text-lg font-semibold">Validations en attente de votre décision</h2>
        {approvals.filter((a) => a.status === "pending").length === 0 ? (
          <p className="text-sm text-nexora-muted">Aucune validation en attente.</p>
        ) : (
          <div className="space-y-4">
            {approvals
              .filter((a) => a.status === "pending")
              .map((a) => (
                <div key={a.id} className="card border-nexora-primary">
                  <h3 className="mb-2 font-semibold">{APPROVAL_STAGE_LABELS[a.stage] ?? a.stage}</h3>
                  <label className="label">Remarques (obligatoires en cas de refus)</label>
                  <textarea
                    className="input mb-3 min-h-[80px]"
                    value={feedback[a.id] ?? ""}
                    onChange={(e) => setFeedback((f) => ({ ...f, [a.id]: e.target.value }))}
                  />
                  <div className="flex gap-3">
                    <button className="btn-primary" disabled={busy === a.id} onClick={() => decide(a, "approved")}>
                      {busy === a.id ? "…" : "Approuver"}
                    </button>
                    <button
                      className="btn-ghost"
                      disabled={busy === a.id || !(feedback[a.id] ?? "").trim()}
                      onClick={() => decide(a, "rejected")}
                    >
                      Demander une correction
                    </button>
                  </div>
                </div>
              ))}
          </div>
        )}
      </section>

      {screens.length > 0 && (
        <section>
          <h2 className="mb-4 text-lg font-semibold">Écrans produits</h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {screens.map((s) => (
              <div key={s.id} className="card">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="font-medium">{s.name}</h3>
                  <span className="rounded-full border border-nexora-border px-2 py-0.5 text-xs text-nexora-muted">
                    {s.kind}
                  </span>
                </div>
                {s.spec?.visual_prompt && (
                  <p className="line-clamp-4 text-xs text-nexora-muted">{s.spec.visual_prompt}</p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="card">
        <h2 className="mb-4 text-lg font-semibold">Journal des agents</h2>
        {runs.length === 0 ? (
          <p className="text-sm text-nexora-muted">Aucune exécution enregistrée.</p>
        ) : (
          <ul className="space-y-1 text-sm">
            {runs.map((r) => (
              <li key={r.id} className="flex items-center justify-between border-b border-nexora-border py-2 last:border-0">
                <span>{AGENT_LABELS[r.agent] ?? r.agent}</span>
                <span className="flex items-center gap-3 text-xs">
                  {r.error && <span className="text-red-400">{r.error}</span>}
                  <span className={r.status === "completed" ? "text-nexora-accent" : "text-nexora-muted"}>
                    {r.status}
                  </span>
                  <span className="text-nexora-muted">{new Date(r.started_at).toLocaleString("fr-FR")}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
