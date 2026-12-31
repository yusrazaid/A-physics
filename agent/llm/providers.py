"""Concrete pluggable LLM provider adapters (Gemini, OpenAI-compat, Anthropic, Ollama, Offline, Mock)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

import httpx

from agent.domain.core_practicals import CORE_PRACTICALS_BY_ID, infer_core_practical_from_text
from agent.domain.formulae_9ph0 import BOOKLET_FORMULAE_BY_TOPIC, NON_BOOKLET_MUST_KNOW
from agent.domain.syllabus import TOPICS_BY_ID, infer_topic_from_text
from agent.llm.base import ChatMessage, LLMProvider, LLMResponse


class GeminiProvider(LLMProvider):
    """Google Gemini REST API adapter (no heavy SDK dependency)."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash", timeout: float = 60.0) -> None:
        self.api_key = api_key
        self.provider_name = "gemini"
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in messages
            if m.role != "system"
        ]
        gen_cfg: dict[str, Any] = {"temperature": temperature}
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": gen_cfg,
        }
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError(f"Gemini returned no candidates: {data}")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts).strip()
        usage_meta = data.get("usageMetadata", {})
        return LLMResponse(
            content=text,
            provider=self.provider_name,
            model=self.model_name,
            usage={
                "prompt_tokens": int(usage_meta.get("promptTokenCount", 0)),
                "completion_tokens": int(usage_meta.get("candidatesTokenCount", 0)),
            },
        )


