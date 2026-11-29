# Task 6 — JMeter Performance Testing: `GET /api/products`

## 1. Objective

We measured how the Daraz Clone's `GET /api/products` endpoint behaves under two levels of concurrent load, **5 and 20 virtual users**, with every other setting held constant. We recorded response time, throughput and error rate at each level. This endpoint is the project's designated load-testing target:
- it's public and read-only, with no login or session
- it has no side effects on the database
- it returns the same JSON (all 12 products, about 5.3 KB) on every call
- each request runs a single SELECT

That makes it safe to call thousands of times concurrently, and its results are repeatable.

## 2. Test Environment

All values below were detected on the test machine.

| Item | Value |
|------|-------|
| Operating system | Microsoft Windows 11 Pro, version 10.0.26300, 64-bit |
| CPU | 12th Gen Intel Core i5-12450HX, 8 cores / 12 logical processors |
| RAM | 23.7 GB |
| Apache JMeter | 5.6.3 (non-GUI mode), running on Java 1.8.0_401 |
| Python | 3.14.4 |
| Flask / Werkzeug | 3.1.3 / 3.1.9: the built-in development server (`python run.py`, `debug=True`, threaded) |
| Database | MariaDB 10.4.32 (XAMPP, MySQL-compatible), `max_connections` = 151 |
| Application URL | `http://localhost:5000/api/products` |
| Run 1 (5 users) | started 29 Nov 2026, 15:38:44 PKT |
| Run 2 (20 users) | started 29 Nov 2026, 15:38:54 PKT (right after run 1) |

JMeter and the application ran on the **same machine**, so they shared its CPU and memory. Before the runs, the app was warmed up with one request, which returned 200.

## 3. Test Configuration (held constant across both runs)

| Setting | Value |
|---------|-------|
| Endpoint | `GET /api/products` (the only sampler) |
| HTTP method | GET; Follow Redirects on, KeepAlive on |
| Ramp-up period | 5 s |
| Loop count | 100 per thread |
| Scheduler | off; same user on each iteration; on sample error: continue |
| Assertion | Response Code **equals** `200` (any other code counts as an error) |
| Thread count | **5** in `products-api-5users.jmx`, **20** in `products-api-20users.jmx` (the only difference) |
| Total requests | 5 × 100 = **500**; 20 × 100 = **2,000** |

## 4. Results

The numbers come from JMeter's own HTML dashboard calculations (`results/html-<N>users/statistics.json`, row "Total"). The `.jtl` files were cross-checked: 500 and 2,000 rows, every one `200 OK`.

| Metric | 5 Users | 20 Users |
|--------|---------|----------|
| Total requests | 500 | 2,000 |
| Successful requests | 500 | 2,000 |
| Failed requests | 0 | 0 |
| Error rate (%) | 0.00 % | 0.00 % |
| Average response time (ms) | 7.78 | 30.76 |
| Median response time (ms) | 7 | 30 |
| 90th percentile (ms) | 11 | 52 |
| 95th percentile (ms) | 12 | 58 |
| 99th percentile (ms) | 17 | 72 |
| Min response time (ms) | 4 | 5 |
| Max response time (ms) | 50 | 84 |
| Throughput (requests/sec) | 110.28 | 262.64 |
| Received KB/sec | 582.51 | 1,387.32 |

**Concurrency actually reached** (from the per-sample `allThreads` column of the `.jtl` files):

| | 5 Users | 20 Users |
|--|---------|----------|
| Peak active threads | 2 | 13 |
| Mean active threads during the run | 1.1 | 8.1 |
| Wall-clock duration of the run | 4.5 s | 7.6 s |

## 5. Analysis

**What changed from 5 to 20 users.** Both runs completed every request successfully, with a 0% error rate. Going to 20 users raised **throughput about 2.4 times**, from 110 to 263 requests/s. The server also served about 1.39 MB/s instead of 0.58 MB/s. At the same time **every request got slower**:
- average response time rose about 4 times, from 7.8 to 30.8 ms
- median rose from 7 to 30 ms
- 95th percentile rose from 12 to 58 ms
- 99th percentile rose from 17 to 72 ms

This is the classic trade-off as concurrency rises: the server completes more requests per second in total, but each request waits longer because it shares the server with more requests in progress. Throughput didn't grow in proportion to the number of users (2.4 times, not 4 times), so the server was already approaching its practical limit on this machine.

**Why it happened.** Flask's development server (`app.run()` in Flask 3.1) is **multi-threaded by default**: it starts one thread per incoming request rather than handling them one by one. Requests therefore did run concurrently. Concurrency still costs time per request, for three reasons:
- Python's **Global Interpreter Lock** lets only one thread run Python code at a time. The CPU-bound parts of each request (routing, building and serialising the JSON for 12 products) are interleaved rather than truly parallel.
- Every request **opens and closes its own MySQL connection** (the app uses no connection pool), and that cost repeats on every call.
- JMeter generated the load **on the same machine**, so the load generator and the server competed for the same CPU.

**A non-trivial observation: ramp-up and concurrency.** With a 5-second ramp-up, JMeter starts a new thread every 1 s in the 5-user plan, and every 0.25 s in the 20-user plan. A single thread finishes its 100 requests in under a second at about 8 ms each. So in the 5-user run, each thread had almost finished before the next one started:
- **5-user run:** never more than 2 threads were active at once, and the average was **1.1**. It effectively measured a single user.
- **20-user run:** threads overlapped, peaking at 13 and averaging **8.1**.

The comparison is therefore really "about 1 versus about 8 concurrent users". That explains why the 5-user latencies are so close to the unloaded single-request time. In both runs the slowest request (50 ms and 84 ms) was well above the 99th percentile. In the 5-user run, the slowest was the very first request: a cold start that included opening the first connections, 43 ms latency with 32 ms connect time. To measure a sustained 5-user load, increase the loop count, for example to 1,000, or shorten the ramp-up, so the threads overlap. The plans' other settings were kept as specified so that the two runs stay comparable.

## 6. Limitations

- **Development server, not production:** the tests ran against Flask's built-in development server in debug mode, not a production WSGI server such as Gunicorn or Waitress behind a reverse proxy. The results show development-mode performance, not the endpoint's production ceiling.
- **One developer machine:** JMeter, the Flask app and MariaDB all shared one laptop, so the numbers can't be compared with a real deployment on separate hardware.
- **Small and short samples:** 500 and 2,000 requests over 4.5 s and 7.6 s are small. Short runs are sensitive to warm-up effects and background activity, and the 5-user plan barely overlapped its threads (see the analysis).
- **No database load:** the endpoint reads a small table of 12 products. A larger catalogue, or concurrent write traffic, would change the picture.

## 7. Conclusion

`GET /api/products` handled both load levels **acceptably**: 2,500 requests with **zero errors**. Even at 20 virtual users (up to 13 active at once), 99% of requests finished within 72 ms and the slowest within 84 ms, at about 263 requests per second. Response times grew about 4 times as concurrency increased, which is expected for a single-machine development server, but they stayed far below anything a user would notice. The endpoint is stable and fast enough for its purpose. A longer, sustained run against a production server would be needed to find its real capacity limit.
