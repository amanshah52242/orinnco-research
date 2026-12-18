"""AI Research Assistant answers.

SPEED: answers are streamed, so the first words show in about a second instead of waiting for
the whole answer.

Which AI answers (the first one that has a key in Streamlit secrets):
1. GROQ_API_KEY   - FREE, no card (console.groq.com). Very fast. Optional GROQ_MODEL.
2. GEMINI_API_KEY - FREE, no card (aistudio.google.com/apikey). Optional GEMINI_MODEL.
3. ANTHROPIC_API_KEY - Claude (paid). Optional AI_MODEL and AI_EFFORT.
4. A local Ollama server (only works when the app runs on your own computer).
With no key at all the app still works; the assistant only shows a friendly message.
"""
import json
import os

import requests
import streamlit as st

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:3b"
DEFAULT_MODEL = "claude-opus-5-5"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_DEFAULT_MODEL = "openai/gpt-oss-120b"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
GEMINI_DEFAULT_MODEL = "gemini-flash-lite-latest"  # the free tier gives Flash-Lite the most requests a day
DEFAULT_EFFORT = "low"

SYSTEM_PROMPT = """You are ORINNCO's AI Research Assistant for students and researchers in
biology, biotechnology and bioinformatics.
Explain scientific topics accurately and clearly, with short headings and mechanisms where useful.
Keep answers focused: usually under 400 words unless the question needs more.
Never invent research papers, citations or experimental results.
Say clearly when something is general knowledge rather than verified evidence."""

NOT_READY = "🤖 The AI assistant is not switched on yet. All other tools work as usual."
OWNER_HINT = " (Owner: add a free GROQ_API_KEY or GEMINI_API_KEY in Streamlit secrets to switch it on.)"
BUSY = "The free AI limit for now is used up. Please try again in a few minutes."


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def _is_owner():
    try:
        from core.admin_tools import looks_like_admin
        return looks_like_admin()
    except Exception:
        return False


@st.cache_resource(show_spinner=False)
def _claude_client(api_key):
    """One Claude client for the whole server: it keeps its connection open, so answers start faster."""
    import anthropic
    return anthropic.Anthropic(api_key=api_key, max_retries=2, timeout=120)


def _user_prompt(question, context):
    return (f"Retrieved scientific evidence:\n{context}\n\nQuestion:\n{question}" if context
            else question)


