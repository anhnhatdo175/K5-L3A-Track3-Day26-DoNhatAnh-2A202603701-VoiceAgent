"""Measure latency from a recognized transcript to the first local Piper audio frame.

This isolates LLM, knowledge retrieval, and TTS. It excludes microphone, VAD,
WebRTC, and STT; run the live microphone demo for end-to-end latency.
"""

from __future__ import annotations

import asyncio
import json
import statistics
import sys
import time
from dataclasses import replace

from openai import OpenAI

from voice_agent.cli import EVAL_PATH
from voice_agent.config import load_config
from voice_agent.evaluation import load_cases
from voice_agent.knowledge import KnowledgeBase
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_tts
from voice_agent.tools import SEARCH_KNOWLEDGE, search_knowledge

MODEL_CONFIGS = (150, 300, 450)
IN_SCOPE_CASES = 4


def _use_utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")


async def _measure_case(client, cfg, kb, tts, system_prompt, tools, case):
    started = time.perf_counter()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": case.question},
    ]
    first = client.chat.completions.create(
        model=cfg.model_for("llm"),
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=cfg.llm_temperature,
        max_tokens=cfg.llm_max_tokens,
    ).choices[0].message

    retrieval_passed = False
    retrieved_headings = []
    answer = first.content or ""
    if first.tool_calls:
        retrieval_passed = True
        assistant_calls = []
        tool_messages = []
        for call in first.tool_calls:
            result = search_knowledge(kb, cfg, json.loads(call.function.arguments).get("query", ""))
            if result["results"]:
                retrieved_headings.append(result["results"][0]["question"])
            if call.function.name != SEARCH_KNOWLEDGE:
                retrieval_passed = False
            elif case.expect is None:
                retrieval_passed = retrieval_passed and not result["found"]
            else:
                retrieval_passed = (
                    retrieval_passed
                    and bool(result["results"])
                    and result["results"][0]["question"] == case.expect
                )
            assistant_calls.append(
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
            )
            tool_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
        messages.append(
            {"role": "assistant", "content": first.content, "tool_calls": assistant_calls}
        )
        messages.extend(tool_messages)
        answer = (
            client.chat.completions.create(
                model=cfg.model_for("llm"),
                messages=messages,
                tools=tools,
                temperature=cfg.llm_temperature,
                max_tokens=cfg.llm_max_tokens,
            )
            .choices[0]
            .message.content
            or ""
        )

    if not answer.strip():
        return None, retrieval_passed, False, retrieved_headings, answer

    async for frame in tts.run_tts(answer, context_id="post-stt-benchmark"):
        if hasattr(frame, "audio"):
            return (
                time.perf_counter() - started,
                retrieval_passed,
                True,
                retrieved_headings,
                answer,
            )
    return None, retrieval_passed, False, retrieved_headings, answer


async def main() -> None:
    _use_utf8_output()
    cfg = load_config()
    cfg.validate()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    cases = load_cases(EVAL_PATH)
    selected = [case for case in cases if case.expect is not None][:IN_SCOPE_CASES]
    selected.append(next(case for case in cases if case.expect is None))
    if len(selected) != IN_SCOPE_CASES + 1:
        raise RuntimeError(
            "Eval file must contain at least four in-scope and one out-of-scope case"
        )

    client = OpenAI(api_key=cfg.api_key("openai"), base_url=cfg.llm_base_url)
    tts = build_tts(cfg)
    system_prompt = build_system_prompt(cfg)
    tools = [
        {
            "type": "function",
            "function": {
                "name": SEARCH_KNOWLEDGE,
                "description": "Search the FAQ before answering a knowledge question.",
                "parameters": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            },
        }
    ]

    print("Latency starts at text transcript and ends at the first Piper audio frame.")
    print("Five fixed eval questions per config; transcription/VAD/WebRTC are excluded.")
    print("max_tokens,mean_post_stt_latency_s,grounded_retrievals,audio_responses,total")
    for max_tokens in MODEL_CONFIGS:
        cfg_for_run = replace(cfg, llm_max_tokens=max_tokens)
        timings = []
        grounded = 0
        audio_responses = 0
        for case in selected:
            duration, retrieval_passed, audio_generated, headings, answer = await _measure_case(
                client, cfg_for_run, kb, tts, system_prompt, tools, case
            )
            grounded += retrieval_passed
            audio_responses += audio_generated
            if duration is not None:
                timings.append(duration)
            print(
                f"  {max_tokens}: question={case.question!r}; "
                f"expected={case.expect!r}; got={headings!r}; "
                f"grounded={retrieval_passed}; audio={audio_generated}; "
                f"answer={answer[:100]!r}"
            )
        mean_latency = f"{statistics.mean(timings):.3f}" if timings else "N/A"
        print(f"{max_tokens},{mean_latency},{grounded},{audio_responses},{len(selected)}")


if __name__ == "__main__":
    asyncio.run(main())
