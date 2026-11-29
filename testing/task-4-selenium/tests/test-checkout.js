/**
 * test-checkout.js — end-to-end checkout with a coupon (one positive journey).
 *
 * Test case covered (ID from testing/task-1-blackbox/test-cases.md):
 *   TC-SB-002 — POSITIVE: apply the valid coupon WELCOME10 at checkout and get a
 *               10% discount. The journey then continues the TC-SB-001 flow: place
 *               the Cash-on-Delivery order, check the confirmation page, and find
 *               the order in "My Orders".
 *
 * Setup: a fresh customer is registered (unique email per run), logs in and adds
 * 1 unit of the first product on the homepage to the cart.
 * Cleanup: the new order is cancelled at the end (through the order page and
 * its confirm dialog), so repeated runs don't keep lowering the product's stock.
 *
 * Author: QA Team
 * Date:   2026-11-29
 * Run:    npm run test:checkout
 */

const { By, until } = require('selenium-webdriver');
const {
  BASE_URL, createDriver, waitVisible, waitForText, typeInto, clickWhenReady,
} = require('../utils/driver');
const {
  runCase, logStep, logSummary, takeScreenshot, assertEqual, assertContains, assertTrue,
} = require('../utils/logger');

const SCRIPT = 'test-checkout.js';
const TC = 'TC-SB-002';
const PASSWORD = 'Selenium@2024';
const ADDRESS = 'House 12, Street 5, Lahore, Pakistan';

/** "Rs. 3,599.10" or "− Rs. 399.90" -> 3599.1 / 399.9 */
function rupees(text) {
  // Drop the "Rs." prefix first: its dot would otherwise be read as a decimal point.
  return Number(text.replace(/Rs\./g, '').replace(/[^0-9.]/g, ''));
}

/** Register a new customer and log in. Returns the email used. */
async function registerAndLogin(driver) {
  const stamp = Date.now();
  const email = `selcheckout_${stamp}@test.local`;

  await driver.get(BASE_URL + '/register');
  await typeInto(driver, By.id('username'), `selcheckout_${stamp}`);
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
  let orderId = null;

  try {
    // ---------------------------- setup ----------------------------
    const email = await registerAndLogin(driver);
    logStep(SCRIPT, 'SETUP', `registered and logged in as ${email}`);

    await driver.get(BASE_URL + '/');
    const firstCard = await waitVisible(driver, By.css('.product-card[data-product-id]'));
    const productId = await firstCard.getAttribute('data-product-id');
    await firstCard.click();
    await typeInto(driver, By.id('add-to-cart-quantity'), '1');
    await clickWhenReady(driver, By.id('add-to-cart-btn'));
    await waitForText(driver, By.id('flash-messages'), 'Added to cart.');
    logStep(SCRIPT, 'SETUP', `added 1 x product #${productId} to the cart`);

    // ------------------------------------------------------------------
    // TC-SB-002 (POSITIVE) — coupon WELCOME10, place order, verify
    // ------------------------------------------------------------------
    outcomes.push(await runCase(driver, SCRIPT, TC, 'Checkout with coupon WELCOME10 and place the order',
      'checkout-journey', async () => {
        // 1. Cart -> Proceed to Checkout
        await driver.get(BASE_URL + '/cart');
        await clickWhenReady(driver, By.id('checkout-btn'));

        // 2. Checkout page
        await waitVisible(driver, By.id('checkout-form'));
        const subtotal = rupees(await (await waitVisible(driver, By.id('checkout-subtotal'))).getText());
        logStep(SCRIPT, TC, `checkout subtotal Rs. ${subtotal}`);

        // 3. Apply the coupon
        await typeInto(driver, By.id('coupon-code-input'), 'WELCOME10');
        await clickWhenReady(driver, By.id('apply-coupon-btn'));
        const applied = await waitVisible(driver, By.id('coupon-applied-message'));
        const appliedText = await applied.getText();
        assertContains(appliedText, 'WELCOME10', 'applied message names the coupon');
        assertContains(appliedText, '10%', 'applied message shows the percentage');
        await waitVisible(driver, By.id('coupon-discount-line'));
        assertTrue(true, '#coupon-discount-line is present');

        const discount = rupees(await (await waitVisible(driver, By.id('checkout-discount'))).getText());
        const total = rupees(await (await waitVisible(driver, By.id('checkout-total'))).getText());
        logStep(SCRIPT, TC, `discount Rs. ${discount}, total Rs. ${total}`);
        assertEqual(discount, Math.round(subtotal * 0.10 * 100) / 100, 'discount is 10% of the subtotal');
        assertEqual(total, Math.round((subtotal - discount) * 100) / 100, 'total = subtotal - discount');
        await takeScreenshot(driver, 'checkout-coupon-applied.png');

        // 4. Address, 5. Place order
        await typeInto(driver, By.id('checkout-address'), ADDRESS);
        await clickWhenReady(driver, By.id('place-order-btn'));

        // 6–8. Confirmation page
        await waitVisible(driver, By.id('order-confirmation'));
        orderId = (await (await waitVisible(driver, By.id('order-confirmation-id'))).getText()).trim();
        assertTrue(/^\d+$/.test(orderId), `order id is numeric (${orderId})`);
        const confirmedTotal = rupees(await (await waitVisible(driver, By.id('order-confirmation-total'))).getText());
        assertEqual(confirmedTotal, total, 'confirmation total equals the discounted checkout total');
        await takeScreenshot(driver, 'checkout-order-confirmed.png');

        // 9. My Orders lists the new order
        await driver.get(BASE_URL + '/orders');
        await waitVisible(driver, By.id('orders-list'));
        const rowLocator = By.css(`.order-row[data-order-id="${orderId}"]`);
        await waitVisible(driver, rowLocator);
        assertTrue(true, `order #${orderId} is listed in #orders-list`);

        // 10–11. Open it from the list
        await clickWhenReady(driver, By.css(`.order-row[data-order-id="${orderId}"] .view-order-link`));
        const detailId = await waitVisible(driver, By.id('order-detail-id'));
        assertEqual((await detailId.getText()).trim(), orderId, 'order detail shows the same order id');
        await takeScreenshot(driver, 'checkout-order-detail.png');
      }));

    // ---------------- cleanup (not a test case) ----------------
    if (orderId) {
      try {
        await clickWhenReady(driver, By.id('cancel-order-btn'));
        await driver.wait(until.alertIsPresent(), 10000);       // the "Are you sure…?" dialog
        await (await driver.switchTo().alert()).accept();
        await waitForText(driver, By.id('order-detail-status'), 'Cancelled');
        logStep(SCRIPT, 'CLEANUP', `order #${orderId} cancelled; stock restored`);
      } catch (error) {
        logStep(SCRIPT, 'CLEANUP', `could not cancel order #${orderId}: ${error.message}`);
      }
    }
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
