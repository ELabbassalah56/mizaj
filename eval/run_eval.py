#!/usr/bin/env python3
"""run_eval.py: ask a model each prompt twice, without and with the skill.

"before" = system prompt is one neutral line.
"after"  = system prompt is SKILL.md.
The user prompt is the same in both. Answers go to eval/results.json.
Then run report.py to score them and build report.html.

No packages needed. Python 3.8+.

Examples:
  # A local model in LM Studio (start its server first)
  python eval/run_eval.py --provider openai --base-url http://localhost:1234/v1 --model qwen3-4b

  # A local model in Ollama
  python eval/run_eval.py --provider openai --base-url http://localhost:11434/v1 --model llama3.1

  # Claude through the Claude Code CLI (uses your Claude plan)
  python eval/run_eval.py --provider claude-cli --model sonnet

  # A model you can only use in a web chat: make a template, paste answers, import it
  python eval/run_eval.py --make-template chatgpt-web
  python eval/run_eval.py --import eval/manual/chatgpt-web.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL = ROOT / "skill" / "arabic-english-mixed-writing" / "SKILL.md"
PROMPTS = HERE / "prompts.json"
RESULTS = HERE / "results.json"
THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def load_prompts() -> dict:
    return json.loads(PROMPTS.read_text(encoding="utf-8"))


def system_prompt(condition: str, spec: dict) -> str:
    if condition == "before":
        return spec["baseline_system"]
    return SKILL.read_text(encoding="utf-8")


def clean(text: str) -> str:
    """Remove hidden reasoning that some local models print."""
    text = THINK.sub("", text)
    if "</think>" in text:  # opening tag was in the template, not the output
        text = text.split("</think>", 1)[1]
    return text.strip()


def call_openai(base_url: str, model: str, system: str, user: str,
                max_tokens: int, api_key: str | None) -> str:
    body = json.dumps({
        "model": model,
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"].get("content") or ""


def call_claude_cli(model: str, system: str, user: str) -> tuple[str, dict]:
    """Bare Claude: our system prompt only, no tools, no settings, no MCP."""
    with tempfile.TemporaryDirectory() as tmp:
        sys_file = Path(tmp) / "system.md"
        sys_file.write_text(system, encoding="utf-8")
        cmd = ["claude", "-p", "--model", model, "--output-format", "json",
               "--system-prompt-file", str(sys_file), "--tools", "",
               "--setting-sources", "", "--strict-mcp-config"]
        proc = subprocess.run(cmd, input=user, capture_output=True, text=True,
                              encoding="utf-8", cwd=tmp, timeout=600)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    data = json.loads(proc.stdout)
    usage = data.get("usage", {})
    meta = {"input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
            "cost_usd": data.get("total_cost_usd")}
    return data.get("result", ""), meta


def save(records: list[dict]) -> None:
    """Add records to results.json, replacing older runs of the same cell."""
    old = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else []
    keys = {(r["model"], r["condition"], r["prompt_id"]) for r in records}
    kept = [r for r in old if (r["model"], r["condition"], r["prompt_id"]) not in keys]
    RESULTS.write_text(json.dumps(kept + records, ensure_ascii=False, indent=1),
                       encoding="utf-8")


def run(args: argparse.Namespace) -> int:
    spec = load_prompts()
    label = args.label or args.model
    prompts = [p for p in spec["prompts"] if not args.only or p["id"] in args.only]
    records = []
    for condition in args.conditions:
        system = system_prompt(condition, spec)
        for p in prompts:
            user = p["text"] + spec["user_suffix"]
            start = time.time()
            meta: dict = {}
            try:
                if args.provider == "openai":
                    raw = call_openai(args.base_url, args.model, system, user,
                                      args.max_tokens, os.environ.get(args.api_key_env or "", None))
                else:
                    raw, meta = call_claude_cli(args.model, system, user)
                output = clean(raw)
                error = None if output else "empty answer (thinking used all max_tokens?)"
            except Exception as exc:  # keep going; the report shows the error
                output, error = "", str(exc)[:300]
            rec = {"model": label, "provider": args.provider, "condition": condition,
                   "prompt_id": p["id"], "output": output, "error": error,
                   "seconds": round(time.time() - start, 1), **meta}
            records.append(rec)
            status = "ERROR " + error if error else f"{len(output)} chars"
            print(f"{label} | {condition:6} | {p['id']} | {status}", flush=True)
            save([rec])  # save each answer so a crash loses nothing
    return 0


def make_template(name: str) -> int:
    spec = load_prompts()
    out_dir = HERE / "manual"
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"{name}.json"
    data = {
        "model": name,
        "how_to": ("BEFORE: open a NEW chat, paste each prompt, copy the answer into 'before'. "
                   "AFTER: open a NEW chat, first paste the full SKILL.md text, then each prompt, "
                   "copy the answer into 'after'."),
        "prompts": [{"id": p["id"], "prompt": p["text"] + spec["user_suffix"],
                     "before": "", "after": ""} for p in spec["prompts"]],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {path}")
    return 0


def import_manual(path: str) -> int:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    records = []
    for p in data["prompts"]:
        for condition in ("before", "after"):
            if p.get(condition, "").strip():
                records.append({"model": data["model"], "provider": "manual",
                                "condition": condition, "prompt_id": p["id"],
                                "output": p[condition].strip(), "error": None})
    save(records)
    print(f"imported {len(records)} answers for {data['model']}")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--provider", choices=["openai", "claude-cli"])
    ap.add_argument("--model", help="model id sent to the provider")
    ap.add_argument("--label", help="name in the report (default: model)")
    ap.add_argument("--base-url", default="http://localhost:1234/v1",
                    help="OpenAI-compatible server (LM Studio, Ollama, ...)")
    ap.add_argument("--api-key-env", help="name of an env var that holds the key")
    ap.add_argument("--max-tokens", type=int, default=4096,
                    help="high, so thinking models still reach the answer")
    ap.add_argument("--only", nargs="*", help="run only these prompt ids")
    ap.add_argument("--conditions", nargs="*", default=["before", "after"],
                    choices=["before", "after"], help="run only these conditions")
    ap.add_argument("--make-template", metavar="NAME")
    ap.add_argument("--import", dest="import_path", metavar="FILE")
    args = ap.parse_args()

    if args.make_template:
        return make_template(args.make_template)
    if args.import_path:
        return import_manual(args.import_path)
    if not args.provider or not args.model:
        ap.error("--provider and --model are required")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
