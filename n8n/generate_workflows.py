#!/usr/bin/env python3
"""Génère les 8 workflows n8n de NEXORA (JSON exportables) depuis ce fichier
et les prompts du dossier prompts/. Usage : python3 generate_workflows.py"""

import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "workflows")
PROMPTS = os.path.join(HERE, "prompts")
os.makedirs(OUT, exist_ok=True)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
SUPA_HEADERS = [
    {"name": "apikey", "value": "={{ $env.SUPABASE_SERVICE_ROLE_KEY }}"},
    {"name": "Authorization", "value": "=Bearer {{ $env.SUPABASE_SERVICE_ROLE_KEY }}"},
]
N8N_BASE = "http://localhost:5678"


def nid():
    return str(uuid.uuid4())


PROMPT_ALIASES = {"design-system": "design-system-expert"}


def load_prompt(slug):
    path = os.path.join(PROMPTS, PROMPT_ALIASES.get(slug, slug) + ".md")
    with open(path, encoding="utf-8") as f:
        return f.read()


def node(name, ntype, tv, pos, params, webhook=False):
    n = {"id": nid(), "name": name, "type": ntype, "typeVersion": tv,
         "position": pos, "parameters": params}
    if webhook:
        n["webhookId"] = nid()
    return n


def http_node(name, pos, method, url, body=None, extra_headers=None, prefer_rep=False):
    headers = list(SUPA_HEADERS)
    if prefer_rep:
        headers.append({"name": "Prefer", "value": "return=minimal"})
    if extra_headers:
        headers.extend(extra_headers)
    params = {"method": method, "url": url, "sendHeaders": True,
              "headerParameters": {"parameters": headers}, "options": {}}
    if body is not None:
        params["sendBody"] = True
        params["specifyBody"] = "json"
        params["jsonBody"] = body
    return node(name, "n8n-nodes-base.httpRequest", 4.2, pos, params)


def code_node(name, pos, js):
    return node(name, "n8n-nodes-base.code", 2, pos, {"jsCode": js})


def set_node(name, pos, fields):
    assigns = [{"id": nid(), "name": k, "value": v, "type": "string"} for k, v in fields]
    return node(name, "n8n-nodes-base.set", 3.4, pos,
                {"assignments": {"assignments": assigns}, "options": {}})


def webhook_node(name, pos, path):
    return node(name, "n8n-nodes-base.webhook", 2, pos,
                {"httpMethod": "POST", "path": path,
                 "responseMode": "responseNode", "options": {}}, webhook=True)


def if_node(name, pos, left):
    return node(name, "n8n-nodes-base.if", 2.2, pos, {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "",
                        "typeValidation": "loose", "version": 2},
            "conditions": [{"id": nid(), "leftValue": left, "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true",
                                         "singleValue": True}}],
            "combinator": "and",
        },
        "options": {},
    })


def respond_node(name, pos):
    return node(name, "n8n-nodes-base.respondToWebhook", 1.1, pos,
                {"respondWith": "json",
                 "responseBody": "={{ JSON.stringify($json) }}", "options": {}})


def gemini_node(name, pos):
    return http_node(name, pos, "POST", GEMINI_URL,
                     body="={{ JSON.stringify($json.geminiBody) }}",
                     extra_headers=[{"name": "X-goog-api-key",
                                     "value": "={{ $env.GEMINI_API_KEY }}"}])


def seq(wf, names):
    for a, b in zip(names, names[1:]):
        wf["connections"].setdefault(a, {"main": [[]]})["main"][0].append(
            {"node": b, "type": "main", "index": 0})


def branch(wf, src, true_dst, false_dst):
    wf["connections"].setdefault(src, {"main": [[], []]})["main"][0].append(
        {"node": true_dst, "type": "main", "index": 0})
    wf["connections"].setdefault(src, {"main": [[], []]})["main"][1].append(
        {"node": false_dst, "type": "main", "index": 0})


PARSE_HEAD = """const resp = $input.first().json;
const parts = resp && resp.candidates && resp.candidates[0] && resp.candidates[0].content && resp.candidates[0].content.parts ? resp.candidates[0].content.parts : [];
const text = parts.map(p => p.text || "").join("") || "{}";
let parsed;
try { parsed = JSON.parse(text); } catch (e) { parsed = { raw: text.slice(0, 20000), parse_error: String(e) }; }
const input = $('Input').first().json;
const projectId = input.projectId;
"""

