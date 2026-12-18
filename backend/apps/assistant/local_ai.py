"""Shared local Ollama client. No institutional data is retrieved here."""
import json
import math
import os
from threading import BoundedSemaphore
from urllib.request import Request, urlopen
from urllib.error import URLError

BASE = 'http://127.0.0.1:11434'
LANGUAGE_MODEL = os.getenv('EDUSMART_LANGUAGE_MODEL', 'qwen2.5:3b')
EMBEDDING_MODEL = os.getenv('EDUSMART_EMBEDDING_MODEL', 'nomic-embed-text')
_slot = BoundedSemaphore(1)

class AIUnavailable(RuntimeError):
    pass

def _call(path, payload=None, timeout=120):
    if not _slot.acquire(blocking=False):
        raise AIUnavailable('Local AI is busy. Try again shortly.')
    try:
        body = None if payload is None else json.dumps(payload).encode('utf-8')
        request = Request(BASE + path, data=body, headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read(4_000_000))
        if not isinstance(result, dict) or result.get('error'):
            raise AIUnavailable('Unexpected local AI response.')
        return result
    except (URLError, OSError, ValueError) as exc:
        raise AIUnavailable('Local AI request failed. Check Ollama and installed models.') from exc
    finally:
        _slot.release()

def installed_models():
    return [m['name'] for m in _call('/api/tags', timeout=5).get('models', []) if isinstance(m, dict) and 'name' in m]

def generate(prompt, system='Answer concisely and do not invent facts.'):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt)>12000:
        raise ValueError('Prompt must contain 1–12000 characters.')
    result = _call('/api/generate', {'model': LANGUAGE_MODEL, 'prompt': prompt, 'system': system, 'stream': False, 'options': {'temperature': 0.1, 'num_ctx': 4096, 'num_predict': 256}})
    answer = result.get('response')
    if not isinstance(answer, str) or not answer.strip():
        raise AIUnavailable('Model returned no answer.')
    return answer.strip()

def embed(text, *, query=False):
    if not isinstance(text, str) or not text.strip() or len(text)>12000:
        raise ValueError('Embedding input must contain 1–12000 characters.')
    # Nomic retrieval uses distinct query and document task prefixes.
    prefix = ('search_query: ' if query else 'search_document: ') if EMBEDDING_MODEL.startswith('nomic-embed-text') else ''
    result = _call('/api/embeddings', {'model': EMBEDDING_MODEL, 'prompt': prefix + text})
    vector = result.get('embedding')
    if not isinstance(vector, list) or not vector or not all(isinstance(x, (int,float)) and math.isfinite(x) for x in vector):
        raise AIUnavailable('Invalid embedding returned.')
    norm = math.sqrt(sum(x*x for x in vector))
    if not norm or not math.isfinite(norm):
        raise AIUnavailable('Invalid embedding norm.')
    return [x/norm for x in vector]
