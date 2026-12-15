# AI Animation Studio — Studio Skills Master Study Programme

**Document:** `STUDIO_SKILLS_MASTER_STUDY.md`\
**Brand:** The Grand How\
**Tagline:** Everything has a how.\
**Initial production:** The Hidden Machine — Season 1: The Invisible Digital World\
**Status:** Research and skill-development specification, v1.0\
**Audience:** Studio owner, research agent, coding agent and production agent

## 1. Mission and operating context

Build a professional knowledge library that allows AI agents to operate a code-controlled animation studio with informed creative judgment. Study exemplary practitioners, compare their methods, extract transferable principles, convert those principles into usable skills, and validate the skills on real productions.

The studio is not attempting to imitate a particular filmmaker, creator, narrator or composer. Its goal is to develop an original filmmaking language, grounded in professional practice and suited to The Grand How's educational mission.

### Existing studio decisions

- Track 1: cinematic educational explainers using the existing video engine (HyperFrames / Motion Canvas direction).
- Track 2: original IP, characters and world building; not a dependency for Track 1.
- First series: The Hidden Machine; nine-episode first season is locked.
- First episode: What Actually Happens When You Send a Message?
- Narration: Qwen3-TTS only; original designed voices, not celebrity imitation.
- Music and effects: ACE-Step 1.5 and Stable Audio 3 Small-SFX are proposed implementations, subject to performance, quality and licence gates in `AUDIO_ENGINE.md`.
- Local hardware: RTX 4060 laptop GPU (8 GB VRAM), 32 GB system RAM; sequential GPU workloads; no additional recurring software subscription target.
- Initial output: 1080p, 30 FPS, 5–8 minute English-language cinematic explainers. These are production targets, not immutable rules.
- The channel identity, display picture, banner and flagship series have been established. Engine readiness must be checked against the actual repository and local tests rather than inferred from specifications.

### Architecture principle

**Skills decide; engines execute; the orchestrator coordinates; the human approves.**

A skill is a collection of professional knowledge, decision rules, workflows, examples, engine constraints and evaluation rubrics. It is not just a role-playing prompt. Engines should perform deterministic operations wherever possible. A single capable agent can load relevant skills in sequence; do not create 19 separate agents or new infrastructure merely to mirror the organizational chart.

| Layer | Responsibility |
|---|---|
| Creative skills | Research, narrative, direction, artistic judgment and review |
| Production contract | Versioned scene, claim, shot, asset, audio and timeline data |
| Orchestrator | Dependencies, state, approvals, retries, caching and job scheduling |
| Engines | Animation, speech, music, SFX, editing, encoding and technical validation |
| Brand and series bibles | Channel-specific visual, editorial and sonic identity |
| Human approval | Editorial truth, creative quality, rights and publication |

## 2. Master study roster

The following is a curated study roster, **not a statistically established top-five global ranking**. It preserves the 18 previously proposed skills (90 study positions, with some repeated practitioners). A nineteenth specialization is proposed separately with five additional study positions. References are starting points for investigation, not claims that the source material has already been exhaustively studied. Study primary materials and verify credits, editions and specific claims before treating them as evidence.

### 01 — Executive Producer

**Mission:** Define the studio's long-term identity, greenlighting process and portfolio strategy.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Kevin Feige | Marvel Studios | Franchise architecture, interconnected series and planning |
| Ed Catmull | Pixar; *Creativity, Inc.* | Creative culture, candid feedback and organizational learning |
| Walt Disney | Disney studio development | IP development, brand identity and studio evolution |
| Alastair Fothergill | *Planet Earth*, *Our Planet* | Documentary franchises, consistent quality and audience promise |
| Jimmy Donaldson (MrBeast) | YouTube production | Audience-first investment and idea selection; adapt selectively |

**Primary study:** Ed Catmull with Amy Wallace, *Creativity, Inc.*

**Investigate:** How are projects greenlit? How is creative feedback kept useful? Which decisions are central versus delegated? How can franchise strategy coexist with experimentation?

**Skill deliverables:** Greenlight rubric, series portfolio plan, creative review protocol, investment and scope decision rules, cancellation criteria.

### 02 — Producer

**Mission:** Convert creative ambitions into achievable productions.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Kathleen Kennedy | *E.T.*, *Jurassic Park* | Coordination of large creative productions |
| Jon Landau | *Titanic*, *Avatar* | Technology-driven filmmaking and production dependencies |
| Jonas Rivera | *Up*, *Inside Out* | Animated feature production and iteration |
| Ken Burns | *The Civil War*, *The Vietnam War* | Research-intensive documentary production |
| Sam Denby | Wendover Productions, Nebula | Sustainable digital documentary production |

**Investigate:** Scheduling under uncertainty, approval gates, budget trade-offs, creative dependencies and deciding which shots justify expensive rendering.

**Skill deliverables:** Production brief, resource budget, dependency graph, milestone plan, risk register, revision and escalation policies.

### 03 — Researcher

**Mission:** Find reliable facts, explain mechanisms and discover worthwhile narrative connections.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Carl Sagan | *Cosmos* | Scientific synthesis, curiosity and intellectual humility |
| Robert Caro | *The Power Broker* | Exhaustive primary-source investigation |
| James Burke | *Connections* | Relationships between technologies and historical events |
| Derek Muller | Veritasium | Scientific investigation, misconceptions and audience questions |
| Carl Zimmer | Science journalism | Reading scientific literature and communicating evidence |

**Primary study:** James Burke, *Connections*.

**Investigate:** Source hierarchies, mechanism decomposition, competing hypotheses, research stopping rules and discovery of compelling questions.

**Skill deliverables:** Research plan, evidence inventory, mechanism map, claim ledger, uncertainty register, glossary and narrative-angle candidates.

### 04 — Fact Checker

