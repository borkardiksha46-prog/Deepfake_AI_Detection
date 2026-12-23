import { useCallback, useEffect, useState } from "react";
import Icon from "./components/Icon.jsx";
import AboutPage from "./pages/AboutPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import WorkspacePage from "./pages/WorkspacePage.jsx";
import { getHealth, getRecentHistory, getStatistics } from "./services/api.js";

const INITIAL_HEALTH = { checking: true, server: null, model_loaded: false };
const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: "dashboard" },
  { id: "detection", label: "Image authenticity check", icon: "scan" },
  { id: "history", label: "Detection history", icon: "history" },
  { id: "about", label: "About / How it works", icon: "about" },
];

const PAGE_TITLES = {
  dashboard: ["Dashboard", "Your image analysis workspace"],
  detection: ["Image authenticity check", "Upload and review an image"],
  history: ["Detection history", "Saved analysis records"],
  about: ["About AuthentiQ", "How image analysis works"],
};

function getStoredTheme() {
  return window.localStorage.getItem("verity-theme") === "dark" ? "dark" : "light";
}

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [health, setHealth] = useState(INITIAL_HEALTH);
  const [historyVersion, setHistoryVersion] = useState(0);
  const [statistics, setStatistics] = useState(null);
  const [recentHistory, setRecentHistory] = useState([]);
  const [dashboardError, setDashboardError] = useState("");
  const [theme, setTheme] = useState(getStoredTheme);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const checkHealth = useCallback(async () => {
    setHealth((current) => ({ ...current, checking: true }));
    try {
      const data = await getHealth();
      setHealth({ ...data, checking: false, server: true });
    } catch {
      setHealth({
        checking: false,
        server: false,
        model_loaded: false,
        detail: "Could not reach the detection service. Please try again shortly.",
      });
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("verity-theme", theme);
  }, [theme]);

  useEffect(() => {
    let active = true;
    Promise.all([getStatistics(), getRecentHistory()])
      .then(([nextStatistics, nextHistory]) => {
        if (!active) return;
        setStatistics(nextStatistics);
        setRecentHistory(nextHistory);
        setDashboardError("");
      })
      .catch(() => {
        if (active) setDashboardError("Dashboard history and statistics are unavailable.");
      });
    return () => { active = false; };
  }, [historyVersion]);

  const modelReady = Boolean(health.server && health.model_loaded);
  const statusText = health.checking
    ? "Checking model"
    : !health.server
      ? "Service unavailable"
      : !health.model_loaded
        ? "Model unavailable"
        : health.model_mode === "demo"
          ? "Demo mode — no verdict"
          : "Model ready";
  const statusClass = health.checking
    ? "is-pending"
    : !health.server
      ? "is-offline"
      : health.model_mode === "demo"
        ? "is-demo"
        : modelReady
          ? "is-ready"
          : "is-offline";
  const [pageTitle, pageSubtitle] = PAGE_TITLES[page];

  function navigate(nextPage) {
    setPage(nextPage);
    setSidebarOpen(false);
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "is-open" : ""}`} id="primary-navigation">
        <a
          className="brand"
          href="/"
          aria-label="AuthentiQ dashboard"
          onClick={(event) => {
            event.preventDefault();
            navigate("dashboard");
          }}
        >
          <span className="brand-mark" aria-hidden="true">A</span>
          <span className="brand-copy">AuthentiQ<small>AUTHENTICITY + INTELLIGENCE</small></span>
        </a>

        <div className="sidebar-section-label">WORKSPACE</div>
        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => (
            <button
              type="button"
              key={item.id}
              className={`sidebar-nav-item ${page === item.id ? "is-active" : ""}`}
              aria-current={page === item.id ? "page" : undefined}
              onClick={() => navigate(item.id)}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
              {page === item.id && <span className="nav-active-mark" />}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />
        <section className="sidebar-model" aria-label="Active model status">
          <div className="sidebar-model-title">
            <span>MODEL STATUS</span>
            <span className={`sidebar-dot ${statusClass}`} />
          </div>
          <strong>{health.model_info?.name || "Model information unavailable"}</strong>
          <span>{statusText}</span>
        </section>
        <div className="sidebar-note">
          <Icon name="shield" size={15} />
          <span>Images are processed in memory and are not saved.</span>
        </div>
      </aside>

      {sidebarOpen && (
        <button
          type="button"
          className="sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <div className="app-main">
        <header className="topbar">
          <button
            type="button"
            className="mobile-menu"
            aria-label={sidebarOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={sidebarOpen}
            aria-controls="primary-navigation"
            onClick={() => setSidebarOpen((open) => !open)}
          >
            <Icon name={sidebarOpen ? "close" : "menu"} size={20} />
          </button>
          <div className="topbar-context">
            <span className="topbar-breadcrumb">AUTHENTIQ <span>/</span> IMAGE AUTHENTICITY</span>
            <div className="topbar-title">{pageTitle}</div>
            <p>{pageSubtitle}</p>
          </div>
          <div className="topbar-actions">
            <button
              type="button"
              className="theme-toggle"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              aria-pressed={theme === "dark"}
              onClick={() => setTheme((current) => current === "dark" ? "light" : "dark")}
            >
              <Icon name={theme === "dark" ? "sun" : "moon"} size={17} />
              <span>{theme === "dark" ? "Light" : "Dark"} mode</span>
            </button>
            <div className={`topbar-status ${statusClass}`} role="status" aria-live="polite">
              <span className="status-dot" />
              <span>{statusText}</span>
            </div>
          </div>
        </header>

        <main className="page-content">
          {page === "dashboard" && (
            <DashboardPage
              health={health}
              statistics={statistics}
              recentHistory={recentHistory}
              dashboardError={dashboardError}
              onAnalyze={() => navigate("detection")}
              onHistory={() => navigate("history")}
            />
          )}
          {page === "detection" && (
            <WorkspacePage
              health={health}
              modelReady={modelReady}
              statistics={statistics}
              recentHistory={recentHistory}
              dashboardError={dashboardError}
              onRefreshHealth={checkHealth}
              onDetectionSaved={() => setHistoryVersion((version) => version + 1)}
            />
          )}
          {page === "history" && (
            <HistoryPage
              refreshVersion={historyVersion}
              onHistoryChanged={() => setHistoryVersion((version) => version + 1)}
              statistics={statistics}
            />
          )}
          {page === "about" && <AboutPage health={health} />}
        </main>

        <footer className="footer">
          <strong>AuthentiQ <span aria-hidden="true">|</span> Authenticity + Intelligence</strong>
          <span>Helping you explore the story behind every image.</span>
          <span>AI results are estimates and should not be treated as proof of authenticity.</span>
        </footer>
      </div>
    </div>
  );
}