PARSE_TAIL = """return [{ json: { projectId, resultRows, runRow, approvalRow, dispatchBody, hasApproval, summary } }];"""


def build_request_code(slug):
    prompt = json.dumps(load_prompt(slug), ensure_ascii=False)
    return (
        "const input = $input.first().json;\n"
        f"const PROMPT = {prompt};\n"
        "const context = {\n"
        "  projectId: input.projectId,\n"
        "  task: input.task || null,\n"
        "  feedback: input.feedback || null,\n"
        "  corrective: !!input.corrective,\n"
        "  platform: input.platform || null,\n"
        "  phase: input.phase || null,\n"
        "  brief: input.brief || null\n"
        "};\n"
        "const prompt = PROMPT + '\\n\\n## CONTEXTE DU PROJET\\n' + JSON.stringify(context, null, 2);\n"
        "const geminiBody = { contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.6, responseMimeType: 'application/json' } };\n"
        "return [{ json: { geminiBody } }];"
    )


def supa_url(table, query=""):
    return "={{ $env.SUPABASE_URL }}/rest/v1/" + table + query


def make_specialist(slug, wf_name, agent, table, stage, approval, dispatch, parse_rows, x0=0):
    nodes, conns = [], {}
    wf = {"name": wf_name, "nodes": nodes, "connections": conns,
          "settings": {"executionOrder": "v1"}, "pinData": {}}

    n_webhook = webhook_node("Webhook", [x0, 0], "nexora-" + slug)
    n_input = set_node("Input", [x0 + 200, 0], [
        ("projectId", "={{ $json.body.projectId }}"),
        ("task", "={{ $json.body.task }}"),
        ("brief", "={{ $json.body.brief }}"),
        ("feedback", "={{ $json.body.feedback }}"),
        ("corrective", "={{ $json.body.corrective }}"),
        ("platform", "={{ $json.body.platform }}"),
        ("phase", "={{ $json.body.phase }}"),
    ])
    n_build = code_node("Build Request", [x0 + 400, 0], build_request_code(slug))
    n_gemini = gemini_node("Gemini", [x0 + 600, 0])
    n_parse = code_node("Prepare", [x0 + 800, 0], PARSE_HEAD + parse_rows + "\n" + PARSE_TAIL)
    n_log = http_node("Log Run", [x0 + 1200, 0], "POST", supa_url("workflow_runs"),
                      body="={{ JSON.stringify($('Prepare').first().json.runRow) }}",
                      prefer_rep=True)
    n_respond = respond_node("Respond", [x0 + 1400, 0])
    nodes += [n_webhook, n_input, n_build, n_gemini, n_parse, n_log, n_respond]
    chain = ["Webhook", "Input", "Build Request", "Gemini", "Prepare"]
    if table:
        n_save = http_node("Save Result", [x0 + 1000, 0], "POST", supa_url(table),
                           body="={{ JSON.stringify($('Prepare').first().json.resultRows) }}",
                           prefer_rep=True)
        nodes.insert(6, n_save)
        chain.append("Save Result")
    chain.append("Log Run")
    seq(wf, chain)

    tail = "Log Run"
    if approval:
        n_gate = if_node("Needs Approval?", [x0 + 1400, 200],
                         "={{ $('Prepare').first().json.hasApproval }}")
        n_appr = http_node("Create Approval", [x0 + 1600, 100], "POST",
                           supa_url("approvals"),
                           body="={{ JSON.stringify($('Prepare').first().json.approvalRow) }}",
                           prefer_rep=True)
        nodes += [n_gate, n_appr]
        branch(wf, tail, "Create Approval", "Respond")
        seq(wf, ["Create Approval", "Respond"])
        tail = "Create Approval"

    if dispatch == "fixed":
        n_disp = http_node("Dispatch Next", [x0 + 1600, 300], "POST",
                           N8N_BASE + "/webhook/nexora-" + dispatch["slug"],
                           body="={{ JSON.stringify($('Prepare').first().json.dispatchBody) }}",
                           prefer_rep=True)
        nodes.append(n_disp)
        branch(wf, tail, "Dispatch Next", "Respond")
        seq(wf, ["Dispatch Next", "Respond"])
    elif dispatch == "qa":
        n_gate2 = if_node("QA Passed?", [x0 + 1600, 300],
                          "={{ $('Prepare').first().json.verdictPass }}")
        n_pass = http_node("Dispatch Delivery", [x0 + 1800, 200], "POST",
                           N8N_BASE + "/webhook/nexora-delivery",
                           body="={{ JSON.stringify($('Prepare').first().json.dispatchPass) }}",
                           prefer_rep=True)
        n_fail = http_node("Dispatch Correction", [x0 + 1800, 400], "POST",
                           N8N_BASE + "/webhook/nexora-frontend-engineer",
                           body="={{ JSON.stringify($('Prepare').first().json.dispatchFail) }}",
                           prefer_rep=True)
        nodes += [n_gate2, n_pass, n_fail]
        branch(wf, tail, "QA Passed?", "Respond")
        branch(wf, "QA Passed?", "Dispatch Delivery", "Dispatch Correction")
        seq(wf, ["Dispatch Delivery", "Respond"])
        seq(wf, ["Dispatch Correction", "Respond"])

    path = os.path.join(OUT, slug + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)
    return path


