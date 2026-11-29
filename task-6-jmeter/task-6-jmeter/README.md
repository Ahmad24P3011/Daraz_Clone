# Task 6 — Performance Testing with JMeter

## Overview

This folder contains a basic load test of one endpoint, **`GET /api/products`**, at two load levels. Everything is identical between the two configurations except the number of virtual users.

| File | Contents |
|------|----------|
| `products-api-5users.jmx` | JMeter test plan: 5 threads, 5 s ramp-up, 100 loops each = 500 requests |
| `products-api-20users.jmx` | JMeter test plan: 20 threads, 5 s ramp-up, 100 loops each = 2,000 requests |
| `performance-comparison.md` | The write-up: environment, results table, analysis, limitations, conclusion |
| `results/results-5users.jtl`, `results/results-20users.jtl` | Raw results, one CSV row per request |
| `results/html-5users/`, `results/html-20users/` | JMeter HTML dashboards generated from the `.jtl` files |

Each plan contains:
- an **HTTP Request Defaults** element (`http`, `localhost`, port `5000`)
- one **Thread Group**
- one **HTTP Request** sampler (`GET /api/products`)
- a **Response Assertion** (response code equals `200`)
- a **Summary Report** listener

## Prerequisites

- **Apache JMeter 5.6 or newer** (Java 8 or newer), with its `bin` folder on your PATH so `jmeter` runs from any terminal
- **Daraz Clone running** at `http://localhost:5000` (`python run.py` from the project root), with the database seeded

Only run these tests against your own local copy of the app.

## Run the 5-user test (command line, non-GUI mode)

Run from the project root:

```bash
jmeter -n \
  -t testing/task-6-jmeter/products-api-5users.jmx \
  -l testing/task-6-jmeter/results/results-5users.jtl \
  -e -o testing/task-6-jmeter/results/html-5users
```

## Run the 20-user test

```bash
jmeter -n \
  -t testing/task-6-jmeter/products-api-20users.jmx \
  -l testing/task-6-jmeter/results/results-20users.jtl \
  -e -o testing/task-6-jmeter/results/html-20users
```

Run the two tests one after the other, not at the same time, so they don't compete for the server.

## Open the HTML reports

- `testing/task-6-jmeter/results/html-5users/index.html`
- `testing/task-6-jmeter/results/html-20users/index.html`

Open either file in a browser. The **Statistics** table holds the numbers used in `performance-comparison.md`; JMeter also writes the same data to `statistics.json` in each folder.

## Re-run cleanly

JMeter won't write its HTML report into a folder that isn't empty. It also adds new rows to an existing `.jtl` instead of replacing it, which would mix two runs together. Delete the old results before running again:

```bash
rm -rf testing/task-6-jmeter/results/*.jtl testing/task-6-jmeter/results/html-5users testing/task-6-jmeter/results/html-20users
```

The same in Windows PowerShell:

```powershell
Remove-Item -Recurse -Force testing/task-6-jmeter/results/*.jtl, testing/task-6-jmeter/results/html-5users, testing/task-6-jmeter/results/html-20users
```

## Windows single-line commands

For PowerShell or cmd, where `\` line continuations don't work:

```
jmeter -n -t testing/task-6-jmeter/products-api-5users.jmx -l testing/task-6-jmeter/results/results-5users.jtl -e -o testing/task-6-jmeter/results/html-5users
```

```
jmeter -n -t testing/task-6-jmeter/products-api-20users.jmx -l testing/task-6-jmeter/results/results-20users.jtl -e -o testing/task-6-jmeter/results/html-20users
```

On Windows, `jmeter` runs `jmeter.bat` from JMeter's `bin` folder.

## Open a test plan in the JMeter GUI

1. Start the GUI by running `jmeter` with no arguments (or double-clicking `jmeter.bat` in JMeter's `bin` folder).
2. Choose **File → Open** and select `products-api-5users.jmx` or `products-api-20users.jmx`.
3. Expand the tree to see the HTTP Request Defaults, the Thread Group, the `GET /api/products` request with its assertion, and the Summary Report.
4. Use the GUI for viewing and editing. For the actual measurements, use the non-GUI commands above, because the GUI itself uses CPU and skews results.

## Hardware note

These loads are small and ran without errors on the test laptop. If your machine struggles, for example with errors or very high response times from JMeter competing with the app for CPU, you may lower the thread counts; the project specification allows this. Keep every other setting identical between the two plans so the comparison stays fair, and record the counts you used in `performance-comparison.md`.

## Recorded results (29 Nov 2026)

| | 5 users | 20 users |
|--|---------|----------|
| Requests | 500 (0 errors) | 2,000 (0 errors) |
| Average response time | 7.8 ms | 30.8 ms |
| Throughput | 110.3 req/s | 262.6 req/s |

See `performance-comparison.md` for the full table and analysis.
