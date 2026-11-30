"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { getSupabase } from "@/lib/supabase";
import { sendBrief, type ProjectType } from "@/lib/nexora";
import type { Session } from "@supabase/supabase-js";

type Project = {
  id: string;
  name: string;
  type: ProjectType;
  status: string;
  current_stage: string | null;
  updated_at: string;
};

export default function WorkspacePage() {
  const [session, setSession] = useState<Session | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authMode, setAuthMode] = useState<"signin" | "signup">("signin");
  const [authError, setAuthError] = useState<string | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [type, setType] = useState<ProjectType>("mobile");
  const [brief, setBrief] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const supabase = getSupabase();
    const { data } = await supabase
      .from("projects")
      .select("id, name, type, status, current_stage, updated_at")
      .order("updated_at", { ascending: false });
    setProjects((data as Project[]) ?? []);
  }, []);

  useEffect(() => {
    const supabase = getSupabase();
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: sub } = supabase.auth.onAuthStateChange((_e, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (session) refresh().catch((e) => setError(String((e as Error).message ?? e)));
  }, [session, refresh]);

  async function handleAuth() {
    setAuthError(null);
    try {
      const supabase = getSupabase();
      const { error } =
        authMode === "signin"
          ? await supabase.auth.signInWithPassword({ email, password })
          : await supabase.auth.signUp({ email, password });
      if (error) throw error;
      if (authMode === "signup")
        setAuthError("Compte créé. Vérifiez votre boîte mail si une confirmation est demandée.");
    } catch (e) {
      setAuthError((e as Error).message);
    }
  }

  async function createProject() {
    if (!name.trim() || !brief.trim()) {
      setError("Nom du projet et brief obligatoires.");
      return;
    }
    setCreating(true);
    setError(null);
    try {
      const supabase = getSupabase();
      const { data: userData } = await supabase.auth.getUser();
      const { data: project, error: projectError } = await supabase
        .from("projects")
        .insert({ user_id: userData.user!.id, name, type, status: "draft" })
        .select("id")
        .single();
      if (projectError) throw projectError;
      const { error: briefError } = await supabase
        .from("project_briefs")
        .insert({ project_id: project.id, content: brief });
      if (briefError) throw briefError;
      await sendBrief({ projectId: project.id, brief });
      setName("");
      setBrief("");
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setCreating(false);
    }
  }

  if (!session) {
    return (
      <div className="mx-auto max-w-sm">
        <div className="card">
          <h1 className="mb-4 text-xl font-semibold">Connexion à NEXORA</h1>
          <label className="label">Email</label>
          <input className="input mb-3" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <label className="label">Mot de passe</label>
          <input className="input mb-4" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button className="btn-primary w-full" onClick={handleAuth}>
            {authMode === "signin" ? "Se connecter" : "Créer un compte"}
          </button>
          <button
            className="mt-3 w-full text-center text-xs text-nexora-muted hover:text-nexora-text"
            onClick={() => setAuthMode(authMode === "signin" ? "signup" : "signin")}
          >
            {authMode === "signin" ? "Pas encore de compte ? S'inscrire" : "Déjà un compte ? Se connecter"}
          </button>
          {authError && <p className="mt-3 text-xs text-red-400">{authError}</p>}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <section className="card">
        <h1 className="mb-1 text-xl font-semibold">Nouveau projet</h1>
        <p className="mb-4 text-sm text-nexora-muted">
          Décrivez votre idée. NEXORA CORE l&apos;analyse et lance la chaîne de conception (validations humaines à chaque étape clé).
        </p>
        <label className="label">Nom du projet</label>
        <input
          className="input mb-3"
          placeholder="Ex. Application de cours en ligne"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <label className="label">Type de produit</label>
        <select className="input mb-3" value={type} onChange={(e) => setType(e.target.value as ProjectType)}>
          <option value="mobile">Application mobile (Android / iOS)</option>
          <option value="web">Site web</option>
          <option value="saas">Plateforme SaaS</option>
          <option value="desktop">Application desktop</option>
        </select>
        <label className="label">Brief</label>
        <textarea
          className="input mb-3 min-h-[120px]"
          placeholder="Objectif, audience, fonctionnalités principales, ambiance souhaitée…"
          value={brief}
          onChange={(e) => setBrief(e.target.value)}
        />
        <button className="btn-primary" onClick={createProject} disabled={creating}>
          {creating ? "NEXORA analyse…" : "Lancer la conception"}
        </button>
        {error && <p className="mt-3 text-sm text-red-400">{error}</p>}
      </section>

      <section>
        <h2 className="mb-4 text-lg font-semibold">Mes projets</h2>
        {projects.length === 0 ? (
          <p className="text-sm text-nexora-muted">Aucun projet pour l&apos;instant.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <Link key={p.id} href={`/projects/${p.id}`} className="card transition hover:border-nexora-primary">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="font-semibold">{p.name}</h3>
                  <span className="rounded-full border border-nexora-border px-2 py-0.5 text-xs text-nexora-muted">
                    {p.type}
                  </span>
                </div>
                <p className="text-xs text-nexora-muted">
                  Étape : {p.current_stage ?? p.status} · MAJ {new Date(p.updated_at).toLocaleDateString("fr-FR")}
                </p>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