# ------------------------------------------------------------------
# Workflows spécialistes
# ------------------------------------------------------------------

make_specialist(
    "ux-architect", "NEXORA - UX ARCHITECT", "ux_architect", "ux_architectures", "ux",
    approval={"stage": "ux"}, dispatch=None,
    parse_rows="""
const resultRows = [{ project_id: projectId, version: 1, personas: parsed.personas || null, user_journeys: parsed.user_journeys || null, sitemap: parsed.sitemap || null, page_specifications: parsed.page_specifications || null, status: 'pending', feedback: input.feedback || null }];
const runRow = { project_id: projectId, agent: 'ux_architect', status: 'completed', input: { task: input.task, corrective: !!input.corrective }, output: parsed };
const approvalRow = { project_id: projectId, stage: 'ux', artifact_table: 'ux_architectures', artifact_id: null, status: 'pending', feedback: null };
const dispatchBody = null;
const hasApproval = true;
const summary = 'Architecture UX proposee : ' + ((parsed.screens_to_design || []).join(', ') || 'ecrans a definir');
""")

make_specialist(
    "art-director", "NEXORA - ART DIRECTOR", "art_director", "design_directions", "art_direction",
    approval={"stage": "art_direction"}, dispatch=None,
    parse_rows="""
const rec = typeof parsed.recommended === 'number' && parsed.concepts && parsed.concepts[parsed.recommended] ? parsed.concepts[parsed.recommended] : (parsed.concepts ? parsed.concepts[0] : null);
const resultRows = [{ project_id: projectId, version: 1, mood: rec ? (rec.mood || null) : null, palette: rec ? (rec.palette || null) : null, typography: rec ? (rec.typography || null) : null, art_direction: parsed, status: 'pending', feedback: input.feedback || null }];
const runRow = { project_id: projectId, agent: 'art_director', status: 'completed', input: { task: input.task, corrective: !!input.corrective }, output: parsed };
const approvalRow = { project_id: projectId, stage: 'art_direction', artifact_table: 'design_directions', artifact_id: null, status: 'pending', feedback: null };
const dispatchBody = null;
const hasApproval = true;
const summary = parsed.concepts ? parsed.concepts.length + ' concepts proposes, recommandation : ' + (rec ? rec.name : '?') : 'Reponse incomplete';
""")

make_specialist(
    "ui-designer", "NEXORA - UI DESIGNER", "ui_designer", "screens", None,
    approval=None, dispatch=None,
    parse_rows="""
const phase = input.phase === 'hi_fi' ? 'hi_fi' : 'wireframe';
const stage = phase === 'hi_fi' ? 'hi_fi' : 'wireframes';
const screens = Array.isArray(parsed.screens) ? parsed.screens : [];
const resultRows = screens.map((s, i) => ({ project_id: projectId, name: s.name || ('screen-' + i), kind: phase, fidelity: phase === 'hi_fi' ? 'high' : 'low', spec: s, asset_url: null, order_index: i, status: 'pending', feedback: input.feedback || null, version: 1 }));
const runRow = { project_id: projectId, agent: 'ui_designer', status: 'completed', input: { task: input.task, phase: phase, corrective: !!input.corrective }, output: parsed };
const approvalRow = { project_id: projectId, stage: stage, artifact_table: 'screens', artifact_id: null, status: 'pending', feedback: null };
const dispatchBody = null;
const hasApproval = true;
const summary = phase + ' : ' + resultRows.length + ' ecrans produits';
""")

