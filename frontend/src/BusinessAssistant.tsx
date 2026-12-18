import { useState } from 'react';
const businessQuestions = ['How many active students do we have?', 'How many instructors are registered?', 'How many active courses are available?', 'How many students are enrolled?', 'Show today’s attendance summary', 'What classes are scheduled tomorrow?', 'How much money have we collected this month?', 'What is the total outstanding balance?', 'How much salary has been paid this month?', 'What is the total institute portion this month?', 'How many applications are pending?', 'Which students are enrolled in today’s classes?', 'Which ones have paid?', 'Which students have outstanding balances?', 'Which teachers have classes tomorrow?', 'Summarize last month’s institutional performance'];
type Reply = {answer:string;source:string;period:string;mode?:string};
export default function BusinessAssistant({csrfToken}:{csrfToken:string}) {
  const [mode,setMode] = useState<'business'|'documents'>('business');
  const [q,setQ] = useState('');
  const [reply,setReply] = useState<Reply|null>(null);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  async function ask(question:string) {
    if(busy || !question.trim()) return;
    setQ(question); setBusy(true); setError(''); setReply(null);
    try {
      const endpoint = mode==='business'?'/api/v1/assistant/ask/':'/api/v1/assistant/documents/ask/';
      const r = await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrfToken},body:JSON.stringify({question})});
      if(!r.ok) throw new Error(r.status===403?'Permission denied for this information.':'Unable to retrieve an answer.');
      setReply(await r.json());
    } catch(e) {setError(e instanceof Error?e.message:'Request failed');} finally {setBusy(false);}
  }
  function switchMode(next:'business'|'documents') {setMode(next);setQ('');setReply(null);setError('');}
  return <section className="landing land-section" style={{padding:24,borderRadius:16}}>
    <span className="land-eyebrow">INSTITUTIONAL AI</span><h2>EduSmart Internal Assistant</h2>
    <div className="land-chips"><button disabled={busy} aria-pressed={mode==='business'} onClick={()=>switchMode('business')}>Business queries</button><button disabled={busy} aria-pressed={mode==='documents'} onClick={()=>switchMode('documents')}>Document assistant</button></div>
    <p>{mode==='business'?'Read-only queries against actual institutional records.':'Administrator-only approved knowledge search. Private questions never go to Gemini.'}</p>
    <div className="land-chat">{mode==='business'&&<div className="land-chips">{businessQuestions.map(s=><button key={s} disabled={busy} onClick={()=>void ask(s)}>{s}</button>)}</div>}
    <form onSubmit={e=>{e.preventDefault();void ask(q);}}><input aria-label="Institutional question" required maxLength={mode==='business'?300:400} value={q} onChange={e=>setQ(e.target.value)}/><button className="land-btn" disabled={busy}>{busy?'Retrieving…':'Ask'}</button></form>
    {error&&<p role="alert">{error}</p>}{reply&&<div role="status"><p style={{whiteSpace:'pre-wrap'}}>{reply.answer}</p><p>Source: {reply.source}<br/>Period: {reply.period}<br/>{reply.mode==='extractive'?'Mode: Retrieved passages (not generated)':reply.mode==='local_rag'?'Mode: Local AI':reply.mode==='fallback'?'Mode: No match':'Mode: Database query'}</p></div>}</div></section>;
}
