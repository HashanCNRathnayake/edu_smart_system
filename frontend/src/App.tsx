import DashboardInsights, {GlobalSearch} from "./DashboardInsights";
import InstitutionSettings, {useInstitution} from "./InstitutionSettings";
import Notifications from "./Notifications";
import DashboardAssistant from "./DashboardAssistant";
import AIManagement from "./AIManagement";
import MotionField from './MotionField';
import Landing from "./Landing";
import BusinessAssistant from "./BusinessAssistant";
import Registration, { ApplicationReview } from "./Registration";
import Reports from "./Reports";
import Payroll, { PayrollSummary } from "./Payroll";
import Payments, { FinanceSummary } from "./Payments";
import AttendanceManagement, { AttendanceSummary } from "./AttendanceManagement";
import TimetableManagement from "./TimetableManagement";
import UpcomingClasses from "./UpcomingClasses";
import AcademicManagement from "./AcademicManagement";
import ProfileDropdown from "./components/ProfileDropdown";
import TeacherManagement from "./TeacherManagement";
import StudentManagement from "./StudentManagement";
import {
  Bell,
  BookOpen,
  Bot,
  CalendarDays,
  CircleDollarSign,
  Clock3,
  CreditCard,
  FileText,
  GraduationCap,
  Home,
  LayoutDashboard,
  Search,
  Settings,
  Sparkles,
  TrendingUp,
  UserPlus,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";



import "./App.css";
import AccountSecurity from "./AccountSecurity";
import type { SecurityMode } from "./AccountSecurity";

const menuItems = [
  { label: "Dashboard", icon: LayoutDashboard, active: true },
  { label: "Students", icon: Users },
  { label: "Teachers", icon: UserPlus },
  { label: "Courses", icon: BookOpen },
  { label: "Timetable", icon: CalendarDays },
  { label: "Attendance", icon: Clock3 },
  { label: "Payments", icon: CreditCard },
  { label: "Payroll", icon: CircleDollarSign },
  { label: "Applications", icon: GraduationCap },
  { label: "Reports", icon: TrendingUp },
  { label: "Notifications", icon: Bell },
  { label: "Documents", icon: FileText },
  { label: "AI Assistant", icon: Sparkles },
  { label: "AI Management", icon: Sparkles },
  { label: "Settings", icon: Settings },
];



type User = {payroll_permissions:{view:boolean;rate:boolean;generate:boolean;change:boolean};payment_permissions:{view:boolean;issue:boolean;record:boolean};attendance_permissions: {view:boolean;add:boolean;change:boolean};timetable_permissions: Record<"classroom" | "scheduledclass", {view:boolean; add:boolean; change:boolean}>;academic_permissions: Record<"course" | "batch" | "enrolment", {view:boolean; add:boolean; change:boolean}>;can_view_teachers: boolean; can_add_teachers: boolean; can_change_teachers: boolean; email: string; email_verified: boolean; username: string; name: string; is_staff: boolean; is_superuser: boolean; groups: string[]; can_view_students: boolean; can_add_students: boolean; can_change_students: boolean};
type Session = {user: User | null; csrfToken: string};

function App() {
  const [securityMode, setSecurityMode] = useState<SecurityMode | null>(() => {const action = new URLSearchParams(location.search).get('action'); return action === 'reset' || action === 'verify' ? action : null;});
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/v1/me/', {signal: controller.signal, cache: 'no-store'})
      .then(r => {if (!r.ok) throw new Error('Session check failed'); return r.json();})
      .then(setSession).catch(() => {if (!controller.signal.aborted) setError('Cannot connect to the backend. Reload to retry.');});
    return () => controller.abort();
  }, []);
  async function auth(action: 'login' | 'logout') {
    if (!session || busy) return;
    setBusy(true); setError("");
    try {
      const r = await fetch(`/api/v1/auth/${action}/`, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': session.csrfToken}, body: JSON.stringify(action === 'login' ? {username, password} : {})});
      if (!r.ok) throw new Error(r.status === 401 ? 'Incorrect username or password.' : `Request failed (HTTP ${r.status}). Reload and try again.`);
      setSession(await r.json()); setPassword("");
    } catch (e) {setError(e instanceof Error ? e.message : 'Request failed');}
    finally {setBusy(false);}
  }
  const query = new URLSearchParams(location.search);
  if (!securityMode && !query.has("register") && !query.has("login")) return <Landing signedIn={!!session?.user}/>;
  if (!session) return <div className="auth-screen"><p role="status">{error || 'Checking session…'}</p>{error && <button onClick={() => location.reload()}>Retry</button>}</div>;
  if (new URLSearchParams(location.search).get("register") === "1") return <Registration csrfToken={session.csrfToken}/>;
  if (securityMode) return <AccountSecurity key={securityMode} mode={securityMode} csrfToken={session.csrfToken} close={()=>{history.replaceState(null,'',location.pathname); setSecurityMode(null); location.reload();}}/>;
  if (!session.user) return <div className="auth-screen premium-login"><MotionField/><aside className="login-intro"><a className="public-back" href="/">← EduSmart home</a><span>CONNECTED EDUCATION</span><h2>Welcome to smarter administration.</h2><p>One secure workspace for academic records, finance and intelligent assistance.</p></aside><form className="auth-card" onSubmit={e => {e.preventDefault(); void auth('login');}}><GraduationCap size={40}/><h1>EduSmart</h1><p>Sign in to your institution</p><label>Username<input autoComplete="username" required value={username} onChange={e => setUsername(e.target.value)}/></label><label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)}/></label>{error && <p role="alert">{error}</p>}<button disabled={busy} type="submit">{busy ? 'Signing in…' : 'Sign in'}</button><button type="button" onClick={()=>setSecurityMode("forgot")}>Forgot password?</button><a className="public-register" href="?register=1">Apply for student registration →</a><a className="public-back" href="/">← Back to home</a></form></div>;
  return <Dashboard key={session.user.username} user={session.user} csrfToken={session.csrfToken} logout={() => void auth('logout')} busy={busy} error={error} openSecurity={setSecurityMode}/>;
}

