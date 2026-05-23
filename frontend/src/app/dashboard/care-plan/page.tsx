"use client";
import { ProtectedRoute } from "@/components/ui/ProtectedRoute";
import { MainLayout } from "@/components/ui/MainLayout";
import { useGlucose } from "@/hooks/useGlucose";
import { useState } from "react";
import { TrendingUp, TrendingDown, Minus, Clock, Activity } from "lucide-react";

export default function CarePlanPage() {
  const { history } = useGlucose();
  const [activeTab, setActiveTab] = useState<"overview" | "goals" | "schedule">("overview");

  const goals = [
    { label: "Glucosa en ayunas", target: "80-130 mg/dL", current: history.length > 0 ? `${Math.round(history.slice(0, 10).filter((h) => h.value >= 80 && h.value <= 130).length / Math.min(history.length, 10) * 100)}%` : "N/A", status: "in_progress" },
    { label: "Glucosa postprandial (2h)", target: "<180 mg/dL", current: history.length > 0 ? `${Math.round(history.filter((h) => h.value <= 180).length / Math.max(history.length, 1) * 100)}%` : "N/A", status: "in_progress" },
    { label: "Time in Range (70-180)", target: ">70%", current: history.length > 0 ? `${Math.round(history.filter((h) => h.value >= 70 && h.value <= 180).length / Math.max(history.length, 1) * 100)}%` : "N/A", status: "in_progress" },
  ];

  const schedule = [
    { time: "07:00", action: "Medir glucosa en ayunas", type: "measurement" },
    { time: "07:30", action: "Desayuno + medicación", type: "medication" },
    { time: "09:00", action: "Medir glucosa postprandial (opcional)", type: "measurement" },
    { time: "12:00", action: "Medir glucosa prealmuerzo", type: "measurement" },
    { time: "12:30", action: "Almuerzo + medicación", type: "medication" },
    { time: "14:30", action: "Medir glucosa postalmuerzo", type: "measurement" },
    { time: "18:00", action: "Medir glucosa precomida", type: "measurement" },
    { time: "18:30", action: "Cena + medicación", type: "medication" },
    { time: "21:00", action: "Medir glucosa hora de dormir", type: "measurement" },
  ];

  return (
    <ProtectedRoute>
      <MainLayout>
        <div style={{ maxWidth: 900, margin: "0 auto" }}>
          <div style={{ marginBottom: "1.5rem" }}>
            <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Plan de Cuidado</h1>
            <p style={{ color: "#666", fontSize: "0.875rem" }}>Tu plan personalizado de autogestión</p>
          </div>

          <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem", borderBottom: "1px solid var(--color-border)", paddingBottom: "0.5rem" }}>
            {(["overview", "goals", "schedule"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                style={{
                  padding: "0.5rem 1rem", border: "none", borderRadius: "0.5rem",
                  cursor: "pointer", fontSize: "0.875rem", fontWeight: 500,
                  background: activeTab === tab ? "var(--color-primary)" : "transparent",
                  color: activeTab === tab ? "white" : "#666"
                }}
              >
                {tab === "overview" ? "Resumen" : tab === "goals" ? "Metas" : "Horario"}
              </button>
            ))}
          </div>

          {activeTab === "overview" && (
            <div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1rem", marginBottom: "1.5rem" }}>
                <div className="card">
                  <p style={{ fontSize: "0.75rem", color: "#666", textTransform: "uppercase", marginBottom: "0.5rem" }}>Lecturas esta semana</p>
                  <p style={{ fontSize: "2rem", fontWeight: 700 }}>{history.length}</p>
                </div>
                <div className="card">
                  <p style={{ fontSize: "0.75rem", color: "#666", textTransform: "uppercase", marginBottom: "0.5rem" }}>Adherencia al plan</p>
                  <p style={{ fontSize: "2rem", fontWeight: 700, color: "var(--color-primary)" }}>
                    {history.length >= 21 ? "85%" : history.length >= 14 ? "70%" : "—"}
                  </p>
                </div>
                <div className="card">
                  <p style={{ fontSize: "0.75rem", color: "#666", textTransform: "uppercase", marginBottom: "0.5rem" }}>Progreso mensual</p>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <div style={{ flex: 1, height: 8, background: "#E5E7EB", borderRadius: 4 }}>
                      <div style={{ width: `${Math.min(history.length * 5, 100)}%`, height: "100%", background: "var(--color-primary)", borderRadius: 4 }} />
                    </div>
                    <span style={{ fontSize: "0.875rem", fontWeight: 600 }}>{Math.min(history.length * 5, 100)}%</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === "goals" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {goals.map((goal, i) => {
                const pct = parseInt(goal.current);
                return (
                  <div key={i} className="card">
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.5rem" }}>
                      <span style={{ fontWeight: 500 }}>{goal.label}</span>
                      <span style={{ fontSize: "0.8rem", color: "#666" }}>Meta: {goal.target}</span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
                      <div style={{ flex: 1, height: 10, background: "#E5E7EB", borderRadius: 5 }}>
                        <div style={{
                          width: `${pct}%`,
                          height: "100%",
                          background: pct >= 70 ? "#059669" : pct >= 50 ? "#D97706" : "#DC2626",
                          borderRadius: 5
                        }} />
                      </div>
                      <span style={{ fontSize: "0.875rem", fontWeight: 600, minWidth: 40, textAlign: "right" }}>
                        {goal.current}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {activeTab === "schedule" && (
            <div className="card">
              <h3 style={{ fontSize: "1rem", fontWeight: 600, marginBottom: "1rem" }}>Horario diario</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {schedule.map((item, i) => (
                  <div key={i} style={{
                    display: "flex", alignItems: "center", gap: "1rem",
                    padding: "0.75rem", borderRadius: "0.5rem",
                    background: item.type === "measurement" ? "#E8F5EF" : "#DBEAFE"
                  }}>
                    <div style={{
                      minWidth: 60, fontSize: "0.875rem", fontWeight: 600,
                      color: item.type === "measurement" ? "var(--color-primary)" : "#1D4ED8"
                    }}>
                      <Clock size={14} style={{ display: "inline", marginRight: 4 }} />
                      {item.time}
                    </div>
                    <span style={{ fontSize: "0.875rem" }}>
                      {item.action}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </MainLayout>
    </ProtectedRoute>
  );
}