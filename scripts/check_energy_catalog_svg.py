#!/usr/bin/env python3
"""Measure every energy comparison in the production SVG with a native renderer.

Development dependencies only: Inkscape, or Playwright and a local Chromium.
Usage: python3 scripts/check_energy_catalog_svg.py --output-dir /tmp/energy-svg

The deployed E1002 conversion service may use different installed fonts. This
checks the renderer's declared Arial/Helvetica/sans-serif stack in a local SVG
renderer; it does not claim to have tested physical e-paper hardware.
"""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.facts.width import text_width_px
from tests.test_energy_catalog_review import catalog_cases, story_svg


def measure_inkscape(rows, markup, output_dir):
    """Measure original SVG text nodes, unchanged except an enclosing translation.

    Batching the text nodes avoids spawning several thousand renderer processes.
    All text styling and positioning come directly from render_dashboard output.
    The widest full dashboard SVGs are separately rasterized below.
    """
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    root = ET.Element(f"{{{ns}}}svg", width="800", height=str(len(rows) * 60 + 480),
                      viewBox=f"0 0 800 {len(rows) * 60 + 480}")
    original_texts = {}
    for index, svg in enumerate(markup):
        if svg is None:
            continue
        nodes = [node for node in ET.fromstring(svg).iter(f"{{{ns}}}text")
                 if node.get("x") == "255" and node.get("y") in ("354", "374")]
        group = ET.SubElement(root, f"{{{ns}}}g", transform=f"translate(0 {index * 60})")
        for line, node in enumerate(nodes):
            copied = deepcopy(node)
            ident = f"case{index}line{line}"
            copied.set("id", ident)
            group.append(copied)
            original_texts[ident] = (index, line, node)
    batch = output_dir / "measured-story-texts.svg"
    ET.ElementTree(root).write(batch, encoding="utf-8", xml_declaration=True)
    result = subprocess.run(["inkscape", str(batch), "--query-all"],
                            check=True, text=True, capture_output=True)
    boxes = {}
    for line in result.stdout.splitlines():
        fields = line.split(",")
        if len(fields) == 5 and fields[0] in original_texts:
            boxes[fields[0]] = tuple(map(float, fields[1:]))
    for index, row in enumerate(rows):
        if not row["rendered"]:
            row["measured"] = None
            continue
        measured = []
        for line in range(2):
            ident = f"case{index}line{line}"
            node = original_texts[ident][2]
            if node.text and ident not in boxes:
                raise RuntimeError(f"Inkscape returned no glyph bounding box for {ident}: {node.text}")
            x, y, width, height = boxes.get(ident, (255, float(node.get("y")) + index * 60, 0, 0))
            y -= index * 60
            measured.append({"text": node.text or "", "x": x, "y": y, "width_px": width,
                             "height_px": height, "right_px": x + width, "bottom_px": y + height,
                             "font": node.get("font-family"), "font_size_px": node.get("font-size")})
        row["measured"] = measured
    return subprocess.check_output(["inkscape", "--version"], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--engine", choices=("inkscape", "chromium"), default="inkscape")
    parser.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("chromium-browser"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    markup = []
    for case in catalog_cases():
        lines, svg = story_svg(case)
        row = {key: value for key, value in case.items() if key != "candidate"}
        row["lines"] = lines
        row["estimated_widths_px"] = [text_width_px(line) for line in lines] if lines else []
        row["context_present"] = case["when"] in " ".join(lines or ())
        row["rendered"] = svg is not None
        rows.append(row)
        markup.append(svg)

    if args.engine == "inkscape":
        renderer_version = measure_inkscape(rows, markup, args.output_dir)
        page = None
        browser = None
    else:
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(executable_path=args.chromium, headless=True,
                                             args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 820, "height": 500}, device_scale_factor=1)
        page.set_content("<html><body style='margin:0'><div id='canvas'></div></body></html>")
        for start in range(0, len(rows), 30):
            measured = page.evaluate("""svgs => svgs.map(svg => {
                if (svg === null) return null;
                const canvas = document.getElementById('canvas');
                canvas.innerHTML = svg;
                return [...canvas.querySelectorAll('text[x="255"]')]
                    .filter(node => ['354', '374'].includes(node.getAttribute('y')))
                    .map(node => {
                        const box = node.getBBox();
                        return {text: node.textContent, advance_px: node.getComputedTextLength(),
                            x: box.x, y: box.y, width_px: box.width, height_px: box.height,
                            font: getComputedStyle(node).font,
                            right_px: box.x + box.width, bottom_px: box.y + box.height};
                    });
            })""", markup[start:start + 30])
            for offset, glyphs in enumerate(measured):
                rows[start + offset]["measured"] = glyphs

        renderer_version = f"Chromium {browser.version}"

    ranked = sorted(((max(m["width_px"] for m in row["measured"]), i)
                     for i, row in enumerate(rows) if row.get("measured")), reverse=True)
    # Keep the widest distinct templates as full SVG/PNG evidence.
    saved = set()
    for width, index in ranked:
        row = rows[index]
        key = (row["id"], row["branch"], row["variant"])
        if key in saved:
            continue
        saved.add(key)
        stem = f"{len(saved):02d}-{row['id']}-{row['branch']}-{row['variant']}"
        svg_path = args.output_dir / f"{stem}.svg"
        png_path = args.output_dir / f"{stem}.png"
        svg_path.write_text(markup[index], encoding="utf8")
        if page is not None:
            page.set_content("<html><body style='margin:0'>" + markup[index] + "</body></html>")
            page.locator("svg").screenshot(path=str(png_path))
        else:
            subprocess.run(["inkscape", str(svg_path), "--export-type=png", "--export-width=800",
                            f"--export-filename={png_path}"], check=True, capture_output=True)
        if len(saved) == 6:
            break
    if browser is not None:
        browser.close()
        playwright.stop()

    # A glyph may overhang its advance origin slightly (e.g. Arial's lowercase w).
    # Allow half a pixel at the left text anchor; the divider is another 15 px left.
    failures = [row for row in rows if not row["rendered"] or any(
        m["width_px"] > 510 or m["x"] < 254.5 or m["right_px"] > 785
        or m["y"] < 325 or m["bottom_px"] > 395 for m in (row.get("measured") or []))]
    missing_context = {f"{row['id']}:{row['branch']}:{row['variant']}" for row in rows
                       if not row["context_present"]}
    summary = {
        "renderer": renderer_version,
        "fontconfig_arial": subprocess.check_output(["fc-match", "Arial"], text=True).strip()
                            if shutil.which("fc-match") else "not available",
        "cases": len(rows),
        "templates": len({(r['id'], r['branch'], r['variant']) for r in rows}),
        "contexts": ["heute", "gestern"],
        "layout_failures": len(failures),
        "templates_missing_context": len(missing_context),
        "maximum_measured_width_px": ranked[0][0] if ranked else None,
        "maximum_estimated_width_px": max(max(r["estimated_widths_px"], default=0) for r in rows),
        "width_limit_px": 510,
        "left_glyph_overhang_tolerance_px": 0.5,
        "physical_story_box": {"left": 255, "right": 785, "top": 325, "bottom": 395},
        "measurement": ("Actual SVG glyph bounding boxes in Inkscape; original text nodes from render_dashboard"
                        if args.engine == "inkscape" else
                        "Actual SVG DOM getBBox and getComputedTextLength in local Chromium"),
        "hardware_tested": False,
    }
    (args.output_dir / "report.json").write_text(json.dumps({"summary": summary, "cases": rows},
                                                       ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if failures:
        print("Layout failures:", [(r['id'], r['branch'], r['variant'], r['actual_kwh']) for r in failures])
    return 1 if failures or missing_context else 0


if __name__ == "__main__":
    raise SystemExit(main())
