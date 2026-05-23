"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";

interface PasswordRequirements {
  length: boolean;
  upper: boolean;
  lower: boolean;
  digit: boolean;
  special: boolean;
}

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const { login, isLoading } = useAuth();
  const router = useRouter();

  const validateEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const checkPasswordRequirements = (pwd: string): PasswordRequirements => {
    return {
      length: pwd.length >= 8,
      upper: /[A-Z]/.test(pwd),
      lower: /[a-z]/.test(pwd),
      digit: /[0-9]/.test(pwd),
      special: /[!@#$%^&*(),.?":{}|<>]/.test(pwd),
    };
  };

  const isEmailValid = email.length > 0 ? validateEmail(email) : null;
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

  const handleEmailChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setEmail(e.target.value);
  };

  const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setPassword(e.target.value);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!validateEmail(email)) {
      setError("Por favor ingresa un correo electrónico válido");
      return;
    }

    const result = await login(email, password);
    if (result.success) {
      if (rememberMe) {
        document.cookie = `rememberEmail=${encodeURIComponent(email)}; path=/; max-age=${30 * 24 * 60 * 60}`;
      }
      router.push("/dashboard");
    } else {
      setError(result.error || "Error al iniciar sesión");
    }
  };

  const strength = getPasswordStrength();
  const showRequirements = password.length > 0;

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
              <path d="M12 2L2 7l10 5 10-5-10-5z" />
              <path d="M2 17l10 5 10-5" />
              <path d="M2 12l10 5 10-5" />
            </svg>
          </div>
          <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "var(--color-primary)" }}>
            Empoderamiento Saludable
          </h1>
          <p style={{ color: "#666", fontSize: "0.875rem", marginTop: "0.5rem" }}>
            Inicia sesión en tu cuenta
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
          <div style={{ marginBottom: "1.25rem" }}>
            <label className="label" htmlFor="email">Correo electrónico</label>
            <div style={{ position: "relative" }}>
              <input
                id="email"
                type="email"
                className="input-field"
                value={email}
                onChange={handleEmailChange}
                placeholder="tu@email.com"
                required
                style={{
                  paddingRight: email.length > 0 ? "2.5rem" : "0.75rem",
                  borderColor: isEmailValid === true ? "#1D9E75" : isEmailValid === false ? "#8B1A1A" : undefined
                }}
              />
              {email.length > 0 && (
                <span style={{
                  position: "absolute", right: "0.75rem", top: "50%",
                  transform: "translateY(-50%)", display: "flex", alignItems: "center"
                }}>
                  {isEmailValid ? (
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1D9E75" strokeWidth="2.5">
                      <path d="M20 6L9 17l-5-5" />
                    </svg>
                  ) : (
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#8B1A1A" strokeWidth="2.5">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  )}
                </span>
              )}
            </div>
          </div>

          <div style={{ marginBottom: "1.25rem" }}>
            <label className="label" htmlFor="password">Contraseña</label>
            <div style={{ position: "relative" }}>
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                className="input-field"
                value={password}
                onChange={handlePasswordChange}
                placeholder="Tu contraseña"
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

          <div style={{
            display: "flex", justifyContent: "space-between", alignItems: "center",
            marginBottom: "1.25rem"
          }}>
            <label style={{
              display: "flex", alignItems: "center", gap: "0.5rem",
              cursor: "pointer", fontSize: "0.875rem", color: "#666"
            }}>
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                style={{
                  width: 16, height: 16, accentColor: "var(--color-primary)",
                  cursor: "pointer"
                }}
              />
              Recordarme
            </label>
            <Link href="/auth/forgot-password" style={{
              fontSize: "0.875rem", color: "var(--color-primary)",
              fontWeight: 500
            }}>
              ¿Olvidaste tu contraseña?
            </Link>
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
                Iniciando sesión...
              </span>
            ) : "Iniciar sesión"}
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: "1.5rem", fontSize: "0.875rem", color: "#666" }}>
          ¿No tienes cuenta?{" "}
          <Link href="/auth/register" style={{ color: "var(--color-primary)", fontWeight: 600 }}>
            Regístrate aquí
          </Link>
        </p>
      </div>
    </div>
  );
}