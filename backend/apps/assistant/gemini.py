"""Cloud adapter: callers must supply only approved public or synthetic content."""
import json
import os
import re
from urllib.request import Request, urlopen
from .local_ai import AIUnavailable

def call(model, action, payload):
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key or not re.fullmatch(r'[A-Za-z0-9._-]+', model):
        raise AIUnavailable('Configure a Gemini API key and model first.')
    try:
        req = Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:{action}', data=json.dumps(payload).encode(), headers={'Content-Type':'application/json','x-goog-api-key':key})
        with urlopen(req, timeout=45) as response:
            return json.loads(response.read(2_000_000))
    except (OSError, ValueError) as exc:
        raise AIUnavailable('Gemini unavailable; check model, quota and connection.') from exc

def generate(model, prompt):
    result = call(model, 'generateContent', {'contents':[{'parts':[{'text':prompt}]}], 'generationConfig':{'temperature':0.1,'maxOutputTokens':256}})
    try:
        return ''.join(p.get('text','') for p in result['candidates'][0]['content']['parts']).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise AIUnavailable('Gemini returned no answer.') from exc

def embed(model, text, query=False):
    return call(model, 'embedContent', {'model':'models/'+model,'content':{'parts':[{'text':text}]},'taskType':'RETRIEVAL_QUERY' if query else 'RETRIEVAL_DOCUMENT'})['embedding']['values']