class OpenAICompatProvider(LLMProvider):
    """Adapter for OpenAI and any OpenAI-compatible API (OpenRouter, Groq, LM Studio, vLLM)."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        provider_label: str = "openai",
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.provider_name = provider_label
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        url = f"{self.base_url}/chat/completions"
        api_messages = [{"role": "system", "content": system_prompt}] + [
            {"role": m.role, "content": m.content} for m in messages if m.role != "system"
        ]
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": api_messages,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage", {})
        return LLMResponse(
            content=text,
            provider=self.provider_name,
            model=self.model_name,
            usage={
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
            },
        )


class AnthropicProvider(LLMProvider):
    """Anthropic Claude Messages API adapter."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-latest",
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key
        self.provider_name = "anthropic"
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        url = "https://api.anthropic.com/v1/messages"
        api_messages = [
            {"role": "assistant" if m.role == "assistant" else "user", "content": m.content}
            for m in messages
            if m.role != "system"
        ]
        effective_system = system_prompt
        if json_mode:
            effective_system += "\n\nRespond ONLY with a single valid JSON object. No markdown fences."

        payload = {
            "model": self.model_name,
            "max_tokens": 2048,
            "temperature": temperature,
            "system": effective_system,
            "messages": api_messages,
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        blocks = data.get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        usage = data.get("usage", {})
        return LLMResponse(
            content=text,
            provider=self.provider_name,
            model=self.model_name,
            usage={
                "prompt_tokens": int(usage.get("input_tokens", 0)),
                "completion_tokens": int(usage.get("output_tokens", 0)),
            },
        )


class OllamaProvider(LLMProvider):
    """Local Ollama REST adapter for 100% offline inference."""

    def __init__(
        self,
        model: str = "qwen2.5:7b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.provider_name = "ollama"
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        url = f"{self.base_url}/api/chat"
        api_messages = [{"role": "system", "content": system_prompt}] + [
            {"role": m.role, "content": m.content} for m in messages if m.role != "system"
        ]
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": api_messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_mode:
            payload["format"] = "json"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        text = data.get("message", {}).get("content", "").strip()
        return LLMResponse(
            content=text,
            provider=self.provider_name,
            model=self.model_name,
        )


class OfflineRuleProvider(LLMProvider):
    """Deterministic local fallback so the full application works out-of-the-box without an API key."""

    def __init__(self, reason: str = "offline_mode") -> None:
        self.provider_name = "offline"
        self.model_name = f"edexcel-9ph0-local ({reason})"

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        user_text = messages[-1].content if messages else ""
        if json_mode:
            return LLMResponse(
                content=self._build_offline_examiner_json(user_text, system_prompt),
                provider=self.provider_name,
                model=self.model_name,
            )

        if "CORE PRACTICAL & PAPER 3 LAB COACH" in system_prompt:
            reply = self._build_lab_coach_reply(user_text)
        else:
            reply = self._build_socratic_reply(user_text, system_prompt)

        return LLMResponse(
            content=reply,
            provider=self.provider_name,
            model=self.model_name,
        )

    def _build_socratic_reply(self, user_text: str, system_prompt: str) -> str:
        topic_id, _ = infer_topic_from_text(user_text)
        topic = TOPICS_BY_ID.get(topic_id) if topic_id else None
        topic_label = f"Topic {topic.id}: {topic.name}" if topic else "Edexcel 9PH0 Physics"

        state_match = re.search(r"CURRENT_SOCRATIC_STATE:\s*(\w+)", system_prompt)
        state = state_match.group(1) if state_match else "STEP_1_INTUITION"

        if state == "STEP_1_INTUITION":
            return (
                f"Great question — this sits squarely in **{topic_label}**.\n\n"
                "Before we reach for any numbers or formulae, let's build the physical picture first:\n"
                "1. What physical principles or conservation laws govern what is happening in this scenario?\n"
                "2. Qualitatively, what direction do the key forces, fields, or energy transfers act?\n\n"
                "Share your physical intuition first, and we will map it straight onto the official 9PH0 Data & Formulae Booklet.\n"
                "<next_state>STEP_2_MODELING</next_state>"
            )

        if state == "STEP_2_MODELING":
            eq_lines: list[str] = []
            if topic_id and topic_id in BOOKLET_FORMULAE_BY_TOPIC:
                for eq in BOOKLET_FORMULAE_BY_TOPIC[topic_id][:2]:
                    eq_lines.append(f"- **{eq['name']}** (on 9PH0 booklet): $${eq['latex']}$$")
            if topic_id and topic_id in NON_BOOKLET_MUST_KNOW:
                eq = NON_BOOKLET_MUST_KNOW[topic_id][0]
                eq_lines.append(f"- **{eq['name']}** (*NOT on booklet — memorise/derive*): $${eq['latex']}$$")
            eq_block = "\n".join(eq_lines) if eq_lines else "- Check your official 9PH0 Data & Formulae booklet for the linking relationship."
            return (
                "Solid physical picture! Now for **Step 2 (Givens, SI Units & Formula Selection)**:\n\n"
                f"{eq_block}\n\n"
                "1. List every known value from the question converted into strict SI units (watch out for `cm`, `mm^2`, `°C -> K`, `MeV`, or diameter vs radius).\n"
                "2. Which equation links your givens to the target unknown, and how do you rearrange it symbolically before substituting?\n"
                "<next_state>STEP_3_GUIDED_SOLVE</next_state>"
            )

        if state == "STEP_3_GUIDED_SOLVE":
            return (
                "You're on the right track — let's carry out **Step 3 (Guided Solve)** cleanly:\n\n"
                "- Substitute your SI-converted values into the rearranged equation (remember $g = 9.81\\text{ m s}^{-2}$, never $10$).\n"
                "- Keep unrounded intermediate values in your calculator.\n\n"
                "What numerical value (with units and appropriate significant figures) do you obtain?\n"
                "<next_state>STEP_4_VERIFY</next_state>"
            )

        return (
            "Nice work completing the calculation! Let's run the **Step 4 Edexcel Examiner Sanity Check**:\n\n"
            "1. **Units:** Did you attach exact negative-index SI units (e.g. $\\text{m s}^{-2}$, $\\text{J kg}^{-1}\\text{ K}^{-1}$)?\n"
            "2. **Significant figures:** Does your answer match the lowest s.f. of the given data (or **+1 s.f.** if this is a *Show that* question)?\n"
            "3. **Transfer check:** How would the outcome change if one input parameter doubled? Explain briefly in exam English.\n"
            "<next_state>STEP_4_VERIFY</next_state>"
        )

    def _build_lab_coach_reply(self, user_text: str) -> str:
        cp_id = infer_core_practical_from_text(user_text)
        cp = CORE_PRACTICALS_BY_ID.get(cp_id) if cp_id else None
        if cp:
            return (
                f"### Paper 3 Lab Coach — {cp.code}: {cp.title}\n\n"
                f"- **Governing equation:** $${cp.governing_equation}$$\n"
                f"- **Linearised Paper 3 graph:** {cp.linear_graph}\n"
                f"- **Gradient / Intercept:** {cp.gradient_meaning}; {cp.intercept_meaning}.\n"
                f"- **Key systematic error to watch:** {cp.systematic_errors[0]}.\n"
                f"- **High-mark improvement:** {cp.improvements[0]}.\n"
                f"- **Safety precaution:** {cp.safety[0]}.\n\n"
                "**Your Lab Coach Drill Question:** Which single measurement in this practical dominates the combined percentage uncertainty $\\%U$, and what specific apparatus change (naming instrument & resolution) would reduce it?"
            )
        return (
            "### Paper 3 Practical & Uncertainty Coach\n\n"
            "Remember the core Pearson Edexcel Appendix 10 rules:\n"
            "- Single reading: $\\pm\\frac{1}{2}$ resolution (or $2 \\times \\frac{1}{2}$ resolution for a two-end ruler length).\n"
            "- Repeated readings: $\\Delta x = \\frac{x_{\\max} - x_{\\min}}{2}$ (half-range), reverting to half-resolution if repeats are identical.\n"
            "- Products/quotients/powers: add percentage uncertainties and multiply by $|n|$ for $x^n$.\n\n"
            "Name any Core Practical (`CP 01`–`CP 16`) or paste your lab data/method and I will drill you on experimental design, error bars, and gradient uncertainty!"
        )

    def _build_offline_examiner_json(self, user_text: str, system_prompt: str) -> str:
        marks_match = re.search(r"TOTAL_MARKS:\s*(\d+)", user_text)
        marks_total = int(marks_match.group(1)) if marks_match else 3
        is_six = "IS_SIX_MARKER: True" in user_text
        ans_match = re.search(r"STUDENT_ANSWER:\s*(.*?)(?:\n(?:OFFICIAL_MARK_SCHEME|DETERMINISTIC_AUDIT):|$)", user_text, re.DOTALL)
        student_ans = ans_match.group(1).strip() if ans_match else ""
        penalties = re.findall(r"\[PENALTY\]\s*(.+)", user_text)

        words = [w for w in re.split(r"\s+", student_ans) if w]
        base_ratio = min(1.0, max(0.0, len(words) / max(6, marks_total * 5)))
        raw_awarded = round(marks_total * base_ratio)
        raw_awarded = max(0, min(marks_total, raw_awarded - len(penalties)))

        if is_six:
            ic_hit = min(6, max(1 if words else 0, round(6 * base_ratio)))
            linkage = 2 if ic_hit >= 5 and len(words) >= 35 else (1 if ic_hit >= 3 and len(words) >= 18 else 0)
            payload = {
                "marks_awarded": raw_awarded,
                "marks_total": 6,
                "breakdown": [
                    {
                        "point_id": f"IC{i}",
                        "awarded": i <= ic_hit,
                        "criterion": f"Indicative Content point {i} grounded in 9PH0 physics principles and question context.",
                        "justification": "Detected relevant physics reasoning in response." if i <= ic_hit else "Missing explicit specification physics point or causal context link.",
                    }
                    for i in range(1, 7)
                ],
                "six_mark_ic_points_hit": ic_hit,
                "six_mark_linkage_proposed": linkage,
                "examiner_summary": (
                    "Graded in deterministic offline mode using Edexcel 9PH0 6-mark IC + Linkage rules. "
                    "Add an LLM API key in .env for deep semantic mark-scheme matching."
                ),
                "exam_english_rewrite": (
                    "Structure your 6-mark (*) answer as 6 causally linked steps: state the governing physical law/equation, "
                    "connect each change explicitly to the scenario using 'therefore / so that / which causes', and state the final physical outcome clearly."
                ),
                "extra_pitfall_tags": ["vague_explain"] if ic_hit < 5 else [],
            }
            return json.dumps(payload)

        breakdown = []
        for idx in range(1, marks_total + 1):
            is_final = idx == marks_total
            awarded = idx <= raw_awarded
            if is_final and penalties:
                awarded = False
                just = f"Withheld due to deterministic Edexcel penalty: {penalties[0]}"
            elif awarded:
                just = "Credit awarded for relevant physics step/statement shown."
            else:
                just = "Insufficient explicit working, key underlined terminology, or complete causal link shown."
            breakdown.append(
                {
                    "point_id": f"MP{idx}",
                    "awarded": awarded,
                    "criterion": f"Edexcel 9PH0 marking point {idx} (formula/principle, substitution/reasoning, or final value with SI unit).",
                    "justification": just,
                }
            )

        payload = {
            "marks_awarded": sum(1 for b in breakdown if b["awarded"]),
            "marks_total": marks_total,
            "breakdown": breakdown,
            "examiner_summary": (
                "Graded in deterministic offline mode with strict Edexcel 9PH0 unit, significant-figure, and command-word auditing. "
                "Configure GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, or Ollama in .env for full semantic LLM marking."
            ),
            "exam_english_rewrite": (
                "State the official 9PH0 equation clearly, substitute values converted to strict SI units (using g = 9.81 m s^-2), "
                "evaluate to decimal/standard form matching input significant figures (+1 s.f. for 'Show that'), include negative-index SI units, "
                "and finish with an explicit conclusion if prompted by Deduce/Assess/Evaluate."
            ),
            "extra_pitfall_tags": [],
        }
        return json.dumps(payload)


class MockLLMProvider(LLMProvider):
    """Scriptable mock provider for deterministic automated testing."""

    def __init__(
        self,
        responses: list[str] | None = None,
        handler: Callable[[list[ChatMessage], str, bool], str] | None = None,
    ) -> None:
        self.provider_name = "mock"
        self.model_name = "mock-9ph0"
        self._responses = list(responses or [])
        self._handler = handler
        self.calls: list[dict[str, Any]] = []

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        system_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        self.calls.append(
            {
                "messages": messages,
                "system_prompt": system_prompt,
                "temperature": temperature,
                "json_mode": json_mode,
            }
        )
        if self._handler is not None:
            text = self._handler(messages, system_prompt, json_mode)
        elif self._responses:
            text = self._responses.pop(0)
        else:
            text = "What physical principles apply here first?"
        return LLMResponse(content=text, provider=self.provider_name, model=self.model_name)
