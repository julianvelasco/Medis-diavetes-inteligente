"use client";
import { useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

interface PasswordRequirements {
  length: boolean;
  upper: boolean;
  lower: boolean;
  digit: boolean;
  special: boolean;
}

function ResetPasswordContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const token = searchParams.get("token");

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const checkPasswordRequirements = (pwd: string): PasswordRequirements => {
    return {
      length: pwd.length >= 8,
      upper: /[A-Z]/.test(pwd),
      lower: /[a-z]/.test(pwd),
      digit: /[0-9]/.test(pwd),
      special: /[!@#$%^&*(),.?":{}|<>]/.test(pwd),
    };
  };

  const passwordRequirements = password.length > 0
    ? checkPasswordRequirements(password)
    : { length: false, upper: false, lower: false, digit: false, special: false };

  const getPasswordStrength = (): { level: string; color: string; width: string } => {
    const metCount = Object.values(passwordRequirements).filter(Boolean).length;
    if (metCount <= 1) return { level: "Débil", color: "#8B1A1A", width: "25%" };
    if (metCount === 2) return { level: "Regular", color: "#D97706", width: "50%" };
    if (metCount <= 3) return { level: "Buena", color: "#1D9E75", width: "75%" };
    return { level: "Fuerte", color: "#085041", width: "100%" };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setMessage(null);

    if (!token) {
      setMessage({
        type: "error",
        text: "Token de recuperación inválido o expirado.",
      });
      setIsLoading(false);
      return;
    }

    if (password !== confirmPassword) {
      setMessage({
        type: "error",
        text: "Las contraseñas no coinciden.",
      });
      setIsLoading(false);
      return;
    }

    const requirements = checkPasswordRequirements(password);
    if (!requirements.length || !requirements.upper || !requirements.lower || !requirements.digit || !requirements.special) {
      setMessage({
        type: "error",
        text: "La contraseña no cumple con todos los requisitos.",
      });
      setIsLoading(false);
      return;
    }

    try {
      const response = await fetch("/api/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });

      const data = await response.json();

      if (response.ok) {
        setMessage({
          type: "success",
          text: "Tu contraseña ha sido actualizada correctamente.",
        });
        setTimeout(() => {
          router.push("/auth/login");
        }, 2000);
      } else {
        setMessage({
          type: "error",
          text: data.error || "Error al restablecer la contraseña.",
        });
      }
    } catch {
      setMessage({
        type: "error",
        text: "Error de conexión. Intenta de nuevo más tarde.",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const strength = getPasswordStrength();
  const showRequirements = password.length > 0;
  const passwordsMatch = confirmPassword.length > 0 && password === confirmPassword;

  if (!token) {
    return (
      <div style={{
        minHeight: "100vh", display: "flex", alignItems: "center",
        justifyContent: "center", background: "var(--color-bg)",
        padding: "1rem"
      }}>
        <div className="card" style={{ width: "100%", maxWidth: 420, textAlign: "center" }}>
          <div style={{
            width: 64, height: 64, margin: "0 auto 1rem",
            background: "#FEE2E2", borderRadius: "1rem",
            display: "flex", alignItems: "center", justifyContent: "center"
          }}>
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#991B1B" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
          </div>
          <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "#991B1B", marginBottom: "1rem" }}>
            Enlace inválido
          </h1>
          <p style={{ color: "#666", fontSize: "0.875rem", marginBottom: "1.5rem" }}>
            El enlace de recuperación ha expirado o es inválido.
          </p>
          <Link href="/auth/forgot-password" className="btn-primary" style={{
            display: "inline-block", padding: "0.75rem 1.5rem", textDecoration: "none"
          }}>
            Solicitar nuevo enlace
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{
      minHeight: "100vh", display: "flex", alignItems: "center",
      justifyContent: "center", background: "var(--color-bg)",
      padding: "1rem"
    }}>
      <div className="card" style={{ width: "100%", maxWidth: 420 }}>
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <div style={{
            width: 64, height: 64, margin: "0 auto 1rem",
            background: "linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-light) 100%)",
            borderRadius: "1rem", display: "flex", alignItems: "center", justifyContent: "center"
          }}>
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
          </div>
          <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "var(--color-primary)" }}>
            Nueva Contraseña
          </h1>
          <p style={{ color: "#666", fontSize: "0.875rem", marginTop: "0.5rem" }}>
            Crea una nueva contraseña segura
          </p>
        </div>

        {message && (
          <div style={{
            background: message.type === "success" ? "#D1FAE5" : "#FEE2E2",
            color: message.type === "success" ? "#065F46" : "#991B1B",
            padding: "0.75rem", borderRadius: "0.5rem", marginBottom: "1rem",
            fontSize: "0.875rem"
          }}>
            {message.text}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: "1.25rem" }}>
            <label className="label" htmlFor="password">Nueva contraseña</label>
            <div style={{ position: "relative" }}>
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                className="input-field"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Mínimo 8 caracteres"
                required
                style={{ paddingRight: "2.5rem" }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                style={{
                  position: "absolute", right: "0.75rem", top: "50%",
                  transform: "translateY(-50%)", background: "none", border: "none",
                  cursor: "pointer", padding: 0, display: "flex", alignItems: "center",
                  color: "#666"
                }}
              >
                {showPassword ? (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
                    <line x1="1" y1="1" x2="23" y2="23" />
                  </svg>
                ) : (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                )}
              </button>
            </div>

            {showRequirements && (
              <>
                <div style={{
                  marginTop: "0.75rem", height: 6, background: "#E5E7EB",
                  borderRadius: 3, overflow: "hidden"
                }}>
                  <div style={{
                    height: "100%", width: strength.width,
                    background: strength.color, borderRadius: 3,
                    transition: "all 0.3s ease"
                  }} />
                </div>
                <p style={{
                  marginTop: "0.25rem", fontSize: "0.75rem", color: strength.color,
                  fontWeight: 500
                }}>
                  Fortaleza: {strength.level}
                </p>
              </>
            )}
          </div>

          {showRequirements && (
            <div style={{
              marginBottom: "1.25rem", padding: "0.75rem",
              background: "#F9FAFB", borderRadius: "0.5rem",
              border: "1px solid var(--color-border)"
            }}>
              <p style={{ fontSize: "0.75rem", fontWeight: 600, color: "#666", marginBottom: "0.5rem" }}>
                Requisitos de contraseña:
              </p>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.25rem" }}>
                {[
                  { key: "length", label: "Mínimo 8 caracteres" },
                  { key: "upper", label: "Una letra mayúscula" },
                  { key: "lower", label: "Una letra minúscula" },
                  { key: "digit", label: "Un número" },
                  { key: "special", label: "Un carácter especial" },
                ].map((req) => (
                  <div key={req.key} style={{
                    display: "flex", alignItems: "center", gap: "0.25rem",
                    fontSize: "0.75rem", color: passwordRequirements[req.key as keyof PasswordRequirements] ? "#1D9E75" : "#999"
                  }}>
                    {passwordRequirements[req.key as keyof PasswordRequirements] ? (
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#1D9E75" strokeWidth="3">
                        <path d="M20 6L9 17l-5-5" />
                      </svg>
                    ) : (
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#D1D5DB" strokeWidth="2">
                        <circle cx="12" cy="12" r="10" />
                      </svg>
                    )}
                    {req.label}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div style={{ marginBottom: "1.5rem" }}>
            <label className="label" htmlFor="confirmPassword">Confirmar contraseña</label>
            <div style={{ position: "relative" }}>
              <input
                id="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                className="input-field"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repite tu contraseña"
                required
                style={{
                  paddingRight: "2.5rem",
                  borderColor: passwordsMatch ? "#1D9E75" : confirmPassword.length > 0 ? "#8B1A1A" : undefined
                }}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                style={{
                  position: "absolute", right: "0.75rem", top: "50%",
                  transform: "translateY(-50%)", background: "none", border: "none",
                  cursor: "pointer", padding: 0, display: "flex", alignItems: "center",
                  color: "#666"
                }}
              >
                {showConfirmPassword ? (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
                    <line x1="1" y1="1" x2="23" y2="23" />
                  </svg>
                ) : (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                )}
              </button>
            </div>
            {confirmPassword.length > 0 && (
              <p style={{
                marginTop: "0.25rem", fontSize: "0.75rem",
                color: passwordsMatch ? "#1D9E75" : "#8B1A1A",
                fontWeight: 500
              }}>
                {passwordsMatch ? "Las contraseñas coinciden" : "Las contraseñas no coinciden"}
              </p>
            )}
          </div>

          <button
            type="submit"
            className="btn-primary"
            disabled={isLoading}
            style={{ width: "100%", padding: "0.875rem", opacity: isLoading ? 0.7 : 1 }}
          >
            {isLoading ? (
              <span style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "0.5rem" }}>
                <svg width="18" height="18" viewBox="0 0 24 24" style={{ animation: "spin 1s linear infinite" }}>
                  <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" fill="none" strokeDasharray="30 70" />
                </svg>
                Actualizando...
              </span>
            ) : "Actualizar contraseña"}
          </button>
        </form>

        <div style={{
          textAlign: "center", marginTop: "1.5rem",
          paddingTop: "1.5rem", borderTop: "1px solid var(--color-border)"
        }}>
          <Link href="/auth/login" style={{
            display: "inline-flex", alignItems: "center", gap: "0.5rem",
            color: "var(--color-primary)", fontSize: "0.875rem", fontWeight: 500
          }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M19 12H5M12 19l-7-7 7-7" />
            </svg>
            Volver a iniciar sesión
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={
      <div style={{
        minHeight: "100vh", display: "flex", alignItems: "center",
        justifyContent: "center", background: "var(--color-bg)"
      }}>
        <div style={{ textAlign: "center" }}>
          <svg width="32" height="32" viewBox="0 0 24 24" style={{ animation: "spin 1s linear infinite" }}>
            <circle cx="12" cy="12" r="10" stroke="var(--color-primary)" strokeWidth="3" fill="none" strokeDasharray="30 70" />
          </svg>
          <p style={{ marginTop: "1rem", color: "#666" }}>Cargando...</p>
        </div>
      </div>
    }>
      <ResetPasswordContent />
    </Suspense>
  );
}