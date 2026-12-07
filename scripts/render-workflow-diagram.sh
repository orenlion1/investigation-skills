#!/usr/bin/env bash
# Render each README diagram with fixed light and dark palettes and an adaptive SVG.
set -euo pipefail

repository_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
resolver="$repository_root/skills/workflow-artifact-naming/scripts/resolve_artifact_names.py"

command -v dot >/dev/null || { printf 'Graphviz dot is required.\n' >&2; exit 1; }
command -v python3 >/dev/null || { printf 'Python 3.8+ is required.\n' >&2; exit 1; }

resolve_path() {
  python3 "$resolver" --repository-root "$repository_root" \
    --title "$diagram_title" --type DIAGRAM --destination diagrams "$@" \
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["absolute_path"])'
}

# README figures written in one light palette (amber problem, blue solution, as in skill-sync
# and skill-ownership). Their dark rendition swaps each light colour for its counterpart, so both
# renditions share one layout; an unmapped colour fails the render.
palette_mapped_titles=('Investigation Overview' 'Investigation Timeline' 'Investigation Skill Routing')
dark_palette='{
  "#ffffff": "#0d1117", "#1f2328": "#e6edf3", "#57606a": "#9198a1",
  "#8c959f": "#6e7681", "#f6f8fa": "#161b22", "#eaeef2": "#262c36", "#d0d7de": "#30363d",
  "#b26f00": "#e69f00", "#8a4b00": "#f2b84b", "#fff4dc": "#2b2111",
  "#0072b2": "#56b4e9", "#0b4f8a": "#8cc8f0", "#e6f1fa": "#0f2537"
}'

palette_mapped() {
  local title
  for title in "${palette_mapped_titles[@]}"; do
    [[ "$title" == "$1" ]] && return 0
  done
  return 1
}

for diagram_title in 'Investigation Overview' 'Investigation Timeline' 'Investigation Workflow' 'Investigation Skill Routing' 'Parallel Alert Investigation' 'Per-Store Fan-Out' 'Rhyming Issue Search'; do
source_path="$(resolve_path --extension dot)"
[[ ! -L "$source_path" ]] || { printf 'Refusing symlink source: %s\n' "$source_path" >&2; exit 1; }
test -f "$source_path" || { printf 'Missing canonical diagram: %s\n' "$source_path" >&2; exit 1; }

