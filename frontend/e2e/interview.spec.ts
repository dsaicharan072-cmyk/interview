import { test, expect } from '@playwright/test';

test.describe('Phase 7: End-to-End Frontend Interview Experience', () => {
  test('student completes a practice interview flow with speech, clarification, editor run/submit, reconnect, and scoring', async ({
    page,
    context,
  }) => {
    // Grant microphone permission
    await context.grantPermissions(['microphone']);

    page.on('console', (msg) => console.log(`[BROWSER ${msg.type()}] ${msg.text()}`));
    page.on('pageerror', (err) => console.log(`[BROWSER ERROR] ${err.message}`));

    // 1. Login as Student
    await page.goto('/login');
    await expect(page.locator('text=College Interview Portal')).toBeVisible();

    await page.fill('input[placeholder*="1MS21CS001" i]', '1MS21CS001');
    await page.fill('input[type="password"]', 'Password123!');
    await page.click('button:has-text("Sign in")');

    // 2. Redirected to Student Home / Dashboard
    await page.waitForURL('**/student/dashboard');
    await expect(page.getByRole('heading', { name: /welcome back/i })).toBeVisible();

    // 3. Navigate to Practice Setup
    await page.click('button:has-text("Practice Interview")');
    await page.waitForURL('**/student/practice');
    await expect(page.getByRole('heading', { name: /configure practice interview/i })).toBeVisible();

    // 4. Configure Practice Session
    // Select DSA domain
    const dsaTab = page.locator('button:has-text("Data Structures & Algorithms")').first();
    await dsaTab.click();

    // Click Launch Practice Interview
    const launchBtn = page.locator('button:has-text("Launch Practice Interview")');
    await launchBtn.click();

    // 5. Pass Consent Modal if shown
    const consentCheckbox = page.getByRole('checkbox', { name: /I have read and agree/i });
    const hasConsent = await consentCheckbox
      .waitFor({ state: 'visible', timeout: 6000 })
      .then(() => true)
      .catch(() => false);

    if (hasConsent) {
      await consentCheckbox.check({ force: true });
      const consentAgreeBtn = page.locator('button:has-text("I Understand & Agree")');
      await expect(consentAgreeBtn).toBeEnabled({ timeout: 5000 });
      await consentAgreeBtn.click();
    }

    // 6. Pass Mic Check Modal
    const micContinueBtn = page.locator('button:has-text("Enter Interview Room")').first();
    await expect(micContinueBtn).toBeVisible({ timeout: 10000 });
    await expect(micContinueBtn).toBeEnabled({ timeout: 10000 });
    await micContinueBtn.click();

    // 7. Verify Interview Room Entry
    await page.waitForURL('**/interview/**', { timeout: 15000 });
    await expect(page.locator('text=Aria').first()).toBeVisible({ timeout: 15000 });
    await expect(page.locator('text=LIVE').first()).toBeVisible({ timeout: 15000 });

    // 8. Verify Captions Stream & Persona Greeting
    const captionsLog = page.locator('[role="log"], .scrollbar-thin');
    await expect(captionsLog).toBeVisible();
    await expect(page.locator('text=Aria').first()).toBeVisible();

    // 9. Speech Interaction with Fake Audio & Clarification/Response
    // Candidate triggers speech or sends answer
    const doneSpeakingBtn = page.locator('button:has-text("I\'m Done Speaking"), button:has-text("Start Speaking")').first();
    if (await doneSpeakingBtn.isVisible()) {
      await doneSpeakingBtn.click();
      await page.waitForTimeout(500);
      // If still speaking, click to finalize turn
      const finishSpeechBtn = page.locator('button:has-text("I\'m Done Speaking")');
      if (await finishSpeechBtn.isVisible()) {
        await finishSpeechBtn.click();
      }
    }

    // Also use typing fallback to guarantee immediate candidate turn response
    const typeFallbackToggle = page.locator('button:has-text("Type Answer")');
    if (await typeFallbackToggle.isVisible()) {
      await typeFallbackToggle.click();
      const textInput = page.locator('input[placeholder*="Type your explanation" i]');
      await textInput.fill('We can use a hash map to achieve O(N) time complexity by storing complements.');
      await page.keyboard.press('Enter');
    }

    // Wait for candidate caption to render in transcript
    await expect(page.locator('text=hash map').or(page.locator('text=You')).first()).toBeVisible({ timeout: 10000 });

    // 10. Code Editor Panel Interaction
    // Verify Monaco editor container or code textarea is loaded
    await expect(page.locator('button:has-text("Solution Code")')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('button:has-text("Problem Details")')).toBeVisible();
    await expect(page.locator('button:has-text("Run Code")')).toBeVisible();
    await expect(page.locator('button:has-text("Submit Final")')).toBeVisible();

    // Switch to Problem Details tab
    await page.click('button:has-text("Problem Details")');
    await expect(page.locator('text=Constraints').or(page.locator('text=Visible Examples')).first()).toBeVisible({ timeout: 6000 });

    // Switch back to Solution Code
    await page.click('button:has-text("Solution Code")');

    // Run Code with fast feedback
    const runCodeBtn = page.locator('button:has-text("Run Code")');
    await runCodeBtn.click();
    await expect(page.locator('text=Sample Run Outcome').or(page.locator('text=Tests Passed'))).toBeVisible({ timeout: 15000 });
    await expect(runCodeBtn).toBeEnabled({ timeout: 10000 });

    // Submit Final Code
    const submitBtn = page.locator('button:has-text("Submit Final")');
    await expect(submitBtn).toBeEnabled({ timeout: 10000 });
    await submitBtn.click();
    await expect(page.locator('text=Official Submission Evaluation').or(page.locator('text=Evaluation Outcome'))).toBeVisible({ timeout: 15000 });
    await expect(submitBtn).toBeEnabled({ timeout: 10000 });

    // 11. Mid-Interview Reconnect Test (SPEC §8.3)
    // Reload the page while mid-interview to trigger reconnect handshake with resume=true
    const currentUrl = page.url();
    await page.reload();

    // Verify interview state resumes smoothly
    await expect(page.locator('text=Aria').first()).toBeVisible({ timeout: 15000 });
    await expect(page.locator('text=LIVE').first()).toBeVisible({ timeout: 15000 });
    await expect(page.locator('button:has-text("Solution Code")')).toBeVisible({ timeout: 10000 });

    // 12. Finalize Interview & Generate Scorecard
    const endInterviewBtn = page.locator('button:has-text("End Interview")');
    await endInterviewBtn.click();

    // Confirm in modal
    const confirmFinalizeBtn = page.locator('button:has-text("Finalize & Score")');
    await expect(confirmFinalizeBtn).toBeVisible();
    await confirmFinalizeBtn.click();

    // 13. Verify Scorecard Generation
    await expect(
      page.locator('text=Scorecard Generated').or(page.locator('text=Official Candidate Scorecard')).or(page.locator('text=Recommendation')).first()
    ).toBeVisible({ timeout: 30000 });

    const viewScorecardBtn = page.locator('button:has-text("View Complete Scorecard")');
    if (await viewScorecardBtn.isVisible()) {
      await viewScorecardBtn.click();
    }

    // 14. Verify Scorecard or History Page
    await expect(
      page.locator('text=Official Candidate Scorecard').or(page.locator('text=Scorecard History')).or(page.locator('text=Performance & Analytics')).first()
    ).toBeVisible({ timeout: 15000 });
  });
});