make_specialist(
    "design-system", "NEXORA - DESIGN SYSTEM", "design_system", "design_systems", None,
    approval=None, dispatch={"slug": "frontend-engineer"},
    parse_rows="""
const resultRows = [{ project_id: projectId, version: 1, tokens: parsed.tokens || null, components: parsed.components || null, status: 'pending', feedback: input.feedback || null }];
const runRow = { project_id: projectId, agent: 'design_system', status: 'completed', input: { task: input.task }, output: parsed };
const approvalRow = null;
const dispatchBody = { projectId: projectId, task: 'Implementer les ecrans valides en respectant strictement le design system', platform: input.platform || 'web' };
const hasApproval = false;
const summary = 'Design system : ' + (parsed.components ? parsed.components.length : 0) + ' composants definis';
""")

make_specialist(
    "frontend-engineer", "NEXORA - FRONTEND ENGINEER", "frontend_engineer", "code_versions", None,
    approval=None, dispatch={"slug": "qa-specialist"},
    parse_rows="""
const resultRows = [{ project_id: projectId, version: 1, repo_url: parsed.repo && parsed.repo.url ? parsed.repo.url : null, branch: parsed.repo && parsed.repo.branch ? parsed.repo.branch : 'main', commit_sha: null, changelog: parsed.commit_message || null, status: 'pending', feedback: input.feedback || null }];
const runRow = { project_id: projectId, agent: 'frontend_engineer', status: 'completed', input: { task: input.task, corrective: !!input.corrective }, output: parsed };
const approvalRow = null;
const dispatchBody = { projectId: projectId, task: 'Tester le code produit, verifier conformite maquettes, responsive, accessibilite et compilation', codeVersion: parsed.commit_message || null };
const hasApproval = false;
const summary = 'Code genere : ' + (parsed.files ? parsed.files.length : 0) + ' fichiers';
""")

make_specialist(
    "qa-specialist", "NEXORA - QA SPECIALIST", "qa_specialist", None, None,
    approval=None, dispatch="qa",
    parse_rows="""
const resultRows = [{ project_id: projectId }];
const verdictPass = parsed.verdict === 'pass';
const runRow = { project_id: projectId, agent: 'qa_specialist', status: 'completed', input: { task: input.task }, output: parsed };
const approvalRow = null;
const dispatchBody = null;
const dispatchPass = { projectId: projectId, task: 'Preparer la livraison finale du projet (archive, resume, liens)' };
const dispatchFail = { projectId: projectId, task: 'Corriger les anomalies remontees par le QA SPECIALIST', feedback: parsed.issues ? JSON.stringify(parsed.issues) : null, corrective: true };
const hasApproval = false;
const summary = 'QA : ' + (parsed.summary || (verdictPass ? 'pass' : 'fail'));
""")

make_specialist(
    "creative-lab", "NEXORA - CREATIVE LAB", "creative_lab", None, None,
    approval=None, dispatch=None,
    parse_rows="""
const resultRows = [{ project_id: projectId }];
const runRow = { project_id: projectId, agent: 'creative_lab', status: 'completed', input: { task: input.task, goal: input.task }, output: parsed };
const approvalRow = null;
const dispatchBody = null;
const hasApproval = false;
const summary = 'Exploration : ' + (parsed.explorations ? parsed.explorations.length : 0) + ' pistes creatives';
""")

# ------------------------------------------------------------------
# NEXORA CORE (2 webhooks : brief entrant + routage des validations)
# ------------------------------------------------------------------

