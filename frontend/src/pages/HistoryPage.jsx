import { useEffect, useState } from "react";
import Icon from "../components/Icon.jsx";
import StatCard from "../components/StatCard.jsx";
import { clearHistory, deleteHistoryRecord, getHistory } from "../services/api.js";
import { getResultPresentation, withDisplayResult } from "./historyResult.js";

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Time not available" : date.toLocaleString();
}

function exportRecords(records) {
  const blob = new Blob([JSON.stringify(records.map(withDisplayResult), null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `verity-history-${Date.now()}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function HistoryPage({ refreshVersion, onHistoryChanged, statistics }) {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("");
  const [page, setPage] = useState(0);
  const pageSize = 20;

  async function refresh(targetPage = page) {
    setLoading(true);
    setError("");
    try {
      const data = await getHistory({
        limit: pageSize,
        offset: targetPage * pageSize,
        search,
        label: filter,
      });
      setRecords(data.items);
      setTotal(data.total);
      setSelected((current) => data.items.find((record) => record.id === current?.id) || null);
    } catch (requestError) {
      setError(requestError.message || "History is temporarily unavailable.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh(page);
  }, [refreshVersion, page, search, filter]);

  async function removeRecord(recordId) {
    if (!window.confirm("Delete this history record? The uploaded image was not stored.")) return;
    setBusy(true);
    setError("");
    try {
      await deleteHistoryRecord(recordId);
      onHistoryChanged();
    } catch (requestError) {
      setError(requestError.message || "The record could not be deleted.");
    } finally {
      setBusy(false);
    }
  }

  async function removeAll() {
    if (!window.confirm("Clear all saved analysis history? This cannot be undone.")) return;
    setBusy(true);
    setError("");
    try {
      await clearHistory();
      setSelected(null);
      setPage(0);
      onHistoryChanged();
    } catch (requestError) {
      setError(requestError.message || "History could not be cleared.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="subpage">
      <div className="page-heading">
        <div>
          <div className="eyebrow">PRIVATE LOCAL RECORDS</div>
          <h1>Analysis History</h1>
          <p>Review your previously analyzed images and their results. Original image files are not stored; only filenames and analysis details are saved.</p>
        </div>
        <div className="page-actions">
          <button className="secondary-button" type="button" onClick={() => exportRecords(records)} disabled={!records.length || loading}>
            <Icon name="download" size={16} /> Export JSON
          </button>
          <button className="danger-button" type="button" onClick={removeAll} disabled={!records.length || loading || busy}>
            <Icon name="trash" size={16} /> Clear History
          </button>
        </div>
      </div>

      <section className="stats-grid history-stats" aria-label="Analysis history summary">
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

      {error && <div className="inline-error" role="alert"><Icon name="alert" size={17} />{error}</div>}

      <section className="history-card">
        <div className="history-filters">
          <label>
            <span className="visually-hidden">Search by filename</span>
            <input value={search} maxLength={120} placeholder="Search filename" onChange={(event) => {
              setSearch(event.target.value);
              setPage(0);
            }} />
          </label>
          <label>
            <span className="visually-hidden">Filter by result</span>
            <select value={filter} onChange={(event) => {
              setFilter(event.target.value);
              setPage(0);
            }}>
              <option value="">All Results</option>
              <option value="real">Real Image</option>
              <option value="ai_generated">AI-Generated Image</option>
              <option value="inconclusive">Unable to Determine</option>
            </select>
          </label>
          <span>{total.toLocaleString()} records</span>
        </div>
        {loading ? <p className="empty-state">Loading saved analyses…</p>
          : records.length === 0 ? <div className="empty-state"><Icon name="history" size={24} /><strong>No analyses yet</strong><span>Completed analyses will appear here. Uploaded images are never stored.</span></div>
            : (
              <div className="history-table-wrap">
                <table className="history-table">
                  <thead><tr><th>Image</th><th>Result</th><th>Mode</th><th>Analyzed</th><th>Model</th><th aria-label="Action" /></tr></thead>
                  <tbody>
                    {records.map((record) => {
                      const result = getResultPresentation(record);
                      return (
                        <tr key={record.id}>
                          <td className="filename-cell">{record.file_name}</td>
                          <td><span className={`history-result ${result.historyClass}`}>{result.label}</span></td>
                          <td>{record.model_mode === "demo" ? "Demo" : "Classifier"}</td>
                          <td>{formatDate(record.created_at)}</td>
                          <td>{record.model_name}{record.model_version ? ` · ${record.model_version}` : ""}</td>
                          <td className="history-actions">
                            <button className="text-button" type="button" onClick={() => setSelected(record)}>View</button>
                            <button className="icon-button" type="button" disabled={busy} onClick={() => removeRecord(record.id)} aria-label={`Delete ${record.file_name}`}>
                              <Icon name="trash" size={15} />
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
      </section>
      {total > pageSize && (
        <div className="history-pagination">
          <button type="button" className="secondary-button" disabled={page === 0 || loading}
            onClick={() => setPage((current) => Math.max(0, current - 1))}>Previous</button>
          <span>Page {page + 1} of {Math.ceil(total / pageSize)}</span>
          <button type="button" className="secondary-button" disabled={(page + 1) * pageSize >= total || loading}
            onClick={() => setPage((current) => current + 1)}>Next</button>
        </div>
      )}

      {selected && (
        <section className="history-detail" aria-live="polite">
          <div className="detail-heading"><div><div className="section-kicker">SAVED ANALYSIS</div><h2>{selected.file_name}</h2></div>
            <button className="icon-button" type="button" onClick={() => setSelected(null)} aria-label="Close saved analysis"><Icon name="close" size={17} /></button></div>
          <div className="detail-grid">
            <Detail label="Result" value={getResultPresentation(selected).label} />
            <Detail label="Analysis mode" value={selected.model_mode === "demo" ? "Demo — no authenticity verdict" : "Classifier"} />
            <Detail label="Model" value={selected.model_name} />
            <Detail label="Model version" value={selected.model_version || "Not recorded"} />
            <Detail label="Analyzed" value={formatDate(selected.created_at)} />
            <Detail label="Processing time" value={selected.inference_ms == null ? "Not available" : `${selected.inference_ms} ms`} />
            {selected.confidence != null && <Detail label="Model confidence" value={`${(selected.confidence * 100).toFixed(1)}%`} />}
            {selected.probability_ai != null && <Detail label="AI-generated model score" value={`${(selected.probability_ai * 100).toFixed(1)}%`} />}
            {selected.probability_real != null && <Detail label="Authentic model score" value={`${(selected.probability_real * 100).toFixed(1)}%`} />}
          </div>
          {selected.confidence != null && (
            <p className="privacy-note">Model confidence describes how sure the model is about its prediction, not the probability that the image is genuinely authentic.</p>
          )}
          <p className="privacy-note">The uploaded image was not saved, so it cannot be previewed from history.</p>
        </section>
      )}
    </section>
  );
}

function Detail({ label, value }) {
  return <div className="detail-item"><span>{label}</span><strong>{value}</strong></div>;
}
