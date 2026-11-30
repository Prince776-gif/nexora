# Phases 7-9 — Agents, Studio, tests et mise en service

## Phase 7 : Importer les agents dans n8n

Les 8 workflows sont dans `n8n/workflows/` (le workflow CORE contient aussi le routeur des validations, CREATIVE LAB est le 9e workflow complémentaire) :

1. n8n → **Workflows** → **⋯** (menu) → **Import from file** → importer chaque JSON.
2. Après import, **activer chaque workflow** (toggle « Active » en haut à droite) : les webhooks `/webhook/nexora*` s'enregistrent.
3. Chaque agent lit son instructions système depuis les nœuds « Build Request » (prompts embarqués, sources dans `n8n/prompts/`). Pour modifier un agent : éditer le `.md`, relancer `python3 n8n/generate_workflows.py`, réimporter.

### Définition de chaque agent

| Workflow | Rôle | Entrée | Sortie | Validation humaine |
|---|---|---|---|---|
| CORE | analyse, plan, délégation | brief | plan JSON | — |
| UX ARCHITECT | personas, parcours, sitemap, specs | brief + plan | `ux_architectures` | ✅ ux |
| ART DIRECTOR | 2 concepts visuels | UX validée | `design_directions` | ✅ art_direction |
| UI DESIGNER | wireframes puis maquettes HD | UX + DA validées | `screens` | ✅ wireframes, hi_fi |
| DESIGN SYSTEM | tokens + composants | maquettes HD validées | `design_systems` | — |
| FRONTEND ENGINEER | code Next.js/React/TS/Tailwind | design system | `code_versions` | — |
| QA SPECIALIST | tests, Playwright, verdict | code | `workflow_runs` | — |
| CREATIVE LAB | exploration (à la demande) | contexte | `workflow_runs` | — |
| DELIVERY MANAGER | résumé + checklist finale | dossier complet | `workflow_runs` + approval | ✅ final |

### Modèle IA

Par défaut : `gemini-2.0-flash` (gratuit, JSON mode). Architecture modulaire : changer le modèle = modifier l'URL dans le nœud « Gemini » d'un workflow, sans toucher au reste.

## Phase 8 : NEXORA STUDIO

```bash
cd studio
cp .env.example .env.local   # compléter Supabase + webhooks
npm install
npm run dev                  # http://localhost:3000
```

Pages : **/** (connexion + création de projet + brief), **/projects/[id]** (pipeline, validations, écrans, journal des agents — temps réel via Supabase Realtime), **/configuration** (état des intégrations, test du webhook n8n).

Parcours complet : créer un compte → créer un projet avec brief → NEXORA CORE analyse → UX ARCHITECT propose → vous validez/refusez avec remarques (boutons sur la page projet) → la chaîne se poursuit jusqu'à la validation finale.

## Phase 9 : Tests et mise en service

1. **Chaque workflow isolément** : n8n → ouvrir le workflow → bouton « Test workflow » (écoute le webhook) → envoyer la requête curl donnée dans la doc du workflow (ou via le bouton « Tester le webhook » de la page Configuration).
2. **Chaîne complète** : projet test → 5 validations humaines → statut `done`.
3. **Persistance** : `docker compose down && up -d` → projets et historique intacts (Supabase + volume n8n).
4. **Playwright** :
   ```bash
   npx playwright install chromium
   npm run dev   # dans un terminal
   npm run test:e2e
   ```
5. **Corrections** : en cas d'échec d'un workflow, consulter `workflow_runs.error` et l'onglet **Executions** de n8n.
6. **Documentation** : ce dépôt + notes d'exécution dans `docs/`.
7. **Version stable** : tag git `v0.1.0` après une chaîne complète réussie.

## Dépannage général

| Symptôme | Vérification |
|---|---|
| Webhook 404 dans n8n | Workflow non activé (toggle Active) |
| Studio ne voit pas les projets | `.env.local` + RLS : vérifier que vous êtes connecté |
| Workflow `failed` | `workflow_runs.error` + logs n8n (`docker compose logs -f n8n`) |
| Validation sans effet | Le webhook `nexora/approval` doit être actif ; voir Executions n8n |
