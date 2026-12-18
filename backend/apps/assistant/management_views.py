import io
import os
from pathlib import Path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import AIConfiguration, KnowledgeDocument
from . import gemini, local_ai

def denied(request):
    return not request.user.is_superuser

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def configuration(request):
    if denied(request): return Response({'detail':'Administrator only.'}, status=403)
    config, _ = AIConfiguration.objects.get_or_create(pk=1)
    if request.method == 'POST':
        provider = request.data.get('provider')
        model = request.data.get('gemini_model','')
        instructions = request.data.get('instructions','')
        if provider not in ('gemini','ollama','disabled') or not isinstance(model,str) or len(model)>100 or not isinstance(instructions,str) or len(instructions)>4000:
            return Response({'detail':'Invalid configuration.'},status=400)
        config.provider, config.gemini_model, config.instructions = provider, model, instructions
        config.save()
    return Response({'provider':config.provider,'gemini_model':config.gemini_model,'instructions':config.instructions,'key_configured':bool(os.environ.get('GEMINI_API_KEY'))})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_provider(request):
    if denied(request): return Response({'detail':'Administrator only.'},status=403)
    config, _ = AIConfiguration.objects.get_or_create(pk=1)
    # Fixed synthetic prompt: no private documents or user-entered text leave the server.
    prompt = 'Reply with a short greeting for a fictional educational institution.'
    try:
        if config.provider == 'gemini': answer = gemini.generate(config.gemini_model,prompt)
        elif config.provider == 'ollama': answer = local_ai.generate(prompt)
        else: return Response({'detail':'AI provider disabled.'},status=400)
        if not answer: raise local_ai.AIUnavailable('Empty response.')
        return Response({'answer':answer})
    except local_ai.AIUnavailable as exc: return Response({'detail':str(exc)},status=503)

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def documents(request):
    if denied(request): return Response({'detail':'Administrator only.'},status=403)
    if request.method == 'POST':
        title = request.data.get('title','').strip()
        scope = request.data.get('scope','private')
        text = request.data.get('text','')
        file = request.FILES.get('file')
        if not title or len(title)>200 or scope not in ('public','private'): return Response({'detail':'Invalid title or scope.'},status=400)
        try:
            if file:
                if file.size>5*1024*1024: raise ValueError()
                suffix = Path(file.name).suffix.lower()
                data = file.read()
                if suffix in ('.txt','.md'): text = data.decode('utf-8')
                elif suffix == '.pdf':
                    from pypdf import PdfReader
                    reader = PdfReader(io.BytesIO(data))
                    if len(reader.pages)>100: raise ValueError()
                    text = '\n'.join(p.extract_text() or '' for p in reader.pages)
                elif suffix == '.docx':
                    from docx import Document
                    from zipfile import ZipFile
                    with ZipFile(io.BytesIO(data)) as archive:
                        if sum(x.file_size for x in archive.infolist())>25*1024*1024: raise ValueError()
                    doc = Document(io.BytesIO(data))
                    text = '\n'.join([p.text for p in doc.paragraphs]+[' | '.join(c.text for c in r.cells) for t in doc.tables for r in t.rows])
                else: raise ValueError()
            if not isinstance(text,str) or not text.strip() or len(text)>200000: raise ValueError()
        except Exception: return Response({'detail':'Cannot extract text. Use readable PDF, DOCX or UTF-8 TXT/MD (5 MB maximum, 100 PDF pages).'},status=400)
        KnowledgeDocument.objects.create(title=title,scope=scope,text=text.strip())
    return Response(list(KnowledgeDocument.objects.order_by('-id').values('id','title','scope','enabled','text','created_at')))

@api_view(['PATCH','DELETE'])
@permission_classes([IsAuthenticated])
def document(request, pk):
    if denied(request): return Response({'detail':'Administrator only.'},status=403)
    doc = KnowledgeDocument.objects.filter(pk=pk).first()
    if not doc: return Response({'detail':'Not found.'},status=404)
    if request.method == 'DELETE': doc.delete(); return Response(status=204)
    enabled = request.data.get('enabled')
    if not isinstance(enabled,bool): return Response({'detail':'Expected enabled boolean.'},status=400)
    doc.enabled=enabled; doc.save(update_fields=['enabled'])
    return Response({'enabled':enabled})
