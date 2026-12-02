const BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      ...options,
      credentials: "omit",
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Is the backend running?");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    let message = `Request failed (status ${response.status})`;
    if (data && typeof data.detail === "string") {
      message = data.detail;
    } else if (data && Array.isArray(data.detail)) {
      const joined = data.detail
        .map((item) => (item && typeof item.msg === "string" ? item.msg : null))
        .filter(Boolean)
        .join("; ");
      if (joined) {
        message = joined;
      }
    }
    throw new ApiError(response.status, message);
  }

  return data;
}

// Check whether the backend API is reachable and healthy.
export function health() {
  return request("/api/health");
}

// Register a PDF document and its metadata with the backend.
export function registerDocument(formData) {
  return request("/api/documents/register", {
    method: "POST",
    body: formData,
  });
}

// Verify a submitted PDF against a registered document ID.
export function verifyDocument(formData) {
  return request("/api/documents/verify", {
    method: "POST",
    body: formData,
  });
}

// Fetch a paginated list of registered documents.
export function listDocuments(limit = 20, offset = 0) {
  return request(`/api/documents?limit=${limit}&offset=${offset}`);
}

// Fetch a single registered document by its ID.
export function getDocument(id) {
  return request(`/api/documents/${encodeURIComponent(id)}`);
}

// Fetch paginated verification attempts for a specific document.
export function listDocumentVerifications(id, limit = 20, offset = 0) {
  return request(
    `/api/documents/${encodeURIComponent(id)}/verifications?limit=${limit}&offset=${offset}`
  );
}

// Fetch a paginated list of all verification attempts.
export function listVerifications(limit = 20, offset = 0) {
  return request(`/api/verifications?limit=${limit}&offset=${offset}`);
}