def make_core():
    wf = {"name": "NEXORA - CORE", "nodes": [], "connections": {},
          "settings": {"executionOrder": "v1"}, "pinData": {}}
    nodes, conns = wf["nodes"], wf["connections"]

    n_webhook = webhook_node("Webhook Brief", [0, 0], "nexora")
    n_input = set_node("Input", [200, 0], [
        ("projectId", "={{ $json.body.projectId }}"),
        ("brief", "={{ $json.body.brief }}"),
        ("action", "={{ $json.body.action }}"),
        ("feedback", "={{ $json.body.feedback }}"),
    ])
    n_build = code_node("Build Request", [400, 0], build_request_code("nexora-core"))
    n_gemini = gemini_node("Gemini", [600, 0])
    n_parse = code_node("Prepare", [800, 0], PARSE_HEAD + """
const hasMissing = Array.isArray(parsed.missing_info) && parsed.missing_info.length > 0;
const runRow = { project_id: projectId, agent: 'nexora_core', status: hasMissing ? 'waiting_approval' : 'completed', input: { brief: input.brief, action: input.action }, output: parsed };
const resultRows = [{ project_id: projectId }];
const approvalRow = null;
const dispatchBody = { projectId: projectId, task: parsed.next_task || null, plan: parsed.plan || null, brief: input.brief };
const hasApproval = false;
const summary = parsed.analysis || 'Analyse terminee';
""" + PARSE_TAIL)
    n_log = http_node("Log Run", [1000, 0], "POST", supa_url("workflow_runs"),
                      body="={{ JSON.stringify($('Prepare').first().json.runRow) }}",
                      prefer_rep=True)
    n_missing = if_node("Missing Info?", [1200, 0],
                        "={{ $('Prepare').first().json.hasMissing }}")
    n_proj = http_node("Update Project", [1400, -100], "PATCH",
                       supa_url("projects", "?id=eq.{{ $('Prepare').first().json.projectId }}"),
                       body="={{ JSON.stringify({ status: 'ux', current_stage: 'ux_architect' }) }}",
                       prefer_rep=True)
    n_disp = http_node("Dispatch UX", [1600, -100], "POST",
                       N8N_BASE + "/webhook/nexora-ux-architect",
                       body="={{ JSON.stringify($('Prepare').first().json.dispatchBody) }}",
                       prefer_rep=True)
    n_respond = respond_node("Respond", [1800, 0])
    nodes += [n_webhook, n_input, n_build, n_gemini, n_parse, n_log, n_missing,
              n_proj, n_disp, n_respond]
    seq(wf, ["Webhook Brief", "Input", "Build Request", "Gemini", "Prepare", "Log Run", "Missing Info?"])
    branch(wf, "Missing Info?", "Respond", "Update Project")
    seq(wf, ["Update Project", "Dispatch UX", "Respond"])

    # --- webhook de validation humaine (routage) ---
    n_awebhook = webhook_node("Webhook Approval", [0, 400], "nexora/approval")
    n_ainput = set_node("Approval Input", [200, 400], [
        ("approvalId", "={{ $json.body.approvalId }}"),
        ("decision", "={{ $json.body.decision }}"),
        ("feedback", "={{ $json.body.feedback }}"),
    ])
    n_apatch = http_node("Update Approval", [400, 400], "PATCH",
                         supa_url("approvals", "?id=eq.{{ $('Approval Input').first().json.approvalId }}"),
                         body="={{ JSON.stringify({ status: $('Approval Input').first().json.decision, feedback: $('Approval Input').first().json.feedback || null, decided_at: new Date().toISOString() }) }}")
    n_route = code_node("Route", [600, 400], """
const appr = Array.isArray($input.first().json) ? $input.first().json[0] : $input.first().json;
const decision = $('Approval Input').first().json.decision;
const nextMap = { ux: 'art-director', art_direction: 'ui-designer', wireframes: 'ui-designer', hi_fi: 'design-system', final: null };
const correctiveMap = { ux: 'ux-architect', art_direction: 'art-director', wireframes: 'ui-designer', hi_fi: 'ui-designer', final: 'frontend-engineer' };
const phaseMap = { art_direction: 'wireframes', wireframes: 'hi_fi', hi_fi: null, ux: null, final: null };
const statusMap = { ux: 'art_direction', art_direction: 'wireframes', wireframes: 'hi_fi', hi_fi: 'design_system', final: 'done' };
const approved = decision === 'approved';
const target = approved ? nextMap[appr.stage] : correctiveMap[appr.stage];
const body = {
  projectId: appr.project_id,
  feedback: $('Approval Input').first().json.feedback || null,
  corrective: !approved,
  phase: approved ? phaseMap[appr.stage] : phaseMap[appr.stage],
  brief: null,
  task: approved ? 'Poursuivre selon le plan NEXORA CORE' : 'Corriger selon les remarques de validation'
};
return [{ json: { approved, target, body, projectStatus: approved ? statusMap[appr.stage] : 'blocked', stage: appr.stage, projectId: appr.project_id } }];
""")
    n_branch = if_node("Approved?", [800, 400], "={{ $json.approved }}")
    n_pstat = http_node("Update Project Status", [1000, 300], "PATCH",
                        supa_url("projects", "?id=eq.{{ $('Route').first().json.projectId }}"),
                        body="={{ JSON.stringify({ status: $('Route').first().json.projectStatus, current_stage: $('Route').first().json.stage }) }}",
                        prefer_rep=True)
    n_adisp = http_node("Dispatch Next Stage", [1200, 300], "POST",
                        N8N_BASE + "/webhook/nexora-{{ $('Route').first().json.target }}",
                        body="={{ JSON.stringify($('Route').first().json.body) }}",
                        prefer_rep=True)
    n_cdisp = http_node("Dispatch Correction", [1200, 500], "POST",
                        N8N_BASE + "/webhook/nexora-{{ $('Route').first().json.target }}",
                        body="={{ JSON.stringify($('Route').first().json.body) }}",
                        prefer_rep=True)
    n_aresp = respond_node("Approval Respond", [1400, 400])
    nodes += [n_awebhook, n_ainput, n_apatch, n_route, n_branch, n_pstat,
              n_adisp, n_cdisp, n_aresp]
    seq(wf, ["Webhook Approval", "Approval Input", "Update Approval", "Route", "Approved?"])
    branch(wf, "Approved?", "Update Project Status", "Dispatch Correction")
    seq(wf, ["Update Project Status", "Dispatch Next Stage", "Approval Respond"])
    seq(wf, ["Dispatch Correction", "Approval Respond"])

    path = os.path.join(OUT, "01-nexora-core.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)
    return path


def make_delivery():
    wf = {"name": "NEXORA - DELIVERY MANAGER", "nodes": [], "connections": {},
          "settings": {"executionOrder": "v1"}, "pinData": {}}
    nodes, conns = wf["nodes"], wf["connections"]
    n_webhook = webhook_node("Webhook", [0, 0], "nexora-delivery")
    n_input = set_node("Input", [200, 0], [
        ("projectId", "={{ $json.body.projectId }}"),
        ("task", "={{ $json.body.task }}"),
        ("brief", "={{ $json.body.brief }}"),
        ("feedback", "={{ $json.body.feedback }}"),
        ("corrective", "={{ $json.body.corrective }}"),
        ("platform", "={{ $json.body.platform }}"),
        ("phase", "={{ $json.body.phase }}"),
    ])
    n_build = code_node("Build Request", [400, 0], build_request_code("delivery-manager"))
    n_gemini = gemini_node("Gemini", [600, 0])
    n_parse = code_node("Prepare", [800, 0], PARSE_HEAD + """
const resultRows = [{ project_id: projectId }];
const runRow = { project_id: projectId, agent: 'delivery_manager', status: 'completed', input: { task: input.task }, output: parsed };
const approvalRow = { project_id: projectId, stage: 'final', artifact_table: 'workflow_runs', artifact_id: null, status: 'pending', feedback: null };
const dispatchBody = null;
const hasApproval = true;
const summary = parsed.summary || 'Livrable prepare, en attente de validation finale';
""" + PARSE_TAIL)
    n_log = http_node("Log Run", [1000, 0], "POST", supa_url("workflow_runs"),
                      body="={{ JSON.stringify($('Prepare').first().json.runRow) }}",
                      prefer_rep=True)
    n_appr = http_node("Create Approval", [1200, 0], "POST", supa_url("approvals"),
                       body="={{ JSON.stringify($('Prepare').first().json.approvalRow) }}",
                       prefer_rep=True)
    n_proj = http_node("Update Project", [1400, 0], "PATCH",
                       supa_url("projects", "?id=eq.{{ $('Prepare').first().json.projectId }}"),
                       body="={{ JSON.stringify({ status: 'delivery', current_stage: 'delivery_manager' }) }}",
                       prefer_rep=True)
    n_respond = respond_node("Respond", [1600, 0])
    nodes += [n_webhook, n_input, n_build, n_gemini, n_parse, n_log, n_appr, n_proj, n_respond]
    seq(wf, ["Webhook", "Input", "Build Request", "Gemini", "Prepare", "Log Run",
             "Create Approval", "Update Project", "Respond"])
    path = os.path.join(OUT, "08-delivery-manager.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)
    return path


# ------------------------------------------------------------------

if __name__ == "__main__":
    paths = []
    paths.append(make_core())
    for f in sorted(os.listdir(OUT)):
        pass
    paths.append(make_delivery())
    print("Genere :")
    for p in sorted(set(os.listdir(OUT))):
        print("  workflows/" + p)
