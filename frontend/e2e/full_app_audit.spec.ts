import { test, expect } from '@playwright/test';

test.describe('Complete Application End-to-End Audit', () => {

  test('Audit Student Sign Up, Dashboard, and all navigation routes', async ({ page }) => {
    // 1. Sign Up / Activation with 1RM25CI045
    await page.goto('/signup');
    await expect(page.locator('text=Student Account Activation')).toBeVisible();

    await page.fill('input[placeholder*="1MS21CS001" i]', '1RM25CI045');
    await page.locator('input[type="password"]').first().fill('Password123!');
    await page.locator('input[type="password"]').nth(1).fill('Password123!');
    await page.click('button:has-text("Sign Up / Activate & Enter Portal")');

    // Verify successful redirect to /student/dashboard
    await page.waitForURL('**/student/dashboard', { timeout: 10000 });
    await expect(page.locator('h1, h2, h3').filter({ hasText: /welcome back/i }).first()).toBeVisible();

    // 2. Classroom & Assessments page
    await page.goto('/student/classroom');
    await expect(page.locator('text=Classroom Assessments').or(page.locator('text=Assessments')).first()).toBeVisible({ timeout: 10000 });

    // 3. Scorecards page
    await page.goto('/student/scorecards');
    await expect(page.locator('text=Interview Scorecards').or(page.locator('text=Performance')).first()).toBeVisible({ timeout: 10000 });

    // 4. Profile page
    await page.goto('/student/profile');
    await expect(page.locator('text=Candidate Profile').or(page.locator('text=Profile Settings')).first()).toBeVisible({ timeout: 10000 });

    // 5. Practice setup page
    await page.goto('/student/practice');
    await expect(page.locator('text=Configure Practice Interview').or(page.locator('text=Practice Session')).first()).toBeVisible({ timeout: 10000 });
  });

  test('Audit Faculty Flow: Classroom, Layout, Templates, and Modals', async ({ page }) => {
    await page.goto('/login');
    await page.click('button:has-text("Faculty / Admin")');
    await page.fill('input[type="email"]', 'dr.sharma@college.edu');
    await page.fill('input[type="password"]', 'Password123!');
    await page.click('button:has-text("Sign In")');

    // Verify faculty redirect
    await page.waitForURL('**/faculty/**', { timeout: 10000 });
    await expect(page.locator('text=CSE-A-2026').first()).toBeVisible({ timeout: 10000 });

    // Open classroom layout
    await page.click('text=CSE-A-2026');
    await expect(page.locator('text=Smartboard').or(page.locator('text=Classroom Overview')).first()).toBeVisible({ timeout: 10000 });

    // Switch to Path 2: Interviews tab
    await page.click('button:has-text("Path 2: Interviews")');
    const createBtn = page.locator('button:has-text("Create Interview Template")');
    await expect(createBtn).toBeVisible();
    await createBtn.click();
    await expect(page.locator('text=Create New Interview Template')).toBeVisible({ timeout: 5000 });

    // Navigate to All Classroom Templates page
    await page.goto('/faculty/templates');
    await expect(page.locator('text=All Classroom Templates').or(page.locator('text=Interview Templates')).first()).toBeVisible({ timeout: 10000 });
  });

  test('Audit Admin Flow: Dashboard, Approvals, Classrooms, Observation, and Health', async ({ page }) => {
    await page.goto('/login');
    await page.click('button:has-text("Faculty / Admin")');
    await page.fill('input[type="email"]', 'admin@college.edu');
    await page.fill('input[type="password"]', 'Admin123!');
    await page.click('button:has-text("Sign In")');

    // Admin Dashboard
    await page.waitForURL('**/admin/**', { timeout: 10000 });
    await expect(page.locator('text=Administrator Overview').or(page.locator('text=Admin Dashboard')).first()).toBeVisible({ timeout: 10000 });

    // Faculty Approvals
    await page.goto('/admin/faculty');
    await expect(page.locator('text=Faculty Registrations').or(page.locator('text=Faculty Approvals')).first()).toBeVisible({ timeout: 10000 });

    // Classrooms & Rosters
    await page.goto('/admin/classrooms');
    await expect(page.locator('text=Classrooms & Rosters').first()).toBeVisible({ timeout: 10000 });

    // Live Observation (Read-Only)
    await page.goto('/admin/observation');
    await expect(page.locator('text=Observation Portal').or(page.locator('text=Read-only')).first()).toBeVisible({ timeout: 10000 });

    // System Health & Providers
    await page.goto('/admin/health');
    await expect(page.locator('text=System Health & Observability').or(page.locator('text=System Health')).first()).toBeVisible({ timeout: 10000 });
  });

});
