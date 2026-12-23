const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
const REQUEST_TIMEOUT_MS = 60_000;

export class ApiError extends Error {
  constructor(message, status = 0, code = "REQUEST_FAILED") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function messageForResponse(status, code) {
  if (status === 413 || code === "FILE_TOO_LARGE") {
    return "The selected image exceeds the allowed file size.";
  }
  if (status === 415 || code === "UNSUPPORTED_TYPE") {
    return "Please upload a valid JPG, PNG, or WEBP image.";
  }
  if (status === 422 || code === "EMPTY_FILE") {
    return "Please select an image before continuing.";
  }
  if (status === 400 || code === "INVALID_IMAGE" || code === "IMAGE_TOO_SMALL") {
    return "Please upload a valid JPG, PNG, or WEBP image.";
  }
  if (status === 429) {
    return "Image detection is temporarily unavailable. Please try again shortly.";
  }
  if (status === 503 || status >= 500) {
    return "Image detection is temporarily unavailable. Please try again.";
  }
  return "We couldn't complete that request. Please try again.";
}

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
    });
    if (response.status === 204) return null;
    let body = null;
    try {
      body = await response.json();
    } catch { /* Non-JSON errors are mapped by their HTTP status below. */ }
    if (!response.ok) {
      const code = body?.error?.code;
      throw new ApiError(messageForResponse(response.status, code), response.status, code);
    }
    if (body === null) {
      throw new ApiError("The service returned an unexpected response.", response.status);
    }
    return body;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error?.name === "AbortError") {
      throw new ApiError("Analysis took too long. Please try again with a smaller image.", 408, "TIMEOUT");
    }
    if (error instanceof TypeError) {
      throw new ApiError("Image detection is temporarily unavailable. Please try again.", 0, "API_UNAVAILABLE");
    }
    throw new ApiError("We couldn't complete that request. Please try again.");
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function getHealth() {
  return request("/health");
}

export function predictImage(file, explain, onProgress = () => {}) {
  const form = new FormData();
  form.append("file", file);
  const query = new URLSearchParams({ explain: String(explain) });
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/predict?${query}`);
    xhr.timeout = REQUEST_TIMEOUT_MS;
    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    });
    xhr.addEventListener("load", () => {
      let body = null;
      try {
        body = JSON.parse(xhr.responseText);
      } catch {
        reject(new ApiError("The service returned an unexpected response.", xhr.status));
        return;
      }
      if (xhr.status < 200 || xhr.status >= 300) {
        const code = body?.error?.code;
        reject(new ApiError(messageForResponse(xhr.status, code), xhr.status, code));
        return;
      }
      try {
        resolve(validatePrediction(body));
      } catch (error) {
        reject(error);
      }
    });
    xhr.addEventListener("error", () => {
      reject(new ApiError("Image detection is temporarily unavailable. Please try again.", 0, "API_UNAVAILABLE"));
    });
    xhr.addEventListener("timeout", () => {
      reject(new ApiError("Analysis took too long. Please try again with a smaller image.", 408, "TIMEOUT"));
    });
    xhr.send(form);
  });
}

export async function getHistory({ limit = 20, offset = 0, search = "", label = "" } = {}) {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (search) query.set("search", search);
  if (label) query.set("label", label);
  const page = await request(`/api/v1/history?${query}`);
  if (!page || !Array.isArray(page.items) || !Number.isInteger(page.total)) {
    throw new ApiError("The service returned an unexpected history response.");
  }
  return page;
}

export async function getRecentHistory() {
  const page = await request("/api/v1/history?limit=5&offset=0");
  if (!page || !Array.isArray(page.items)) {
    throw new ApiError("The service returned an unexpected recent-history response.");
  }
  return page.items;
}

export async function getStatistics() {
  const statistics = await request("/api/v1/statistics");
  if (!statistics || !Number.isInteger(statistics.total)
      || !Number.isInteger(statistics.real_count)
      || !Number.isInteger(statistics.ai_generated_count)
      || !Number.isInteger(statistics.no_verdict_count)) {
    throw new ApiError("The service returned unexpected dashboard statistics.");
  }
  return statistics;
}

export function deleteHistoryRecord(recordId) {
  return request(`/history/${encodeURIComponent(recordId)}`, { method: "DELETE" });
}

export function clearHistory() {
  return request("/history", { method: "DELETE" });
}

function isProbability(value) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1;
}

function validatePrediction(result) {
  if (!result || typeof result !== "object" || typeof result.model_name !== "string"
      || typeof result.analysis_timestamp !== "string") {
    throw new ApiError("The service returned an unexpected analysis response.");
  }
  if (result.model_mode === "demo" && result.verdict_available === false
      && result.analysis_status === "no_verdict") {
    if (result.label != null || result.confidence != null || result.probability_ai != null
        || result.probability_real != null || result.explanation != null) {
      throw new ApiError("The service returned an unexpected demo response.");
    }
    return result;
  }
  if (result.model_mode === "production" && result.verdict_available === false
      && result.analysis_status === "inconclusive" && result.label === "inconclusive"
      && result.prediction == null
      && isProbability(result.confidence)
      && isProbability(result.probability_ai)
      && isProbability(result.probability_real)
      && Math.abs(result.probability_ai + result.probability_real - 1) <= 0.02) {
    return result;
  }
  if (result.model_mode !== "production" || result.verdict_available !== true
      || result.analysis_status !== "completed"
      || !["real", "ai_generated"].includes(result.label)
      || !isProbability(result.confidence)
      || !isProbability(result.probability_ai)
      || !isProbability(result.probability_real)
      || Math.abs(result.probability_ai + result.probability_real - 1) > 0.02) {
    throw new ApiError("The service returned an incomplete analysis. Please try again.");
  }
  if (result.explanation != null
      && (typeof result.explanation.heatmap_png_base64 !== "string"
          || !result.explanation.heatmap_png_base64.length)) {
    throw new ApiError("The service returned an invalid explanation.");
  }
  return result;
}
