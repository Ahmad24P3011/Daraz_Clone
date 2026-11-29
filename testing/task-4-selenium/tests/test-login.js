/**
 * test-login.js — login and registration checks.
 *
 * Test cases covered (IDs from testing/task-1-blackbox/test-cases.md):
 *   1. TC-SB-001 (login step) — POSITIVE: the seeded admin logs in
 *   2. SUPP-LOGIN-01           — NEGATIVE: wrong password is refused
 *                                (supplementary case; Task 1 has no wrong-password case)
 *   3. TC-EP-001               — NEGATIVE: a 6-character password (partition 1–7) is
 *                                rejected at registration
 *
 * Author: QA Team
 * Date:   2026-11-29
 * Run:    npm run test:login
 */

const { By, until } = require('selenium-webdriver');
const {
  BASE_URL, createDriver, waitVisible, waitForText, typeInto, clickWhenReady,
} = require('../utils/driver');
const {
  runCase, logStep, logSummary, takeScreenshot, assertEqual, assertContains, assertTrue,
} = require('../utils/logger');

const SCRIPT = 'test-login.js';
const ADMIN_EMAIL = 'admin@daraz.local';
const ADMIN_PASSWORD = 'admin123';

async function main() {
  const startedAt = Date.now();
  const outcomes = [];
  const driver = await createDriver();

  try {
    // ------------------------------------------------------------------
    // Test 1 (POSITIVE) — TC-SB-001, login step: admin logs in
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, 'TC-SB-001', 'Admin logs in with valid credentials',
      'login-positive-success', async () => {
        await driver.get(BASE_URL + '/login');
        await driver.wait(until.elementLocated(By.id('login-form')), 10000);
        logStep(SCRIPT, 'TC-SB-001', 'login form shown; entering admin credentials');

        await typeInto(driver, By.id('login-email'), ADMIN_EMAIL);
        await typeInto(driver, By.id('login-password'), ADMIN_PASSWORD);
        await clickWhenReady(driver, By.id('login-submit'));

        // A successful login redirects home, where the navbar greets the user.
        const greeting = await waitVisible(driver, By.id('user-greeting'));
        assertContains(await greeting.getText(), 'admin', 'navbar greeting names the admin');
        await takeScreenshot(driver, 'login-positive-success.png');

        // Log out again so the next test starts anonymous.
        await clickWhenReady(driver, By.id('logout-link'));
        await waitVisible(driver, By.id('login-link'));
        logStep(SCRIPT, 'TC-SB-001', 'logged out; #login-link visible again');
      }));

    // ------------------------------------------------------------------
    // Test 2 (NEGATIVE) — SUPP-LOGIN-01: wrong password
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, 'SUPP-LOGIN-01', 'Login with a wrong password is refused',
      'login-negative-wrong-password', async () => {
        await driver.get(BASE_URL + '/login');
        await driver.wait(until.elementLocated(By.id('login-form')), 10000);

        await typeInto(driver, By.id('login-email'), ADMIN_EMAIL);
        await typeInto(driver, By.id('login-password'), 'wrongpassword123');
        await clickWhenReady(driver, By.id('login-submit'));

        const flash = await waitForText(driver, By.id('flash-messages'), 'Invalid email or password.');
        assertContains(await flash.getText(), 'Invalid email or password.', 'error message shown');
        assertContains(await driver.getCurrentUrl(), '/login', 'still on the login page (no redirect)');
        await takeScreenshot(driver, 'login-negative-wrong-password.png');
      }));

    // ------------------------------------------------------------------
    // Test 3 (NEGATIVE) — TC-EP-001: password from the 1–7 character partition
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, 'TC-EP-001', 'Registration rejects a 6-character password',
      'register-negative-short-password', async () => {
        const stamp = Date.now();
        await driver.get(BASE_URL + '/register');
        await driver.wait(until.elementLocated(By.id('register-form')), 10000);

        await typeInto(driver, By.id('username'), `seltestuser_${stamp}`);
        await typeInto(driver, By.id('email'), `sel_${stamp}@test.local`);
        await typeInto(driver, By.id('password'), 'Pak123');          // Task 1 test data, 6 chars
        await typeInto(driver, By.id('confirm_password'), 'Pak123');
        const submit = await clickWhenReady(driver, By.id('register-submit'));

        // Either the browser's own minlength check keeps us on the page (the form
        // didn't submit), or the server re-renders the form with a field error.
        // This form uses novalidate, so the server path is the one expected.
        let blockedByBrowser = false;
        try {
          await driver.wait(until.stalenessOf(submit), 5000);       // the page reloaded
        } catch (notReloaded) {
          blockedByBrowser = true;
        }

        if (blockedByBrowser) {
          const activeId = await driver.executeScript('return document.activeElement.id;');
          assertEqual(activeId, 'password', 'browser validation kept focus on #password');
        } else {
          const fieldError = await waitForText(driver,
            By.css('.field-error[data-field="password"]'), 'Password must be at least 8 characters.');
          assertEqual(await fieldError.getText(), 'Password must be at least 8 characters.',
            'server shows the password error under #password');
        }
        assertContains(await driver.getCurrentUrl(), '/register', 'still on the registration page');
        await takeScreenshot(driver, 'register-negative-short-password.png');
      }));
  } finally {
    await driver.quit();
  }

  const allPassed = logSummary(SCRIPT, outcomes, startedAt);
  process.exitCode = allPassed ? 0 : 1;
}

main().catch((error) => {
  console.error(`${SCRIPT}: could not run — ${error.message}`);
  process.exitCode = 1;
});
