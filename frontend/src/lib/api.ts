import axios from "axios";
import { getToken } from "./auth";

const getApiUrl = () => {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "") + "/";
  if (typeof window !== "undefined") {
    return "/api/v1/";
  }
  return "http://localhost:8000/api/v1/";
};

export const api = axios.create({
  baseURL: getApiUrl(),
  timeout: 10000,
});

// Interceptor para depuración de URLs
api.interceptors.request.use((config) => {
  console.log(`[API Request] ${config.method?.toUpperCase()} ${config.baseURL}${config.url}`);
  return config;
});


export interface GlucoseReading {
  value: number;
  datetime: string;
  meal_context?: string;
  trend?: string;
  alert?: "normal" | "warning" | "critical";
}

export interface GlucoseResponse {
  data: {
    total: number;
    readings: GlucoseReading[];
  };
}

export interface TrendsResponse {
  data: {
    daily_statistics: Array<{
      date: string;
      mean: number;
      min: number;
      max: number;
      std_dev: number;
      tir: number;
      values: number[];
    }>;
    overall_tir: number;
    average_glucose?: number;
    estimated_hba1c: number;
    prediction_enabled: boolean;
  };
}

export interface Prediction {
  horizon_minutes: number;
  predicted_value: number;
  confidence: number;
  trend: string;
  alert: string;
}

export const glucoseAPI = {
  history: (limit = 100, before?: string) =>
    api.get<{ items: Array<GlucoseReading>; total: number }>(
      `observations/history${before ? `?before=${before}&limit=${limit}` : `?limit=${limit}`}`,
      authHeader()
    ),
  trends: (days = 14) =>
    api.get<{
      period_days: number;
      daily_statistics: Array<{
        date: string;
        mean: number;
        min: number;
        max: number;
        std: number;
        readings: number;
        tir: number;
      }>;
      patterns: {
        morning_avg: number | null;
        afternoon_avg: number | null;
        evening_avg: number | null;
        night_avg: number | null;
        trend: string;
      };
      estimated_hba1c: number;
      time_in_range_70_180: number;
      reading_count: number;
    }>(`ml/trends?days=${days}`, authHeader()),
  add: (data: { value: number; effective_datetime: string; unit?: string; meal_context?: string; observation_type?: string }) =>
    api.post("observations/", data, authHeader()),
  prediction: (horizon_hours = 1) =>
    api.get<{
      predicted_value: number;
      confidence: number;
      trend: string;
      predicted_for: string;
      horizon_hours: number;
    }>(
      `ml/predict?horizon_hours=${horizon_hours}`,
      authHeader()
    ),
  latestAlert: () =>
    api.get<{ level: string; value: number; message: string; recommendation: string } | null>(
      "observations/alerts/latest",
      authHeader()
    ),
};


export interface ConsentResponse {
  data: {
    consent_given: boolean;
    consent_date: string | null;
    consent_type: string;
    withdraw_date: string | null;
  };
}

export interface AuditLog {
  data: {
    id: string;
    user_id: string;
    action: string;
    resource_type: string;
    resource_id: string | null;
    ip_address: string;
    user_agent: string;
    request_body_hash: string;
    timestamp: string;
  };
}

export const consentAPI = {
  getMy: () => api.get<{
    consents: Array<{
      id: string; consent_type: string; status: string;
      version: string; granted_at: string | null; revoked_at: string | null;
      expires_at: string | null; is_valid: boolean;
    }>;
    has_habeas_data: boolean;
  }>("consent/me", authHeader()),
  withdraw: (consent_type: string) =>
    api.post<{ id: string; consent_type: string; status: string }>(
      "consent/revoke",
      { consent_type },
      authHeader()
    ),
  grant: (data: { consent_type: string; version: string; granted: boolean; policy_url?: string }) =>
    api.post<{
      id: string; consent_type: string; status: string;
      version: string; granted_at: string | null; revoked_at: string | null;
      expires_at: string | null; is_valid: boolean;
    }>("consent/grant", data, authHeader()),
  getAuditLogs: () =>
    api.get<Array<{
      id: string; action: string; resource_type: string;
      resource_id: string | null; ip_address: string | null;
      created_at: string; response_status: number | null;
    }>>(
      "consent/audit/me",
      authHeader()
    ),
  getPolicy: () =>
    api.get<{ text: string; version: string; created_at: string }>(
      "consent/policy",
      authHeader()
    ),
};


export interface NotificationPreferences {
  critical_glucose?: boolean;
  glucose_out_of_range?: boolean;
  daily_reminder?: boolean;
  medication_reminder?: boolean;
  weekly_report?: boolean;
  care_plan_update?: boolean;
  ai_insights?: boolean;
  prediction_alert?: boolean;
  reminder_time?: string;
  reminder_interval_minutes?: number;
}

