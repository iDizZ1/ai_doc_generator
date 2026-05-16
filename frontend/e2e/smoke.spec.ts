import { test, expect } from '@playwright/test';

test.describe('smoke', () => {
  test('главная и логин открываются', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.goto('/login');
    await expect(page.getByText('Вход в систему')).toBeVisible();
  });
});
