import Icon from "../components/Icon.jsx";

function modelAvailability(health) {
  if (health.checking) return "Checking availability";
  if (!health.server || !health.model_loaded) return "Unavailable";
  return health.model_mode === "demo" ? "Demo mode — no verdict" : "Available";
}

function modelType(mode) {
  if (mode === "production") return "Image authenticity classifier";
  if (mode === "demo") return "Demonstration only";
  return null;
}

function percent(value) {
  return Number.isFinite(value) ? `${(value * 100).toFixed(1)}%` : null;
}

function Detail({ label, value, title }) {
  if (value == null || value === "") return null;
  return (
    <div className="detail-item">
      <span title={title}>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default function AboutPage({ health }) {
  const info = health.model_info || {};
  const metrics = info.evaluation_metrics || {};
  const technicalDetails = [
    ["Architecture", info.architecture],
    ["Training data", info.training_dataset],
    ["Spatial branch", info.spatial_branch],
    ["Frequency branch", info.frequency_branch === null
      ? "Not available on the loaded checkpoint"
      : info.frequency_branch],
    ["Fusion model", info.fusion_method === null
      ? "Not available on the loaded checkpoint"
      : info.fusion_method],
    ["Resize method", info.resize_mode],
  ].filter(([, value]) => value != null && value !== "");

  return (
    <section className="subpage">
      <div className="page-heading">
        <div>
          <div className="eyebrow">GET TO KNOW AUTHENTIQ</div>
          <h1>Look beyond the pixels.</h1>
          <p>AuthentiQ helps you explore whether an image may be authentic or AI-generated using image analysis and machine learning.</p>
        </div>
      </div>

      <div className="about-grid">
        <section className="about-card about-overview">
          <span className="about-icon"><Icon name="sparkles" size={20} /></span>
          <h2>How does it work?</h2>
          <ol className="about-steps">
            {/* <li><strong>Upload an image</strong><span>Choose a JPG, PNG, or WEBP image.</span></li>
            <li><strong>Image analysis</strong><span>AuthentiQ examines visual patterns and available image signals.</span></li>
            <li><strong>Model assessment</strong><span>The configured AI model estimates whether the image may be authentic or AI-generated.</span></li>
            <li><strong>Understand the result</strong><span>Review the prediction, confidence score, and available analysis details.</span></li>
            <li><strong>Verify the image</strong><span>Use the analysis insights to make a more informed decision about the image's authenticity.</span></li> */}
            <li><strong>Upload an image</strong><span>Choose a JPG, PNG, or WEBP image.</span></li>
            <li><strong>Image preprocessing</strong><span>The uploaded image is resized and prepared for model analysis.</span></li>
            <li><strong>Feature extraction</strong><span>The AI model examines visual patterns and image features.</span></li>
            <li><strong>Model prediction</strong><span>The trained model predicts whether the image is real or AI-generated.</span></li>
            <li><strong>View analysis results</strong><span>Review the prediction, confidence score, and available analysis details.</span></li>
          </ol>
        </section>

        <section className="about-card">
          <div className="section-kicker">CURRENT CONFIGURATION</div>
          <h2>Model information</h2>
          <div className="detail-grid">
            <Detail label="Model availability" value={modelAvailability(health)} />
            <Detail label="Model type" value={modelType(health.model_mode)} />
            <Detail label="Model name" value={info.name || health.model_name} />
            <Detail label="Model version" value={info.version} />
            <Detail
              label="Image input size"
              value={info.image_size ? `${info.image_size} x ${info.image_size} pixels` : null}
            />
            {Number.isFinite(metrics.accuracy) && (
              <Detail label="Test accuracy" value={percent(metrics.accuracy)} title="Share of correct predictions in the held-out evaluation set." />
            )}
            {Number.isFinite(metrics.precision) && (
              <Detail label="Precision" value={percent(metrics.precision)} title="How often the model's positive predictions were correct in its evaluation set." />
            )}
            {Number.isFinite(metrics.recall) && (
              <Detail label="Recall" value={percent(metrics.recall)} title="How many positive examples the model found in its evaluation set." />
            )}
            {Number.isFinite(metrics.f1) && (
              <Detail label="F1-score" value={percent(metrics.f1)} title="A combined measure of precision and recall on the evaluation set." />
            )}
            {Number.isFinite(metrics.roc_auc) && (
              <Detail label="ROC-AUC" value={percent(metrics.roc_auc)} title="How well the model separates the two classes across decision thresholds." />
            )}
          </div>
          {!Object.values(metrics).some(Number.isFinite) && (
            <p className="signal-note">Evaluation metrics are not available from the loaded model.</p>
          )}
          {Object.values(metrics).some(Number.isFinite) && (
            <p className="signal-note">Test metrics describe the model's evaluation set, not any individual image.</p>
          )}
        </section>

        <section className="about-card">
          <div className="section-kicker">UNDERSTANDING YOUR RESULTS</div>
          <h2>What the prediction means</h2>
          <dl className="result-definitions">
            <div>
              <dt>Real Image</dt>
              <dd>The model estimates that the image is more likely to be authentic.</dd>
            </div>
            <div>
              <dt>AI-Generated Image</dt>
              <dd>The model estimates that the image is more likely to be AI-generated.</dd>
            </div>
            <div>
              <dt>Unable to Determine</dt>
              <dd>The model cannot confidently classify the image.</dd>
            </div>
          </dl>
        </section>

        <section className="about-card about-caution">
          <div className="section-kicker">A NOTE ABOUT ACCURACY</div>
          <h2>Use context, not just a score</h2>
          <p>AI predictions are estimates, not proof. Image editing, compression, resizing, and unfamiliar AI generators can affect results. Always consider the original source and context.</p>
          {!health.server && health.detail && <p role="status">{health.detail}</p>}
        </section>

        {technicalDetails.length > 0 && (
          <details className="about-card technical-details">
            <summary>Technical details</summary>
            <div className="detail-grid">
              {technicalDetails.map(([label, value]) => (
                <Detail key={label} label={label} value={value} />
              ))}
            </div>
            <p className="signal-note">The loaded model returns a single prediction; separate frequency-branch scores are not available.</p>
          </details>
        )}
      </div>
    </section>
  );
}
