-- ============================================================
-- NEXORA AI DESIGN STUDIO - Schéma Supabase
-- Exécution : Dashboard Supabase > SQL Editor > New query > coller > Run
-- ============================================================

create extension if not exists "pgcrypto";

-- ------------------------------------------------------------
-- users (profil public lié à auth.users)
-- ------------------------------------------------------------
create table if not exists public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  display_name text,
  avatar_url text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- projects
-- ------------------------------------------------------------
create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  name text not null,
  type text not null check (type in ('mobile','web','saas','desktop')),
  status text not null default 'draft'
    check (status in ('draft','ux','art_direction','wireframes','hi_fi','design_system','development','qa','delivery','done','blocked')),
  current_stage text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- project_briefs
-- ------------------------------------------------------------
create table if not exists public.project_briefs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  content text not null,
  audience text,
  platforms text[],
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- project_references
-- ------------------------------------------------------------
create table if not exists public.project_references (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  kind text not null default 'image' check (kind in ('image','url','note')),
  url text,
  storage_path text,
  note text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- design_directions (ART DIRECTOR)
-- ------------------------------------------------------------
create table if not exists public.design_directions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  version int not null default 1,
  mood text,
  palette jsonb,
  typography jsonb,
  art_direction text,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- ux_architectures (UX ARCHITECT)
-- ------------------------------------------------------------
create table if not exists public.ux_architectures (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  version int not null default 1,
  personas jsonb,
  user_journeys jsonb,
  sitemap jsonb,
  page_specifications jsonb,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- design_systems (DESIGN SYSTEM EXPERT)
-- ------------------------------------------------------------
create table if not exists public.design_systems (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  version int not null default 1,
  tokens jsonb,
  components jsonb,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- screens (UI DESIGNER : wireframes et maquettes HD)
-- ------------------------------------------------------------
create table if not exists public.screens (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  name text not null,
  kind text not null default 'wireframe' check (kind in ('wireframe','hi_fi','component_sheet')),
  fidelity text check (fidelity in ('low','medium','high')),
  spec jsonb,
  asset_url text,
  order_index int not null default 0,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  version int not null default 1,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- assets
-- ------------------------------------------------------------
create table if not exists public.assets (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  kind text not null default 'image' check (kind in ('image','icon','font','export','other')),
  name text not null,
  storage_bucket text,
  storage_path text,
  url text,
  metadata jsonb,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- code_versions (FRONTEND ENGINEER)
-- ------------------------------------------------------------
create table if not exists public.code_versions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  version int not null default 1,
  repo_url text,
  branch text,
  commit_sha text,
  changelog text,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- approvals (validation humaine, cœur du mode semi-autonome)
-- ------------------------------------------------------------
create table if not exists public.approvals (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  stage text not null check (stage in ('ux','art_direction','wireframes','hi_fi','final')),
  artifact_table text not null,
  artifact_id uuid,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  feedback text,
  decided_at timestamptz,
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- workflow_runs (journal d'exécution des 8 workflows)
-- ------------------------------------------------------------
create table if not exists public.workflow_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  agent text not null check (agent in ('nexora_core','ux_architect','art_director','ui_designer','design_system','frontend_engineer','qa_specialist','creative_lab','delivery_manager')),
  status text not null default 'running' check (status in ('running','waiting_approval','completed','failed','correcting')),
  input jsonb,
  output jsonb,
  error text,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);

-- ------------------------------------------------------------
-- messages (fil de discussion par projet)
-- ------------------------------------------------------------
create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  author text not null check (author in ('user','agent')),
  agent text,
  content text not null,
  created_at timestamptz not null default now()
);

-- ============================================================
-- Index
-- ============================================================
create index if not exists idx_projects_user on public.projects(user_id);
create index if not exists idx_briefs_project on public.project_briefs(project_id);
create index if not exists idx_refs_project on public.project_references(project_id);
create index if not exists idx_directions_project on public.design_directions(project_id);
create index if not exists idx_ux_project on public.ux_architectures(project_id);
create index if not exists idx_ds_project on public.design_systems(project_id);
create index if not exists idx_screens_project on public.screens(project_id);
create index if not exists idx_assets_project on public.assets(project_id);
create index if not exists idx_code_project on public.code_versions(project_id);
create index if not exists idx_approvals_project on public.approvals(project_id, status);
create index if not exists idx_runs_project on public.workflow_runs(project_id, started_at desc);
create index if not exists idx_messages_project on public.messages(project_id, created_at);

-- ============================================================
-- RLS : chaque utilisateur n'accède qu'à ses propres données
-- ============================================================
alter table public.users enable row level security;
alter table public.projects enable row level security;
alter table public.project_briefs enable row level security;
alter table public.project_references enable row level security;
alter table public.design_directions enable row level security;
alter table public.ux_architectures enable row level security;
alter table public.design_systems enable row level security;
alter table public.screens enable row level security;
alter table public.assets enable row level security;
alter table public.code_versions enable row level security;
alter table public.approvals enable row level security;
alter table public.workflow_runs enable row level security;
alter table public.messages enable row level security;

-- users : chacun voit et édite son propre profil
create policy "users own profile" on public.users
  for all using (auth.uid() = id) with check (auth.uid() = id);

-- projets
create policy "projects select own" on public.projects
  for select using (auth.uid() = user_id);
create policy "projects insert own" on public.projects
  for insert with check (auth.uid() = user_id);
create policy "projects update own" on public.projects
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "projects delete own" on public.projects
  for delete using (auth.uid() = user_id);

-- tables enfants : accès si l'utilisateur possède le projet parent
-- (service_role de n8n contourne la RLS par design)
do $$
declare
  t text;
  parent table_name;
begin
  foreach t in array array[
    'project_briefs','project_references','design_directions','ux_architectures',
    'design_systems','screens','assets','code_versions','approvals','workflow_runs','messages'
  ] loop
    execute format('create policy "%1$s own project" on public.%1$I for all
      using (exists (select 1 from public.projects p where p.id = %1$s.project_id and p.user_id = auth.uid()))
      with check (exists (select 1 from public.projects p where p.id = %1$s.project_id and p.user_id = auth.uid()));', t);
  end loop;
end $$;

-- ============================================================
-- Trigger : profil créé automatiquement à l'inscription
-- ============================================================
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.users (id, email, display_name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data->>'full_name', split_part(new.email, '@', 1)))
  on conflict (id) do nothing;
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Trigger : updated_at sur projects
create or replace function public.touch_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end $$;

drop trigger if exists projects_touch on public.projects;
create trigger projects_touch
  before update on public.projects
  for each row execute function public.touch_updated_at();

-- ============================================================
-- Storage : buckets 'references' (briefs visuels) et 'assets' (livrables)
-- ============================================================
insert into storage.buckets (id, name, public)
values ('references', 'references', false), ('assets', 'assets', false)
on conflict (id) do nothing;

create policy "storage references own" on storage.objects
  for all using (
    bucket_id in ('references','assets')
    and exists (select 1 from public.projects p where p.user_id = auth.uid()
                and ((bucket_id = 'references' and storage.objects.name like 'references/' || p.id || '/%')
                  or (bucket_id = 'assets' and storage.objects.name like 'assets/' || p.id || '/%')))
  ) with check (
    bucket_id in ('references','assets')
    and exists (select 1 from public.projects p where p.user_id = auth.uid()
                and ((bucket_id = 'references' and storage.objects.name like 'references/' || p.id || '/%')
                  or (bucket_id = 'assets' and storage.objects.name like 'assets/' || p.id || '/%')))
  );

-- ============================================================
-- Rappel : n8n utilise SUPABASE_SERVICE_ROLE_KEY, qui contourne
-- la RLS (écriture des résultats d'agents). Le studio (navigateur)
-- utilise la clé anon : un utilisateur ne voit que ses projets.
-- ============================================================
