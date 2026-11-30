# NEXORA AI DESIGN STUDIO

Studio de design numérique intelligent : transforme une idée en maquettes professionnelles, en design systems et en interfaces web/mobiles fonctionnelles.

Architecture : **n8n (orchestration multi-agents)** + **API Gemini** + **Supabase** + **Next.js/Tailwind** + **GitHub** + **Playwright**.

## Structure du dépôt

```
nexora/
├── docker-compose.yml        # n8n en local (WSL 2 + Docker Desktop)
├── .env.example              # variables à copier en .env (jamais commitées)
├── supabase/schema.sql       # 13 tables + RLS, à exécuter dans Supabase
├── n8n/
│   ├── workflows/            # 8 workflows exportables (import direct dans n8n)
│   ├── prompts/              # instructions système des 8 agents
│   └── generate_workflows.py # régénère les JSON depuis la source unique
├── studio/                   # interface NEXORA STUDIO (Next.js 14 + Tailwind)
└── docs/
    ├── 01-WINDOWS-WSL.md     # Phase 1 : Windows 11 + WSL 2 + Ubuntu
    ├── 02-DOCKER-N8N.md      # Phase 2-3 : Docker Desktop + n8n
    ├── 03-SUPABASE.md        # Phase 4 : projet, tables, auth, storage, RLS
    ├── 04-GEMINI-OUTILS.md   # Phase 5-6 : Gemini, Figma, GitHub
    └── 05-AGENTS-TESTS.md    # Phase 7-9 : agents, studio, tests, mise en service
```

## Démarrage rapide

1. Suivre `docs/01-WINDOWS-WSL.md` puis `docs/02-DOCKER-N8N.md` (WSL 2 → Docker → n8n).
2. Créer le projet Supabase et exécuter `supabase/schema.sql` (`docs/03-SUPABASE.md`).
3. Copier `.env.example` en `.env`, remplir les clés (Supabase, Gemini).
4. `docker compose up -d` puis importer les 8 JSON de `n8n/workflows/` dans n8n.
5. Configurer le studio : `cd studio && npm install && npm run dev` (`docs/05-AGENTS-TESTS.md`).

## Fonctionnement

Flux semi-autonome avec **5 validations humaines obligatoires** : architecture UX, direction artistique, wireframes, maquettes haute fidélité, version finale.

```
Brief → NEXORA CORE (analyse + plan)
      → UX ARCHITECT      → validation humaine
      → ART DIRECTOR      → validation humaine
      → UI DESIGNER       → wireframes → validation → maquettes HD → validation
      → DESIGN SYSTEM     → tokens + composants
      → FRONTEND ENGINEER → code React/Next.js/Tailwind (GitHub)
      → QA SPECIALIST     → tests + corrections
      → DELIVERY MANAGER  → livrables + archive
```

Chaque étape est journalisée dans `workflow_runs`, chaque décision dans `approvals`. Un refus renvoie l'étape en correction avec les remarques de l'utilisateur ; aucune étape n'est considérée validée sans confirmation explicite.

## Sécurité

- Les clés API vivent uniquement dans le `.env` de n8n (variables d'environnement) — jamais dans le frontend ni dans un fichier commité.
- Toutes les tables sont protégées par RLS : un utilisateur n'accède qu'à ses projets (`docs/03-SUPABASE.md`).
- Le studio utilise la clé publique Supabase (`NEXT_PUBLIC_SUPABASE_ANON_KEY`) côté client ; la `SERVICE_ROLE_KEY` ne quitte jamais n8n.
