import { useEffect, useRef, useState } from "react";
import Icon from "../components/Icon.jsx";
import StatCard from "../components/StatCard.jsx";
import { predictImage } from "../services/api.js";
import { getResultPresentation, withDisplayResult } from "./historyResult.js";

const ACCEPTED_FILE = /\.(jpe?g|png|webp)$/i;

function formatBytes(bytes) {
  return bytes < 1024 * 1024
    ? `${(bytes / 1024).toFixed(0)} KB`
    : `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Time not available" : date.toLocaleString();
}

function downloadReport(result) {
  const blob = new Blob([JSON.stringify(withDisplayResult(result), null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `verity-report-${Date.now()}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function ModelComponents({ info }) {
  if (!info || (!info.spatial_branch && !info.frequency_branch && !info.fusion_method)) return null;
  const rows = [
    ["Spatial branch", info.spatial_branch || "Not reported"],
    ["Frequency branch", info.frequency_branch || "Not available on the loaded model"],
    ["Fusion model", info.fusion_method || "Not available on the loaded model"],
  ];
  return (
    <details className="signal-card model-components">
      <summary>Technical details</summary>
      <div className="signal-list">
        {rows.map(([label, value]) => (
          <div className="signal-row" key={label}>
            <strong>{label}</strong>
            <span>{value}</span>
          </div>
        ))}
      </div>
      <p className="signal-note">The model returns one prediction; separate branch scores are not available.</p>
    </details>
  );
}

export default function WorkspacePage({
  health,
  modelReady,
  statistics,
  recentHistory,
  dashboardError,
  onRefreshHealth,
  onDetectionSaved,
}) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [result, setResult] = useState(null);
  const maxBytes = (health.max_upload_mb || 10) * 1024 * 1024;
  const demoMode = health.model_mode === "demo";

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function chooseFile(nextFile) {
    setError("");
    setResult(null);
    if (!nextFile) return;
    if (!ACCEPTED_FILE.test(nextFile.name)) {
      setFile(null);
      setError("Choose a JPG, PNG, or WEBP image.");
      return;
    }
    if (!nextFile.size) {
      setFile(null);
      setError("This file is empty. Choose an image and try again.");
      return;
    }
    if (nextFile.size > maxBytes) {
      setFile(null);
      setError(`This image is larger than ${health.max_upload_mb || 10} MB. Choose a smaller file.`);
      return;
    }
    setFile(nextFile);
  }

  function removeFile() {
    setFile(null);
    setResult(null);
    setError("");
  }

  async function analyzeImage() {
    if (!file) {
      setError("Please select an image before continuing.");
      return;
    }
    if (!modelReady || loading) return;
    setError("");
    setLoading(true);
    setUploadProgress(0);
    try {
      const response = await predictImage(file, !demoMode, setUploadProgress);
      setResult(response);
      onDetectionSaved();
    } catch (requestError) {
      if (requestError.status === 503 || requestError.status === 0) {
        onRefreshHealth();
      }
      setError(requestError.message || "We couldn't analyze this image. Please try another image.");
    } finally {
      setLoading(false);
    }
  }

  const isDemoResult = result?.model_mode === "demo" && result?.verdict_available === false;
  const isInconclusive = result?.analysis_status === "inconclusive";
  const isAiGenerated = result?.label === "ai_generated";
  const resultPresentation = result ? getResultPresentation(result) : null;
  const resultExplanation = isInconclusive
    ? "We couldn't confidently classify this image. Try another image or review its original source."
    : isAiGenerated
      ? "Our model found patterns that may be associated with AI-generated images."
      : "Our model found patterns more commonly associated with authentic images.";
  const explanationImage = result?.model_mode === "production"
    && result?.explanation?.heatmap_png_base64
    ? `data:image/png;base64,${result.explanation.heatmap_png_base64}`
    : "";
  const modelInfo = result?.model_info || health.model_info;

  return (
    <>
      <section className="intro">
        <div className="eyebrow">AUTHENTICITY CHECK</div>
        <h1>Let's check your image.</h1>
        <p className="intro-copy">Upload an image to explore its visual patterns and see what our AI model estimates.</p>
      </section>

      <section className="dashboard-overview" aria-label="Analysis dashboard">
        <div className="dashboard-heading">
          <div className="section-kicker">YOUR ANALYSIS HISTORY</div>
          <div className="dashboard-model">
            {health.model_info?.name || "Model unavailable"}
            {health.model_info?.version ? ` · v${health.model_info.version}` : ""}
          </div>
        </div>
        {dashboardError ? <p className="dashboard-error" role="status">{dashboardError}</p> : (
          <div className="dashboard-grid">
            <StatCard icon="image" label="Images Analyzed" value={statistics?.total} note="Total saved analysis records" tone="blue" />
            <StatCard icon="badge-check" label="Real Image" value={statistics?.real_count} note="Classified as authentic" tone="violet" />
            <StatCard icon="scan" label="AI-Generated Image" value={statistics?.ai_generated_count} note="Classified as AI-generated" tone="cyan" />
            <StatCard icon="circle-help" label="Unable to Determine" value={statistics?.no_verdict_count} note="No reliable classification" tone="amber" />
          </div>
        )}
        {recentHistory.length > 0 && (
          <div className="recent-analysis">
            <strong>Recent analysis</strong>
            {recentHistory.slice(0, 3).map((record) => (
              <span key={record.id}>
                {record.file_name} <em>{getResultPresentation(record).label}</em>
              </span>
            ))}
          </div>
        )}
      </section>

      {(!health.server || !health.model_loaded || demoMode) && (
        <section className={`setup-notice ${demoMode ? "notice-demo" : "notice-offline"}`} role="status">
          <div className="notice-icon"><Icon name="alert" size={21} /></div>
          <div className="notice-copy">
            <h2>{demoMode ? "Demo mode — no authenticity verdict" : !health.server ? "Image analysis is unavailable" : "Model unavailable"}</h2>
            <p>{demoMode
              ? "The current model is for demonstration only. It does not provide an authenticity prediction, confidence score, or model explanation."
              : health.detail || "Image detection is temporarily unavailable. Please try again."}</p>
          </div>
          <button className="refresh-button" type="button" onClick={onRefreshHealth} disabled={health.checking}>
            <Icon name="refresh" size={16} /> {health.checking ? "Checking" : "Recheck"}
          </button>
        </section>
      )}

      <div className="workspace">
        <section className="analyzer-panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">01 <span>/</span> ANALYZE</div>
              <h2>Upload your image</h2>
            </div>
            <span className="file-limit">Maximum file size: {(health.max_upload_mb || 10).toFixed(0)} MB</span>
          </div>

          <input
            ref={inputRef}
            className="visually-hidden"
            type="file"
            aria-label="Choose an image"
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            onChange={(event) => {
              chooseFile(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
          <button
            className={`drop-zone ${dragging ? "is-dragging" : ""} ${file ? "has-file" : ""}`}
            type="button"
            onClick={() => inputRef.current?.click()}
            onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              chooseFile(event.dataTransfer.files?.[0]);
            }}
          >
            <span className="upload-icon"><Icon name={file ? "image" : "upload"} size={22} /></span>
            <span className="drop-title">{file ? file.name : "Drag and drop your image here"}</span>
            <span className="drop-subtitle">{file ? `${formatBytes(file.size)} · Ready to analyze` : "or choose an image from your device"}</span>
            <span className="browse-button">{file ? "Choose another" : "Choose an image"} <Icon name="arrow" size={14} /></span>
            <span className="formats">Supported formats: JPG, PNG, WEBP</span>
          </button>

          {file && (
            <div className="file-summary">
              <span>
                <strong>{file.name}</strong>
                <span>{formatBytes(file.size)} · {(file.type.split("/")[1] || file.name.split(".").pop()).toUpperCase()}</span>
              </span>
              <button className="text-button" type="button" onClick={removeFile} aria-label="Remove selected image">
                <Icon name="close" size={16} /> Remove
              </button>
            </div>
          )}
          {error && <div className="inline-error" role="alert"><Icon name="alert" size={17} />{error}</div>}

          <div className="preview-grid">
            <PreviewCard title="Your image" icon="image" image={previewUrl} empty="Your selected image will appear here." />
            <PreviewCard
              title={explanationImage ? "Model-backed Grad-CAM" : "Explainability"}
              icon="scan"
              image={explanationImage}
              empty={demoMode
                ? "No model-backed explanation is available in demo mode."
                : result ? "The model did not return an explanation." : "A model explanation appears here when supported."}
            />
          </div>

          <button className="analyze-button" type="button" disabled={!file || !modelReady || loading} onClick={analyzeImage}>
            {loading ? <span className="spinner" /> : <Icon name="sparkles" size={18} />}
            {loading ? "Analyzing your image..." : "Analyze Image"}
            {!loading && <span className="button-arrow">→</span>}
          </button>
          {loading && (
            <div className="upload-progress" role="progressbar" aria-label="Image upload progress"
              aria-valuemin="0" aria-valuemax="100" aria-valuenow={uploadProgress}>
              <span style={{ width: `${uploadProgress}%` }} />
              <small>{uploadProgress === 100 ? "Image uploaded · analyzing" : `Uploading image · ${uploadProgress}%`}</small>
            </div>
          )}
          {!modelReady && <p className="button-hint">Analysis becomes available when the API and a model checkpoint are loaded.</p>}

          {result && (
            <section className={`result-card ${isDemoResult ? "result-demo" : isInconclusive ? "result-inconclusive" : isAiGenerated ? "result-ai" : "result-real"}`} aria-live="polite">
              <div className="result-topline">
                <div>
                  <div className="section-kicker">{isDemoResult ? "Unable to Determine" : "Your analysis is ready"}</div>
                  <h3>{resultPresentation.label}</h3>
                </div>
                <span className="result-mark"><Icon name={isDemoResult || isInconclusive ? "info" : "check"} size={20} /></span>
              </div>
              {isDemoResult ? (
                <p className="demo-result-copy">
                  The image was validated and recorded, but the synthetic demo checkpoint is not used to classify it.
                  No authenticity probability, confidence score, or activation map is available.
                </p>
              ) : (
                <>
                  <p className="result-explanation">{resultExplanation}</p>
                  <div className="probability-row"><span>AI-generated score (model estimate)</span><strong>{(result.probability_ai * 100).toFixed(1)}%</strong></div>
                  <div className="probability-track"><span style={{ width: `${Math.min(100, Math.max(0, result.probability_ai * 100))}%` }} /></div>
                  <div className="probability-pair">
                    <span>Authentic score <strong>{(result.probability_real * 100).toFixed(1)}%</strong></span>
                    <span>AI-generated score <strong>{(result.probability_ai * 100).toFixed(1)}%</strong></span>
                  </div>
                  <p className="result-meta">
                    Model confidence: {(result.confidence * 100).toFixed(1)}% <span>·</span> Model: {result.model_name}
                    {result.inference_ms != null && <> <span>·</span> Analysis time: {result.inference_ms.toFixed(1)} ms</>}
                  </p>
                  <p className="confidence-explanation">
                    Confidence is how sure the model is about its prediction, not the probability that the image is genuinely authentic.
                  </p>
                </>
              )}
              <p className="result-meta">Analyzed {formatDate(result.analysis_timestamp)} <span>·</span> {result.model_mode === "demo" ? "Demo" : "Classifier"} mode</p>
              {result.disclaimer && <p className="disclaimer"><strong>Important limitation:</strong> {result.disclaimer}</p>}
              <ModelComponents info={modelInfo} />
              {result.image_analysis && <ImageSignalSummary analysis={result.image_analysis} />}
              <button className="secondary-button report-button" type="button" onClick={() => downloadReport(result)}>
                <Icon name="download" size={16} /> Download analysis report
              </button>
            </section>
          )}
        </section>

        <aside className="info-column">
          <section className="guide-card">
            <div className="section-kicker">A SIMPLE PROCESS</div>
            <h2>Understand your result.</h2>
            <div className="guide-step"><span className="step-number">01</span><div><h3>Add an image</h3><p>Choose an image from your device to begin.</p></div></div>
            <div className="guide-step"><span className="step-number">02</span><div><h3>Explore the signals</h3><p>AuthentiQ examines available image patterns and visual details.</p></div></div>
            <div className="guide-step"><span className="step-number">03</span><div><h3>Understand the result</h3><p>Review the model's estimate and understand what it means.</p></div></div>
          </section>
          <section className="trust-card">
            <div className="trust-icon"><Icon name="sparkles" size={18} /></div>
            <div><h3>Thoughtful by design</h3><p>AI detection is not definitive. Results vary across generators, compression, resizing, and editing. Consider the original source and context.</p></div>
          </section>
        </aside>
      </div>
    </>
  );
}

function ImageSignalSummary({ analysis }) {
  const spatial = analysis.spatial_analysis;
  const frequency = analysis.frequency_analysis;
  const peak = Math.max(...frequency.radial_profile, 1);
  return (
    <details className="signal-card image-signals" aria-label="Image spatial and frequency signals">
      <summary>Image signals (descriptive only)</summary>
      <div className="section-kicker">IMAGE SIGNALS · DESCRIPTIVE ONLY</div>
      <div className="signal-list">
        <SignalRow label="Image dimensions" value={`${spatial.width} × ${spatial.height}`} />
        <SignalRow label="Edge density" value={`${(spatial.edge_density * 100).toFixed(1)}%`} />
        <SignalRow label="Mean RGB" value={spatial.mean_rgb.map((value) => (value * 255).toFixed(0)).join(" / ")} />
        <SignalRow label="FFT high-frequency energy" value={`${(frequency.high_frequency_energy_ratio * 100).toFixed(1)}%`} />
      </div>
      <div className="frequency-profile" aria-label="FFT radial spectrum profile">
        {frequency.radial_profile.map((value, index) => (
          <span
            key={index}
            title={`Frequency band ${index + 1}: ${value.toFixed(2)}`}
            style={{ height: `${Math.max(3, (value / peak) * 32)}px` }}
          />
        ))}
      </div>
      <p className="signal-note">{analysis.note} The profile is not a model score.</p>
    </details>
  );
}

function SignalRow({ label, value }) {
  return <div className="signal-row"><strong>{label}</strong><span>{value}</span></div>;
}

function PreviewCard({ title, icon, image, empty }) {
  return (
    <div className="preview-card">
      <div className="preview-heading"><span><Icon name={icon} size={15} />{title}</span>{image && <span className="preview-ready"><i />AVAILABLE</span>}</div>
      {image
        ? <img className="preview-image" src={image} alt={title} />
        : <div className="preview-empty"><span className="empty-image-icon"><Icon name={icon} size={20} /></span><span>{empty}</span></div>}
    </div>
  );
}
