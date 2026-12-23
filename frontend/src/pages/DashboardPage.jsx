import { lazy, Suspense } from "react";
import Icon from "../components/Icon.jsx";
import StatCard from "../components/StatCard.jsx";
import { getResultPresentation } from "./historyResult.js";

const HistorySummaryChart = lazy(() => import("./HistorySummaryChart.jsx"));

const HISTORY_COLORS = {
  authentic: "#329566",
  ai: "#4c78df",
  inconclusive: "#d49a3a",
};

function formatPercent(value) {
  return Number.isFinite(value) ? `${(value * 100).toFixed(1)}%` : "Not recorded";
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "Time not available"
    : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

export default function DashboardPage({
  health,
  statistics,
  recentHistory,
  dashboardError,
  onAnalyze,
  onHistory,
}) {
  const metrics = health.model_info?.evaluation_metrics;
  const total = statistics?.total || 0;
  const distribution = [
    { key: "authentic", label: "Real Image", value: statistics?.real_count || 0, color: HISTORY_COLORS.authentic },
    { key: "ai", label: "AI-Generated Image", value: statistics?.ai_generated_count || 0, color: HISTORY_COLORS.ai },
    { key: "inconclusive", label: "Unable to Determine", value: statistics?.no_verdict_count || 0, color: HISTORY_COLORS.inconclusive },
  ];
  const modelAvailability = health.checking
    ? "Checking model"
    : !health.server
      ? "Service unavailable"
      : health.model_loaded
        ? health.model_mode === "demo" ? "Demo available — no verdict" : "Available"
        : "Unavailable";
  const modelType = health.model_mode === "production"
    ? "Image classifier"
    : health.model_mode === "demo"
      ? "Demo only — no authenticity verdict"
      : null;
  const modelDetails = [
    ["Model type", modelType],
    ["Model name", health.model_info?.name],
    ["Model version", health.model_info?.version],
  ].filter(([, value]) => value);

  return (
    <div className="dashboard-page">
      <section className="welcome-panel">
        <div className="welcome-copy">
          <div className="eyebrow">IMAGE AUTHENTICITY ANALYSIS</div>
          <h1>Clarity for every image.</h1>
          <p>Explore image patterns and AI-generated image predictions with clear results and easy-to-understand insights.</p>
          <div className="welcome-actions">
            <button type="button" className="primary-button" onClick={onAnalyze}>
              <Icon name="scan" size={17} /> Analyze an image <Icon name="arrow-right" size={16} />
            </button>
            <button type="button" className="quiet-button" onClick={onHistory}>
              View detection history <Icon name="arrow" size={15} />
            </button>
          </div>
        </div>
        <div className="welcome-art" aria-hidden="true">
          <span className="art-ring art-ring-one" />
          <span className="art-ring art-ring-two" />
          <span className="art-orbit"><Icon name="shield" size={34} /></span>
          <span className="art-spark art-spark-one"><Icon name="sparkles" size={16} /></span>
          <span className="art-spark art-spark-two"><Icon name="circle-check" size={14} /></span>
        </div>
      </section>

      {dashboardError && (
        <div className="dashboard-error" role="status">
          <Icon name="alert" size={17} />
          <span>{dashboardError}</span>
        </div>
      )}

      <section className="stats-grid" aria-label="Detection statistics">
        <StatCard
          icon="image"
          label="Images Analyzed"
          value={statistics?.total}
          note="Total saved analysis records"
          tone="blue"
        />
        <StatCard
          icon="badge-check"
          label="Real Image"
          value={statistics?.real_count}
          note="Classified as authentic"
          tone="violet"
        />
        <StatCard
          icon="scan"
          label="AI-Generated Image"
          value={statistics?.ai_generated_count}
          note="Classified as AI-generated"
          tone="cyan"
        />
        <StatCard
          icon="circle-help"
          label="Unable to Determine"
          value={statistics?.no_verdict_count}
          note="No reliable classification"
          tone="amber"
        />
      </section>

      <div className="dashboard-columns">
        <section className="surface-card activity-card">
          <div className="card-heading">
            <div>
              <span className="section-kicker">RECENT ACTIVITY</span>
              <h2>Recently analyzed images</h2>
            </div>
            <button type="button" className="text-action" onClick={onHistory}>
              View all <Icon name="chevron-right" size={16} />
            </button>
          </div>
          {recentHistory.length ? (
            <div className="activity-list">
              {recentHistory.slice(0, 5).map((record) => {
                const result = getResultPresentation(record);
                return (
                  <article className="activity-row" key={record.id}>
                    <span className="activity-file-icon"><Icon name="file" size={18} /></span>
                    <div className="activity-file">
                      <strong title={record.file_name}>{record.file_name}</strong>
                      <span>{formatDate(record.created_at)} · {record.model_name}</span>
                    </div>
                    {record.confidence != null && (
                      <span className="activity-confidence">{formatPercent(record.confidence)}</span>
                    )}
                    <span className={`result-badge result-${result.badgeClass}`}>{result.label}</span>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="empty-state dashboard-empty">
              <span className="empty-icon"><Icon name="history" size={21} /></span>
              <strong>{dashboardError ? "Activity unavailable" : "No detections yet"}</strong>
              <span>{dashboardError || "Your saved analysis records will appear here."}</span>
              {!dashboardError && (
                <button type="button" className="text-action" onClick={onAnalyze}>
                  Start an analysis <Icon name="arrow-right" size={15} />
                </button>
              )}
            </div>
          )}
        </section>

        <aside className="dashboard-side-stack">
          <section className="surface-card breakdown-card">
            <div className="card-heading">
              <div>
                <span className="section-kicker">YOUR ANALYSIS HISTORY</span>
                <h2>Image Analysis Summary</h2>
              </div>
              <span className="card-heading-icon"><Icon name="activity" size={17} /></span>
            </div>
            <p className="chart-description">
              See how many images were identified as real, AI-generated, or could not be determined.
            </p>
            {statistics && total > 0 ? (
              <Suspense fallback={<p className="empty-inline">Loading your analysis summary…</p>}>
                <HistorySummaryChart total={total} distribution={distribution} />
              </Suspense>
            ) : statistics ? (
              <div className="chart-empty">
                <span className="empty-icon"><Icon name="history" size={20} /></span>
                <strong>No analyses yet</strong>
                <span>Your completed analyses will appear here.</span>
              </div>
            ) : (
              <p className="empty-inline">{dashboardError || "Loading recorded statistics…"}</p>
            )}
          </section>

          <section className="surface-card model-card">
            <div className="model-card-heading">
              <span className={`model-status-icon ${health.model_loaded ? "is-ready" : "is-unavailable"}`}>
                <Icon name="shield" size={19} />
              </span>
              <div>
                <span className="section-kicker">MODEL INFORMATION</span>
                <h2>{modelAvailability}</h2>
              </div>
            </div>
            {health.server && modelDetails.length ? (
              <>
                <div className="model-facts">
                  {modelDetails.map(([label, value]) => (
                    <div key={label}><span>{label}</span><strong>{value}</strong></div>
                  ))}
                </div>
                {Number.isFinite(metrics?.accuracy) && Number.isFinite(metrics?.roc_auc) && (
                  <div className="model-metric-row">
                    <span title="Measured on a held-out test set">Test accuracy <strong>{formatPercent(metrics.accuracy)}</strong></span>
                    <span title="How well the model separates the two classes">ROC-AUC <strong>{formatPercent(metrics.roc_auc)}</strong></span>
                  </div>
                )}
              </>
            ) : (
              <p className="model-unavailable-copy">
                {health.detail || (health.checking
                  ? "Checking the model status…"
                  : "Model information is not available from the service.")}
              </p>
            )}
            <p className="model-caveat">
              AI results are estimates, not proof. See About / How it works for model limits.
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
}
