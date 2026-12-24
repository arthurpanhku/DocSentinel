import type { GovernanceSession } from "./governanceApi";

const sessionKey = "docsentinel-governance-session";

export function getGovernanceSession(): GovernanceSession | null {
  const raw = window.localStorage.getItem(sessionKey);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as GovernanceSession;
  } catch {
    window.localStorage.removeItem(sessionKey);
    return null;
  }
}

export function saveGovernanceSession(session: GovernanceSession) {
  window.localStorage.setItem(sessionKey, JSON.stringify(session));
}

export function clearGovernanceSession() {
  window.localStorage.removeItem(sessionKey);
}
