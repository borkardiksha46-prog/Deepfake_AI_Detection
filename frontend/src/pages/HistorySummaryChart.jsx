import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

function HistoryPieTooltip({ active, payload, total }) {
  if (!active || !payload?.length) return null;
  const { label, value, color } = payload[0].payload;
  const percentage = total ? (value / total) * 100 : 0;
  return (
    <div className="history-chart-tooltip">
      <span className="chart-tooltip-dot" style={{ backgroundColor: color }} />
      <span>{label}</span>
      <strong>{value} · {percentage.toFixed(1)}%</strong>
    </div>
  );
}

export default function HistorySummaryChart({ total, distribution }) {
  return (
    <div className="history-chart-layout">
      <div className="history-chart" role="img" aria-label="Image analysis summary pie chart">
        <ResponsiveContainer width="100%" height={190}>
          <PieChart>
            <Pie
              data={distribution}
              dataKey="value"
              nameKey="label"
              cx="50%"
              cy="59%"
              innerRadius={51}
              outerRadius={76}
              paddingAngle={2}
              stroke="none"
            >
              {distribution.map((item) => (
                <Cell key={item.key} fill={item.color} />
              ))}
            </Pie>
            <Tooltip position={{ x: 0, y: 0 }} content={<HistoryPieTooltip total={total} />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="history-chart-center" aria-hidden="true">
          <strong>{total.toLocaleString()}</strong>
          <span>analyzed</span>
        </div>
      </div>
      <div className="breakdown-legend">
        {distribution.map(({ key, label, value, color }) => (
          <div className="legend-row" key={key}>
            <span className="legend-dot" style={{ backgroundColor: color }} />
            <span>{label}</span>
            <strong>{value.toLocaleString()}</strong>
          </div>
        ))}
      </div>
      <p className="chart-note">Results are AI-generated estimates and may not always be accurate.</p>
    </div>
  );
}
