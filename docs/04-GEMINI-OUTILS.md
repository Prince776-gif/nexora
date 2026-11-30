# Phases 5-6 — API Gemini, Figma, GitHub

## Phase 5 : API Gemini

1. Créer un compte : **https://aistudio.google.com/** (compte Google).
2. **Get API key** → **Create API key** → copier la clé (format `AIza…`).
3. Dans `~/nexora/.env` (Ubuntu) : `GEMINI_API_KEY=AIza…` puis `docker compose up -d` (recrée le conteneur avec la variable).

### Premier appel de test (Ubuntu, sans n8n)

```bash
source .env && curl -s "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent" \
  -H "Content-Type: application/json" \
  -H "X-goog-api-key: $GEMINI_API_KEY" \
  -d '{"contents":[{"parts":[{"text":"Réponds en JSON : {\"ok\": true}"}]}],"generationConfig":{"responseMimeType":"application/json"}}'
```

Réponse attendue : JSON avec `candidates[0].content.parts[0].text`.

### Dans n8n

Les workflows appellent Gemini via des nœuds HTTP Request avec l'en-tête `X-goog-api-key: {{ $env.GEMINI_API_KEY }}` et `responseMimeType: application/json` pour obtenir du JSON exploitable. Gestion des erreurs : chaque workflow journalise l'échec dans `workflow_runs.status = 'failed'` avec `error` ; en cas de quota (HTTP 429), relancer après quelques minutes — le modèle `gemini-2.0-flash` a un quota gratuit généreux.

### Règle de sécurité

La clé Gemini ne doit **jamais** apparaître : dans le code du studio, dans un fichier commité, dans un frontend, ou dans une URL. Elle vit uniquement dans `.env` (n8n).

## Phase 6 : Outils externes

### GitHub

1. Créer un **token Fine-grained** : https://github.com/settings/personal-access-tokens → scope **Repositories: Contents (Read & write)** sur le dépôt du code généré.
2. `GITHUB_TOKEN=github_pat_…` dans le `.env` de n8n.
3. Le FRONTEND ENGINEER produit les fichiers ; le push GitHub (API Contents) se branche sur le nœud « Log Run » du workflow quand vous êtes prêt (Phase 6 de mise en service). Vérifier d'abord les capacités réelles : l'API GitHub crée/modifie des fichiers et branches, mais ne pousse pas un projet complet en un appel — le workflow itère fichier par fichier.

### Figma — capacités réelles de l'API

- L'API Figma (**https://www.figma.com/developers/api**, token dans Account Settings → Personal access tokens, `FIGMA_TOKEN`) sait **lire** les fichiers (nœuds, styles, composants) et exporter des images.
- Elle ne sait **pas** créer des designs complets de façon générale : l'écriture se limite au plugin API (dans Figma) et à des opérations limitées (variables, dev mode).
- Conséquence architecturale : les maquettes de NEXORA sont stockées comme **spécifications JSON + images générées** (tables `screens`/`assets`), et le plugin Figma (développé plus tard, Phase avancée) lit ces spécifications pour reconstruire les frames éditables dans Figma. Ne pas compter sur une écriture directe par API.

### Génération visuelle

Les `visual_prompt` produits par l'UI DESIGNER sont envoyés à un service de génération d'images au choix (selon les modèles disponibles dans votre compte Gemini — image generation via l'API, ou tout autre service gratuit/peu coûteux). Le workflow reste modulaire : seul le nœud HTTP de génération change.

### Dépannage

| Erreur | Solution |
|---|---|
| 400 sur Gemini | Vérifier le nom du modèle et le format du body |
| 403 GitHub | Token expiré ou scope Contents manquant |
| 403 Figma | Token invalide ou fichier non accessible au token |
