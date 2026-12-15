import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def generate_answer(question, context=""):

    if not question or not question.strip():
        return "Please enter a scientific question."

    prompt = f"""
You are BioResearch AI, a scientific research assistant.

Explain scientific topics accurately and clearly.
Never invent research papers, citations or experimental results.
Distinguish verified evidence from general knowledge.

Retrieved scientific evidence:
{context if context else "No external evidence supplied."}

User question:
{question}

Give a structured answer with headings and mechanisms.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False
            },
            timeout=180
        )

        response.raise_for_status()

        return response.json().get("response", "").strip()

    except requests.exceptions.ConnectionError:
        return "Ollama is not running."

    except requests.exceptions.RequestException as error:
        return f"AI service error: {error}"