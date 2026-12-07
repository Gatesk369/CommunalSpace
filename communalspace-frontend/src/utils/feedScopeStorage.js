const STORAGE_KEY = "feedScope";

// returns "everyone", a numeric community id, or null if nothing valid is stored
export function readStoredScope() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw === "everyone") return "everyone";
    const id = Number(raw);
    return raw !== null && Number.isInteger(id) ? id : null;
  } catch {
    return null;
  }
}

export function writeStoredScope(scope) {
  try {
    localStorage.setItem(STORAGE_KEY, String(scope));
  } catch {
    // storage unavailable (private mode, etc.), scope just won't persist
  }
}

export function clearStoredScope() {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore
  }
}
