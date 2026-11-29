/**
 * test-cart.js — add to cart and the stock limit.
 *
 * Test cases covered (IDs from testing/task-1-blackbox/test-cases.md):
 *   1. TC-BVA-002 — POSITIVE: a quantity inside the valid range (2) is added
 *   2. TC-BVA-001 — NEGATIVE: the quantity is raised with "+" up to the stock
 *                   (upper boundary), then stock + 1 is submitted and refused with
 *                   "Only <stock> available in stock."
 *
 * Setup: a fresh customer is registered (unique email per run) and logs in;
 * the first product card on the homepage is used.
 *
 * Author: QA Team
 * Date:   2026-11-29
 * Run:    npm run test:cart
 */

const { By, until } = require('selenium-webdriver');
const {
  BASE_URL, createDriver, waitVisible, waitForText, typeInto, clickWhenReady,
} = require('../utils/driver');
const {
  runCase, logStep, logSummary, takeScreenshot, assertEqual, assertTrue,
} = require('../utils/logger');

const SCRIPT = 'test-cart.js';
const PASSWORD = 'Selenium@2024';

/** Register a new customer and log in. Returns the email used. */
async function registerAndLogin(driver) {
  const stamp = Date.now();
  const username = `selcart_${stamp}`;
  const email = `selcart_${stamp}@test.local`;

  await driver.get(BASE_URL + '/register');
  await typeInto(driver, By.id('username'), username);
  await typeInto(driver, By.id('email'), email);
  await typeInto(driver, By.id('password'), PASSWORD);
  await typeInto(driver, By.id('confirm_password'), PASSWORD);
  await clickWhenReady(driver, By.id('register-submit'));
  await waitForText(driver, By.id('flash-messages'), 'Account created. Please log in.');

  await typeInto(driver, By.id('login-email'), email);
  await typeInto(driver, By.id('login-password'), PASSWORD);
  await clickWhenReady(driver, By.id('login-submit'));
  await waitVisible(driver, By.id('user-greeting'));
  return email;
}

async function main() {
  const startedAt = Date.now();
  const outcomes = [];
  const driver = await createDriver();
  let stock = null;           // read from the product page in test 1

  try {
    // ---------------------------- setup ----------------------------
    const email = await registerAndLogin(driver);
    logStep(SCRIPT, 'SETUP', `registered and logged in as ${email}`);

    await driver.get(BASE_URL + '/');
    const firstCard = await waitVisible(driver, By.css('.product-card[data-product-id]'));
    const productId = await firstCard.getAttribute('data-product-id');
    await firstCard.click();
    const productName = await (await waitVisible(driver, By.id('product-name'))).getText();
    logStep(SCRIPT, 'SETUP', `opened product #${productId} "${productName}"`);

    // ------------------------------------------------------------------
    // Test 1 (POSITIVE) — TC-BVA-002: valid quantity is added
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, 'TC-BVA-002', 'Valid quantity (2) is added to the cart',
      'cart-positive-added', async () => {
        const stockText = await (await waitVisible(driver, By.id('product-stock-status'))).getText();
        const match = stockText.match(/\((\d+) available\)/);
        assertTrue(match !== null, `stock shown on the product page: "${stockText}"`);
        stock = Number(match[1]);

        await typeInto(driver, By.id('add-to-cart-quantity'), '2');
        await clickWhenReady(driver, By.id('add-to-cart-btn'));
        await waitForText(driver, By.id('flash-messages'), 'Added to cart.');

        await driver.get(BASE_URL + '/cart');
        await waitVisible(driver, By.id('cart-table'));
        const rows = await driver.findElements(By.css('.cart-item'));
        assertTrue(rows.length >= 1, `cart has ${rows.length} item row(s)`);
        const quantity = await (await waitVisible(driver, By.css('.cart-item-quantity'))).getText();
        assertEqual(quantity, '2', 'cart quantity');
        await takeScreenshot(driver, 'cart-positive-added.png');
      }));

    // ------------------------------------------------------------------
    // Test 2 (NEGATIVE) — TC-BVA-001: stock + 1 is refused
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, 'TC-BVA-001', 'Quantity above the stock is refused',
      'cart-negative-exceed-stock', async () => {
        assertTrue(stock !== null, 'stock was read in the previous test');
        await waitVisible(driver, By.id('cart-table'));

        // Press "+" until the button is disabled (the quantity has reached the stock).
        let clicks = 0;
        for (;;) {
          const plus = await waitVisible(driver, By.css('.cart-item-increase'));
          if (!(await plus.isEnabled())) break;
          await plus.click();
          await driver.wait(until.stalenessOf(plus), 10000);       // the page reloaded
          clicks += 1;
          if (clicks > stock) throw new Error('"+" never became disabled');
        }
        const reached = Number(await (await waitVisible(driver, By.css('.cart-item-quantity'))).getText());
        logStep(SCRIPT, 'TC-BVA-001', `"+" pressed ${clicks} times; disabled at quantity ${reached}`);
        assertEqual(reached, stock, 'quantity stops at the stock (upper boundary)');

        // Submit one more: send stock + 1 through the same update form, as if the
        // disabled button had been re-enabled in the browser's developer tools.
        const plus = await waitVisible(driver, By.css('.cart-item-increase'));
        await driver.executeScript(
          'arguments[0].disabled = false; arguments[0].value = String(arguments[1]); arguments[0].click();',
          plus, stock + 1);
        await driver.wait(until.stalenessOf(plus), 10000);

        const expected = `Only ${stock} available in stock.`;
        const flash = await waitForText(driver, By.id('flash-messages'), expected);
        assertTrue(/Only \d+ available in stock\./.test(await flash.getText()), 'error matches "Only <stock> available in stock."');
        assertEqual(await (await waitVisible(driver, By.css('.flash-error'))).getText(), expected, 'exact error text');
        const after = await (await waitVisible(driver, By.css('.cart-item-quantity'))).getText();
        assertEqual(after, String(stock), 'cart quantity is unchanged');
        await takeScreenshot(driver, 'cart-negative-exceed-stock.png');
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
