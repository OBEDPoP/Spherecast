"""Run the first, solution-blind API model architecture pass."""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from langfuse import get_client
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / "research" / "blind-framework-input.md"
OUT_JSON = ROOT / "research" / "blind-framework-design.json"
OUT_MD = ROOT / "research" / "blind-framework-design.md"
MODEL = "gpt-6.2-sol"
MAX_OUTPUT = 8000


def main() -> None:
    # utf-8-sig also strips a BOM if one is present in the local .env file.
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is missing from .env")
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        raise SystemExit("Langfuse keys are missing from .env")

    packet = PACKET.read_text(encoding="utf-8")
    packet_hash = hashlib.sha256(packet.encode()).hexdigest()
    prompt = """You are an independent supply-chain systems architect. Derive a practical, testable design for the challenge using only the supplied original challenge materials. The challenge examples and expected answers are deliberately withheld for a later blind test. Do not assume any implementation or research beyond this packet.

The goal is not to maximize cleverness or LLM usage. Design for correct rule interpretation, valid plans, low cost, low latency, honest handling of uncertainty, and support for new business parameters over time. Do not claim zero faults or 100% accuracy. Do not reveal private chain-of-thought; give concise, auditable conclusions and reasons.

Use the available web search tool to verify at most three high-value external concepts or technical claims. Prefer primary/authoritative sources. Clearly distinguish source-backed facts from your design recommendations. Include the exact search queries, direct URLs, and what each source changes in the design. If a search fails, say so.

Return these sections:
1. Challenge objective and measurable scoring risks.
2. A compact end-to-end architecture, showing what is deterministic, what the model extracts, and what the solver decides.
3. A typed rule/proposal contract covering all rule/data-change types and solver checks in the supplied interface, plus how to represent evidence, scope, units, timing, uncertainty, source and lifecycle.
4. A decision table for propose, ask, data_gap, and decline, including conflict, ambiguity, unsupported semantics, missing data, impossible rules, and multi-turn corrections. Avoid asking/declining clear, supported rules by default.
5. A new-parameter extension policy: distinguish new data values, new combinations of existing semantics, and genuinely new solver semantics; explain what may be handled as data and what requires reviewed code/tests.
6. Validation and planning sequence, including pre-solver checks, solver feasibility/optimization, approval, rollback and explanation. Keep the LLM out of arithmetic and direct plan mutation.
7. A lean test/evaluation strategy using the provided evaluator: measure decision correctness, rule fidelity, hard-constraint adherence, cost, latency, failures, and calibration; include adversarial/edge-case classes.
8. A minimal implementation priority list with expected benefit, cost/latency impact, and failure mode addressed.
9. External source table and the exact search details requested above.

Do not use the examples/cases or any expected output: they are held out. Do not include an invented benchmark score. Keep the design concise enough to implement and test."""
    user_input = f"""Original challenge packet (SHA-256 {packet_hash}; source commit bf829ea; {len(packet)} characters):

<challenge_materials>
{packet}
</challenge_materials>

Design the framework from these materials only. The prompt deliberately excludes the 17 example cases and any later solution documents or application source."""

    client = OpenAI(timeout=300.0, max_retries=1)
    lf = get_client()
    start = time.perf_counter()
    langfuse_ids: dict[str, str] = {}
    with lf.start_as_current_observation(
        as_type="span",
        name="blind-framework-design",
        input={
            "phase": "1_blind_design",
            "model": MODEL,
            "reasoning_effort": "medium",
            "source_commit": "bf829ea",
            "source_packet_sha256": packet_hash,
            "source_packet_characters": len(packet),
            "prompt": prompt,
        },
    ) as root:
        langfuse_ids["trace_id"] = lf.get_current_trace_id()
        with lf.start_as_current_observation(
            as_type="generation",
            name="openai-blind-design",
            model=MODEL,
            input=[{"role": "user", "content": user_input}],
            model_parameters={
                "reasoning_effort": "medium",
                "max_output_tokens": MAX_OUTPUT,
                "web_search_max_tool_calls": 3,
            },
        ) as generation:
            langfuse_ids["generation_id"] = generation.id
            response = client.responses.create(
                model=MODEL,
                reasoning={"effort": "medium"},
                max_output_tokens=MAX_OUTPUT,
                store=False,
                tools=[{"type": "web_search", "search_context_size": "low"}],
                max_tool_calls=3,
                input=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": user_input},
                ],
            )
            output = response.output_text
            usage = response.usage.model_dump(mode="json") if response.usage else {}
            generation.update(
                output=output,
                usage_details={
                    "input": usage.get("input_tokens", 0),
                    "output": usage.get("output_tokens", 0),
                },
                metadata={"openai_response_id": response.id, "source_packet_sha256": packet_hash},
            )
            elapsed = time.perf_counter() - start
        root.update(output={"openai_response_id": response.id, "elapsed_seconds": round(elapsed, 2)})
    lf.flush()

    raw = response.model_dump(mode="json", exclude_none=True)
    record = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "1_blind_design",
        "model": MODEL,
        "reasoning_effort": "medium",
        "source_commit": "bf829ea",
        "source_packet_sha256": packet_hash,
        "source_packet_characters": len(packet),
        "system_prompt": prompt,
        "user_input": user_input,
        "response_id": response.id,
        "usage": usage,
        "elapsed_seconds": round(elapsed, 2),
        "langfuse": langfuse_ids,
        "response_text": output,
        "raw_response": raw,
    }
    OUT_JSON.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_MD.write_text(
        "# Blind API model design\n\n"
        f"- Model: `{MODEL}` (reasoning: medium)\n"
        "- Source: original challenge commit `bf829ea` only\n"
        f"- Packet SHA-256: `{packet_hash}` ({len(packet)} chars)\n"
        f"- OpenAI response: `{response.id}`\n"
        f"- Langfuse trace: `{langfuse_ids.get('trace_id', '')}`\n"
        f"- Usage: `{json.dumps(usage, ensure_ascii=False)}`\n"
        f"- Elapsed: {elapsed:.2f}s\n\n"
        "The complete exact prompts and unmodified API response, including search tool events, are in [blind-framework-design.json](blind-framework-design.json).\n\n"
        "## Model response\n\n"
        f"{output}\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "response_id": response.id,
        "model": MODEL,
        "usage": usage,
        "elapsed_seconds": round(elapsed, 2),
        "packet_sha256": packet_hash,
        "langfuse": langfuse_ids,
        "markdown": str(OUT_MD),
        "json": str(OUT_JSON),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
