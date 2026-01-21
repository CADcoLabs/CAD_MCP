# Parametric Panel Creation – What To Do (HiCAD, IMPERIAL training ref)

Purpose: Give the next AI a clear playbook for creating a four-sided parametric panel with 1" flanges (per IMPERIAL Element Installation English Training 2024 rev 0, ~p92) and for curating that content into RAG so the LLM can guide users or execute the workflow without hallucination.

## Immediate How-To (HiCAD order of operations)
Use this sequence in HiCAD (sidecar/in-process). Do not skip steps; validate after each step.

1) Preconditions
   - HiCAD running with a main assembly open and writable.
   - Sidecar DLL loaded; `HICAD_SIDECAR_MODE=force`; pipe `\\.\pipe\hicad_mcp_sidecar` reachable.
   - Working units: imperial; confirm 1" = 25.4 mm if conversions are needed.

2) Start the panel part
   - Create a new sheet/plate part in the main assembly (sheet metal context).
   - Set base thickness per spec (e.g., 1/8" or per manual); confirm material if required.

3) Define driving parameters (names + values)
   - Width, Height, Thickness, FlangeWidth, FlangeAngle (usually 90°), CornerRelief (type + size), BendRadius.
   - Store as variables so flanges and profiles reference them (parametric linkage).

4) Sketch base profile on correct plane
   - Working plane at origin; draw rectangular profile using Width/Height vars.
   - Constrain: horizontal/vertical edges, coincident at origin/axes as per manual.
   - Close profile; validate no self-intersections.

5) Create base plate
   - Extrude/bend as required for sheet metal base using Thickness var.
   - Verify plate normal/origin matches expected orientation (per training doc diagrams).

6) Add four flanges
   - For each edge (order: bottom, right, top, left to stay consistent), create flange using FlangeWidth and FlangeAngle vars.
   - Set bend radius/relief per params; ensure “positioning” matches manual (inside/outside offset).
   - Lock flanges to edges; ensure tangent/colinear constraints where required.

7) Corner/relief handling
   - Apply corner relief type/size per manual (e.g., rectangular/round, size = CornerRelief).
   - Check overlap/gap warnings; adjust relief if needed.

8) Regenerate and validate
   - Regenerate model; no Feature Tree errors.
   - Measure resulting geometry to confirm Width/Height match intent (accounting for bend deductions if applicable).
   - Save/check part attaches under main assembly; if not, run attach helper (sidecar) or manually attach.

9) Post-create verification (automate when possible)
   - `hicad_query_parts` to ensure new part exists and is under Main Assembly.
   - `hicad_get_part_properties` to confirm dimensions/material/parameters.
   - If absent, rerun attach or log failure; do not claim success without visibility.

## LLM/RAG enablement checklist
To let Qwen answer “make a four-sided panel with 1\" flanges” reliably, add authoritative references and prompt exemplars.

- Source passages: Extract the exact step-by-step from IMPERIAL Element Installation English Training 2024 rev 0 (around page 92). Also capture any tables with default values, relief types, bend radius guidance, and required constraints.
- Chunking: Save clean text in `docs/rag_sources/panel_imperial_p92.txt` (one section per chunk, keep order). Avoid screenshots; prefer text.
- Metadata: Tag chunks with `{"topic":"panel","units":"imperial","doc":"IMPERIAL Element Installation 2024 rev0","pages":"92-XX"}` for targeted retrieval.
- Ingestion: Run `python qwen_agent_config/rag_ingest.py` after adding sources; verify `qwen_rag.db` updates.
- Prompt exemplars (add to system prompt or few-shot store):
  - Example 1: User asks for “1\" flange panel 24x36, thickness 0.125\"”. Assistant extracts params, confirms units, then calls the single panel-creation tool or guides with concise numbered steps.
  - Example 2 (missing info): User omits thickness; assistant asks only for missing thickness/material before proceeding.
  - Example 3 (guidance mode): HiCAD not available → assistant provides the exact step order (as above) referencing variables and constraints.
- Guardrail: In the prompt, state “Do not invent tools; use hicad_create_part (box/cylinder/extrusion) only for simple solids. For panels, use the dedicated panel tool or provide the manual steps verbatim.”

## Tooling plan (if building a dedicated panel tool)
- Add MCP tool `hicad_create_parametric_panel` with args: width, height, thickness, flange_width, flange_angle, bend_radius, corner_relief_type, corner_relief_size, origin/plane, material, name/tag.
- Implement in sidecar (C#) to ensure attachment under Main Assembly; return detailed result (part id, attached=True/False, warnings).
- Add a post-creation verification step inside the tool: query part existence, ensure assembly attachment, return errors if missing.
- Unit tests: feed a known param set and assert payload mapping; integration smoke via sidecar diagnostics when HiCAD available.

## Operator prompts to use today (before a dedicated panel tool)
- “Run hicad_create_part with part_type='extrusion', profile=[[0,0],[W,0],[W,H],[0,H],[0,0]], height=Thickness, position=[0,0,0], then add four flanges manually per the training steps.” (Only if extrusion path is acceptable.)
- Prefer manual guidance mode if flanges must be sheet-metal features; the current `hicad_create_part` does not add flanges. Use the step list above and avoid claiming completion without verification.

## Verification/triage flow
- If tool says success but HiCAD shows nothing: check `active_scene_status` (hasMainAssembly?), then run attach helper or log failure.
- If sidecar errors: ensure pipe not busy, only one sidecar DLL loaded, and main assembly present.
- If LLM hallucinates tool/part types: lower temperature (already 0.04), restate supported types in the prompt, and provide exemplars.

Keep this doc updated as you add the dedicated panel tool or refine the step list from the source PDFs. Save any new authoritative excerpts under `docs/rag_sources/` and re-run ingestion.
