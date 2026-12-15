# Production handoff and review

## Choose the handoff

Use the smallest artifact that can answer the current production question. Track dependencies with stable IDs and revisions across the applicable handoffs. Section 8 of the [Master Study Programme](../../../STUDIO_SKILLS_MASTER_STUDY.md) lists owners and expected contents.

| From → to | Carry forward |
| --- | --- |
| Producer → research and writing | Brief, audience promise, scope, feasibility, and budget |
| Research and fact check → script and visuals | Sources, claim IDs and decisions, causal mechanism, qualifiers, and simplifications |
| Writing and creative direction → shots | Beat IDs, narration and pronunciation, claim and visual model links, shot intent, scene and asset IDs, and feasible camera or animation controls |
| Voice, music and sound → timeline | Reviewed voice revision, exact source WAV, caption or word timing, cue and event IDs, asset rights, and levels |
| Edit and colour → review | Editable timing, cuts, grade and export plan, edition and dependency versions, and rendered proof |
| Review → owner and publication | Timecoded blockers, claim and asset rights review, technical results, release decision, then packaging and audience feedback |

For new handoff files use an explicit schema version and record the producing role or skill version, the artifact ID and revision, upstream artifact references, source IDs, generated asset IDs, and review status. Use the existing engine schema for an executable job. Confirm which fields it accepts before passing it through.

## Time a slice

- Plan each beat in seconds, with what the audience should understand and what changes on screen. Lock the narration take and measure anchors against that file. Record speech in samples or verified aligned times.
- Resolve cuts and important visual actions to frames once. Use stable event IDs so sound cues reference the same frame. Record the frame rate, sample rate, and conversion rule with the timeline. Keep timing consistent across scene and episode coordinates. If the WAV changes, re-align the affected timing.
- Check the actual artifact for semantic sync as well as technical sync. In the Hidden Machine fixture, the original notification was early even though mux timing was valid. The revised cut aligns the phone highlight and ping on frame 120 at 24 fps with the measured “lights up” anchor at 5.003 seconds. If available in the checkout, see `docs/checkpoints/tgh-audio-spotting.md` for the prototype evidence.

## Confirm capabilities and review

Read the relevant renderer, voice or audio command and its latest verified checkpoint in the current checkout. The explainer prototype uses Python graphics and FFmpeg. Its audio cue sheets can specify rational frame rate, program duration, and frame-based events. Where available, consult `docs/decisions/tgh-audio-engine.md`, `docs/checkpoints/tgh-voice-v1.md`, or `docs/checkpoints/2026-12-13-blender-camera-smoke.md` for the relevant prototype. Distinguish what ran on the laptop from proposed replacements and creative targets. Record failed and untested capabilities with a feasible alternative.

Review a 30–60 second pilot slice for comprehension, accuracy, motivation of shots, readable labels, consistent voice, and sound balance. Use deterministic checks for paths, checksums, media validity, timings, clipping, and the appropriate output profile. Record resource use, defects, revision requests, and the independent fact and rights checks. For maturity reviews, apply the study programme's weighted rubric to applicable dimensions and report blocking defects separately. Use a human playback review for creative approval and obtain explicit authorization for publication.