**Mission:** Independently challenge claims, numbers, explanations and visual representations.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Brooke Borel | *The Chicago Guide to Fact-Checking* | Systematic editorial verification |
| Craig Silverman | *Verification Handbook* | Digital source verification |
| Nils Hanson | Investigative journalism, GIJN | Challenging conclusions and assumptions |
| Jane Lytvynenko | Digital investigations | Misinformation and online evidence |
| Mike Caulfield | SIFT methodology | Lateral reading and source evaluation |

**Investigate:** Primary evidence, circular citation, numerical verification, disputed claims, visual accuracy, misleading simplifications and confidence levels.

**Skill deliverables:** Claim-by-claim review, independent verification report, blocking defects, correction requests and release clearance. A writer or researcher must not simply approve their own work without a separate review pass.

### 05 — Screenwriter

**Mission:** Combine educational clarity, curiosity and cinematic narrative.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Andrew Stanton | *WALL-E*, *Finding Nemo* | Wonder, curiosity and audience participation |
| Michael Arndt | *Toy Story 3*, *Little Miss Sunshine* | Narrative structure and satisfying conclusions |
| Aaron Sorkin | *The Social Network* | Information-rich dialogue and intellectual tension |
| Robert McKee | *Story* | Narrative progression, conflict and structure |
| Philipp Dettmer | Kurzgesagt | Scientific storytelling for broad audiences |

