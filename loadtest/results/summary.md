# Load test - 2026-12-15 18:01

## Machine

- Host: Linux 6.12.115+deb13.1-amd64 x86_64, Debian GNU/Linux 13 (trixie)
- CPU: Intel(R) Core(TM) i5-5350U CPU @ 1.80GHz, 4 threads
- RAM: 7,7Gi
- Backend: 1 uvicorn process, PostgreSQL 16 on the same machine, Locust on the same machine

## Results (90s per step, 1 to 3 s between actions per user)

| Users | Req/s | Median ms | p95 ms | p99 ms | Failures / requests |
|---|---|---|---|---|---|
| 25 | 12.4 | 23 | 61 | 1000 | 0 / 1112 |
| 50 | 24.3 | 24 | 59 | 980 | 0 / 2186 |
| 100 | 47.4 | 21 | 160 | 1100 | 0 / 4263 |
| 200 | 85.1 | 21 | 1000 | 2700 | 0 / 7640 |
| 400 | 105.7 | 470 | 3600 | 7600 | 0 / 9496 |

## Reading

- Up to 200 simultaneous users: no failure, median 21 ms, p95 at most 1 s.
- 400 users: still no failure, but the machine is saturated (about 105 req/s, median 470 ms).
  Locust runs on the same 2-core laptop, so it takes part of the CPU.
- Capacity retained for this machine: about 200 simultaneous users across the services.

## Before the fix (same machine, same scenario)

| Users | Req/s | Median ms | p95 ms | p99 ms | Failures / requests |
|---|---|---|---|---|---|
| 25 | 11.4 | 24 | 75 | 5800 | 0 / 1026 |
| 50 | 21.0 | 25 | 2100 | 10000 | 0 / 1888 |
| 100 | 33.7 | 20 | 7300 | 21000 | 0 / 3024 |
| 200 | 36.6 | 20 | 21000 | 36000 | 67 / 3284 |
| 400 | 7.9 | 31000 | 51000 | 55000 | 273 / 713 |

Password hashing (bcrypt) ran inside the event loop: every registration froze the server for
about 0.3 s, waiting requests kept their database connection, the pool (5 + 10) ran out and
requests failed after 30 s. Hashing now runs in a thread and the pool holds 20 + 20 connections
(`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`).