def _stream_claude(question, context, api_key):
    import anthropic
    model = _secret("AI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL
    effort = _secret("AI_EFFORT", DEFAULT_EFFORT) or DEFAULT_EFFORT
    params = dict(
        model=model,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={"effort": effort},
        messages=[{"role": "user", "content": _user_prompt(question, context)}],
    )
    client = _claude_client(api_key)
    try:
        if model.startswith(("claude-opus-5", "claude-fable-5", "claude-sonnet-5-5")):
            # If the model declines a question, the API retries it on a suitable model by itself.
            stream_ctx = client.beta.messages.stream(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **params)
        else:
            stream_ctx = client.messages.stream(**params)
        with stream_ctx as stream:
            yield from stream.text_stream
            final = stream.get_final_message()
        if final.stop_reason == "refusal":
            yield "\n\nSorry, I can't help with that question. Please ask another scientific question."
        elif final.stop_reason == "max_tokens":
            yield "\n\n_(The answer was cut short. Ask a narrower question for the rest.)_"
    except anthropic.AuthenticationError:
        yield "The AI key is not valid. The owner should check ANTHROPIC_API_KEY in Streamlit secrets."
    except anthropic.RateLimitError:
        yield "The AI is busy right now. Please try again in a minute."
    except anthropic.APIStatusError as error:
        yield f"The AI service had a problem ({error.status_code}). Please try again later."
    except anthropic.APIConnectionError:
        yield "Could not reach the AI service. Please try again in a moment."


def _sse_lines(response):
    """The data parts of a server-sent-events stream.
    Always read as UTF-8: these streams say "text/event-stream" without a charset, and the
    requests library then guesses Latin-1, which turned "FRET‑based" into "FRETâ\x80\x91based"."""
    for raw in response.iter_lines():  # whole lines as bytes, so no character is cut in half
        line = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
        if line.startswith("data:"):
            yield line[5:].strip()


def _stream_groq(question, context, api_key):
    """Groq's free plan (no card). It speaks the OpenAI chat format."""
    model = _secret("GROQ_MODEL", GROQ_DEFAULT_MODEL) or GROQ_DEFAULT_MODEL
    body = {"model": model, "stream": True, "max_tokens": 4000,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": _user_prompt(question, context)}]}
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"  # think less, answer faster
    try:
        with _http().post(GROQ_URL, json=body, stream=True, timeout=(5, 120),
                          headers={"Authorization": f"Bearer {api_key}"}) as response:
            if response.status_code == 429:
                yield BUSY
                return
            if response.status_code in (401, 403):
                yield "The Groq key is not valid. The owner should check GROQ_API_KEY in Streamlit secrets."
                return
            response.raise_for_status()
            for data in _sse_lines(response):
                if data == "[DONE]":
                    break
                for choice in json.loads(data).get("choices") or []:
                    text = (choice.get("delta") or {}).get("content")
                    if text:
                        yield text
    except requests.exceptions.RequestException:
        yield "The AI service is not available right now. Please try again in a moment."


def _stream_gemini(question, context, api_key):
    """Google Gemini's free tier (key from Google AI Studio, no card)."""
    model = _secret("GEMINI_MODEL", GEMINI_DEFAULT_MODEL) or GEMINI_DEFAULT_MODEL
    body = {"systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": _user_prompt(question, context)}]}],
            "generationConfig": {"maxOutputTokens": 4000}}
    try:
        with _http().post(GEMINI_URL.format(model=model), json=body, stream=True, timeout=(5, 120),
                          headers={"x-goog-api-key": api_key}) as response:
            if response.status_code == 429:
                yield BUSY
                return
            if response.status_code in (400, 401, 403) and "API key" in response.content.decode("utf-8", errors="replace"):
                yield "The Gemini key is not valid. The owner should check GEMINI_API_KEY in Streamlit secrets."
                return
            response.raise_for_status()
            got_text = False
            for data in _sse_lines(response):
                chunk = json.loads(data)
                for cand in chunk.get("candidates") or []:
                    for part in (cand.get("content") or {}).get("parts") or []:
                        if part.get("text") and not part.get("thought"):
                            got_text = True
                            yield part["text"]
            if not got_text:
                yield "Sorry, I could not answer that. Please ask the question in another way."
    except requests.exceptions.RequestException:
        yield "The AI service is not available right now. Please try again in a moment."


@st.cache_resource(show_spinner=False)
def _http():
    """One shared HTTP session: it keeps connections open, so answers start faster."""
    return requests.Session()


def _stream_ollama(question, context):
    prompt = f"{SYSTEM_PROMPT}\n\n{_user_prompt(question, context)}"
    try:
        with requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": True},
                           stream=True, timeout=(3, 120)) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                chunk = json.loads(line.decode("utf-8", errors="replace"))
                if chunk.get("response"):
                    yield chunk["response"]
                if chunk.get("done"):
                    break
    except requests.exceptions.ConnectionError:
        yield NOT_READY + (OWNER_HINT if _is_owner() else "")
    except requests.exceptions.RequestException:
        yield "The AI service is not available right now. Please try again later."


def stream_answer(question, context=""):
    """Yield the answer piece by piece (use with st.write_stream)."""
    if not question or not question.strip():
        yield "Please enter a scientific question."
        return
    if _secret("GROQ_API_KEY"):
        yield from _stream_groq(question, context, _secret("GROQ_API_KEY"))
    elif _secret("GEMINI_API_KEY"):
        yield from _stream_gemini(question, context, _secret("GEMINI_API_KEY"))
    elif _secret("ANTHROPIC_API_KEY"):
        yield from _stream_claude(question, context, _secret("ANTHROPIC_API_KEY"))
    else:
        yield from _stream_ollama(question, context)


def generate_answer(question, context=""):
    """The whole answer as one string."""
    return "".join(stream_answer(question, context)).strip()
