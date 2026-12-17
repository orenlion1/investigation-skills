#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'usage: %s PATH\n' "$0" >&2
  exit 2
fi

task_path=$1
if [[ ! -f "$task_path" ]]; then
  printf 'task file does not exist: %s\n' "$task_path" >&2
  exit 1
fi

run_configured_editor() {
  local editor_string=$1
  local -a editor_command normalized_command
  local argument wait_flag=""

  read -r -a editor_command <<< "$editor_string"
  if (( ${#editor_command[@]} == 0 )); then
    return 1
  fi

  case "${editor_command[0]##*/}" in
    code|code-insiders|codium)
      normalized_command=("${editor_command[0]}")
      for argument in "${editor_command[@]:1}"; do
        case "$argument" in
          --reuse-window|-r|--wait|-w|--new-window|-n) ;;
          *) normalized_command+=("$argument") ;;
        esac
      done
      editor_command=("${normalized_command[@]}" --reuse-window --wait)
      ;;
    open) wait_flag=-W ;;
  esac
  if [[ -n "$wait_flag" ]]; then
    for argument in "${editor_command[@]:1}"; do
      if [[ "$argument" == "$wait_flag" || ( "$wait_flag" == --wait && "$argument" == -w ) ]]; then
        wait_flag=""
        break
      fi
    done
    if [[ -n "$wait_flag" ]]; then
      editor_command+=("$wait_flag")
    fi
  fi

  "${editor_command[@]}" "$task_path"
}

if [[ -n "${VISUAL:-}" ]]; then
  run_configured_editor "$VISUAL"
elif [[ -n "${EDITOR:-}" ]]; then
  run_configured_editor "$EDITOR"
elif [[ "$(uname -s)" == "Darwin" ]] && command -v open >/dev/null 2>&1; then
  open -W -t "$task_path"
elif command -v code >/dev/null 2>&1; then
  code --reuse-window --wait "$task_path"
elif command -v nano >/dev/null 2>&1; then
  nano "$task_path"
else
  printf 'no blocking editor found; set VISUAL or EDITOR and retry\n' >&2
  exit 1
fi
