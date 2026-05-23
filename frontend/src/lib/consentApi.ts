import axios from "axios";
import { getToken } from "./auth";

const apiClient = axios.create({
  baseURL: (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1").replace(/\/$/, "") + "/",
  timeout: 10000,
});

function authHeaders() {
  return { headers: { Authorization: `Bearer ${getToken()}` } };
}

export const consentAPI = {
  getPolicy: () => apiClient.get("consent/policy", authHeaders()).then(res => res.data),

  grant: (data: { consent_type: string; version: string; granted: boolean; policy_url?: string; ip_address?: string }) =>
    apiClient.post("consent/grant", data, authHeaders()).then(res => res.data),

  getMyConsents: () => apiClient.get("consent/me", authHeaders()).then(res => res.data),

  revoke: (consent_type: string) => apiClient.post("consent/revoke", { consent_type }, authHeaders()).then(res => res.data),

  getAuditLog: () => apiClient.get("consent/audit/me", authHeaders()).then(res => res.data),
};