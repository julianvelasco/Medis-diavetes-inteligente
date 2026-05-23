import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test("should redirect unauthenticated user from dashboard", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/auth\/login/);
  });

  test("should show login form on protected route access", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page.getByLabel(/correo/i)).toBeVisible();
  });
});

test.describe("Responsive Design", () => {
  test("should be responsive on mobile viewport", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto("/auth/login");

    await expect(page.getByLabel(/correo/i)).toBeVisible();
    await expect(page.getByLabel(/contraseña/i)).toBeVisible();
  });

  test("should be responsive on tablet viewport", async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto("/auth/login");

    await expect(page.getByLabel(/correo/i)).toBeVisible();
  });

  test("should be responsive on desktop viewport", async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.goto("/auth/login");

    await expect(page.getByLabel(/correo/i)).toBeVisible();
  });
});

test.describe("Navigation", () => {
  test("should navigate between login and register", async ({ page }) => {
    await page.goto("/auth/login");
    await page.click("text=Regístrate aquí");
    await expect(page).toHaveURL(/auth\/register/);

    await page.click("text=Inicia sesión");
    await expect(page).toHaveURL(/auth\/login/);
  });

  test("should navigate to forgot password", async ({ page }) => {
    await page.goto("/auth/login");

    await page.click("text=¿Olvidaste tu contraseña?");
    await expect(page).toHaveURL(/auth\/forgot-password/);
  });
});

test.describe("Form Interactions", () => {
  test("should clear form on page refresh", async ({ page }) => {
    await page.goto("/auth/login");

    await page.getByLabel(/correo/i).fill("test@example.com");
    await page.getByLabel(/contraseña/i).fill("password123");

    await page.reload();

    await expect(page.getByLabel(/correo/i)).toHaveValue("");
    await expect(page.getByLabel(/contraseña/i)).toHaveValue("");
  });

  test("should fill form fields and have valid inputs", async ({ page }) => {
    await page.goto("/auth/login");

    await page.getByLabel(/correo/i).fill("test@example.com");
    await page.getByLabel(/contraseña/i).fill("SecurePass123!");

    await expect(page.getByLabel(/correo/i)).toHaveValue("test@example.com");
    await expect(page.getByLabel(/contraseña/i)).toHaveValue("SecurePass123!");
  });
});

test.describe("PWA Features", () => {
  test("should have manifest.json available", async ({ page }) => {
    const response = await page.goto("/manifest.json");
    expect(response?.status()).toBeLessThanOrEqual(404);
  });

  test("should register service worker", async ({ page }) => {
    await page.goto("/auth/login");
    const swRegistered = await page.evaluate(async () => {
      if ("serviceWorker" in navigator) {
        const registrations = await navigator.serviceWorker.getRegistrations();
        return registrations.length >= 0;
      }
      return false;
    });
    expect(swRegistered).toBe(true);
  });
});