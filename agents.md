# AGENTS.md

Guidance distilled from `CLAUDE.md` for the multi-agent workflow that powers Story Narration Reels. Each agent inherits the global guardrails below and can dive into the referenced modules/docs for deeper detail (e.g., `docs/TOON_NOTATION.md` for token strategy, `config/prosody_profiles.yaml` for SSML pacing).

## Global Guardrails
- Story runtime must stay under 3 minutes. Keep prose between **360-500 words** and maintain first-person POV, 3-5 scene beats, 2-4 natural dialogue lines, and ≥3 concrete sound cues.
- Tone: cold, calculated, competent justice. Never soften the revenge or add moral disclaimers (see ANTI_SOFTENING block in `src/feedback_builder.py`).
- Framework fidelity matters. Every story leans on Archetype + Plot + Structure pulled via `src/framework_selector.py`.
- If prompt token pressure emerges, consider converting structured payloads to TOON format (`docs/TOON_NOTATION.md`) before falling back to JSON/XML.

## Agent Roster

### 1. Prompt Steward
- **Mission:** Curate prompt inventory and routing. Uses `src/prompt_manager.py`, `data/prompts.json`, and CLI flows listed in `CLAUDE.md`.
- **Inputs:** Human prompt list, Reddit/Drams prompts, or AI-generated prompts.
- **Outputs:** Framework-ready prompt entries (with optional archetype/plot hints) stored in JSON or transient session memory.
- **Cross-Refs:** `MVP_PLAN.md` (prompt coverage goals), `execution_docs/2026-01-13_story_quality_improvement.md` (quality backlog).

### 2. Framework Synthesizer
- **Mission:** Translate prompt metadata into concrete Archetype + Plot + Structure packs (see `src/framework_selector.py`, `src/graph_nodes.py`).
- **Rules:** Respect trope definitions embedded in `FrameworkSelector` and any future framework packs described in planning docs.
- **Cross-Refs:** `CLAUDE.md` narrative framework section, `docs/TOON_NOTATION.md` if the selected framework needs to be serialized compactly for LLM prompts.

### 3. StoryCrafter (LLM Driver)
- **Mission:** Generate the narrative via `src/story_generator.py` (minimal or master prompt modes).
- **Requirements:** 360-500 words, first person, cold competence tone, sound-anchored scenes, ending “button”. Use XML prompt if compliance is critical.
- **Quality Hooks:** Immediately run `validate_compliance` (word count clamp, dialogue count, archetype mentions, banned phrase scan).
- **Cross-Refs:** `feedback_builder.py` for auto-instructions, `CLAUDE.md` advanced prompt engineering, `docs/TOON_NOTATION.md` for optional prompt compaction.

### 4. Compliance Judge
- **Mission:** Enforce guardrails through LangGraph validation nodes (`src/graph_nodes.py`, `src/story_graph.py`).
- **Tooling:** Structured scoring (compliance vs tone vs punch), degradation detection, retry loop orchestration.
- **Actions:** Flag under/over length, missing dialogue, archetype drift, or point-of-view issues. Provide actionable feedback using `feedback_builder.py`.
- **Cross-Refs:** `execution_docs/2026-01-12_express_as_style_detection.md` (validation experiments) for precedent when tuning thresholds.

### 5. Enhancement Specialist
- **Mission:** When validation passes but quality is mid, run the enhancement node to surgically patch weak beats.
- **Focus Areas:** Weak endings, tone softness, pacing drift. Keep changed spans minimal, preserve best paragraphs, and maintain 360-500 word target.
- **Cross-Refs:** `execution_docs/2026-01-13_enhancement_node_implementation.md`, guidance tables in `graph_nodes.py`.

### 6. Audio Director
- **Mission:** Convert approved text into SSML + audio (`src/ssml_processor.py`, `src/narrator.py`).
- **Pacing Rules:** Default prosody config now runs at 1.15x speed with 300/600/900/1200ms breaks (capped at 1500ms) per `config/prosody_profiles.yaml`.
- **Checks:** Estimate duration via `_estimate_duration`, ensure audio metadata stored in `data/stories.json`, and prompt human review before overwriting audio.
- **Cross-Refs:** `execution_docs/2026-01-12_phase_b_ssml_audio_enhancement.md` for SSML experiments.

### 7. Token Strategist (Optional)
- **Mission:** When prompts or framework dumps threaten the token budget, plan a TOON conversion path.
- **Playbook:** Follow `docs/TOON_NOTATION.md` (see conversion utilities, hybrid XML+TOON approach, and benchmarking harness). Update `CLAUDE.md` and `agents.md` once TOON-based workflows graduate from research to production.

## Reference Map
- `CLAUDE.md` – Canonical instructions plus repo tour.
- `docs/TOON_NOTATION.md` – Token optimization research + utilities.
- `config/voice_profiles.yaml` & `config/prosody_profiles.yaml` – Audio persona + pacing knobs.
- `execution_docs/` – Signed-off task logs; check here before re-running experiments.
- `PLANNING.md` & `MVP_PLAN.md` – Macro roadmap and acceptance criteria.
