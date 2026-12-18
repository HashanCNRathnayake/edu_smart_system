"""Run from backend: python test_local_ai.py. Uses fictional data only."""
from time import perf_counter
from apps.assistant.local_ai import installed_models, generate, embed, AIUnavailable

def main():
    try:
        print('Installed models:', installed_models())
        start = perf_counter()
        answer = generate('Approved information: applicants submit a form and await approval. No fees are specified. Question: What is the admission fee?', 'Use only approved information. If unknown, refer to administration.')
        print('Generated answer:', answer)
        print(f'Generation seconds: {perf_counter()-start:.2f}')
        start = perf_counter()
        q = embed('How do I join the institute?', query=True)
        a = embed('Applicants complete the student registration form.')
        b = embed('Classroom furniture is made of wood.')
        if not len(q)==len(a)==len(b):
            raise AIUnavailable('Embedding dimensions differ.')
        relevant = sum(x*y for x,y in zip(q,a))
        unrelated = sum(x*y for x,y in zip(q,b))
        print('Embedding dimensions:', len(q))
        print('Relevant similarity:', round(relevant,4), 'Unrelated similarity:', round(unrelated,4))
        print(f'Embedding seconds: {perf_counter()-start:.2f}')
        print('Retrieval smoke test:', 'PASS' if relevant>unrelated else 'REVIEW')
    except AIUnavailable as exc:
        print('AI check failed:', exc)
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
