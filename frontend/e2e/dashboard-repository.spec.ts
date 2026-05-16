import { test, expect } from '@playwright/test';

test.describe('dashboard repo', () => {
  test('CRUD и поиск по списку', async ({ page }) => {
    const email = `pw_crud_${Date.now()}@example.com`;
    const password = 'password123';
    const repoName = `e2e_repo_${Date.now()}`;
    const editedName = `${repoName}_edit`;
    const githubUrl = 'https://github.com/octocat/Hello-World';

    await page.goto('/register');
    await page.locator('#fullName').fill('E2E CRUD');
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.locator('#confirmPassword').fill(password);
    await page.getByRole('button', { name: 'Зарегистрироваться' }).click();
    await expect(page).toHaveURL(/\/login$/);

    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.getByRole('button', { name: 'Войти' }).click();
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByRole('heading', { name: 'Мои репозитории' })).toBeVisible();

    await expect(page.getByText('Загрузка репозиториев')).not.toBeVisible({ timeout: 20_000 });

    await page.getByRole('button', { name: '+ Добавить репозиторий' }).click();
    await page.locator('#name').fill(repoName);
    await page.locator('#url').fill(githubUrl);
    await page.getByRole('button', { name: 'Добавить' }).click();

    await expect(page.getByRole('heading', { level: 3, name: repoName })).toBeVisible({
      timeout: 20_000,
    });

    await page.locator('#search').fill(repoName);
    await expect(page.getByText('Найдено: 1')).toBeVisible({ timeout: 15_000 });

    await page.locator('#sortBy').selectOption('name');
    await page.locator('#sortOrder').selectOption('asc');

    const card = page.locator('.repo-card').filter({ hasText: repoName });
    await card.getByRole('button', { name: 'Изменить' }).click();
    await expect(page.getByRole('heading', { name: 'Редактировать репозиторий' })).toBeVisible();
    await page.locator('#name').fill(editedName);
    await page.getByRole('button', { name: 'Сохранить' }).click();
    await expect(page.getByRole('heading', { level: 3, name: editedName })).toBeVisible({
      timeout: 20_000,
    });

    page.once('dialog', (d) => d.accept());
    await page
      .locator('.repo-card')
      .filter({ hasText: editedName })
      .getByRole('button', { name: 'Удалить' })
      .click();

    await expect(page.getByRole('heading', { name: 'Репозитории не найдены' })).toBeVisible({
      timeout: 20_000,
    });
  });
});
