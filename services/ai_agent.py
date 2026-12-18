"""AI Research Assistant answers.

SPEED: answers are streamed, so the first words show in about a second instead of waiting for
the whole answer.

Which AI answers (first one that is set up):
1. Claude (Anthropic API): add ANTHROPIC_API_KEY to Streamlit secrets.
   Optional AI_MODEL secret picks the model (default claude-opus-5-5; claude-haiku-5-5 is the
   cheapest and fastest), AI_EFFORT picks how hard it thinks (default "low" = fastest).
2. A local Ollama server (only works when the app runs on your own computer).
"""
import json
import os

import requests
import streamlit as st

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:3b"
DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "low"

SYSTEM_PROMPT = """You are ORINNCO's AI Research Assistant for students and researchers in
biology, biotechnology and bioinformatics.
Explain scientific topics accurately and clearly, with short headings and mechanisms where useful.
Keep answers focused: usually under 400 words unless the question needs more.
Never invent research papers, citations or experimental results.
Say clearly when something is general knowledge rather than verified evidence."""

NOT_READY = ("The AI assistant is not switched on yet. The owner needs to add an ANTHROPIC_API_KEY "
             "in Streamlit secrets.")


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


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


def _stream_ollama(question, context):
    prompt = f"{SYSTEM_PROMPT}\n\n{_user_prompt(question, context)}"
    try:
        with requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": True},
                           stream=True, timeout=(3, 120)) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                chunk = json.loads(line)
                if chunk.get("response"):
                    yield chunk["response"]
                if chunk.get("done"):
                    break
    except requests.exceptions.ConnectionError:
        yield NOT_READY
    except requests.exceptions.RequestException:
        yield "The AI service is not available right now. Please try again later."


def stream_answer(question, context=""):
    """Yield the answer piece by piece (use with st.write_stream)."""
    if not question or not question.strip():
        yield "Please enter a scientific question."
        return
    api_key = _secret("ANTHROPIC_API_KEY")
    if api_key:
        yield from _stream_claude(question, context, api_key)
    else:
        yield from _stream_ollama(question, context)


def generate_answer(question, context=""):
    """The whole answer as one string."""
    return "".join(stream_answer(question, context)).strip()
