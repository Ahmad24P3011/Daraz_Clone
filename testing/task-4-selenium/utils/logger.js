/**
 * logger.js — logging, screenshots and simple assertions for the Selenium scripts.
 *
 * Every line goes to the console and to logs/selenium-run.log:
 *   [timestamp] [scriptName] [TC-ID] message
 */

const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const LOG_FILE = path.join(ROOT, 'logs', 'selenium-run.log');
const SCREENSHOT_DIR = path.join(ROOT, 'screenshots');

// The script and test case the assertion helpers report against
// (set with setContext at the start of each test case).
const context = { scriptName: '-', testCaseId: '-' };

function setContext(scriptName, testCaseId) {
  context.scriptName = scriptName;
  context.testCaseId = testCaseId;
}

function writeLine(line) {
  console.log(line);
  fs.mkdirSync(path.dirname(LOG_FILE), { recursive: true });
  fs.appendFileSync(LOG_FILE, line + '\n');
}

/** Log one step of a test case. */
function logStep(scriptName, testCaseId, message) {
  writeLine(`[${new Date().toISOString()}] [${scriptName}] [${testCaseId}] ${message}`);
}

/** Log a result: status is PASS, FAIL or INFO. */
function logResult(scriptName, testCaseId, status, message = '') {
  writeLine(`[${new Date().toISOString()}] [${scriptName}] [${testCaseId}] ${status}${message ? ' — ' + message : ''}`);
}

/** Save a PNG of the current browser window to screenshots/<filename>. */
async function takeScreenshot(driver, filename) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const image = await driver.takeScreenshot();           // base64 PNG
  fs.writeFileSync(path.join(SCREENSHOT_DIR, filename), image, 'base64');
  logStep(context.scriptName, context.testCaseId, `screenshot saved: screenshots/${filename}`);
}

/** Throw if actual !== expected; otherwise log a PASS line. */
function assertEqual(actual, expected, message) {
  if (actual !== expected) {
    throw new Error(`${message} — expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`);
  }
  logResult(context.scriptName, context.testCaseId, 'PASS', `${message} (${JSON.stringify(actual)})`);
}

/** Throw if haystack does not contain needle; otherwise log a PASS line. */
function assertContains(haystack, needle, message) {
  if (!String(haystack).includes(needle)) {
    throw new Error(`${message} — expected to find ${JSON.stringify(needle)} in ${JSON.stringify(String(haystack))}`);
  }
  logResult(context.scriptName, context.testCaseId, 'PASS', `${message} (found ${JSON.stringify(needle)})`);
}

/** Throw if condition is false; otherwise log a PASS line. */
function assertTrue(condition, message) {
  if (!condition) {
    throw new Error(`${message} — condition was false`);
  }
  logResult(context.scriptName, context.testCaseId, 'PASS', message);
}

/**
 * Run one test case: set the logging context, run `body`, and record PASS or FAIL.
 * A failure takes a "<screenshotName>-FAIL.png" screenshot and is logged, but
 * doesn't stop the remaining test cases. Returns true for PASS.
 */
async function runCase(driver, scriptName, testCaseId, title, screenshotName, body) {
  setContext(scriptName, testCaseId);
  logStep(scriptName, testCaseId, `START — ${title}`);
  try {
    await body();
    logResult(scriptName, testCaseId, 'PASS', title);
    return true;
  } catch (error) {
    logResult(scriptName, testCaseId, 'FAIL', `${title}: ${error.message}`);
    try {
      await takeScreenshot(driver, `${screenshotName}-FAIL.png`);
    } catch (screenshotError) {
      logStep(scriptName, testCaseId, `could not save failure screenshot: ${screenshotError.message}`);
    }
    return false;
  }
}

/** Print and log the one-line summary for a script. */
function logSummary(scriptName, outcomes, startedAt) {
  const passed = outcomes.filter(Boolean).length;
  const seconds = ((Date.now() - startedAt) / 1000).toFixed(1);
  logResult(scriptName, 'SUMMARY', 'INFO',
    `${scriptName}: ${outcomes.length} cases, ${passed} PASS, ${outcomes.length - passed} FAIL (${seconds}s)`);
  return passed === outcomes.length;
}

module.exports = {
  runCase,
  logSummary,
  setContext,
  logStep,
  logResult,
  takeScreenshot,
  assertEqual,
  assertContains,
  assertTrue,
};