**Primary study:** [Andrew Stanton — The Clues to a Great Story](https://www.ted.com/talks/andrew_stanton_the_clues_to_a_great_story).

**Investigate:** Hooks, information sequencing, analogy boundaries, open questions, emotional progression, payoff and spoken-language clarity. Avoid withholding facts purely to manufacture suspense.

**Skill deliverables:** Narrative treatment, beat sheet, narration script, claim links, pronunciation notes, timing estimates and alternative hooks.

### 06 — Creative Director

**Mission:** Define the total audience experience and align every creative department.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Christopher Nolan | *Interstellar*, *Inception* | Concept-driven storytelling and scale |
| Denis Villeneuve | *Arrival*, *Dune* | Atmosphere, restraint and immersion |
| James Cameron | *Avatar*, *Titanic* | Technology, emotion and spectacle |
| Hayao Miyazaki | *Spirited Away*, *Princess Mononoke* | World-building and attention to detail |
| Grant Sanderson | 3Blue1Brown | Visual intuition for abstract concepts |

**Investigate:** Visual point of view, reveal strategies, continuity, use of restraint, conceptual imagery and resolving conflicts between spectacle and comprehension.

**Skill deliverables:** Creative treatment, sequence-level intent, visual and sonic strategy, scene hierarchy, cross-department direction and rationale for critical choices.

### 07 — Art Director

**Mission:** Define the visual universe and its repeatable design language.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Ralph Eggleston | *WALL-E*, *Inside Out* | Colour scripts and animated visual worlds |
| Hans Bacher | *Mulan*, *Dream Worlds* | Shape language, composition and production design |
| Mary Blair | Disney visual development | Stylization, geometry and colour |
| Saul Bass | Film title sequences | Minimal geometric visual communication |
| Eyvind Earle | *Sleeping Beauty* | Distinctive environments and visual consistency |

**Primary study:** Hans Bacher, *Dream Worlds: Production Design for Animation*.

**Investigate:** Silhouette, value grouping, negative space, contrast, typography, style consistency, asset families and colour scripting.

**Skill deliverables:** Art treatment, palette and typography system, shape grammar, asset requirements, composition examples and visual consistency rubric.

### 08 — Cinematographer

**Mission:** Control virtual cameras, framing, perspective, light and visual attention.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Roger Deakins | *Blade Runner 2049*, *1917* | Motivated composition, light and framing |
| Emmanuel Lubezki | *Gravity*, *The Revenant* | Spatial immersion and camera movement |
| Hoyte van Hoytema | *Interstellar*, *Oppenheimer* | Scale, perspective and cinematic depth |
| Gordon Willis | *The Godfather* | Contrast and selective visibility |
| Conrad Hall | *Road to Perdition* | Expressive lighting and visual atmosphere |

**Primary study:** [Team Deakins podcast](https://teamdeakins.libsyn.com/).

**Investigate:** Shot size, focal length where supported, orthographic versus perspective views, depth cues, parallax, motivated motion, eyelines, screen direction and continuity. Do not introduce camera movement merely because the engine supports it.

**Skill deliverables:** Shot grammar, camera decision trees, movement presets, lighting rules, shot plans, engine capability matrix and frame-review rubric.

### 09 — Storyboard Artist

**Mission:** Convert narrative and direction into concrete visual sequences.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Marcos Mateu-Mestre | *Framed Ink* | Composition and visual storytelling |
| Joe Ranft | *Toy Story*, *Cars* | Story beats and visual clarity |
| Brenda Chapman | *The Lion King*, *Brave* | Emotional visual storytelling |
| Ronnie del Carmen | *Inside Out*, *Up* | Visual sequences and emotional staging |
| Mark Andrews | *The Incredibles*, *Brave* | Action choreography and shot progression |

**Primary study:** Marcos Mateu-Mestre, *Framed Ink: Drawing and Composition for Visual Storytellers*.

**Investigate:** Beat-to-shot mapping, staging, continuity, readable silhouettes, transitions, animatic testing and visual economy.

**Skill deliverables:** Storyboard panels, shot list, annotated keyframes, animatic, asset dependencies and continuity checks.

### 10 — Animation Director

**Mission:** Control expressive motion, timing and the behaviour of visual systems.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Richard Williams | *The Animator's Survival Kit* | Timing, spacing and motion fundamentals |
| Glen Keane | Disney character animation | Expressive motion and organic behaviour |
| Eric Goldberg | *Aladdin*, *Fantasia 2000* | Animation principles and personality |
| Genndy Tartakovsky | *Samurai Jack*, *Primal* | Stylized action, silence and visual pacing |
| Sander van Dijk | Motion design | Motion-graphics choreography and procedural movement |

**Primary study:** Richard Williams, *The Animator's Survival Kit*.

**Investigate:** Timing and spacing, easing, anticipation, staging, follow-through, hierarchy of motion and secondary action. In technical diagrams, expressive motion must not falsely imply physical behaviour.

**Skill deliverables:** Motion grammar, easing library, choreography rules, object-behaviour specifications, animation review rubric and reusable motion examples for both studio tracks.

### 11 — Voice Director

**Mission:** Direct original synthetic voice performances rather than merely generate speech.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Andrea Romano | *Batman: The Animated Series*, *Avatar: The Last Airbender* | Performance direction and vocal consistency |
| Kris Zimmerman Salter | Animation and video games | Interpretation, timing and vocal expression |
| David Attenborough | *Planet Earth* | Wonder, restraint and documentary delivery |
| Peter Coyote | Ken Burns documentaries | Long-form narration and emotional subtlety |
| Morgan Freeman | *Through the Wormhole* | Rhythm, authority and conversational delivery |

The first two are direction references; the last three are performance references. Study techniques, not vocal identity. Do not clone or imitate a recognizable person's voice without appropriate authorization.

**Investigate:** Phrasing, emotional beats, emphasis, pauses, pronunciation, vocal consistency and retake decisions. Verify which directions Qwen actually supports; do not assume arbitrary internal fields are native parameters.

**Skill deliverables:** Voice brief, approved voice ID, passage-level direction, pronunciation dictionary, audition rubric, retake protocol and Qwen-compatible synthesis requests.

### 12 — Music Director

**Mission:** Use music to support the story, emotional arc and studio sonic identity.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Hans Zimmer | *Interstellar*, *Planet Earth II* (with collaborators) | Motifs, tension and scale |
| Thomas Newman | *WALL-E*, *Finding Nemo* | Texture and emotional subtlety |
| Philip Glass | *Koyaanisqatsi* | Repetition and evolving musical structures |
| Hildur Guðnadóttir | *Chernobyl*, *Joker* | Atmospheric tension and sonic texture |
| Ludwig Göransson | *Oppenheimer*, *The Mandalorian* | Rhythm and thematic identity |

**Primary study:** *Score: A Film Music Documentary* (Matt Schrader).

**Investigate:** Music spotting, motifs, arrangement, tempo, instrumentation, silence, transitions and masking of narration. Study abstract compositional techniques; do not reproduce protected melodies or request soundalike tracks of specific artists.

**Skill deliverables:** Spotting sheet, emotional cue map, original music briefs, music asset requests, variation and loop plans, selection rubric and licence review handoff.

### 13 — Sound Designer

**Mission:** Make environments, mechanisms and visual events feel believable and intelligible.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Ben Burtt | *Star Wars*, *WALL-E* | Inventing believable sounds for mechanisms |
| Walter Murch | *Apocalypse Now* | Sound as a storytelling layer |
| Randy Thom | *The Incredibles*, *The Iron Giant* | Designing picture and sound together |
| Gary Rydstrom | *Jurassic Park*, *Terminator 2* | Layering and constructing effects |
| Richard King | *Inception*, *Dunkirk* | Scale, impact and immersive sound |

**Primary study:** *Making Waves: The Art of Cinematic Sound* (Midge Costin).

**Investigate:** Foley, ambience, perspective, layering, sonic metaphors, selective silence, procedural audio and speech intelligibility. Make clear when a sound is an illustrative sonification rather than a literal recording of a phenomenon.

**Skill deliverables:** Sound spotting sheet, event-to-asset map, ambience and SFX briefs, gain/pan guidance, procedural versus generated asset decision rules and sound review rubric.

### 14 — Film Editor

**Mission:** Transform individual shots and audio into a coherent, emotionally effective film.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Walter Murch | *The English Patient* | Rule of Six and emotional editing |
| Thelma Schoonmaker | *Goodfellas*, *The Irishman* | Rhythm and narrative compression |
| Anne V. Coates | *Lawrence of Arabia* | Match cuts and visual transitions |
| Joe Walker | *Arrival*, *Dune* | Nonlinear storytelling and atmospheric pacing |
| Dede Allen | *Bonnie and Clyde* | Dynamic editing and expressive continuity |

**Primary study:** Walter Murch, *In the Blink of an Eye*.

**Investigate:** Cut motivation, rhythm, montage, visual continuity, J-cuts and L-cuts, audio-led editing, information density and revision economy.

**Skill deliverables:** Editable timeline decisions, cut rationale, transition plan, assembly review, revision requests and final editorial checklist. Technical timeline execution belongs to the editing tools, not the skill.

### 15 — Colourist

**Mission:** Preserve consistent colour management, visual hierarchy and cinematic look.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Stefan Sonnenfeld | Company 3 | Cinematic look development |
| Jill Bogdanowicz | *Joker*, *John Wick* | Emotional colour and contrast |
| Walter Volpatto | Feature-film grading | Natural contrast and professional workflows |
| Cullen Kelly | Colour science education | Repeatable colour-managed grading |
| Darren Mostyn | Broadcast colour grading | Correction and finishing |

**Investigate:** Colour spaces, transfer functions, display transforms, exposure, contrast, palette continuity, grading order and LUT limitations. Preserve diagram readability; verify renderer and export colour handling before choosing a transform.

**Skill deliverables:** Colour pipeline specification, scene look targets, palette checks, continuity review and export validation rules.

### 16 — Quality Reviewer

**Mission:** Critically evaluate educational clarity, filmmaking quality and readiness for release.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| David Bordwell | *Film Art* | Systematic analysis of cinematic form |
| Kristin Thompson | Film studies | Narrative structure and stylistic consistency |
| Roger Ebert | Film criticism | Audience experience and emotional effectiveness |
| Tony Zhou | Every Frame a Painting | Frame-level filmmaking analysis |
| Taylor Ramos | Every Frame a Painting | Visual storytelling and editorial analysis |

**Primary study:** *Film Art: An Introduction* (Bordwell and Thompson, with Jeff Smith in newer editions) and Every Frame a Painting.

**Investigate:** Story clarity, shot-level evidence, form versus content, continuity, comprehension, actionable feedback and severity assessment.

**Skill deliverables:** Timecoded review, editorial rubric, defect list, prioritized revision requests and release recommendation. Missing frames, clipping and invalid timecodes require deterministic tests; subjective judgment is not a replacement.

### 17 — Publishing Strategist

**Mission:** Package and distribute excellent educational content without misleading viewers.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Paddy Galloway | YouTube strategy | Topic selection, packaging and retention |
| Derral Eves | *The YouTube Formula* | Audience development and channel strategy |
| Chucky Appleby | MrBeast | Thumbnail development and testing |
| Jake Thomas | Creator Hooks | Titles and curiosity-driven packaging |
| Jimmy Donaldson | MrBeast | Idea selection and communication of concepts |

**Primary study:** Derral Eves, *The YouTube Formula*.

**Investigate:** Viewer promise, title/thumbnail alignment, honest curiosity, playlist structure, metadata, release experiments and platform policy. Verify platform rules against current official guidance; creator advice is not policy.

**Skill deliverables:** Packaging brief, title alternatives, thumbnail concepts, description and chapter draft, release checklist, experiment plan and human publication approval request.

### 18 — Audience Analyst

**Mission:** Convert audience behaviour into testable production improvements.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Todd Beaupré | YouTube Discovery & Growth | Recommendation systems and audience behaviour |
| Paddy Galloway | Creator analytics | Retention analysis and experiments |
| Derral Eves | YouTube strategy | Channel optimization |
| Avinash Kaushik | Digital analytics | Meaningful metrics and experimentation |
| Rene Ritchie | YouTube creator education | Platform insights and metric interpretation |

**Primary study:** [YouTube Studio and official creator help](https://support.google.com/youtube/).

**Investigate:** CTR, audience retention, average view duration, traffic sources, returning viewers, sample-size limitations, causal uncertainty and experiment design. Do not infer why a viewer left solely from a retention dip.

**Skill deliverables:** Metric dictionary, episode performance report, hypotheses linked to timecodes, prioritized experiments and feedback into the next production.

### 19 — Scientific Visualization (proposed additional core skill)

**Mission:** Render complex or invisible mechanisms accurately, intuitively and beautifully. This specialization is particularly important for The Hidden Machine and code-driven educational animation.

The original discussion proposed this skill and a wider pool of experts; the following five-person shortlist is a new editorial selection for this document, not a previously locked roster.

| Practitioner | Reference work / context | Study focus |
|---|---|---|
| Grant Sanderson | 3Blue1Brown | Mathematical intuition and programmatic animation |
| Drew Berry | Molecular and cellular animation | Evidence-informed visualization of invisible biology |
| David Macaulay | *The Way Things Work* | Explaining mechanisms and engineering through cutaways |
| Edward Tufte | *The Visual Display of Quantitative Information* | Information design, comparison and visual integrity |
| Bret Victor | Explorable explanations and interactive visual thinking | Direct manipulation, conceptual models and visual reasoning |

**Primary study:** [Drew Berry — Animations of Unseeable Biology](https://www.ted.com/talks/drew_berry_animations_of_unseeable_biology), [3Blue1Brown](https://www.3blue1brown.com/), [Bret Victor's public work](https://worrydream.com/).

**Investigate:** Mechanism decomposition, abstraction, causal relationships, scale transitions, visual metaphor, units, legends, representation uncertainty and comprehension testing.

**Skill deliverables:** Visual model specification, claim-to-visual map, scale and abstraction policy, diagram grammar, misconception checks, annotated examples and accuracy review rubric.

### Wider educational visualization reference pool

| Reference | Focus |
|---|---|
| Hans Rosling | Animated statistics and comparison |
| Henry Reich | Scientific simplification |
| Freya Holmér | Mathematical and geometric visualization |
| Neil Halloran | Data-driven cinematic documentaries |
| Charles and Ray Eames | Scale, perspective and visual education |
| CGP Grey | Abstract systems and visual simplification |
| Philipp Dettmer | Animated scientific communication |

These supplementary references complement the five primary practitioners and may be promoted after review. The goal is usefulness, not celebrity prestige.

## 3. Research methodology — mandatory for every skill

The agent must study professional practice, not create personality simulations. Each recommendation needs a traceable basis, a stated scope and a testable application.

### 3.1 Study cycle

| Step | Activity | Required output |
|---|---|---|
| 1 | Collect primary material: interviews, books, lectures, commentary and behind-the-scenes discussions | Annotated source register |
| 2 | Examine selected works and sequences | Timecoded or page-referenced case studies |
| 3 | Identify repeatable techniques and documented reasoning | Individual methodology and principle cards |
| 4 | Compare the five practitioners | Comparative analysis with agreements, disagreements and trade-offs |
| 5 | Separate transferable principles from stylistic preferences | Synthesized studio methodology |
| 6 | Translate each useful principle into a decision, workflow, parameter or tool contract | Engine-compatible techniques and decision trees |
| 7 | Define how success and failure will be measured | Evaluation rubric and regression cases |
| 8 | Apply the skill to the pilot, inspect the actual results and revise | Test renders or other relevant outputs, review report and updated skill |

### 3.2 Evidence standard

1. Prioritize firsthand statements, official credits, published professional material, reputable interviews and well-supported scholarly or technical literature.
2. Record the source title, creator, publisher, publication date (if known), URL or edition, access date and the exact relevant page or timecode where possible.
3. Distinguish three categories: **documented practitioner method**, **our observational inference**, and **studio-specific adaptation**. Never present an inferred motive or technique as a direct practitioner statement.
4. Verify credits, technical facts and disputed interpretations independently. Prefer at least two independent credible sources for high-impact or contested claims.
5. If a book, course or film is not accessible, mark the relevant study as incomplete. Do not invent quotations, page numbers, timestamps or claim to have watched material that was not examined.
6. Summarize in original language and link to legitimate sources. Do not copy copyrighted books, courses, scripts, frames, soundtracks or large source excerpts into the skill library without suitable rights.
7. Record counterexamples and limitations. A technique that succeeds in a fiction feature may not succeed in a five-minute educational explainer.
8. Log unresolved questions and the next evidence required. Research is not complete merely because a long report exists.

### 3.3 Minimum research package per practitioner

- A short professional profile and verified relevant credits.
- An annotated register of at least three credible sources where accessible, including primary material when available.
- At least two documented case studies or method examples where accessible.
- A methodology summary that separates evidence from interpretation.
- At least five candidate principles, including limits and counterexamples.
- A relevance assessment for Track 1 and Track 2.
- An application exercise using a representative studio scene or production decision.
- Open questions, access limitations and confidence labels.

These are starting research targets, not permission to pad reports with weak sources. If the evidence is insufficient, mark the practitioner study as partial and explain why. Replace a roster member only after documenting the rationale and obtaining studio approval.

### 3.4 Principle card template

```yaml
principle_id: CIN-001
skill: cinematographer
status: hypothesis # hypothesis | supported | validated | rejected
name: Motivated camera movement
practitioner_references: [] # verified research IDs, not unsupported attribution
source_refs: []
evidence_type: studio_adaptation
purpose: Direct attention toward information that matters to the current beat.
when_to_use:
  - A spatial relationship cannot be clearly communicated in the current framing.
when_to_avoid:
  - The movement distracts from a diagram or interferes with reading.
inputs:
  - narrative_beat
  - subject_bounds
  - adjacent_shots
  - engine_capabilities
outputs:
  - proposed_camera_plan
  - justification
engine_mapping: pending_repository_inspection
failure_modes:
  - needless_motion
  - obscured_labels
  - spatial_disorientation
evaluation:
  method: Compare a static and a motivated-motion version of the same shot.
  acceptance: Choose the version that communicates the relationship more clearly.
```

This example is a proposed studio decision rule, not a quotation or independently verified attribution to any practitioner. Use the existing repository's schema conventions when implementing it.

## 4. Comparative synthesis

For every skill, compare all five master studies before writing the production-ready skill. Organize the comparison around specific decisions, not biographical summaries.

### Comparative analysis template

| Question | Evidence from practitioner A–E | Agreement / conflict | Implication for The Grand How | Test |
|---|---|---|---|---|
| When is this technique appropriate? | Source-linked observations | Record differences | Choose context-dependent rule | Representative scene |
| What quality does it improve? | Documented or observed outcomes | Distinguish fact from inference | Define expected benefit | Review against baseline |
| What does it cost? | Time, attention, rendering or complexity | Identify trade-offs | Fit local hardware and schedule | Benchmark |
| When does it fail? | Exceptions or counterexamples | Preserve uncertainty | Define contraindications | Failure-case test |

For example, the cinematography study should compare simplicity and motivated composition (Deakins), spatial immersion (Lubezki), scale and perspective (Hoytema), selective visibility (Willis), and emotional lighting (Hall). These are study hypotheses to investigate, not exhaustive descriptions of their styles.

A useful synthesized decision framework would be:

```text
Narrative purpose
  -> Viewer attention target
  -> Subject and environment
  -> Shot size and perspective
  -> Camera position and movement
  -> Lighting and composition
  -> Continuity with adjacent shots
  -> Engine feasibility
  -> Rendered shot evaluation
```

Do not optimize for movement, complexity or spectacle by default. A stationary camera can be more effective than an elaborate move. The same principle applies to sound, music, transitions and effects.

## 5. Skill package architecture

The following tree is a proposal. Inspect the current studio repository and preserve working engines and conventions. If the coding agent uses an established agent-skill discovery directory, place or link skill entry points there as appropriate. Do not assume this proposed directory is automatically discoverable.

```text
ai-animation-studio/
├── skills/
│   ├── executive-producer/
│   ├── producer/
│   ├── researcher/
│   ├── fact-checker/
│   ├── screenwriter/
│   ├── creative-director/
│   ├── art-director/
│   ├── cinematographer/
│   ├── storyboard-artist/
│   ├── animation-director/
│   ├── voice-director/
│   ├── music-director/
│   ├── sound-designer/
│   ├── film-editor/
│   ├── colourist/
│   ├── quality-reviewer/
│   ├── publishing-strategist/
│   ├── audience-analyst/
│   └── scientific-visualization/       # proposed nineteenth skill
├── engines/                           # preserve existing implementations
├── orchestrator/
├── schemas/
├── brands/
├── knowledge/
├── assets/
├── productions/
├── workflows/
└── tests/
```

### 5.1 Internal structure of each skill

```text
skills/<skill-id>/
├── SKILL.md                            # concise operational entry point
├── research/
│   ├── <practitioner-01>/
│   │   ├── sources.md
│   │   ├── methodology.md
│   │   ├── case-studies.md
│   │   └── extracted-principles.md
│   ├── <practitioner-02>/
│   ├── <practitioner-03>/
│   ├── <practitioner-04>/
│   └── <practitioner-05>/
├── synthesis/
│   ├── comparative-analysis.md
│   ├── universal-principles.md
│   ├── conflicting-approaches.md
│   └── studio-methodology.md
├── knowledge/                          # domain reference notes
├── workflows/                          # step-by-step procedures
├── decision-trees/                     # contextual selection logic
├── techniques/                         # reusable technique cards
├── engine-reference/                   # verified capabilities and limitations
├── templates/                          # structured outputs
├── examples/                           # studio-authored examples
├── evaluation/                         # rubrics and failure definitions
└── tests/                              # fixtures, benchmark results, regression cases
```

Create folders only when they contain useful material. Avoid empty scaffolding and duplicated generic instructions. Each `SKILL.md` must use progressive disclosure: load only the knowledge and techniques relevant to the current task rather than every research note at once.

### 5.2 SKILL.md entry-point template

```markdown
---
name: cinematographer
description: Plans motivated virtual-camera shots, composition, depth and visual continuity for animated productions. Use when planning or reviewing shot framing, camera motion or perspective.
---

# Cinematographer

## Purpose and scope
[What decisions this skill owns; what it delegates.]

## Inputs and prerequisites
[Required production data, brand context, upstream approvals and capability checks.]

## Workflow
[Ordered, actionable steps with decision gates.]

## Decision rules
[Short, evidence-linked rules; load deeper references when needed.]

## Output contract
[Existing schema, required fields, artifact paths, failure behavior.]

## Engine constraints
[Read the verified capability reference; never invent unsupported controls.]

## Quality checks
[Rubric and blocking defects.]

## Escalation
[When to request clarification, a new render, research or human approval.]

## References
[Relative paths to the studio's own distilled research and technique cards.]
```

Adapt the metadata to the actual agent runtime. The example is not a guarantee of runtime compatibility.

### 5.3 Separate brand identity from professional knowledge

```text
brands/the-grand-how/
├── brand-identity.md
├── visual-style.md
├── storytelling-philosophy.md
├── typography.json
├── colour-palette.json
├── voice-identity.json
├── musical-identity.md
├── editorial-standards.md
└── series/the-hidden-machine/
    ├── series-bible.md
    ├── visual-language.md
    ├── narrative-structure.md
    └── season-01.json
```

Keep universal filmmaking principles in skills, approved channel preferences in brand and series bibles, and episode-specific decisions in the production workspace. This lets future original-IP productions use the same filmmaking skills without inheriting the explainer channel's aesthetic.

## 6. Research waves and priorities

| Wave | Skills | Goal |
|---|---|---|
| 1 — Story and understanding | Researcher, Fact Checker, Screenwriter, Scientific Visualization | Truth, clarity, and educational comprehension |
| 2 — Visual filmmaking | Creative Director, Art Director, Cinematographer, Storyboard Artist, Animation Director | Cinematic and intelligible visuals |
| 3 — Audio filmmaking | Voice Director, Music Director, Sound Designer | Immersive, intelligible, consistent audio |
| 4 — Post-production | Film Editor, Colourist, Quality Reviewer | Coherent professional finishing |
| 5 — Studio operations | Executive Producer, Producer, Publishing Strategist, Audience Analyst | Sustainable production and improvement |

Use lightweight producer and executive-producer functions from day one to manage scope, even though their exhaustive studies are scheduled in Wave 5. Likewise, apply basic editorial, technical and rights review from the first prototype; do not wait for the full Wave 4 skill library.

**First assignment: Researcher skill.** Complete its five individual studies, comparison, synthesis and pilot application before declaring that skill mature. Do not block the pilot until every study position is complete. Build only the minimum validated creative capability needed for the next production checkpoint and deepen the research in subsequent iterations.

## 7. Initial learning curriculum and reference starting points

These are candidate references for legitimate acquisition or online research, not a claim that the studio has read or viewed them. Confirm the correct editions, authors, credits and current availability. No purchased learning resource is a mandatory dependency; use credible publicly accessible alternatives where possible.

| Resource | Author / creator | Department |
|---|---|---|
| *Creativity, Inc.* | Ed Catmull with Amy Wallace | Production |
| *Connections* | James Burke | Research |
| *The Chicago Guide to Fact-Checking* | Brooke Borel | Fact-checking |
| *Verification Handbook* | Craig Silverman (editor) and contributors | Fact-checking |
| SIFT methodology | Mike Caulfield | Source evaluation |
| *The Clues to a Great Story* | Andrew Stanton | Screenwriting |
| *Story* | Robert McKee | Screenwriting |
| *Dream Worlds* | Hans Bacher | Art direction |
| Team Deakins podcast | Roger and James Deakins | Cinematography |
| *Framed Ink* | Marcos Mateu-Mestre | Storyboarding |
| *The Animator's Survival Kit* | Richard Williams | Animation |
| 3Blue1Brown | Grant Sanderson | Scientific visualization |
| *Animations of Unseeable Biology* | Drew Berry | Scientific visualization |
| *The Way Things Work* | David Macaulay and collaborators, depending on edition | Mechanism visualization |
| *The Visual Display of Quantitative Information* | Edward Tufte | Information design |
| *Score: A Film Music Documentary* | Matt Schrader | Music direction |
| *Making Waves: The Art of Cinematic Sound* | Midge Costin | Sound design |
| *In the Blink of an Eye* | Walter Murch | Film editing |
| *Film Art: An Introduction* | David Bordwell, Kristin Thompson, Jeff Smith (newer editions) | Quality review |
| Every Frame a Painting | Tony Zhou and Taylor Ramos | Filmmaking analysis |
| *The YouTube Formula* | Derral Eves | Publishing |
| YouTube official creator documentation | YouTube | Publishing and analytics |

### Online starting points

- [Global Investigative Journalism Network](https://gijn.org/) — investigative methods and verification resources.
- [Andrew Stanton's TED talk](https://www.ted.com/talks/andrew_stanton_the_clues_to_a_great_story) — storytelling.
- [Team Deakins](https://teamdeakins.libsyn.com/) — professional filmmaking discussions.
- [3Blue1Brown](https://www.3blue1brown.com/) — visual mathematics and explanation.
- [Drew Berry's TED talk](https://www.ted.com/talks/drew_berry_animations_of_unseeable_biology) — visualization of invisible biology.
- [Bret Victor's public work](https://worrydream.com/) — explorable explanations and design.
- [Every Frame a Painting](https://www.youtube.com/@everyframeapainting) — film analysis.
- [Company 3](https://www.company3.com/) — professional colour and finishing context.
- [YouTube Help](https://support.google.com/youtube/) — official platform rules and metrics.
- [Manim Community documentation](https://docs.manim.community/) — supplementary technical reference for mathematical animation, not a new engine requirement.

These links are reference starting points, not a completed source bibliography. The research agent must verify the precise source pages and relevant passages during each individual study.

## 8. Production workflow and shared contracts

```text
Producer -> Researcher -> Fact Checker -> Screenwriter
    -> Creative Director -> Art Director + Cinematographer
    -> Storyboard Artist + Animation Director + Scientific Visualization
    -> Voice Director + Music Director + Sound Designer
    -> Production orchestrator + existing generation engines
    -> Film Editor + Colourist -> Quality Reviewer + Fact Checker
    -> Human approval -> Publishing Strategist -> Audience Analyst
```

The workflow is iterative. A failed visualization can trigger research corrections, a new storyboard or a re-render. A rejected voice performance can trigger a segmented retake. An editor can request new shots. The orchestrator must invalidate only affected downstream outputs and preserve unaffected approved assets.

### Required handoff artifacts

| Artifact | Primary owner | Required content |
|---|---|---|
| Episode brief | Producer | Objective, viewer promise, scope, budget, constraints |
| Research dossier and claim ledger | Researcher / Fact Checker | Evidence, uncertainty, accepted and rejected claims |
| Narrative treatment and script | Screenwriter | Beats, spoken text, claim links, pronunciation, intended duration |
| Creative treatment | Creative Director | Visual and sonic intent, sequence-level decisions |
| Scene and shot plan | Storyboard / Cinematography / Art / Animation | Scene IDs, camera, visual components, animation, dependencies, transitions |
| Scientific visualization plan | Scientific Visualization | Models, scale, simplification, evidence and visual accuracy checks |
| Voice performance plan | Voice Director | Approved voice ID, segments, direction, retakes |
| Music and sound cue sheets | Music Director / Sound Designer | Cue IDs, time anchors, assets, levels, rights |
| Editable timeline | Film Editor / orchestrator | Frame/sample timing, cuts, tracks, assets, versioning |
| Grade and finishing plan | Colourist | Colour pipeline, look targets and export checks |
| Review and release report | Quality Reviewer / Fact Checker | Timecoded issues, technical results, claim review, rights, human approval |
| Publication package | Publishing Strategist | Title, thumbnail, description, chapters, disclosures, playlist |
| Performance report | Audience Analyst | Metrics, hypotheses, next experiments |

Exact JSON schemas and paths should be established in `PRODUCTION_SCHEMA.md` or the existing equivalent. All identifiers should remain stable across revisions. Record schema version, producer skill version, source references, upstream artifact versions, approval status and generated asset IDs. Engine-facing instructions must be validated against supported primitives before execution.

Narration timing must come from final generated audio or measured alignment, not assumed reading speed. Avoid promising precise timing or camera features that the renderer does not support. The timeline should support scene-local and episode-global timing, with a single authoritative conversion between frames and audio samples.

## 9. Pilot application — The Hidden Machine S01E01

**Working title:** What Actually Happens When You Send a Message?

**Objective:** Produce a coherent and accurate cinematic explainer about a representative internet messaging journey. Clearly distinguish the chosen example from alternative network routes, app architectures and messaging protocols. Avoid implying that every message crosses an ocean, every service uses the same servers, or every protocol has identical encryption behaviour.

### First vertical slice (30–60 seconds)

1. Research a specific messaging scenario, with authoritative technical sources and a claim ledger.
2. Write a concise opening that establishes a relatable action and a meaningful question.
3. Design an annotated visualization of the first mechanism (e.g., user action, digital representation and local network transmission).
4. Plan shots, camera movement, labels and scale transitions using only confirmed engine capabilities.
5. Generate a consistent original Qwen narration segment, then obtain its actual timing.
6. Select or generate a narration-friendly BGM cue and a few deliberate effects. Confirm applicable rights before using them in release assets.
7. Render a short animatic, review clarity, revise and render the polished prototype.
8. Assemble an editable timeline and verify synchronization, audio quality, readability and accuracy.
9. Conduct human review. Record what worked, what failed and which skill or engine improvements are needed.

### Prototype success criteria

- The audience can describe the main mechanism after watching the sequence once.
- The visuals support the spoken explanation rather than decorate it.
- Each shot has a purpose, labels remain readable and motion does not obscure information.
- Voice identity and delivery are consistent; audio supports the story without masking speech.
- No unapproved factual claims, unlicensed assets or fabricated source references.
- The complete pipeline runs on the actual laptop, with recorded time, peak GPU memory, peak RAM and failure conditions.
- A single segment or shot can be regenerated without rebuilding unrelated approved outputs.
- Human studio owner approves the quality before expanding to the complete episode.

## 10. Evaluation and maturity gates

### 10.1 Skill lifecycle

| Stage | Meaning | Exit evidence |
|---|---|---|
| R0 — Scoped | Mission, practitioner roster and research questions defined | Approved study brief |
| R1 — Researched | Individual source-linked studies complete or gaps recorded | Five study dossiers and evidence register |
| R2 — Synthesized | Comparative principles and limitations identified | Synthesis and proposed studio decision rules |
| R3 — Operational | Entry point, workflows, templates and verified engine contract exist | Runnable/reviewable skill package |
| R4 — Tested | Skill applied to a production slice or appropriate fixture | Test artifacts, baseline comparison and review |
| R5 — Approved | Human owner accepts quality, scope and known limitations | Versioned approval record |
| R6 — Maintained | Revisions based on production and audience feedback | Changelog and regression results |

Do not promote a skill to R5 just because the agent generated all the Markdown files.

### 10.2 Proposed review rubric

Score each applicable dimension from 1 (unacceptable) to 5 (excellent). Mark irrelevant dimensions N/A and explain. Reviewers should identify specific evidence for every score.

| Dimension | Weight | Question |
|---|---:|---|
| Evidence and factual integrity | 25% | Are decisions supported and claims accurate? |
| Domain judgment | 20% | Does the skill choose the right technique for the context? |
| Educational or narrative clarity | 20% | Does it improve comprehension and storytelling? |
| Technical feasibility | 15% | Are the decisions executable with current tools and hardware? |
| Reusability and consistency | 10% | Can another agent reproduce the workflow across episodes? |
| Evaluation and revision quality | 10% | Are success, failure and corrective actions defined? |

Suggested initial gate: weighted score of at least 4/5 over applicable dimensions, no applicable dimension below 3, and no unresolved blocking defects. These are internal proposed targets, not externally validated benchmarks. Adjust after pilot testing and human calibration; renormalize weights when dimensions are N/A.

### 10.3 Blocking defects

- Materially false or misleading factual/visual claims.
- Fabricated citations, unsupported practitioner attribution or unauthorized copying.
- Unresolved rights or consent issue for an asset intended for publication.
- Instructions that cannot be executed using confirmed engine capabilities and have no feasible alternative.
- Incorrect synchronization, invalid outputs, clipping or other technical failures that prevent intended use.
- Missing required human approval for publication.

The quality reviewer must report blockers independently of the numerical score. A high average score cannot override a blocking defect.

### 10.4 Tests and review

Use deterministic tests for schemas, file formats, frame counts, timestamps, missing assets, signal clipping and loudness checks. Use creative review for shot motivation, visual hierarchy, storytelling, voice performance, colour consistency and sound balance. For research and publishing skills, tests may be written fixtures, claim-verification exercises or controlled comparisons instead of video renders.

Maintain at least one strong example, one failure case and one regression fixture for each operational skill. Document changes in observed quality rather than treating AI self-scoring as proof of improvement. When possible, have a human review anonymized A/B comparisons and explain the preference.

## 11. Execution instructions for the research and coding agent

1. Inspect the actual repository, existing engine specifications (`VOICE_ENGINE.md`, `AUDIO_ENGINE.md`), available agent skill mechanism, schemas, production workspaces and test commands. Preserve existing working paths and interfaces.
2. Create a skill registry with 18 core skills and the proposed Scientific Visualization specialization. Record owner, dependencies, research stage, skill version and approval status.
3. Establish minimal production and evidence contracts; reuse existing schemas. Do not implement a new multi-agent framework or rewrite the video engine to accommodate the research archive.
4. Start Wave 1 with the Researcher skill. Build the five practitioner source inventories, studies, comparison and synthesized workflows. Explicitly mark inaccessible or incomplete evidence.
5. Produce a concise operational `SKILL.md` supported by deeper source-linked notes, principle cards and examples. Make the skill discoverable using the actual agent runtime's conventions.
6. Apply the skill to S01E01 and review the resulting research dossier. Add independent Fact Checker, Screenwriter and Scientific Visualization passes as their minimum viable capabilities become available.
7. Continue through Waves 2–4 while developing the integrated 30–60 second prototype. Develop deeper skills in response to actual production requirements.
8. Run engine benchmarks and validate current commercial-use and disclosure rules before relying on generated audio in a release. Keep compliant fallback assets available.
9. Log unresolved issues, failures, scope changes and human approvals. Do not silently mark research complete, simulate unavailable outputs or publish without explicit approval.
10. After the prototype passes review, complete the full pilot and use production results to prioritize further research. Develop Wave 5 into repeatable operations as real performance data becomes available.

### Definition of done for the master study programme

- [ ] All 18 original skill rosters preserved; any changes justified and approved.
- [ ] Scientific Visualization evaluated and accepted or rejected as a nineteenth skill.
- [ ] Each selected practitioner has a source-linked study dossier and documented evidence gaps.
- [ ] Every operational skill has a comparative synthesis, actionable workflow, output contract and review rubric.
- [ ] The skills reference actual engine capabilities, not speculative APIs.
- [ ] Brand and series knowledge is separate from transferable professional knowledge.
- [ ] Cross-skill handoffs are validated through a shared production contract.
- [ ] A real cinematic prototype demonstrates the end-to-end workflow.
- [ ] Independent fact-checking, technical validation, rights checks and human review are in place.
- [ ] Skill versions and test results are recorded; lessons feed back into the next production.

## 12. Scope and limitations of this document

This document consolidates the previously proposed study programme into an implementation-oriented curriculum. It is not a completed scholarly survey, a verification of all professional credits, or a claim that these practitioners objectively outrank everyone else in their fields. The five-person Scientific Visualization roster, minimum research targets, stage gates and weighted rubric are new proposed implementation decisions. They should be reviewed against actual production needs.

The source list is a starting bibliography; direct links and books must be checked during research. The present document does not claim to have individually studied all 95 positions or inspected the current repository. It does not authorize use of copyrighted material or unauthorized voice likenesses. The audio models' local performance and licensing must still pass their respective production gates.

The immediate goal is not to finish a film school before making a film. It is to build a film school that improves with every film the studio makes.

**The Grand How — Everything has a how.**
