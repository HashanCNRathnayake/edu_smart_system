import { useEffect, useRef, useState } from "react";
import { ChevronDown, LockKeyhole, LogOut, Mail, ShieldCheck } from "lucide-react";
import "./ProfileDropdown.css";

interface ProfileDropdownProps {
  user: { name: string; username: string; email: string; email_verified: boolean; is_superuser: boolean; groups: string[] };
  busy: boolean;
  onVerify: () => void;
  onChangePassword: () => void;
  onLogout: () => void;
}

/** Account disclosure: native buttons support keyboard navigation without custom menu roles. */
export default function ProfileDropdown({ user, busy, onVerify, onChangePassword, onLogout }: ProfileDropdownProps) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const role = user.is_superuser ? "Administrator" : user.groups.join(", ") || "User";

  useEffect(() => {
    if (!open) return;
    // Register listeners only while expanded; remove them on close or unmount.
    function outside(event: PointerEvent) {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpen(false);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  function select(action: () => void) {
    setOpen(false);
    trigger.current?.focus();
    action();
  }

  return (
    <div className="account-dropdown" ref={root} onBlur={event => {
      if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
    }}>
      <button ref={trigger} type="button" className="profile account-trigger" aria-expanded={open} aria-controls="account-panel" aria-label={`Account options for ${user.name}`} onClick={() => setOpen(value => !value)}>
        <span className="avatar" aria-hidden="true">{user.name.charAt(0).toUpperCase()}</span>
        <span className="profile-copy"><strong>{user.name}</strong><span>{role}</span></span>
        <ChevronDown size={16} aria-hidden="true" />
      </button>
      <div id="account-panel" className="account-panel" hidden={!open}>
        <div className="account-details">
          <strong>{user.name}</strong><span>{user.username}</span><span>{user.email || "No email configured"}</span>
          {user.email_verified === true ? <span className="account-verified"><ShieldCheck size={16} /> Email verified</span> : <span>{user.email ? "Email not verified" : "Ask your administrator to add an email."}</span>}
        </div>
        {user.email && user.email_verified === false && <button type="button" onClick={() => select(onVerify)}><Mail size={17} /> Verify email</button>}
        <button type="button" onClick={() => select(onChangePassword)}><LockKeyhole size={17} /> Change password</button>
        <button type="button" className="account-signout" disabled={busy} onClick={() => select(onLogout)}><LogOut size={17} /> {busy ? "Signing out…" : "Sign out"}</button>
      </div>
    </div>
  );
}
