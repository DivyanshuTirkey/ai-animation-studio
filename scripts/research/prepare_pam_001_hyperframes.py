"""Prepare a data-bound HyperFrames lookup benchmark or timed scene."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from scripts.research.render_pam_001_lookup_preview import binding


DEFAULT_TIMING = {
    "context": 0.2, "input": 0.9, "tokens": 1.3, "selected": 2.4,
    "id": 3.1, "table": 4.2, "row": 5.1, "vector": 6.1,
}


def prepare(trace_dir: Path, project_dir: Path, *, duration: int = 10,
            timing: dict[str, float] | None = None) -> dict:
    timing = DEFAULT_TIMING.copy() if timing is None else timing.copy()
    if type(duration) is not int or duration < 8 or set(timing) != set(DEFAULT_TIMING):
        raise ValueError("invalid lookup duration or timing keys")
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) or
           not 0 <= value <= duration - 0.8 for value in timing.values()):
        raise ValueError("lookup animation timing outside duration")
    if timing["row"] < timing["table"] or timing["vector"] < timing["row"]:
        raise ValueError("lookup reveal order is invalid")
    scene = binding(trace_dir)
    project_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for row in scene["occurrences"]:
        label = html.escape(row["source_span"].replace(" ", "·"))
        selected = row["position"] == scene["selected_position"]
        css_class = "token selected" if selected else "token"
        rows.append(
            f'<div class="{css_class}" id="token-{row["position"]}">'
            f'<span>{row["position"]:02d}</span><strong>{label}</strong></div>'
        )
    values = scene["visible_values"]
    first_line = "&nbsp; ".join(f"{value:+.3f}" for value in values[:4])
    second_line = "&nbsp; ".join(f"{value:+.3f}" for value in values[4:])
    markup = r'''<!doctype html>
<html lang="en" data-resolution="landscape">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1920, height=1080" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
  <style>
    :root { --paper:#F1E8D5; --ink:#172923; --signal:#C45B39; --cobalt:#365BD4; --grey:#9CAFB0; }
    * { box-sizing:border-box; }
    html,body { margin:0; width:1920px; height:1080px; overflow:hidden; background:var(--paper); }
    #root { position:relative; width:1920px; height:1080px; color:var(--ink); font-family:"DejaVu Sans",sans-serif; }
    .film { position:absolute; inset:0; }
    h1 { position:absolute; left:100px; top:67px; margin:0; font-size:68px; font-weight:500; }
    .question { position:absolute; left:103px; top:160px; font-size:36px; }
    .context { position:absolute; left:105px; top:223px; font-size:28px; color:var(--cobalt); }
    .status { position:absolute; left:104px; top:266px; font-size:28px; }
    .panel { position:absolute; border:3px solid var(--ink); border-radius:24px; }
    .panel h2 { margin:0; font-size:36px; font-weight:400; }
    #input { left:94px; top:305px; width:486px; height:530px; padding:29px; }
    .token { display:flex; align-items:center; height:74px; margin-top:14px; padding:0 19px; gap:24px; border-radius:12px; font-size:30px; }
    .token:first-of-type { margin-top:33px; }
    .token strong { font-weight:400; }
    .token.selected { background:var(--signal); color:var(--paper); }
    .legend { position:absolute; left:29px; bottom:29px; font-size:28px; }
    #idpanel { left:742px; top:438px; width:388px; height:264px; padding:28px 32px; }
    #idpanel .number { margin-top:39px; font-size:68px; color:var(--cobalt); line-height:1; }
    #idpanel .foot { margin-top:21px; font-size:28px; }
    #table { left:1265px; top:305px; width:555px; height:530px; padding:29px 36px; }
    #table .shape { margin-top:19px; font-size:28px; }
    #table .rule { margin-top:36px; height:2px; background:var(--grey); }
    #table .ellipsis { font-size:36px; margin-top:22px; }
    #row { margin:20px -9px 0; padding:15px 24px; height:88px; border-radius:12px; background:var(--signal); color:var(--paper); font-size:36px; }
    #table .last { margin-top:39px; }
    .arrow { position:absolute; top:567px; height:7px; background:var(--signal); }
    .arrow::after { content:""; position:absolute; right:-1px; top:-12px; border-left:27px solid var(--signal); border-top:16px solid transparent; border-bottom:16px solid transparent; }
    #arrow1 { left:597px; width:117px; }
    #arrow2 { left:1145px; width:99px; }
    #vector { position:absolute; left:420px; top:900px; width:1100px; }
    #vector .caption { font-size:36px; white-space:nowrap; }
    #vector .values { margin-top:10px; color:var(--cobalt); font:28px "DejaVu Sans Mono",monospace; white-space:nowrap; }
    #vector .values + .values { margin-top:4px; }
  </style>
</head>
<body>
  <main id="root" data-composition-id="main" data-start="0" data-duration="__DURATION__" data-width="1920" data-height="1080">
    <div id="film" class="film">
      <h1 id="title">AN INPUT TOKEN SELECTS ONE ROW</h1>
      <div class="question">What is intelligence?</div>
      <div class="context">PINNED SmolLM2-135M &nbsp;·&nbsp; POSITION 2</div>
      <div class="status">ENGINEERING BENCHMARK &nbsp;·&nbsp; REVIEW PENDING</div>
      <section class="panel" id="input"><h2>Input occurrences</h2>
        __TOKEN_ROWS__
        <div class="legend">· marks a source space</div>
      </section>
      <div class="arrow" id="arrow1"></div>
      <section class="panel" id="idpanel"><h2>Vocabulary ID</h2>
        <div class="number">__TOKEN_ID__</div><div class="foot">Index, not magnitude</div>
      </section>
      <div class="arrow" id="arrow2"></div>
      <section class="panel" id="table"><h2>Embedding table</h2>
        <div class="shape">49,152 × 576 &nbsp;·&nbsp; schematic</div><div class="rule"></div>
        <div class="ellipsis">…</div><div id="row">ROW __TOKEN_ID__</div><div class="ellipsis last">…</div>
      </section>
      <div id="vector"><div class="caption">Measured row values (rounded), dimensions 0–7 of 576</div>
        <div class="values">__VALUES_FIRST__</div><div class="values">__VALUES_SECOND__</div>
      </div>
    </div>
  </main>
  <script>
    const tl = gsap.timeline({paused:true});
    tl.fromTo(".question,.context,.status", {opacity:0,y:24}, {opacity:1,y:0,duration:0.6,stagger:0.12,ease:"power2.out"}, __T_CONTEXT__);
    tl.fromTo("#input", {opacity:0,x:-28}, {opacity:1,x:0,duration:0.6,ease:"power2.out"}, __T_INPUT__);
    tl.fromTo("#input .token:not(.selected)", {opacity:0,y:14}, {opacity:1,y:0,duration:0.35,stagger:0.17}, __T_TOKENS__);
    tl.fromTo("#input .selected", {opacity:0,scale:0.96}, {opacity:1,scale:1,duration:0.5,ease:"power2.out"}, __T_SELECTED__);
    tl.fromTo("#arrow1,#idpanel", {opacity:0,x:-18}, {opacity:1,x:0,duration:0.55,stagger:0.15}, __T_ID__);
    tl.fromTo("#arrow2,#table", {opacity:0,x:-18}, {opacity:1,x:0,duration:0.55,stagger:0.15}, __T_TABLE__);
    tl.fromTo("#row", {opacity:0,scaleX:0,transformOrigin:"left center"}, {opacity:1,scaleX:1,duration:0.6,ease:"power2.out"}, __T_ROW__);
    tl.fromTo("#vector", {opacity:0,y:24}, {opacity:1,y:0,duration:0.65,ease:"power2.out"}, __T_VECTOR__);
    window.__timelines["main"] = tl;
    tl.seek(0);
  </script>
</body>
</html>
'''
    markup = (
        markup.replace("__TOKEN_ROWS__", "\n        ".join(rows))
        .replace("__TOKEN_ID__", str(scene["selected_token_id"]))
        .replace("__VALUES_FIRST__", first_line)
        .replace("__VALUES_SECOND__", second_line)
        .replace("__DURATION__", str(duration))
    )
    for key, seconds in timing.items():
        markup = markup.replace(f"__T_{key.upper()}__", f"{seconds:.6f}")
    (project_dir / "index.html").write_text(markup, encoding="utf-8")
    record = {
        "benchmark_id": "PAM-VIS-B03",
        "status": "engineering_benchmark_unreviewed",
        "renderer": "hyperframes",
        "pinned_renderer_version": "0.10.46",
        "trace_sha256": scene["trace_sha256"],
        "validation_report_sha256": scene["validation_report_sha256"],
        "selected_token_id": scene["selected_token_id"],
        "visible_values": values,
        "frames": duration * 24,
        "fps": 24,
        "timing_seconds": timing,
        "resolution": [1920, 1080],
        "limitations": ["Fallback fonts; brand review pending.", "Uses external GSAP CDN as generated CLI template does."],
    }
    (project_dir / "benchmark_input.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-dir", type=Path, required=True)
    parser.add_argument("--project-dir", type=Path, required=True)
    args = parser.parse_args()
    record = prepare(args.trace_dir, args.project_dir)
    print(json.dumps({"status": record["status"], "trace_sha256": record["trace_sha256"]}))


if __name__ == "__main__":
    main()
