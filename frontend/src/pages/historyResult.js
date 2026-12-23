export function getResultPresentation(record) {
  const status = record.result_status ?? record.analysis_status;
  if (status !== "completed" || record.label === "inconclusive") {
    return { label: "Unable to Determine", badgeClass: "review", historyClass: "is-unknown" };
  }
  if (record.label === "ai_generated") {
    return { label: "AI-Generated Image", badgeClass: "ai", historyClass: "is-ai" };
  }
  if (record.label === "real") {
    return { label: "Real Image", badgeClass: "authentic", historyClass: "is-real" };
  }
  return { label: "Unable to Determine", badgeClass: "neutral", historyClass: "is-unknown" };
}

export function withDisplayResult(record) {
  return { ...record, display_result: getResultPresentation(record).label };
}
