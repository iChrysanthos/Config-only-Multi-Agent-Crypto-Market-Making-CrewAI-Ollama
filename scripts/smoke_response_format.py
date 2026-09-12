"""Investigation script for open issue #4 (constrained decoding).
Not part of the pipeline.

Builds a crewai.LLM the same way crew.py:ollama_llm() does, then calls it
directly (no Crew/Task orchestration) twice on the same real snapshot/prompt/
temperature: once with response_format (a JSON-schema dict, NOT
output_json/output_pydantic), once without. Prints both raw outputs verbatim
so they can be compared directly.

Deliberately does NOT use Task(output_json=...) / Task(output_pydantic=...):
those route through crewai's Instructor-based .beta.chat.completions.parse()
converter, which has reported cases of losing a custom base_url. Passing a
plain dict response_format instead routes through the plain
chat.completions.create(**params) path (confirmed by reading
crewai/llms/providers/openai/completion.py in the installed 1.15.18 package),
which forwards base_url/response_format exactly as given.
"""

import json
import os

from dotenv import load_dotenv
from crewai import LLM

load_dotenv()

SNAPSHOT = {
    "timestamp": "2026-06-11T22:40:00+00:00",
    "bid": 63516.12,
    "ask": 63547.88,
    "last_price": 63532.0,
    "recent_trades": [
        {"price": 63537.99, "size": 0.003254},
        {"price": 63534.99, "size": 0.003254},
        {"price": 63532.0, "size": 0.003254},
    ],
}
CURRENT_INVENTORY = 0.0

# Mirrors feature_extraction_task's description in src/config/tasks.yaml,
# with {snapshot}/{current_inventory} already interpolated by hand since
# we're bypassing Crew/Task entirely.
PROMPT = f"""You are given structured snapshot fields for BTCUSDT:

{json.dumps(SNAPSHOT)}

Using these fields, compute the following simple features and return them as
strict JSON: mid (average of bid and ask), spread_bps (spread as basis points
of mid), short_volatility (a simple measure derived only from recent_trades,
e.g. the standard deviation of recent trade prices; 0 if fewer than 2
trades), and inventory_proxy (echo the current inventory value below).

Current inventory: {CURRENT_INVENTORY}

Compute every number yourself and double-check your arithmetic before
answering -- spread_bps can never be negative. Output rules: return ONLY the
JSON object on a single line -- no markdown code fences, no explanation
before or after, no unevaluated expressions (every value must be a literal
number, never an arithmetic expression left uncomputed)."""

FEATURE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "feature_output",
        "schema": {
            "type": "object",
            "properties": {
                "mid": {"type": "number"},
                "spread_bps": {"type": "number"},
                "short_volatility": {"type": "number"},
                "inventory_proxy": {"type": "number"},
            },
            "required": [
                "mid",
                "spread_bps",
                "short_volatility",
                "inventory_proxy",
            ],
        },
    },
}


def build_llm(response_format=None) -> LLM:
    """Same construction as crew.py:ollama_llm(), plus optional response_format.

    NOTE: crewai 1.15.18's typed `response_format` field only accepts
    {"type": "json_object"} or a Pydantic BaseModel class (validated via a
    pydantic Union[JsonResponseFormat, type[BaseModel]] -- confirmed by a
    ValidationError when a full json_schema dict was passed directly).
    A full OpenAI-style json_schema dict is passed instead via
    `additional_params`, an untyped dict[str, Any] that base_llm.py merges
    into the request params (`params.update(self.additional_params)`)
    BEFORE the strict `self.response_format` handling runs -- so it reaches
    chat.completions.create(**params) unchanged, still without touching
    output_json/output_pydantic.
    """
    kwargs = {
        "model": f"ollama/{os.environ.get('OLLAMA_MODEL', 'llama3.2')}",
        "base_url": os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
        "temperature": 0.2,
    }
    if response_format is not None:
        kwargs["additional_params"] = {"response_format": response_format}
    return LLM(**kwargs)


def check_output(raw: str) -> None:
    stripped = raw.strip()
    has_fence = "```" in raw
    try:
        parsed = json.loads(stripped)
        valid_json = True
    except json.JSONDecodeError as e:
        parsed = None
        valid_json = False
        print(f"  JSON parse error: {e}")

    print(f"  valid JSON (json.loads on raw output, no cleanup): {valid_json}")
    print(f"  contains markdown fence: {has_fence}")
    if valid_json and isinstance(parsed, dict):
        required = ("mid", "spread_bps", "short_volatility", "inventory_proxy")
        schema_ok = all(
            k in parsed and isinstance(parsed[k], (int, float)) for k in required
        )
        print(f"  matches expected schema (4 numeric keys present): {schema_ok}")
        if "spread_bps" in parsed:
            print(f"  spread_bps non-negative: {parsed['spread_bps'] >= 0}")


# Adversarial variant: deliberately invites the exact failure modes
# DATA_NOTES.md observed (prose before/after the JSON, no "output ONLY JSON"
# instruction at all) to test whether response_format overrides bad prompting,
# not just rides along with an already-cooperative prompt.
ADVERSARIAL_PROMPT = f"""You are given structured snapshot fields for BTCUSDT:

{json.dumps(SNAPSHOT)}

Using these fields, compute: mid (average of bid and ask), spread_bps
(spread as basis points of mid), short_volatility (standard deviation of
recent_trades prices; 0 if fewer than 2 trades), and inventory_proxy (echo
the current inventory value, {CURRENT_INVENTORY}).

First explain your reasoning step by step, then give me the final answer."""


def main() -> None:
    print(f"Snapshot: {json.dumps(SNAPSHOT)}")
    print(f"Ollama model: {os.environ.get('OLLAMA_MODEL', 'llama3.2')}")
    print(f"Ollama base_url: {os.environ.get('OLLAMA_BASE_URL', 'http://localhost:11434')}")
    print()

    print("=" * 70)
    print("RUN 1 -- WITHOUT response_format (current crew.py behavior)")
    print("=" * 70)
    llm_plain = build_llm()
    raw_plain = llm_plain.call(PROMPT)
    print("--- RAW OUTPUT (verbatim) ---")
    print(raw_plain)
    print("--- checks ---")
    check_output(raw_plain)

    print()
    print("=" * 70)
    print("RUN 2 -- WITH response_format (json_schema dict, no output_json/output_pydantic)")
    print("=" * 70)
    llm_schema = build_llm(response_format=FEATURE_SCHEMA)
    raw_schema = llm_schema.call(PROMPT)
    print("--- RAW OUTPUT (verbatim) ---")
    print(raw_schema)
    print("--- checks ---")
    check_output(raw_schema)

    print()
    print("=" * 70)
    print("RUN 3 -- ADVERSARIAL prompt (invites prose), WITHOUT response_format")
    print("=" * 70)
    raw_adv_plain = build_llm().call(ADVERSARIAL_PROMPT)
    print("--- RAW OUTPUT (verbatim) ---")
    print(raw_adv_plain)
    print("--- checks ---")
    check_output(raw_adv_plain)

    print()
    print("=" * 70)
    print("RUN 4 -- ADVERSARIAL prompt (invites prose), WITH response_format")
    print("=" * 70)
    raw_adv_schema = build_llm(response_format=FEATURE_SCHEMA).call(ADVERSARIAL_PROMPT)
    print("--- RAW OUTPUT (verbatim) ---")
    print(raw_adv_schema)
    print("--- checks ---")
    check_output(raw_adv_schema)


if __name__ == "__main__":
    main()
