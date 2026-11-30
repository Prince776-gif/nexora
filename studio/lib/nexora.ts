"use client";

export type ProjectType = "mobile" | "web" | "saas" | "desktop";

export const STAGES = [
  { key: "ux", label: "Architecture UX", agent: "ux_architect" },
  { key: "art_direction", label: "Direction artistique", agent: "art_director" },
  { key: "wireframes", label: "Wireframes", agent: "ui_designer" },
  { key: "hi_fi", label: "Maquettes HD", agent: "ui_designer" },
  { key: "design_system", label: "Design system", agent: "design_system" },
  { key: "development", label: "Développement", agent: "frontend_engineer" },
  { key: "qa", label: "Tests QA", agent: "qa_specialist" },
  { key: "delivery", label: "Livraison", agent: "delivery_manager" },
] as const;

export type StageKey = (typeof STAGES)[number]["key"];

export const STAGE_LABELS: Record<string, string> = Object.fromEntries(
  STAGES.map((s) => [s.key, s.label])
);

export const PROJECT_STATUS_TO_STAGE: Record<string, StageKey | "done" | "draft"> = {
  draft: "draft",
  ux: "ux",
  art_direction: "art_direction",
  wireframes: "wireframes",
  hi_fi: "hi_fi",
  design_system: "design_system",
  development: "development",
  qa: "qa",
  delivery: "delivery",
  done: "done",
  blocked: "draft",
};

export const APPROVAL_STAGE_LABELS: Record<string, string> = {
  ux: "Architecture UX",
  art_direction: "Direction artistique",
  wireframes: "Wireframes",
  hi_fi: "Maquettes haute fidélité",
  final: "Version finale",
};

export async function sendBrief(payload: {
  projectId: string;
  brief: string;
  action?: string;
}): Promise<unknown> {
  const url = process.env.NEXT_PUBLIC_NEXORA_WEBHOOK_URL;
  if (!url) throw new Error("NEXT_PUBLIC_NEXORA_WEBHOOK_URL manquant dans studio/.env.local");
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "start", ...payload }),
  });
  if (!res.ok) throw new Error(`NEXORA CORE a répondu ${res.status}`);
  return res.json().catch(() => ({}));
}

export async function decideApproval(payload: {
  approvalId: string;
  decision: "approved" | "rejected";
  feedback?: string;
}): Promise<void> {
  const url = process.env.NEXT_PUBLIC_NEXORA_APPROVAL_URL;
  if (!url) throw new Error("NEXT_PUBLIC_NEXORA_APPROVAL_URL manquant dans studio/.env.local");
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`La validation a échoué (${res.status})`);
}
