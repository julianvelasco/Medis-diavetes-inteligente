import { useAuthStore } from "@/store";
import { authAPI } from "@/lib/api";
import Cookies from "js-cookie";

export function useAuth() {
  const { user, isAuthenticated, isLoading, setAuth, clearAuth, setLoading } = useAuthStore();

  const login = async (email: string, password: string) => {
    setLoading(true);
    try {
      const { data } = await authAPI.login(email, password);
      Cookies.set("access_token", data.access_token);
      Cookies.set("refresh_token", data.refresh_token);
      const userResponse = await authAPI.me() as { data: { id: string; email: string; full_name?: string } };
      const meData = userResponse.data;
      setAuth({ ...meData, fhir_patient_id: null, is_active: true, is_superuser: false, created_at: new Date().toISOString() } as unknown as import("@/types").User, data.access_token);
      return { success: true };
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } }; message?: string };
      setLoading(false);
      return {
        success: false,
        error: err.response?.data?.detail || err.message || "Login failed",
      };
    }
  };

  const register = async (email: string, password: string, full_name?: string) => {
    setLoading(true);
    try {
      await authAPI.register(email, password, full_name);
      setLoading(false);
      return await login(email, password);
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string; email?: string[] } }; message?: string };
      setLoading(false);
      const msg = err.response?.data?.email?.[0] || err.response?.data?.detail || err.message || "Registration failed";
      return { success: false, error: msg };
    }
  };

  const logout = () => {
    Cookies.remove("access_token");
    Cookies.remove("refresh_token");
    clearAuth();
  };

  return { user, isAuthenticated, isLoading, login, register, logout };
}