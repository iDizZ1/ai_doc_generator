import { test, expect } from '@playwright/test';

test.describe('auth', () => {
  test('регистрация, вход, кабинет', async ({ page }) => {
    const email = `pw_${Date.now()}@example.com`;
    const password = 'password123';

    await page.goto('/register');
    await page.locator('#fullName').fill('Playwright User');
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.locator('#confirmPassword').fill(password);
    await page.getByRole('button', { name: 'Зарегистрироваться' }).click();
    await expect(page).toHaveURL(/login$/);

    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.getByRole('button', { name: 'Войти' }).click();
    await expect(page).toHaveURL(/dashboard/);
    await expect(page.getByRole('heading', { name: 'Мои репозитории' })).toBeVisible();
  });
});