function Dashboard({user, csrfToken, logout, busy, error, openSecurity}: {user: User; csrfToken: string; logout: () => void; busy: boolean; error: string; openSecurity: (mode: SecurityMode) => void}) {
  const [profile,setProfile] = useInstitution();
  const [page, setPage] = useState("Dashboard");
  const [addOnOpen, setAddOnOpen] = useState(false);
  const [revision, setRevision] = useState(0);
  const [count, setCount] = useState<number | null>(null);
  const [studentsLoading, setStudentsLoading] = useState(user.can_view_students);
  const [studentsError, setStudentsError] = useState<string | null>(user.can_view_students ? null : 'No permission to view students');
  useEffect(() => {
    if (!user.can_view_students) return;
    const controller = new AbortController();
    setStudentsLoading(true);
    setStudentsError(null);
    setCount(null);
    async function load() {
      try {
        const response = await fetch('/api/v1/students/', {signal: controller.signal});
        if (!response.ok) throw new Error(`Student API: HTTP ${response.status}`);
        const data = await response.json();
        if (Array.isArray(data)) setCount(data.length);
        else if (typeof data.count === 'number') setCount(data.count);
        else throw new Error('Unexpected student API response');
      } catch (e) {if (!controller.signal.aborted) setStudentsError(e instanceof Error ? e.message : 'Unable to load students');}
      finally {if (!controller.signal.aborted) setStudentsLoading(false);}
    }
    void load(); return () => controller.abort();
  }, [user.can_view_students, revision]);
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';

  const today = new Intl.DateTimeFormat("en-GB", {
    weekday: "long",
    day: "2-digit",
    month: "long",
    year: "numeric",
  }).format(new Date());

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            {profile.logo ? <img className="institution-brand-logo" src={profile.logo} alt="Institution logo"/> : <GraduationCap size={31} strokeWidth={2.4} />}
          </div>

          <div>
            <h1>EduSmart</h1>
            <p>
              AI-Assisted Smart
              <br />
              Administrative System
            </p>
          </div>
        </div>

        <nav className="side-nav">
          {menuItems.map(({ label, icon: Icon }) => (
            <button
              key={label}
              disabled={!(label === "Settings" && user.is_superuser) && !(label === "Notifications" && user.is_superuser) && !(label === "AI Management" && user.is_superuser) && !(label === "Applications" && user.can_view_students && user.can_add_students) && label !== "Reports" && label !== "Documents" && label !== "AI Assistant" && !(label === "Payroll" && user.payroll_permissions?.view) && !(label === "Payments" && user.payment_permissions?.view) && !(label === "Attendance" && user.attendance_permissions?.view) && label !== "Dashboard" && !(label === "Students" && user.can_view_students) && !(label === "Teachers" && user.can_view_teachers) && !(label === "Timetable" && Object.values(user.timetable_permissions ?? {}).some(p => p.view)) && !(label === "Courses" && Object.values(user.academic_permissions ?? {}).some(p => p.view))}
              onClick={() => {setAddOnOpen(false); setPage(label);}}
              className={`nav-link ${page === label ? "active" : ""}`}
            >
              <Icon size={20} strokeWidth={2} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="institution">
          <div className="institution-icon">
            <Home size={22} />
          </div>

          <div>
            <strong className="institution-name">{profile.name || "Institution not configured"}</strong>
            <span>{profile.tagline || (profile.name ? "Institution workspace" : "Institution settings pending")}</span>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="search-box">
            <Search size={19} />
            <GlobalSearch navigate={p=>{setAddOnOpen(false);setPage(p);}}/>
          </div>

          <div className="topbar-actions">
            <button className="notification-button" disabled={!user.is_superuser} title="Open Notification Centre" onClick={()=>setPage("Notifications")}>
              <Bell size={21} />
              
            </button>

            <ProfileDropdown user={user} busy={busy} onVerify={() => openSecurity("send-verification")} onChangePassword={() => openSecurity("change")} onLogout={logout} />
          </div>
        </header>

        <div className="page">
          {error && <p role="alert">{error}</p>}
          {page === "Settings" && user.is_superuser ? <InstitutionSettings profile={profile} csrfToken={csrfToken} onSaved={setProfile}/> : page === "Notifications" && user.is_superuser ? <Notifications csrfToken={csrfToken}/> : page === "AI Management" && user.is_superuser ? <AIManagement csrfToken={csrfToken}/> : page === "AI Assistant" ? <BusinessAssistant csrfToken={csrfToken}/> : page === "Applications" ? <ApplicationReview csrfToken={csrfToken}/> : page === "Documents" ? <Reports key="documents" documentsOnly/> : page === "Reports" ? <Reports key="reports"/> : page === "Payroll" && user.payroll_permissions?.view ? <Payroll rights={user.payroll_permissions} csrfToken={csrfToken}/> : page === "Payments" && user.payment_permissions?.view ? <Payments rights={user.payment_permissions} csrfToken={csrfToken}/> : page === "Attendance" && user.attendance_permissions?.view ? <AttendanceManagement csrfToken={csrfToken} rights={user.attendance_permissions} /> : page === "Timetable" && user.timetable_permissions ? <TimetableManagement csrfToken={csrfToken} rights={user.timetable_permissions} /> : page === "Courses" && user.academic_permissions ? <AcademicManagement csrfToken={csrfToken} rights={user.academic_permissions} /> : page === "Teachers" && user.can_view_teachers ? <TeacherManagement csrfToken={csrfToken} canAdd={user.can_add_teachers} canEdit={user.can_change_teachers} initialAdd={false} onChanged={() => {}} /> : page === "Students" ? <StudentManagement csrfToken={csrfToken} canAdd={user.can_add_students} canEdit={user.can_change_students} initialAdd={addOnOpen} onChanged={() => setRevision(v => v + 1)} /> : <>
          <section className="page-heading">
            <div>
              <h2>{user ? `${greeting}, ${user.name}!` : "Dashboard"}</h2>
              <p>Here's what's happening in your institution today.</p>
            </div>

            <div className="date-box">
              <CalendarDays size={19} />
              <div>
                <strong>{today}</strong>
                <span>Local date</span>
              </div>
            </div>
          </section>

          <section className="stats-grid">
            <article className="stat-card">
              <div className="stat-icon blue">
                <Users size={28} />
              </div>

              <div className="stat-main">
                <span>Total Students</span>
<strong>{studentsLoading ? "…" : count ?? "—"}</strong>
                <small role="status">{studentsLoading ? "Loading students…" : studentsError ?? `${count} registered students`}</small>
              </div>
            </article>

            <article className="stat-card">
              <div className="stat-icon green">
                <Clock3 size={28} />
              </div>

              <div className="stat-main">
                <span>Today's Attendance</span>
                <AttendanceSummary allowed={!!user.attendance_permissions?.view} />
              </div>
            </article>

            <article className="stat-card danger">
              <div className="stat-icon red">
                <CreditCard size={28} />
              </div>

              <div className="stat-main">
                <span>Outstanding Payments</span>
                <FinanceSummary allowed={!!user.payment_permissions?.view} field="outstanding"/>
              </div>
            </article>

            <article className="stat-card">
              <div className="stat-icon cyan">
                <TrendingUp size={28} />
              </div>

              <div className="stat-main">
                <span>Monthly Revenue</span>
                <FinanceSummary allowed={!!user.payment_permissions?.view} field="monthly_revenue"/>
              </div>
            </article>
            {user.payroll_permissions?.view && <>
              <article className="stat-card"><div className="stat-main"><span>Monthly Salary Paid</span><PayrollSummary allowed={true} field="paid"/></div></article>
              <article className="stat-card"><div className="stat-main"><span>Outstanding Salaries</span><PayrollSummary allowed={true} field="outstanding"/></div></article>
            </>}
          </section>

          <DashboardInsights navigate={p=>{setAddOnOpen(false);setPage(p);}}/>

          <section className="bottom-grid">
            <article className="card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <CalendarDays size={21} />
                  <h3>Upcoming Classes</h3>
                </div>

                
              </div>

              <UpcomingClasses allowed={!!user.timetable_permissions?.scheduledclass.view} />
            </article>

            <article className="card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <Sparkles size={21} />
                  <h3>Quick Actions</h3>
                </div>

                
              </div>

              <div className="quick-actions">
                <button disabled={!user.can_view_students || !user.can_add_students} onClick={() => {setAddOnOpen(true); setPage("Students");}} className="quick-action blue-action">
                  <UserPlus size={24} />
                  <div>
                    <strong>Add Student</strong>
                    <span>Register a new student</span>
                  </div>
                </button>

                <button disabled={!user.attendance_permissions?.view || !user.attendance_permissions?.add} onClick={()=>setPage("Attendance")} className="quick-action green-action">
                  <Users size={24} />
                  <div>
                    <strong>Mark Attendance</strong>
                    <span>Take today's attendance</span>
                  </div>
                </button>

                <button disabled={!user.payment_permissions?.view || !user.payment_permissions?.issue} onClick={()=>setPage("Payments")} className="quick-action purple-action">
                  <FileText size={24} />
                  <div>
                    <strong>Create Invoice</strong>
                    <span>Generate fee invoice</span>
                  </div>
                </button>

                <button disabled={!user.academic_permissions?.course.view || !user.academic_permissions?.course.add} onClick={()=>setPage("Courses")} className="quick-action orange-action">
                  <BookOpen size={24} />
                  <div>
                    <strong>Add Course</strong>
                    <span>Create a new course</span>
                  </div>
                </button>

                <button disabled={!Object.values(user.timetable_permissions ?? {}).some(p=>p.view)} onClick={()=>setPage("Timetable")} className="quick-action cyan-action">
                  <CalendarDays size={24} />
                  <div>
                    <strong>Manage Timetable</strong>
                    <span>View or edit schedule</span>
                  </div>
                </button>

                <button disabled={false} onClick={()=>setPage("AI Assistant")} className="quick-action pink-action">
                  <Bot size={24} />
                  <div>
                    <strong>Ask AI Assistant</strong>
                    <span>Get insights and help</span>
                  </div>
                </button>
              </div>
            </article>
          </section>
          </>}
        </div>
      </main>
      <DashboardAssistant key={user.username} csrfToken={csrfToken} administrator={user.is_superuser} page={page}/>
    </div>
  );
}

export default App;