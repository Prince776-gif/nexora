# Phase 4 — Supabase

## 1. Créer le projet

1. https://supabase.com → **Start your project** (gratuit) → créer une organisation.
2. **New project** : nom `nexora`, mot de passe base de données (à conserver), région Europe (Paris/Francfort).

## 2. Créer les tables

1. Menu **SQL Editor** → **New query**.
2. Coller tout le contenu de `supabase/schema.sql` → **Run**.
3. Vérifier dans **Table Editor** : 13 tables présentes (users, projects, project_briefs, project_references, design_directions, ux_architectures, design_systems, screens, assets, code_versions, approvals, workflow_runs, messages) et 2 buckets storage (`references`, `assets` dans **Storage**).

## 3. Authentification

**Authentication → Providers → Email** : activé par défaut. En local, désactiver « Confirm email » le temps des tests (Authentication → Sign In / Providers → Email → décocher Confirm email) pour créer le compte sans passer par la messagerie.

## 4. Récupérer les clés

**Project Settings → API** :
- `Project URL` → `SUPABASE_URL` et `NEXT_PUBLIC_SUPABASE_URL`
- `anon public` → `NEXT_PUBLIC_SUPABASE_ANON_KEY` (studio, côté navigateur)
- `service_role` → `SUPABASE_SERVICE_ROLE_KEY` (n8n uniquement, **jamais** dans le studio ou un fichier public)

## 5. RLS — comment ça marche

- Le **studio** (navigateur) utilise la clé `anon` : la RLS limite chaque utilisateur à **ses** projets (policies sur `user_id = auth.uid()`).
- **n8n** utilise la clé `service_role`, qui contourne la RLS : c'est nécessaire pour que les agents écrivent les résultats des workflows. Cette clé ne quitte jamais le `.env` de n8n.

## 6. Connecter n8n

Aucune extension nécessaire : les workflows utilisent la REST API Supabase via des nœuds HTTP Request, avec les en-têtes `apikey` et `Authorization: Bearer` alimentés par `$env.SUPABASE_SERVICE_ROLE_KEY`. Vérification : exécuter le workflow UX ARCHITECT avec un projectId de test → une ligne apparaît dans `workflow_runs`.

## Dépannage

| Erreur | Solution |
|---|---|
| `new row violates row-level security` | Vous utilisez la clé anon en dehors d'une session authentifiée ; côté n8n, utiliser `service_role` |
| Tables absentes après Run | Vérifier le schéma cible (`public`) et relancer la requête complète |
| 401 sur REST API | URL ou clé erronée ; recopier depuis Project Settings → API |
