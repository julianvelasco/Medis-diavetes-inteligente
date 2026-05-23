"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { patientAPI, glucoseGoalsAPI } from "@/lib/api";
import { consentAPI } from "@/lib/consentApi";

interface GlucoseGoals {
  pre_meal_min: number;
  pre_meal_max: number;
  post_meal_max: number;
  bedtime_min: number;
  bedtime_max: number;
}

interface FormData {
  family_name: string;
  given_name: string;
  birth_date: string;
  gender: string;
  diabetes_type: string;
  identifier: string;
  glucose_goals: GlucoseGoals;
}

const diabetesTypeCards = [
  { value: "type_1", icon: "💉", title: "Tipo 1", description: "Tu páncreas no produce insulina. Requieres insulina inyectada." },
  { value: "type_2", icon: "🩺", title: "Tipo 2", description: "Tu cuerpo no usa bien la insulina. El más común." },
  { value: "prediabetes", icon: "⚠️", title: "Prediabetes", description: "Niveles de azúcar más altos de lo normal." },
  { value: "gestational", icon: "🤰", title: "Gestacional", description: "Durante el embarazo. Temporal." },
  { value: "other", icon: "📋", title: "Otro", description: "Otra forma de diabetes." },
];

const tutorialCards = [
  { icon: "📊", title: "Registra tu glucosa", description: "Registra tus niveles de glucosa de forma fácil y rápida." },
  { icon: "💊", title: "Controla tu medicación", description: "Gestiona tu medicación y recibe recordatorios." },
  { icon: "🔮", title: "Predicción de glucosa", description: "Predicción basada en inteligencia artificial." },
  { icon: "📋", title: "Plan de cuidado", description: "Plan de cuidado personalizado para ti." },
];

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [form, setForm] = useState<FormData>({
    family_name: "",
    given_name: "",
    birth_date: "",
    gender: "unknown",
    diabetes_type: "",
    identifier: "",
    glucose_goals: {
      pre_meal_min: 80,
      pre_meal_max: 130,
      post_meal_max: 180,
      bedtime_min: 100,
      bedtime_max: 150,
    },
  });
  const [tutorialChecked, setTutorialChecked] = useState([true, true, true, true]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [consentStatus, setConsentStatus] = useState<{ has_habeas_data: boolean; consents: Array<{ consent_type: string; status: string }> } | null>(null);

  useEffect(() => {
    consentAPI.getMyConsents().then((res: {
      has_habeas_data: boolean;
      consents: Array<{ consent_type: string; status: string }>
    }) => setConsentStatus(res)).catch(() => {});
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleGoalChange = (field: keyof GlucoseGoals, value: string) => {
    const numValue = parseInt(value) || 0;
    setForm({ ...form, glucose_goals: { ...form.glucose_goals, [field]: numValue } });
  };

  const handleNext = () => setStep(step + 1);
  const handleBack = () => setStep(step - 1);

  const handleSubmit = async () => {
    setLoading(true);
    setError("");
    try {
      await patientAPI.createPatient(form);
      await glucoseGoalsAPI.create(form.glucose_goals);
      if (!consentStatus?.has_habeas_data) {
        await consentAPI.grant({ consent_type: "habeas_data", version: "1.0", granted: true });
      }
      router.push("/dashboard");
    } catch {
      setError("Error al crear perfil. Intenta de nuevo.");
    } finally {
      setLoading(false);
    }
  };

  const renderRangeBar = (min: number, max: number, context: string) => {
    const gradientStyle = {
      background: `linear-gradient(to right, 
        var(--color-primary) 0%, 
        var(--color-primary) ${min / 2}%, 
        #10B981 ${min / 2}%, 
        #10B981 ${max / 2}%, 
        var(--color-primary) ${max / 2}%, 
        var(--color-primary) 100%)`,
      height: 8,
      borderRadius: 4,
      marginTop: 8,
      position: "relative" as const,
    };

    return (
      <div style={{ marginTop: 8 }}>
        <div style={gradientStyle}>
          <div style={{
            position: "absolute",
            left: `${(min / 300) * 100}%`,
            top: -4,
            width: 2,
            height: 16,
            background: "#1F2937",
          }} />
          <div style={{
            position: "absolute",
            left: `${(max / 300) * 100}%`,
            top: -4,
            width: 2,
            height: 16,
            background: "#1F2937",
          }} />
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", color: "#666", marginTop: 4 }}>
          <span>0</span>
          <span>300 mg/dL</span>
        </div>
      </div>
    );
  };

  const stepLabels = ["Tu perfil", "Tipo de diabetes", "Metas de glucosa", "Características"];

  return (
    <div style={{
      minHeight: "100vh", display: "flex", alignItems: "center",
      justifyContent: "center", background: "var(--color-bg)", padding: "1rem"
    }}>
      <div className="card" style={{ width: "100%", maxWidth: 560 }}>
        <div style={{ marginBottom: "2rem" }}>
          <div style={{ display: "flex", justifyContent: "center", marginBottom: "1rem" }}>
            {[1, 2, 3, 4].map((n) => (
              <div key={n} style={{
                width: 32, height: 32, borderRadius: "50%", display: "flex",
                alignItems: "center", justifyContent: "center", fontSize: "0.875rem",
                fontWeight: 600, margin: "0 0.25rem",
                background: n <= step ? "var(--color-primary)" : "#E5E7EB",
                color: n <= step ? "white" : "#666",
                cursor: "pointer",
              }}>
                {n}
              </div>
            ))}
          </div>
          <h1 style={{ fontSize: "1.25rem", fontWeight: 700, textAlign: "center", color: "var(--color-primary)" }}>
            Bienvenido - Configura tu perfil
          </h1>
          <p style={{ textAlign: "center", color: "#666", fontSize: "0.875rem", marginTop: 4 }}>
            {stepLabels[step - 1]}
          </p>
        </div>

        {error && (
          <div style={{ background: "#FEE2E2", color: "#991B1B", padding: "0.75rem", borderRadius: "0.5rem", marginBottom: "1rem" }}>
            {error}
          </div>
        )}

        {step === 1 && (
          <>
            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Nombre(s)</label>
              <input name="given_name" className="input-field" value={form.given_name} onChange={handleChange} placeholder="María" />
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Apellido(s)</label>
              <input name="family_name" className="input-field" value={form.family_name} onChange={handleChange} placeholder="García" />
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Fecha de nacimiento</label>
              <input name="birth_date" type="date" className="input-field" value={form.birth_date} onChange={handleChange} />
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Género</label>
              <select name="gender" className="input-field" value={form.gender} onChange={handleChange}>
                <option value="unknown">Prefiero no decir</option>
                <option value="male">Masculino</option>
                <option value="female">Femenino</option>
                <option value="other">Otro</option>
              </select>
            </div>
          </>
        )}

        {step === 2 && (
          <>
            <div style={{ marginBottom: "0.5rem" }}>
              <label className="label">Selecciona tu tipo de diabetes *</label>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", marginBottom: "1rem" }}>
              {diabetesTypeCards.map((card) => (
                <div
                  key={card.value}
                  onClick={() => setForm({ ...form, diabetes_type: card.value })}
                  style={{
                    padding: "1rem",
                    borderRadius: "0.75rem",
                    border: `2px solid ${form.diabetes_type === card.value ? "var(--color-primary)" : "#E5E7EB"}`,
                    background: form.diabetes_type === card.value ? "#F0F9FF" : "white",
                    cursor: "pointer",
                    transition: "all 0.2s ease",
                    textAlign: "center",
                  }}
                >
                  <div style={{ fontSize: "2rem", marginBottom: "0.5rem" }}>{card.icon}</div>
                  <div style={{ fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.25rem" }}>{card.title}</div>
                  <div style={{ fontSize: "0.75rem", color: "#666", lineHeight: 1.3 }}>{card.description}</div>
                </div>
              ))}
            </div>
            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Número de seguro / ID (opcional)</label>
              <input name="identifier" className="input-field" value={form.identifier} onChange={handleChange} placeholder="Ej: SS-12345" />
            </div>
          </>
        )}

        {step === 3 && (
          <>
            <p style={{ fontSize: "0.875rem", color: "#666", marginBottom: "1.5rem" }}>
              Configura tus rangos objetivo de glucosa. Estos valores te ayudan a mantenerte en un rango saludable.
            </p>
            
            <div style={{ marginBottom: "1.5rem" }}>
              <label className="label">Antes de comer (pre-meal)</label>
              <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="number"
                  className="input-field"
                  value={form.glucose_goals.pre_meal_min}
                  onChange={(e) => handleGoalChange("pre_meal_min", e.target.value)}
                  style={{ width: 80 }}
                  min="40"
                  max="200"
                />
                <span style={{ color: "#666" }}>a</span>
                <input
                  type="number"
                  className="input-field"
                  value={form.glucose_goals.pre_meal_max}
                  onChange={(e) => handleGoalChange("pre_meal_max", e.target.value)}
                  style={{ width: 80 }}
                  min="60"
                  max="250"
                />
                <span style={{ color: "#666" }}>mg/dL</span>
              </div>
              {renderRangeBar(form.glucose_goals.pre_meal_min, form.glucose_goals.pre_meal_max, "pre")}
              <p style={{ fontSize: "0.75rem", color: "#999", marginTop: "0.25rem" }}>Valor típico: 80-130 mg/dL</p>
            </div>

            <div style={{ marginBottom: "1.5rem" }}>
              <label className="label">Después de comer (post-meal)</label>
              <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <span style={{ color: "#666" }}>menos de</span>
                <input
                  type="number"
                  className="input-field"
                  value={form.glucose_goals.post_meal_max}
                  onChange={(e) => handleGoalChange("post_meal_max", e.target.value)}
                  style={{ width: 80 }}
                  min="100"
                  max="300"
                />
                <span style={{ color: "#666" }}>mg/dL</span>
              </div>
              {renderRangeBar(0, form.glucose_goals.post_meal_max, "post")}
              <p style={{ fontSize: "0.75rem", color: "#999", marginTop: "0.25rem" }}>Valor típico: menos de 180 mg/dL</p>
            </div>

            <div style={{ marginBottom: "1rem" }}>
              <label className="label">Antes de dormir (bedtime)</label>
              <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                <input
                  type="number"
                  className="input-field"
                  value={form.glucose_goals.bedtime_min}
                  onChange={(e) => handleGoalChange("bedtime_min", e.target.value)}
                  style={{ width: 80 }}
                  min="50"
                  max="200"
                />
                <span style={{ color: "#666" }}>a</span>
                <input
                  type="number"
                  className="input-field"
                  value={form.glucose_goals.bedtime_max}
                  onChange={(e) => handleGoalChange("bedtime_max", e.target.value)}
                  style={{ width: 80 }}
                  min="70"
                  max="250"
                />
                <span style={{ color: "#666" }}>mg/dL</span>
              </div>
              {renderRangeBar(form.glucose_goals.bedtime_min, form.glucose_goals.bedtime_max, "bedtime")}
              <p style={{ fontSize: "0.75rem", color: "#999", marginTop: "0.25rem" }}>Valor típico: 100-150 mg/dL</p>
            </div>

            <div style={{ background: "#EFF6FF", padding: "0.75rem", borderRadius: "0.5rem", marginTop: "1rem" }}>
              <p style={{ fontSize: "0.8rem", color: "#1E40AF" }}>
                💡 Estos rangos son guías generales. Consulta con tu equipo de salud para personalizarlos según tu plan de tratamiento.
              </p>
            </div>
          </>
        )}

        {step === 4 && (
          <>
            <p style={{ fontSize: "0.875rem", color: "#666", marginBottom: "1.5rem", textAlign: "center" }}>
              Conoce las principales funciones de tu nueva experiencia
            </p>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", marginBottom: "1.5rem" }}>
              {tutorialCards.map((card, idx) => (
                <label
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "0.75rem",
                    padding: "1rem",
                    borderRadius: "0.75rem",
                    border: "1px solid #E5E7EB",
                    cursor: "pointer",
                    background: tutorialChecked[idx] ? "#F0FDF4" : "white",
                    transition: "all 0.2s ease",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={tutorialChecked[idx]}
                    onChange={() => {
                      const newChecked = [...tutorialChecked];
                      newChecked[idx] = !newChecked[idx];
                      setTutorialChecked(newChecked);
                    }}
                    style={{ width: 20, height: 20, accentColor: "var(--color-primary)" }}
                  />
                  <div style={{ fontSize: "1.5rem" }}>{card.icon}</div>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>{card.title}</div>
                    <div style={{ fontSize: "0.8rem", color: "#666" }}>{card.description}</div>
                  </div>
                </label>
              ))}
            </div>

            <div style={{ background: "#F3F4F6", padding: "1rem", borderRadius: "0.5rem", marginBottom: "1rem" }}>
              <p style={{ fontSize: "0.875rem", marginBottom: "0.5rem" }}>
                <strong>Nombre:</strong> {form.given_name} {form.family_name}
              </p>
              <p style={{ fontSize: "0.875rem", marginBottom: "0.5rem" }}>
                <strong>Nacimiento:</strong> {form.birth_date || "No proporcionado"}
              </p>
              <p style={{ fontSize: "0.875rem", marginBottom: "0.5rem" }}>
                <strong>Tipo de diabetes:</strong> {diabetesTypeCards.find(t => t.value === form.diabetes_type)?.title || "No seleccionado"}
              </p>
            </div>

            <div style={{ padding: "0.75rem", background: consentStatus?.has_habeas_data ? "#D1FAE5" : "#FEF3C7", borderRadius: "0.5rem" }}>
              <p style={{ fontSize: "0.8rem", color: consentStatus?.has_habeas_data ? "#065F46" : "#92400E", fontWeight: 500 }}>
                {consentStatus?.has_habeas_data
                  ? "✓ Consentimiento habeas data aceptado"
                  : "⚠ Se solicitará habeas data al crear tu perfil."}
              </p>
            </div>
          </>
        )}

        <div style={{ display: "flex", gap: "0.75rem", marginTop: "1.5rem" }}>
          {step > 1 && (
            <button onClick={handleBack} className="btn-secondary" style={{ flex: 1 }}>
              Atrás
            </button>
          )}
          {step < 4 ? (
            <button
              onClick={handleNext}
              className="btn-primary"
              style={{ flex: 1 }}
              disabled={step === 1 && (!form.given_name || !form.family_name) || step === 2 && !form.diabetes_type}
            >
              Continuar
            </button>
          ) : (
            <button onClick={handleSubmit} className="btn-primary" style={{ flex: 1 }} disabled={loading}>
              {loading ? "Guardando..." : "¡Listo para comenzar!"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}