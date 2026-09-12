import {
  Bell,
  BookOpen,
  Bot,
  CalendarDays,
  ChevronDown,
  CircleDollarSign,
  Clock3,
  CreditCard,
  FileText,
  GraduationCap,
  Home,
  LayoutDashboard,
  Plus,
  Search,
  Settings,
  Sparkles,
  TrendingUp,
  UserPlus,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";

type Student = {
  id: string;
  student_number: string;
  first_name: string;
  last_name: string;
  email: string;
  status: string;
  created_at: string;
};

import "./App.css";

const menuItems = [
  { label: "Dashboard", icon: LayoutDashboard, active: true },
  { label: "Students", icon: Users },
  { label: "Teachers", icon: UserPlus },
  { label: "Courses", icon: BookOpen },
  { label: "Timetable", icon: CalendarDays },
  { label: "Attendance", icon: Clock3 },
  { label: "Payments", icon: CreditCard },
  { label: "Payroll", icon: CircleDollarSign },
  { label: "Reports", icon: TrendingUp },
  { label: "Documents", icon: FileText },
  { label: "AI Assistant", icon: Sparkles },
  { label: "Settings", icon: Settings },
];

const activities = [
  {
    icon: UserPlus,
    title: "New student registered",
    text: "Hashan Rathnayake · STU-0001",
    time: "Recently",
    tone: "green",
  },
  {
    icon: CreditCard,
    title: "Payment module",
    text: "Financial workflow planned",
    time: "Next phase",
    tone: "blue",
  },
  {
    icon: BookOpen,
    title: "Course management",
    text: "Academic module planned",
    time: "Next phase",
    tone: "purple",
  },
  {
    icon: Bot,
    title: "AI assistant",
    text: "RAG and NLP integration planned",
    time: "Later phase",
    tone: "orange",
  },
];

function App() {

  const [students, setStudents] = useState<Student[]>([]);
const [studentsLoading, setStudentsLoading] = useState(true);
const [studentsError, setStudentsError] = useState<string | null>(null);

useEffect(() => {
  const loadStudents = async () => {
    try {
      const response = await fetch("/api/v1/students/");

      if (!response.ok) {
        throw new Error(`Student API returned HTTP ${response.status}`);
      }

      const data: Student[] = await response.json();
      setStudents(data);
    } catch (error) {
      setStudentsError(
        error instanceof Error ? error.message : "Unable to load students",
      );
    } finally {
      setStudentsLoading(false);
    }
  };

  void loadStudents();
}, []);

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
            <GraduationCap size={31} strokeWidth={2.4} />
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
          {menuItems.map(({ label, icon: Icon, active }) => (
            <button
              key={label}
              className={`nav-link ${active ? "active" : ""}`}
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
            <strong>Educational Institute</strong>
            <span>Learn · Grow · Achieve</span>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="search-box">
            <Search size={19} />
            <input
              placeholder="Search students, teachers, courses, or anything..."
              type="text"
            />
            <kbd>Ctrl K</kbd>
          </div>

          <div className="topbar-actions">
            <button className="notification-button">
              <Bell size={21} />
              <span>3</span>
            </button>

            <div className="profile">
              <div className="avatar">H</div>

              <div className="profile-copy">
                <strong>Hashan Admin</strong>
                <span>Administrator</span>
              </div>

              <ChevronDown size={17} />
            </div>
          </div>
        </header>

        <div className="page">
          <section className="page-heading">
            <div>
              <h2>Good morning, Hashan!</h2>
              <p>Here's what's happening in your institution today.</p>
            </div>

            <div className="date-box">
              <CalendarDays size={19} />
              <div>
                <strong>{today}</strong>
                <span>Make a difference today 💚</span>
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
<strong>{studentsLoading ? "…" : students.length}</strong>

<small>
  {studentsError
    ? "Unable to load student data"
    : `${students.length} registered ${
        students.length === 1 ? "student" : "students"
      }`}
</small>              </div>

              <div className="trend positive">↑ Active</div>
            </article>

            <article className="stat-card">
              <div className="stat-icon green">
                <Clock3 size={28} />
              </div>

              <div className="stat-main">
                <span>Today's Attendance</span>
                <strong>—</strong>
                <small>Attendance module pending</small>
              </div>
            </article>

            <article className="stat-card danger">
              <div className="stat-icon red">
                <CreditCard size={28} />
              </div>

              <div className="stat-main">
                <span>Outstanding Payments</span>
                <strong>—</strong>
                <small>Finance module pending</small>
              </div>
            </article>

            <article className="stat-card">
              <div className="stat-icon cyan">
                <TrendingUp size={28} />
              </div>

              <div className="stat-main">
                <span>Monthly Revenue</span>
                <strong>—</strong>
                <small>Revenue analytics pending</small>
              </div>
            </article>
          </section>

          <section className="dashboard-grid">
            <article className="card revenue-card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <TrendingUp size={21} />
                  <h3>Monthly Revenue</h3>
                </div>

                <button className="select-button">
                  Last 6 months
                  <ChevronDown size={15} />
                </button>
              </div>

              <div className="chart">
                <div className="chart-y">
                  <span>120K</span>
                  <span>90K</span>
                  <span>60K</span>
                  <span>30K</span>
                  <span>0</span>
                </div>

                <div className="bars">
                  {[36, 49, 58, 66, 75, 88].map((height, index) => (
                    <div className="bar-column" key={index}>
                      <div
                        className={`bar ${index === 5 ? "current" : ""}`}
                        style={{ height: `${height}%` }}
                      />
                      <span>
                        {["Apr", "May", "Jun", "Jul", "Aug", "Sep"][index]}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </article>

            <article className="card activity-card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <Clock3 size={21} />
                  <h3>Recent Activities</h3>
                </div>

                <button className="text-button">View all</button>
              </div>

              <div className="activity-list">
                {activities.map(
                  ({ icon: Icon, title, text, time, tone }) => (
                    <div className="activity" key={title}>
                      <div className={`activity-icon ${tone}`}>
                        <Icon size={19} />
                      </div>

                      <div className="activity-copy">
                        <strong>{title}</strong>
                        <span>{text}</span>
                      </div>

                      <time>{time}</time>
                    </div>
                  ),
                )}
              </div>
            </article>
          </section>

          <section className="bottom-grid">
            <article className="card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <CalendarDays size={21} />
                  <h3>Upcoming Classes</h3>
                </div>

                <button className="text-button">View timetable</button>
              </div>

              <div className="empty-module">
                <CalendarDays size={32} />
                <strong>Timetable module coming next</strong>
                <span>
                  Scheduled classes will appear here automatically.
                </span>
              </div>
            </article>

            <article className="card">
              <div className="card-heading">
                <div className="title-with-icon">
                  <Sparkles size={21} />
                  <h3>Quick Actions</h3>
                </div>

                <button className="text-button">Customize</button>
              </div>

              <div className="quick-actions">
                <button className="quick-action blue-action">
                  <UserPlus size={24} />
                  <div>
                    <strong>Add Student</strong>
                    <span>Register a new student</span>
                  </div>
                </button>

                <button className="quick-action green-action">
                  <Users size={24} />
                  <div>
                    <strong>Mark Attendance</strong>
                    <span>Take today's attendance</span>
                  </div>
                </button>

                <button className="quick-action purple-action">
                  <FileText size={24} />
                  <div>
                    <strong>Create Invoice</strong>
                    <span>Generate fee invoice</span>
                  </div>
                </button>

                <button className="quick-action orange-action">
                  <BookOpen size={24} />
                  <div>
                    <strong>Add Course</strong>
                    <span>Create a new course</span>
                  </div>
                </button>

                <button className="quick-action cyan-action">
                  <CalendarDays size={24} />
                  <div>
                    <strong>Manage Timetable</strong>
                    <span>View or edit schedule</span>
                  </div>
                </button>

                <button className="quick-action pink-action">
                  <Bot size={24} />
                  <div>
                    <strong>Ask AI Assistant</strong>
                    <span>Get insights and help</span>
                  </div>
                </button>
              </div>
            </article>
          </section>
        </div>
      </main>
    </div>
  );
}

export default App;