for theme in light dark; do
  if palette_mapped "$diagram_title"; then
    themed_source=$(python3 -c '
import json, re, sys
source = open(sys.argv[1], encoding="utf-8").read()
if sys.argv[2] == "dark":
    palette = json.loads(sys.argv[3])
    colour = re.compile(r"#[0-9A-Fa-f]{6}\b")
    unknown = sorted({match.lower() for match in colour.findall(source)} - set(palette))
    if unknown:
        raise SystemExit("No dark colour for: " + ", ".join(unknown))
    source = colour.sub(lambda match: palette[match.group(0).lower()], source)
print(source, end="")
' "$source_path" "$theme" "$dark_palette")
    for format in svg png; do
      output_path="$(resolve_path --extension "$format" --suffix "$theme")"
      [[ ! -L "$output_path" ]] || { printf 'Refusing symlink output: %s\n' "$output_path" >&2; exit 1; }
      dot -Gdpi=144 -T"$format" -o "$output_path" <<< "$themed_source"
      printf 'Rendered %s\n' "${output_path#"$repository_root/"}"
    done
    continue
  fi
  if [[ "$theme" == light ]]; then
    canvas='#ffffff'
    text_color='#0f172a'
    outline='#6366f1'
    arrow='#475569'
    action='#0e7490'
  else
    canvas='#0f172a'
    text_color='#f1f5f9'
    outline='#a5b4fc'
    arrow='#94a3b8'
    action='#67e8f9'
  fi
  theme_options=()
  if [[ "$diagram_title" == 'Investigation Workflow' || "$diagram_title" == 'Parallel Alert Investigation' \
        || "$diagram_title" == 'Per-Store Fan-Out' || "$diagram_title" == 'Rhyming Issue Search' ]]; then
    if [[ "$theme" == light ]]; then
      theme_options=(-Gfillcolor='#fffde7' -Gcolor='#aaaa33' -Nfillcolor='#ECECFF'
        -Ncolor='#9370DB' -Ecolor='#64748b' -Efontcolor='#075985')
    else
      theme_options=(-Gfillcolor='#374151' -Gcolor='#9ca3af' -Nfillcolor='#1e293b'
        -Efontcolor='#a5f3fc')
    fi
  fi
  themed_source=$(python3 -c '
from pathlib import Path
import sys
source = Path(sys.argv[1]).read_text()
# Keep the skill-name emphasis readable on both reference-style node fills.
if sys.argv[2] == "dark":
    source = source.replace("#9a3412", "#ffb366")
print(source, end="")
' "$source_path" "$theme")
  for format in svg png; do
    output_path="$(resolve_path --extension "$format" --suffix "$theme")"
    [[ ! -L "$output_path" ]] || { printf 'Refusing symlink output: %s\n' "$output_path" >&2; exit 1; }
    dot -Gbgcolor="$canvas" -Gfontcolor="$text_color" -Gdpi=144 \
      -Nfontcolor="$text_color" -Ncolor="$outline" \
      -Ecolor="$arrow" -Efontcolor="$action" \
      ${theme_options[@]+"${theme_options[@]}"} \
      -T"$format" -o "$output_path" <<< "$themed_source"
    printf 'Rendered %s\n' "${output_path#"$repository_root/"}"
  done
done

adaptive_path="$(resolve_path --extension svg)"
[[ ! -L "$adaptive_path" ]] || { printf 'Refusing symlink output: %s\n' "$adaptive_path" >&2; exit 1; }
python3 - "$(resolve_path --extension svg --suffix light)" \
  "$(resolve_path --extension svg --suffix dark)" "$adaptive_path" <<'PY'
import sys
import xml.etree.ElementTree as ET

namespace = "http://www.w3.org/2000/svg"
ET.register_namespace("", namespace)
light = ET.parse(sys.argv[1])
dark = ET.parse(sys.argv[2])
light_elements, dark_elements = list(light.getroot().iter()), list(dark.getroot().iter())
if len(light_elements) != len(dark_elements):
    raise SystemExit("Light and dark SVG structures differ")
colors = {}
for left, right in zip(light_elements, dark_elements):
    if left.tag != right.tag or left.text != right.text or left.attrib.keys() != right.attrib.keys():
        raise SystemExit("Light and dark SVG content differs")
    for attribute, value in left.attrib.items():
        replacement = right.attrib[attribute]
        if value == replacement:
            continue
        if attribute not in ("fill", "stroke") or not value.startswith("#") or not replacement.startswith("#"):
            raise SystemExit("Light and dark SVG geometry differs")
        key = (attribute, value)
        if key in colors and colors[key] != replacement:
            raise SystemExit("Conflicting dark palette mapping")
        colors[key] = replacement

style = ET.Element(f"{{{namespace}}}style")
rules = [f'  [{attribute}="{value}"] {{ {attribute}: {replacement}; }}'
         for (attribute, value), replacement in sorted(colors.items())]
style.text = "\n@media (prefers-color-scheme: dark) {\n" + "\n".join(rules) + "\n}\n"
light.getroot().insert(0, style)
light.write(sys.argv[3], encoding="utf-8", xml_declaration=True)
PY
printf 'Rendered %s\n' "${adaptive_path#"$repository_root/"}"

python3 "$repository_root/skills/diagramming-style/scripts/check_diagram_overlaps.py" \
  "$(resolve_path --extension svg --suffix light)" \
  "$(resolve_path --extension svg --suffix dark)"
done
