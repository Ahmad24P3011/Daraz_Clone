/**
 * driver.js — Chrome WebDriver factory, shared settings and wait helpers.
 *
 * selenium-webdriver 4.x includes Selenium Manager, which downloads a
 * ChromeDriver matching the installed Chrome automatically.
 */

const { Builder, until } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

// Where the Daraz Clone app is running. Override with: BASE_URL=http://localhost:5001
const BASE_URL = process.env.BASE_URL || 'http://localhost:5000';

// Every wait in the scripts uses this limit (milliseconds).
const defaultTimeout = 10000;

/**
 * Create a Chrome browser session.
 * headless: run without a visible window. Defaults to the HEADLESS=1
 * environment variable, so `HEADLESS=1 npm run test:all` works too.
 */
async function createDriver({ headless = process.env.HEADLESS === '1' } = {}) {
  const options = new chrome.Options();
  options.addArguments('--window-size=1280,900', '--disable-gpu');
  if (headless) {
    options.addArguments('--headless=new');
  }
  return new Builder().forBrowser('chrome').setChromeOptions(options).build();
}

/**
 * Wait until `check(element)` is true for the element found by `locator`.
 *
 * The element is looked up again on every poll. After a click that loads a
 * new page, an element found a moment earlier can belong to the OLD page
 * (for example #flash-messages, which every page has); Selenium then reports
 * it as "stale". Re-finding it each time, and treating "missing" or "stale"
 * as "not yet", makes the wait reliable across page loads.
 */
async function waitForElement(driver, locator, check, description, timeout = defaultTimeout) {
  return driver.wait(async () => {
    try {
      const element = await driver.findElement(locator);
      return (await check(element)) ? element : false;
    } catch (error) {
      if (error.name === 'NoSuchElementError' || error.name === 'StaleElementReferenceError') {
        return false;            // not there yet / page still changing: keep waiting
      }
      throw error;
    }
  }, timeout, `Timed out after ${timeout} ms waiting for ${description}`);
}

/** Wait until an element is in the page AND visible, then return it. */
async function waitVisible(driver, locator, timeout = defaultTimeout) {
  await driver.wait(until.elementLocated(locator), timeout);
  return waitForElement(driver, locator, (el) => el.isDisplayed(),
    `${locator} to be visible`, timeout);
}

/** Wait until the element found by `locator` contains `substring` in its text. */
async function waitForText(driver, locator, substring, timeout = defaultTimeout) {
  return waitForElement(driver, locator, async (el) => (await el.getText()).includes(substring),
    `${locator} to contain "${substring}"`, timeout);
}

/** Wait for an element, clear it and type a value into it. */
async function typeInto(driver, locator, text) {
  const element = await waitVisible(driver, locator);
  await element.clear();
  await element.sendKeys(text);
  return element;
}

/** Wait for an element to be visible and enabled, then click it. */
async function clickWhenReady(driver, locator) {
  const element = await waitVisible(driver, locator);
  await driver.wait(until.elementIsEnabled(element), defaultTimeout);
  await element.click();
  return element;
}

module.exports = {
  BASE_URL,
  defaultTimeout,
  createDriver,
  waitVisible,
  waitForText,
  typeInto,
  clickWhenReady,
};
