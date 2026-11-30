"use client";

import { useEffect, useState } from "react";

type Check = { label: string; env: string; value?: string };

export default function ConfigurationPage() {
  const [checks, setChecks] = useState<Check[]>([]);
  const [webhookOk, setWebhookOk] = useState<boolean | null>(null);

  useEffect(() => {
    setChecks([
      { label: "URL Supabase", env: "NEXT_PUBLIC_SUPABASE_URL", value: process.env.NEXT_PUBLIC_SUPABASE_URL },
      {
        label: "Clé publique Supabase (anon)",
        env: "NEXT_PUBLIC_SUPABASE_ANON_KEY",
        value: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY,
      },
      {
        label: "Webhook NEXORA CORE",
        env: "NEXT_PUBLIC_NEXORA_WEBHOOK_URL",
        value: process.env.NEXT_PUBLIC_NEXORA_WEBHOOK_URL,
      },
      {
        label: "Webhook de validation",
        env: "NEXT_PUBLIC_NEXORA_APPROVAL_URL",
        value: process.env.NEXT_PUBLIC_NEXORA_APPROVAL_URL,
      },
    ]);
  }, []);

  async function testWebhook() {
    setWebhookOk(null);
    const url = process.env.NEXT_PUBLIC_NEXORA_WEBHOOK_URL;
    if (!url) {
      setWebhookOk(false);
      return;
    }
    try {
      await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ projectId: "00000000-0000-0000-0000-000000000000", brief: "test", action: "ping" }),
      });
      setWebhookOk(true);
    } catch {
      setWebhookOk(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Configuration</h1>
        <p className="text-sm text-nexora-muted">
          État des intégrations du studio. Les clés secrètes (Gemini, service_role) restent dans le .env de n8n — jamais ici.
        </p>
      </div>

      <section className="card">
        <h2 className="mb-4 text-lg font-semibold">Variables d&apos;environnement</h2>
        <ul className="space-y-3 text-sm">
          {checks.map((c) => (
            <li key={c.env} className="flex items-center justify-between border-b border-nexora-border pb-3 last:border-0 last:pb-0">
              <span>
                {c.label}
                <span className="ml-2 font-mono text-xs text-nexora-muted">{c.env}</span>
              </span>
              <span className={c.value ? "text-nexora-accent" : "text-red-400"}>{c.value ? "configuré" : "manquant"}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="card">
        <h2 className="mb-2 text-lg font-semibold">Connexion à n8n</h2>
        <p className="mb-4 text-sm text-nexora-muted">
          Test d&apos;appel vers NEXORA CORE. Le workflow doit être actif dans n8n (bouton « Active »).
        </p>
        <button className="btn-primary" onClick={testWebhook}>
          Tester le webhook
        </button>
        {webhookOk !== null && (
          <p className={`mt-3 text-sm ${webhookOk ? "text-nexora-accent" : "text-red-400"}`}>
            {webhookOk
              ? "n8n a répondu."
              : "Échec : vérifiez que n8n tourne (docker compose ps) et que le workflow CORE est actif."}
          </p>
        )}
      </section>

      <section className="card">
        <h2 className="mb-2 text-lg font-semibold">Espaces de travail</h2>
        <ul className="list-inside list-disc text-sm text-nexora-muted">
          <li><span className="text-nexora-text">Workspace</span> — projets et briefs (page d&apos;accueil)</li>
          <li><span className="text-nexora-text">Creative Studio</span> — suivi du pipeline et validations</li>
          <li><span className="text-nexora-text">Design Lab</span> — écrans produits et prompts visuels</li>
          <li><span className="text-nexora-text">Development</span> — versions de code (via GitHub)</li>
          <li><span className="text-nexora-text">Assets Library</span> — livrables (Supabase Storage)</li>
          <li><span className="text-nexora-text">Configuration</span> — cette page</li>
        </ul>
      </section>
    </div>
  );
}
