# SE3002: Software Quality Engineering
## Assignment 3: Final Testing Report

**Application under test:** Daraz Clone,full stack Flask + MySQL ecommerce web application

**Group members**

| Role | Name | Student ID |
|------|------|------------|
| Person A, Test Design Lead | Ahmad | 24P-3040 |
| Person B, Code + Automation Lead, Repo Maintainer, Report Compiler | Ahmad Kazmi | 24P-3011 |
| Person C, QA + Performance Lead | Muhammad Abdullah | 24P-3067 |

**Repository:** https://github.com/Ahmad24P3011/Daraz_Clone  
**Submission date:** 29-11-2026

## Executive Summary

Daraz Clone is a Flask and MySQL ecommerce web application where customers browse products,manage a cart and wishlist,check out with Cash on Delivery and coupons,and track orders,while administrators manage the catalogue,orders and inventory.Testing covered: 12 black box test cases across 6 techniques; a white box analysis of `validate_order`; scripted execution of all 12 cases with defect reporting; 3 Selenium WebDriver scripts in JavaScript; a Postman collection of 15 requests run with Newman; two JMeter load configurations of `GET /api/products`; and collaboration through GitHub feature branches and pull requests.

All 12 black box test cases passed on two runs,all 6 Selenium test cases and all 39 Postman assertions passed,and the API handled 20 concurrent users with a 0% error rate.No defects were found during execution.

---

## 1.Testing Techniques Applied

| Technique | Feature Targeted | Test Cases | Detailed in |
|-----------|-----------------|------------|-------------|
| Equivalence Partitioning | Registration password | TC-EP-001, TC-EP-002 | `testing/task-1-blackbox/` |
| Boundary Value Analysis | Cart quantity vs. stock | TC-BVA-001, TC-BVA-002 | `testing/task-1-blackbox/` |
| Decision Table | `validate_order` logic | TC-DT-001, TC-DT-002 | `testing/task-1-blackbox/` (8 row truth table) |
| State Transition | Order status lifecycle | TC-ST-001, TC-ST-002 | `testing/task-1-blackbox/` (Mermaid diagram) |
| Scenario Based | End to end checkout + coupon | TC-SB-001, TC-SB-002 | `testing/task-1-blackbox/` |
| Error Guessing | Likely weak spots | TC-EG-001, TC-EG-002 | `testing/task-1-blackbox/` |
| White Box | `validate_order` function | V(G) = 11; 11 independent paths; TC-WB-001 to TC-WB-011 | `testing/task-2-whitebox/white-box-analysis.md` |

All test cases are fully documented in the referenced folders.

---

## 2.Test Execution Results

Executed via `testing/task-3-execution/runner.py` against the locally running application.

| Metric | Value |
|--------|-------|
| Total cases run | 12 |
| Passed | 12 |
| Failed | 0 |
| Pass rate | 100% |

Full per case results,environment details,and any screenshots are in `testing/task-3-execution/execution-report.md`.

## 3.Defects

No defects were found during execution.All executed test cases produced the expected results.

---

## 4.Selenium Automation (JavaScript)

Three Selenium WebDriver scripts automate representative test cases from Task 1:

| Script | Coverage | Result |
|--------|----------|--------|
| `test-login.js` | Positive admin login + 2 negative cases | 3 of 3 PASS on both runs |
| `test-cart.js` | Add to cart at valid quantity + exceed stock negative | 2 of 2 PASS on both runs |
| `test-checkout.js` | End to end checkout with coupon `WELCOME10` | 1 of 1 PASS on both runs |

Scripts,run logs,and screenshots are under `testing/task-4-selenium/`.Run via `npm run test:all`.

---

## 5.Postman API Testing

A Postman collection of 15 requests covers all 5 REST endpoints (`/api/products`: GET all,GET one,POST,PUT,DELETE) with positive and negative paths.

| Metric | Value |
|--------|-------|
| Total requests | 15 |
| HTTP methods covered | GET, POST, PUT, DELETE |
| Negative cases | 3 (401 anonymous, 400 invalid body, 404 missing) |
| Total assertions | 39 |
| Pass rate | 100% |

Session based admin auth via `POST /login` with cookie reuse; `/api/*` write endpoints are CSRF exempt.Collection,environment,and run report are in `testing/task-5-postman/`.

---

## 6.JMeter Performance Testing

Load tested `GET /api/products` with two configurations,identical ramp up (5 s) and loop count (100 per thread).

| Metric | 5 Users | 20 Users |
|--------|---------|----------|
| Total requests | 500 | 2,000 |
| Error rate | 0.00% | 0.00% |
| Average response time (ms) | 7.78 | 30.76 |
| 95th percentile (ms) | 12 | 58 |
| Throughput (req/sec) | 110.28 | 262.64 |

**Observation:** going from 5 to 20 users raised throughput about 2.4 times while the average response time rose about 4 times,because requests shared the server.Flask's development server is multi threaded,but Python's GIL,a new MySQL connection on every request and JMeter sharing the same machine all add time per request.Full HTML dashboards and `.jmx` files in `testing/task-6-jmeter/`.

---

## 7.Overall Assessment

Functionally the application is sound for the features tested: every executed check passed (12 of 12 test cases,6 of 6 Selenium cases,39 of 39 Postman assertions) and no defects were found.It also proved easy to test: stable element IDs kept the Selenium scripts reliable,the named `validate_order` function suited white box analysis,the REST API returned the correct status code in every case,and load behaviour was acceptable with 99% of requests under 72 ms at 20 users.

Risks remain.Results come from Flask's development server,which is not production grade; load was not tested beyond 20 users; payment is Cash on Delivery only; and two design time risks were not executed: passwords longer than 72 bytes,and the admin form's ability to move an order to any status.

---

## 8.GitHub Collaboration

Repository: https://github.com/Ahmad24P3011/Daraz_Clone. Eight feature branches were used (Task 3 needed two); each was reviewed and merged into `main` by Ahmad Kazmi through a pull request,and this report was committed directly to `main`.

| Member | Tasks Owned | Marks |
|--------|-------------|-------|
| Ahmad (Person A) | Task 1, Black box | 35 |
| Ahmad Kazmi (Person B) | Task 2, Task 4, Task 7, Task 8 | 10 + 15 + 5 + 5 = 35 |
| Muhammad Abdullah (Person C) | Task 3, Task 5, Task 6 | 10 + 10 + 10 = 30 |

---

## 9.Conclusion

The group designed,executed and automated tests for Daraz Clone across black box,white box,UI,API and performance testing.Every executed test passed and no defects were found,so we have good confidence in the quality of the tested features,while recognising that the open risks above and a production grade load test would be the next steps.

## References in Repository

| Folder | Contents |
|--------|----------|
| `testing/task-1-blackbox/` | 12 test cases, 6 technique sections, decision table, state transition diagram |
| `testing/task-2-whitebox/` | `validate_order` source, CFG, cyclomatic complexity, independent paths, test cases |
| `testing/task-3-execution/` | Execution runner + per case results + defect reports |
| `testing/task-4-selenium/` | Three JavaScript Selenium scripts, run logs, screenshots |
| `testing/task-5-postman/` | Postman collection, environment, Newman HTML report |
| `testing/task-6-jmeter/` | `.jmx` plans, `.jtl` raw results, HTML dashboards, comparison |
