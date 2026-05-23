export interface User {
  id: string;
  email: string;
  full_name: string | null;
  fhir_patient_id: string | null;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
}

export interface Token {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface GlucoseObservation {
  id: string;
  user_id: string;
  fhir_observation_id: string | null;
  value: number;
  unit: string;
  effective_datetime: string;
  observation_type: string;
  meal_context: string | null;
  loinc_code: string | null;
  alert_level: "normal" | "warning" | "critical" | null;
  created_at: string;
}

export interface GlucoseAlert {
  level: "normal" | "warning" | "critical";
  value: number;
  message: string;
  recommendation: string | null;
}

export interface GlucoseHistoryResponse {
  items: GlucoseObservation[];
  total: number;
  cursor: string | null;
}

export interface Medication {
  id: string;
  user_id: string;
  name: string;
  code: string | null;
  dosage: string | null;
  frequency: string | null;
  is_active: boolean;
  is_insulin: boolean;
}

export interface AIInsightRequest {
  question: string;
}

export interface AIInsightResponse {
  answer: string;
  disclaimer: string;
  sources: string[] | null;
}

export interface MLTrends {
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
}

export interface NotificationItem {
  id: string;
  type: "alert" | "medication" | "insight" | "system";
  title: string;
  message: string;
  read: boolean;
  created_at: string;
}

export interface PatientProfile {
  id: string;
  diabetes_type: "type_1" | "type_2" | "prediabetes" | "gestational" | "other";
  target_glucose_min: number;
  target_glucose_max: number;
  insulin_dependent: boolean;
  health_provider?: string;
}