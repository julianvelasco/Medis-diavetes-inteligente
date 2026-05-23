"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { consentAPI } from "@/lib/consentApi";

const HABEAS_DATA_TEXT = `De conformidad con la Ley 1581 de 2012 de Colombia, autorizo a Empoderamiento Saludable para el tratamiento de mis datos personales de salud, incluyendo glucosa, medicación y datos clínicos, con el propósito de gestionar mi plan de autocuidado de diabetes. Tengo derecho a conocer, actualizar, rectificar y revocar esta autorización en cualquier momento.`;

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", password: "", confirmPassword: "", full_name: "" });
  const [consentGranted, setConsentGranted] = useState(false);
  const [showConsentModal, setShowConsentModal] = useState(false);
  const [error, setError] = useState("");
  const { register: doRegister, isLoading } = useAuth();
  const router = useRouter();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!consentGranted) {
      setError("Debes aceptar la Política de Tratamiento de Datos Personales para continuar");
      return;
    }

    if (form.password.length < 8) {
      setError("La contraseña debe tener al menos 8 caracteres");
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError("Las contraseñas no coinciden");
      return;
    }

    const result = await doRegister(form.email, form.password, form.full_name || undefined);
    if (result.success) {
      try {
        await consentAPI.grant({
          consent_type: "habeas_data",
          version: "1.0",
          granted: true,
          policy_url: "/privacy-policy",
        });
      } catch {
        console.error("No se pudo registrar consentimiento");
      }
      router.push("/auth/onboarding");
    } else {
      setError(result.error || "Error al registrarse");
    }
  };

  return (
    <div style={{
      minHeight: "100vh", display: "flex", alignItems: "center",
      justifyContent: "center", background: "var(--color-bg)", padding: "1rem"
    }}>
      <div className="card" style={{ width: "100%", maxWidth: 450 }}>
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "var(--color-primary)" }}>
            Crea tu cuenta
          </h1>
          <p style={{ color: "#666", fontSize: "0.875rem", marginTop: "0.5rem" }}>
            Comienza tu camino hacia el empoderamiento en salud
          </p>
        </div>

        {error && (
          <div style={{
            background: "#FEE2E2", color: "#991B1B", padding: "0.75rem",
            borderRadius: "0.5rem", marginBottom: "1rem", fontSize: "0.875rem"
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: "1rem" }}>
            <label className="label" htmlFor="full_name">Nombre completo (opcional)</label>
            <input
              id="full_name"
              name="full_name"
              type="text"
              className="input-field"
              value={form.full_name}
              onChange={handleChange}
              placeholder="María García"
            />
          </div>

          <div style={{ marginBottom: "1rem" }}>
            <label className="label" htmlFor="email">Correo electrónico *</label>
            <input
              id="email"
              name="email"
              type="email"
              className="input-field"
              value={form.email}
              onChange={handleChange}
              placeholder="tu@email.com"
              required
            />
          </div>

          <div style={{ marginBottom: "1rem" }}>
            <label className="label" htmlFor="password">Contraseña *</label>
            <input
              id="password"
              name="password"
              type="password"
              className="input-field"
              value={form.password}
              onChange={handleChange}
              placeholder="Mínimo 8 caracteres"
              required
              minLength={8}
            />
          </div>

          <div style={{ marginBottom: "1rem" }}>
            <label className="label" htmlFor="confirmPassword">Confirmar contraseña *</label>
            <input
              id="confirmPassword"
              name="confirmPassword"
              type="password"
              className="input-field"
              value={form.confirmPassword}
              onChange={handleChange}
              placeholder="Repite tu contraseña"
              required
            />
          </div>

          <div style={{
            background: "#F3F4F6", padding: "1rem", borderRadius: "0.5rem",
            marginBottom: "1.5rem", border: "1px solid var(--color-border)"
          }}>
            <label style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={consentGranted}
                onChange={(e) => setConsentGranted(e.target.checked)}
                style={{ marginTop: "0.25rem", width: 18, height: 18, accentColor: "var(--color-primary)" }}
              />
              <span style={{ fontSize: "0.8rem", color: "#333", lineHeight: 1.5 }}>
                <strong>Autorización habeas data *</strong>
                <br />
                {HABEAS_DATA_TEXT}
                <br />
                <button
                  type="button"
                  onClick={() => setShowConsentModal(true)}
                  style={{
                    background: "none", border: "none", color: "var(--color-primary)",
                    fontSize: "0.8rem", textDecoration: "underline", cursor: "pointer",
                    padding: 0, marginTop: "0.5rem"
                  }}
                >
                  Ver política completa
                </button>
              </span>
            </label>
          </div>

          <button
            type="submit"
            className="btn-primary"
            disabled={isLoading || !consentGranted}
            style={{ width: "100%", padding: "0.75rem", opacity: (isLoading || !consentGranted) ? 0.7 : 1 }}
          >
            {isLoading ? "Creando cuenta..." : "Crear cuenta"}
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: "1.5rem", fontSize: "0.875rem", color: "#666" }}>
          ¿Ya tienes cuenta?{" "}
          <Link href="/auth/login" style={{ color: "var(--color-primary)", fontWeight: 500 }}>
            Inicia sesión
          </Link>
        </p>
      </div>

      {showConsentModal && (
        <div style={{
          position: "fixed", top: 0, left: 0, right: 0, bottom: 0,
          background: "rgba(0,0,0,0.5)", display: "flex", alignItems: "center",
          justifyContent: "center", zIndex: 100, padding: "1rem"
        }}>
          <div className="card" style={{ maxWidth: 550, maxHeight: "80vh", overflow: "auto" }}>
            <h2 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "1rem" }}>
              Política de Tratamiento de Datos Personales
            </h2>
            <div style={{ fontSize: "0.875rem", lineHeight: 1.7, color: "#333", marginBottom: "1.5rem" }}>
              <p><strong>Responsable:</strong> Empoderamiento Saludable</p>
              <p><strong>Ley aplicable:</strong> Ley 1581 de 2012 (Colombia)</p>
              <p><strong>Finalidad:</strong> Gestión de datos de salud para el autocuidado de diabetes tipo 1, tipo 2 y prediabetes.</p>
              <p><strong>Datos tratados:</strong> Datos de identificación, datos de salud (glucosa, medicación, tipo diabetes), datos de dispositivos CGM.</p>
              <p><strong>Derechos del titular:</strong></p>
              <ul style={{ paddingLeft: "1.5rem" }}>
                <li>Conocer, actualizar y rectificar datos personales</li>
                <li>Solicitar prueba de la autorización</li>
                <li>Revocar la autorización en cualquier momento</li>
                <li>Presentar quejas ante la SIC</li>
              </ul>
              <p><strong>Contacto:</strong> privacidad@empoderamientosaludable.com</p>
            </div>
            <button
              onClick={() => setShowConsentModal(false)}
              className="btn-primary"
              style={{ width: "100%" }}
            >
              Cerrar
            </button>
          </div>
        </div>
      )}
    </div>
  );
}