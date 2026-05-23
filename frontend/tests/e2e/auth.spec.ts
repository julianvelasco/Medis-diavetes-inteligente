import { test, expect } from "@playwright/test";

test.describe("Navigation", () => {
  test("should load login page (home redirects)", async ({ page }) => {
    await page.goto("/auth/login");
    await expect(page).toHaveURL(/auth\/login/);
  });

  test("should navigate to register page from login", async ({ page }) => {
    await page.goto("/auth/login");
    await page.click("text=Regístrate aquí");
    await expect(page).toHaveURL(/auth\/register/);
  });

  test("should have working auth links on login page", async ({ page }) => {
    await page.goto("/auth/login");

    const forgotPasswordLink = page.getByRole("link", { name: /olvidaste/i });
    await expect(forgotPasswordLink).toBeVisible();

    const registerLink = page.getByRole("link", { name: /regístrate/i });
    await expect(registerLink).toBeVisible();
  });

  test("should navigate back to login from register", async ({ page }) => {
    await page.goto("/auth/register");
    await page.click("text=Inicia sesión");
    await expect(page).toHaveURL(/auth\/login/);
  });
});

test.describe("Login Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/auth/login");
  });

  test("should display login form", async ({ page }) => {
    await expect(page.getByLabel(/correo/i)).toBeVisible();
    await expect(page.getByLabel(/contraseña/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /iniciar sesión/i })).toBeVisible();
  });

  test("should show email validation error on submit with invalid email", async ({ page }) => {
    await page.getByLabel(/correo/i).fill("test@test");
    await page.getByLabel(/contraseña/i).fill("password123");
    await page.getByRole("button", { name: /iniciar sesión/i }).click();
    await expect(page.getByText(/válido/i)).toBeVisible();
  });

  test("should toggle password visibility", async ({ page }) => {
    const passwordInput = page.getByLabel(/contraseña/i);
    await expect(passwordInput).toHaveAttribute("type", "password");

    const toggleButton = page.locator('button[type="button"]').last();
    await toggleButton.click();

    await expect(passwordInput).toHaveAttribute("type", "text");
  });

  test("should show password strength indicator", async ({ page }) => {
    const passwordInput = page.getByLabel(/contraseña/i);
    await passwordInput.fill("weak");

    await expect(page.getByText(/débil/i)).toBeVisible();
  });

  test("should show password strength regular", async ({ page }) => {
    const passwordInput = page.getByLabel(/contraseña/i);
    await passwordInput.fill("A!");
    await expect(page.getByText(/regular/i)).toBeVisible();
  });
});

test.describe("Register Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/auth/register");
  });

  test("should display registration form", async ({ page }) => {
    await expect(page.getByLabel(/nombre/i)).toBeVisible();
    await expect(page.getByLabel(/correo/i)).toBeVisible();
    await expect(page.getByLabel(/contraseña/i).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /crear cuenta/i })).toBeVisible();
  });

  test("should show error when passwords do not match", async ({ page }) => {
    await page.getByLabel(/correo/i).fill("test@test.com");
    await page.getByLabel(/contraseña/i).first().fill("TestPass123!");
    await page.getByLabel(/confirmar/i).fill("DifferentPass123!");
    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: /crear cuenta/i }).click();
    await expect(page.getByText(/no coinciden/i)).toBeVisible();
  });

  test("should have login link", async ({ page }) => {
    const loginLink = page.getByRole("link", { name: /inicia sesión/i });
    await expect(loginLink).toBeVisible();
    await expect(loginLink).toHaveAttribute("href", "/auth/login");
  });

  test("should disable submit without consent", async ({ page }) => {
    const submitButton = page.getByRole("button", { name: /crear cuenta/i });
    await expect(submitButton).toBeDisabled();
  });

  test("should enable submit with consent and valid password", async ({ page }) => {
    await page.getByLabel(/correo/i).fill("test@test.com");
    await page.getByLabel(/contraseña/i).first().fill("TestPass123!");
    await page.getByLabel(/confirmar/i).fill("TestPass123!");
    await page.getByRole("checkbox").check();
    const submitButton = page.getByRole("button", { name: /crear cuenta/i });
    await expect(submitButton).toBeEnabled();
  });
});

test.describe("Accessibility", () => {
  test("should have proper form labels on login", async ({ page }) => {
    await page.goto("/auth/login");

    const emailInput = page.getByLabel(/correo/i);
    await expect(emailInput).toHaveAttribute("id");

    const passwordInput = page.getByLabel(/contraseña/i);
    await expect(passwordInput).toHaveAttribute("id");
  });

  test("should have accessible submit button on login", async ({ page }) => {
    await page.goto("/auth/login");

    const submitButton = page.getByRole("button", { name: /iniciar sesión/i });
    await expect(submitButton).toBeVisible();
    const text = await submitButton.textContent();
    expect(text?.trim().length).toBeGreaterThan(0);
  });

  test("should have accessible submit button on register", async ({ page }) => {
    await page.goto("/auth/register");

    const submitButton = page.getByRole("button", { name: /crear cuenta/i });
    await expect(submitButton).toBeVisible();
    const text = await submitButton.textContent();
    expect(text?.trim().length).toBeGreaterThan(0);
  });
});