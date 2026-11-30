#!/usr/bin/env bash
# usage: gen2.sh <out_png> <mode> <intent> [ref_image...]
# product-photoshoot enhancer writes the prompt; we strip the [STYLE REFERENCE]
# section (named photographers trip Higgsfield's nsfw filter), then render with $MODEL (default nano_banana_pro, set MODEL=gpt_image_2 to override).
set -u
MODEL=${MODEL:-nano_banana_pro}
out=$1; mode=$2; intent=$3; shift 3
args=(); for r in "$@"; do args+=(--image "$r"); done
mkdir -p "$(dirname "$out")"; base="${out%.png}"
higgsfield product-photoshoot create --mode "$mode" --enhance-only --prompt "$intent" ${args[@]+"${args[@]}"} > "$base.enhanced.json" 2>"$base.err" || { echo "FAIL enhance $out"; exit 1; }
read -r ar prompt_file < <(python3 - "$base.enhanced.json" "$base.prompt.txt" <<'PY'
import json,re,sys
d=json.load(open(sys.argv[1]))["prompts"][0]
p=re.sub(r'\[STYLE REFERENCE\].*?(?=\n\[)', '', d["prompt"], flags=re.S)
p=re.sub(r'\nresolution:.*$', '', p)
open(sys.argv[2],"w").write(p.strip())
print(d.get("aspect_ratio","1:1"), sys.argv[2])
PY
)
res=$(higgsfield generate create "$MODEL" --prompt "$(cat "$prompt_file")" --aspect_ratio "$ar" ${args[@]+"${args[@]}"} --wait --json 2>>"$base.err")
echo "$res" > "$base.json"
url=$(python3 -c 'import json,sys
try: d=json.loads(sys.stdin.read())
except Exception: print(""); sys.exit()
d=d[0] if isinstance(d,list) else d
print(d.get("result_url") or "")' <<<"$res")
if [ -n "$url" ]; then curl -sL "$url" -o "$out" && rm -f "$base.err" && echo "OK   $out"; else echo "FAIL $out $(echo "$res" | grep -oE '"status": *"[a-z_]+"' | tail -1)"; fi
