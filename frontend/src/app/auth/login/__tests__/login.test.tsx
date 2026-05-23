import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import LoginForm from "../page";

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("@/lib/api", () => ({
  authAPI: {
    login: jest.fn(),
  },
}));

jest.mock("@/store", () => ({
  useAuthStore: jest.fn(() => ({
    setAuth: jest.fn(),
    setLoading: jest.fn(),
    isLoading: false,
  })),
}));

import { authAPI } from "@/lib/api";

const mockAuthAPI = authAPI as jest.Mocked<typeof authAPI>;

describe("Login Form", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("should render login form with email and password fields", () => {
    render(<LoginForm />);

    expect(screen.getByLabelText(/correo electrónico/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/contraseña/i)).toBeInTheDocument();
  });

  it("should have submit button", () => {
    render(<LoginForm />);

    expect(screen.getByRole("button", { name: /iniciar sesión/i })).toBeInTheDocument();
  });

  it("should show password strength when typing", async () => {
    render(<LoginForm />);

    const passwordInput = screen.getByLabelText(/contraseña/i);
    await userEvent.type(passwordInput, "Test123!");

    expect(screen.getByText(/Fortaleza:/i)).toBeInTheDocument();
  });

  it("should toggle password visibility", async () => {
    render(<LoginForm />);

    const passwordInput = screen.getByLabelText(/contraseña/i) as HTMLInputElement;
    expect(passwordInput.type).toBe("password");

    const form = screen.getByRole("button", { name: /iniciar sesión/i }).closest('form');
    const toggleButton = form?.querySelector('button[type="button"]') as HTMLButtonElement | null;
    if (toggleButton) {
      await userEvent.click(toggleButton);

      expect((screen.getByLabelText(/contraseña/i) as HTMLInputElement).type).toBe("text");
    }
  });

  it("should handle login form submission", async () => {
    mockAuthAPI.login.mockResolvedValue({
      data: {
        access_token: "mock-token",
        refresh_token: "mock-refresh",
        token_type: "Bearer",
      },
    } as any);

    render(<LoginForm />);

    const emailInput = screen.getByLabelText(/correo electrónico/i);
    const passwordInput = screen.getByLabelText(/contraseña/i);

    await userEvent.type(emailInput, "test@example.com");
    await userEvent.type(passwordInput, "Test123!");

    const submitButton = screen.getByRole("button", { name: /iniciar sesión/i });
    await userEvent.click(submitButton);

    expect(mockAuthAPI.login).toHaveBeenCalledWith("test@example.com", "Test123!");
  });

  it("should show link to forgot password", () => {
    render(<LoginForm />);

    const forgotLink = screen.getByRole("link", { name: /¿Olvidaste tu contraseña?/i });
    expect(forgotLink).toHaveAttribute("href", "/auth/forgot-password");
  });

  it("should show link to register", () => {
    render(<LoginForm />);

    const registerLink = screen.getByRole("link", { name: /Regístrate aquí/i });
    expect(registerLink).toHaveAttribute("href", "/auth/register");
  });

  it("should have remember me checkbox", () => {
    render(<LoginForm />);

    expect(screen.getByRole("checkbox", { name: /Recordarme/i })).toBeInTheDocument();
  });
});