export const notificationsAPI = {
  getPreferences: () =>
    api.get<{ data: NotificationPreferences }>(
      "notifications/preferences",
      authHeader()
    ).then(res => res.data),
  updatePreferences: (prefs: NotificationPreferences) =>
    api.patch<{ data: NotificationPreferences }>(
      "notifications/preferences",
      prefs,
      authHeader()
    ).then(res => res.data),
  registerPush: (subscription: {
    endpoint: string;
    keys: { p256dh: string; auth: string };
  }) =>
    api.post<{ message: string }>(
      "notifications/push/register",
      subscription,
      authHeader()
    ).then(res => res.data),
  unregisterPush: () =>
    api.delete<{ message: string }>("notifications/push/unregister", authHeader()).then(res => res.data),
  getVapidKey: () =>
    api.get<{ public_key: string }>("notifications/push/vapid-key").then(res => res.data),
  testPush: () =>
    api.post<{ message: string }>("notifications/test", {}, authHeader()).then(res => res.data),
};


function authHeader() {
  return { headers: { Authorization: `Bearer ${getToken()}` } };
}

export const authAPI = {
  login: (username: string, password: string) => {
    const params = new URLSearchParams();
    params.append("username", username);
    params.append("password", password);
    return api.post<{ access_token: string; refresh_token: string; token_type: string }>(
      "auth/token",
      params,
      {
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
      }
    );
  },
  register: (email: string, password: string, full_name?: string) =>
    api.post<{ id: string; email: string }>(
      "auth/register",
      { email, password, full_name }
    ),
  me: () =>
    api.get<{ id: string; email: string; full_name?: string }>(
      "auth/me",
      authHeader()
    ),
  refresh: (refresh_token: string) =>
    api.post<{ access_token: string; refresh_token: string }>(
      "auth/refresh",
      { refresh_token }
    ),
};


export interface GlucoseGoals {
  pre_meal_min: number;
  pre_meal_max: number;
  post_meal_max: number;
  bedtime_min: number;
  bedtime_max: number;
}

export const patientAPI = {
  createPatient: (data: {
    family_name: string;
    given_name: string;
    birth_date?: string;
    gender?: string;
    diabetes_type?: string;
    identifier?: string;
    glucose_goals?: GlucoseGoals;
  }) =>
    api.post("patients/", data, authHeader()),
  getMe: () =>
    api.get("patients/me", authHeader()),
  updateMe: (data: Partial<{
    family_name: string;
    given_name: string;
    birth_date: string;
    gender: string;
    diabetes_type: string;
  }>) =>
    api.patch("patients/me", data, authHeader()),
};


export const glucoseGoalsAPI = {
  get: () =>
    api.get<GlucoseGoals>("glucose-goals/", authHeader()),
  create: (data: GlucoseGoals) =>
    api.post("glucose-goals/", data, authHeader()),
  update: (data: Partial<GlucoseGoals>) =>
    api.put("glucose-goals/", data, authHeader()),
};


export const passwordAPI = {
  forgot: (email: string) =>
    api.post("auth/forgot-password", { email }),
  reset: (token: string, new_password: string) =>
    api.post("auth/reset-password", { token, new_password }),
  change: (current_password: string, new_password: string) =>
    api.post("auth/change-password", { current_password, new_password }, authHeader()),
  requestOtp: (email: string) =>
    api.post("auth/request-otp", { email }),
  verifyOtp: (email: string, code: string) =>
    api.post("auth/verify-otp", { email, code }),
  resendOtp: (email: string) =>
    api.post("auth/resend-otp", { email }),
};


export const medicationAPI = {
  list: () =>
    api.get<{ data: Array<{
      id: string; name: string; dosage: string | null;
      frequency: string | null; is_insulin: boolean; is_active: boolean
    }> }>("medications/", authHeader()),
  create: (data: { name: string; dosage?: string; frequency?: string; is_insulin?: boolean }) =>
    api.post("medications/", data, authHeader()),
  update: (id: string, data: Partial<{ name: string; dosage: string; frequency: string; is_active: boolean }>) =>
    api.patch(`medications/${id}`, data, authHeader()),
  delete: (id: string) =>
    api.delete(`medications/${id}`, authHeader()),
};


export const aiAPI = {
  summary: () =>
    api.get<{
      period: string;
      average_glucose: number;
      min_glucose: number;
      max_glucose: number;
      readings_count: number;
      alert_summary: { critical: number; warning: number; normal: number };
      estimated_hba1c: number;
    }>("ai/summary", authHeader()),
  insights: (query: string) =>
    api.post<{ answer: string; disclaimer: string; sources: string[] | null }>(
      "ai/insights",
      { question: query },
      authHeader()
    ),
};

