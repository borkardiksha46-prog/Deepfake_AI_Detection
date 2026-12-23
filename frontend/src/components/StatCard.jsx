import Icon from "./Icon.jsx";

function formatNumber(value) {
  return Number.isInteger(value) ? value.toLocaleString() : "—";
}

export default function StatCard({ icon, label, value, note, tone }) {
  return (
    <article className={`stat-card stat-card-${tone}`}>
      <div className="stat-card-top">
        <span className="stat-icon"><Icon name={icon} size={19} /></span>
        <span className="stat-period">Local history</span>
      </div>
      <p>{label}</p>
      <strong>{formatNumber(value)}</strong>
      <span className="stat-note">{note}</span>
    </article>
  );
}
