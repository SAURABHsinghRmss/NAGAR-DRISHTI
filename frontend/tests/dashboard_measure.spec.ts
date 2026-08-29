// dashboard_measure.spec.ts
import { test } from '@playwright/test';

test('Measure OfficerDashboard render timings', async ({ page }) => {
  const messages: string[] = [];
  page.on('console', msg => messages.push(msg.text()));

  await page.goto('/');
  await page.locator('button', { hasText: 'Log In' }).click();
  await page.locator('button', { hasText: 'DEPARTMENT' }).click();
  await page.locator('input[placeholder="Username or email"]').fill('demo_officer');
  await page.locator('input[placeholder="Password"]').fill('officer123');
  await page.locator('button', { hasText: 'LOG IN' }).click();
  await page.locator('button', { hasText: 'Officer Dashboard' }).click();

  // Wait for heading
  await page.waitForSelector('text=Officer Dashboard', { timeout: 30000 });
  // Wait for refresh button
  await page.waitForSelector('button:has-text("Refresh Data")', { timeout: 15000 });

  console.log('Captured console messages:', messages);
});
