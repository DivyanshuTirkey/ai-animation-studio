"""Render a measured Scene 04 lookup frame for engineering review."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


PAPER = "#F1E8D5"
INK = "#172923"
SIGNAL = "#C45B39"
COBALT = "#365BD4"
GREY = "#9CAFB0"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binding(output_dir: Path) -> dict:
    trace_path = output_dir / "embedding_trace.json"
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    manifest = json.loads((output_dir / "trace_manifest.json").read_text(encoding="utf-8"))
    report_path = output_dir / "validation_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    trace_hash = sha256(trace_path)
    if (
        manifest.get("trace_sha256") != trace_hash
        or report.get("trace_sha256") != trace_hash
        or report.get("status") != "passed_unreviewed"
        or trace.get("embedding_table_shape") != [49152, 576]
        or trace.get("input_text") != "What is intelligence?"
    ):
        raise ValueError("Scene preview requires the matching validated measured trace")
    tokens = trace["tokens"]
    if len(tokens) != 4 or tokens[2].get("source_span") != " intelligence":
        raise ValueError("Selected token occurrence differs from the measured input")
    selected = tokens[2]
    if len(selected["embedding"]) != 576:
        raise ValueError("Selected row is incomplete")
    return {
        "schema_version": 1,
        "scene_id": "PAM-001-SC-004",
        "status": "engineering_preview_unreviewed",
        "trace_sha256": trace_hash,
        "validation_report_sha256": sha256(report_path),
        "selected_occurrence_id": selected["occurrence_id"],
        "selected_position": selected["position"],
        "selected_token_id": selected["token_id"],
        "source_span": selected["source_span"],
        "occurrences": [
            {"position": row["position"], "source_span": row["source_span"]}
            for row in tokens
        ],
        "table_shape": [49152, 576],
        "visible_dimensions": list(range(8)),
        "visible_values": selected["embedding"][:8],
        "fidelity": {"table_layout": "F1 schematic", "visible_values": "F3 measured"},
        "limitations": [
            "Static engineering frame; narration timing and motion are not approved.",
            "Uses fallback DejaVu fonts because approved brand fonts are not installed.",
            "Only the selected row is represented numerically; other rows are not shown.",
        ],
    }


def render(output_dir: Path, font_path: Path) -> dict:
    from PIL import Image, ImageDraw, ImageFont

    scene = binding(output_dir)
    if not font_path.is_file():
        raise FileNotFoundError(f"Preview font missing: {font_path}")
    image = Image.new("RGB", (1920, 1080), PAPER)
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(str(font_path), 68)
    heading_font = ImageFont.truetype(str(font_path), 36)
    body_font = ImageFont.truetype(str(font_path), 30)
    small_font = ImageFont.truetype(str(font_path), 24)
    mono_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    number_font = ImageFont.truetype(str(mono_path if mono_path.is_file() else font_path), 28)

    draw.text((100, 70), "AN INPUT TOKEN SELECTS ONE ROW", font=title_font, fill=INK)
    draw.text((103, 160), "What is intelligence?", font=heading_font, fill=INK)
    draw.text((105, 222), "PINNED SmolLM2-135M  ·  POSITION 2", font=small_font, fill=COBALT)
    draw.text((104, 265), "ENGINEERING PREVIEW  ·  REVIEW PENDING", font=small_font, fill=INK)

    draw.rounded_rectangle((94, 305, 580, 835), radius=24, outline=INK, width=3)
    draw.text((125, 340), "Input occurrences", font=heading_font, fill=INK)
    for row in scene["occurrences"]:
        position = row["position"]
        label = row["source_span"].replace(" ", "·")
        y = 420 + 88 * position
        selected = position == scene["selected_position"]
        if selected:
            draw.rounded_rectangle((118, y - 12, 548, y + 62), radius=12, fill=SIGNAL)
        draw.text((143, y), f"{position:02d}  {label}", font=body_font, fill=PAPER if selected else INK)
    draw.text((126, 775), "· marks a source space", font=small_font, fill=INK)

    draw.line((597, 570, 714, 570), fill=SIGNAL, width=7)
    draw.polygon([(714, 570), (688, 555), (688, 585)], fill=SIGNAL)
    draw.rounded_rectangle((742, 438, 1130, 702), radius=24, outline=INK, width=3)
    draw.text((776, 470), "Vocabulary ID", font=heading_font, fill=INK)
    draw.text((777, 552), str(scene["selected_token_id"]), font=title_font, fill=COBALT)
    draw.text((778, 642), "Index, not magnitude", font=small_font, fill=INK)

    draw.line((1145, 570, 1244, 570), fill=SIGNAL, width=7)
    draw.polygon([(1244, 570), (1218, 555), (1218, 585)], fill=SIGNAL)
    draw.rounded_rectangle((1265, 305, 1820, 835), radius=24, outline=INK, width=3)
    draw.text((1302, 340), "Embedding table", font=heading_font, fill=INK)
    draw.text((1304, 403), "49,152 × 576  ·  schematic", font=small_font, fill=INK)
    draw.line((1305, 465, 1777, 465), fill=GREY, width=2)
    draw.text((1307, 500), "…", font=heading_font, fill=INK)
    draw.rounded_rectangle((1295, 572, 1786, 660), radius=12, fill=SIGNAL)
    draw.text((1320, 594), f"ROW {scene['selected_token_id']}", font=heading_font, fill=PAPER)
    draw.text((1307, 718), "…", font=heading_font, fill=INK)

    draw.line((1310, 862, 1310, 903), fill=SIGNAL, width=5)
    draw.polygon([(1310, 903), (1296, 882), (1324, 882)], fill=SIGNAL)
    values = "  ".join(f"{value:+.3f}" for value in scene["visible_values"][:4])
    values_next = "  ".join(f"{value:+.3f}" for value in scene["visible_values"][4:])
    draw.text((420, 906), "Measured row values (rounded), dimensions 0–7 of 576", font=heading_font, fill=INK)
    draw.text((422, 958), values, font=number_font, fill=COBALT)
    draw.text((422, 1000), values_next, font=number_font, fill=COBALT)

    target = output_dir / "scene-04-lookup-preview.png"
    image.save(target, format="PNG")
    scene["preview_sha256"] = sha256(target)
    (output_dir / "scene-04-binding.json").write_text(
        json.dumps(scene, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return scene


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--preview-font", type=Path,
        default=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    )
    args = parser.parse_args()
    scene = render(args.output_dir, args.preview_font)
    print(json.dumps({"status": scene["status"], "preview_sha256": scene["preview_sha256"]}))


if __name__ == "__main__":
    main()
