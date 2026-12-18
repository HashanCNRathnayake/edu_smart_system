import { useState } from 'react';
export type SecurityMode = 'forgot' | 'reset' | 'verify' | 'change' | 'send-verification';
export default function AccountSecurity({mode, csrfToken, close}: {mode: SecurityMode; csrfToken: string; close: () => void}) {
  const [fields, setFields] = useState<Record<string,string>>({});
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState(false);
  const params = new URLSearchParams(location.search);
  const titles = {forgot:'Forgot password', reset:'Reset password', verify:'Verify email', change:'Change password', 'send-verification':'Verify your registered email'};
  const input = (key:string, label:string, type:string, autoComplete:string) => <label>{label}<input required type={type} autoComplete={autoComplete} value={fields[key] || ''} onChange={e=>setFields(p=>({...p,[key]:e.target.value}))}/></label>;
  async function submit() {
    setBusy(true); setMessage('');
    try {
      const payload = {...fields};
      if (mode==='reset' || mode==='verify') {payload.uid=params.get('uid') || ''; payload.token=params.get('token') || '';}
      const r = await fetch(`/api/v1/auth/${mode}/`, {method:'POST', headers:{'Content-Type':'application/json','X-CSRFToken':csrfToken}, body:JSON.stringify(payload)});
      const data = await r.json(); setMessage(data.detail || 'Request failed.'); setSuccess(r.ok);
      if(r.ok) setFields({});
    } catch {setMessage('Request failed. Reload and try again.');} finally {setBusy(false);}
  }
  return <div className="auth-screen"><form className="auth-card" onSubmit={e=>{e.preventDefault(); void submit();}}><h1>{titles[mode]}</h1>
    {!success && <>{mode==='forgot' && input('email','Registered email','email','email')}{mode==='change' && input('current','Current password','password','current-password')}{(mode==='change'||mode==='reset') && <>{input('password','New password','password','new-password')}{input('confirm','Confirm new password','password','new-password')}</>}{mode==='send-verification' && <p>Send a confirmation link to the email assigned by your administrator.</p>}<button disabled={busy} type="submit">{busy?'Please wait…':'Continue'}</button></>}
    {message && <p role={success?'status':'alert'}>{message}</p>}<button type="button" onClick={close}>Back</button></form></div>;
}
