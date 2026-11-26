# Safe First-Hand Data Collection Playbook (OpenCLI + Amap)

This playbook protects user accounts on Chinese consumer platforms (`xiaohongshu`, `ctrip`, `dianping`, `12306`) from anti-bot challenges, rate limits, or account suspension.

## 1. Zero-Account-Risk First (Filter Before Scraping)
Always narrow candidates to the **Top 4–6 finalists** before touching any logged-in site:
1. Run `amap_probe.py probe` and `amap_probe.py transfer` (official REST API, throttled to ~1.9 QPS).
2. Run `opencli 12306 trains` (anonymous, no login required) for any rail-accessible destinations.
3. Run `opencli ctrip hotel-suggest <keyword>` (`Browser: no`, anonymous) to obtain numeric Ctrip hotel IDs.

## 2. Hard Throttling Rules for Logged-In Sites
- **Strictly serial per domain**: Never fire concurrent requests to the same platform. (Distinct domains such as `ctrip` and `xiaohongshu` may run separately, each internally serial.)
- **Human-like pacing**:
  - `ctrip`: 5.0–6.5 seconds between pages; query at most 5–7 hotels per planning session; close the background browser session cleanly when finished.
  - `xiaohongshu`: 6.5–7.5 seconds between searches/note reads; `--limit 5` to `6`; max 4–5 searches and 6–8 detail reads per session.
  - `dianping`: 7.0 seconds between searches; `--limit 5`; rely on `dianping search` cards for ratings/review counts/avg price, and **stop immediately** if `dianping shop` shows an App QR prompt.
- **Immediate Circuit Breaker**: If ANY response contains `验证`, `安全`, `登录`, `扫描二维码下载APP`, or `ok: false`, **halt all further calls to that platform immediately**. Never loop-retry or attempt to bypass CAPTCHAs.

## 3. Capturing Real Target-Date Prices & Remaining Room Inventory
- `opencli ctrip hotel <id>` returns rating breakdown, review count, facilities, and policy, NOT date-specific prices.
- To verify target-date pricing and remaining stock, open the exact dated detail URL once via `opencli browser open "https://hotels.ctrip.com/hotels/detail/?hotelId=<id>&checkIn=YYYY-MM-DD&checkOut=YYYY-MM-DD&adult=2" --session <name> --window background`, wait 5.5 s, extract visible text + `_W_1280_` CDN image URLs, and close the session.
- **Mandatory inventory audit**: Always check whether the cheapest rate shows "仅剩 1 间" / "仅剩 2 间" or "不可取消", whether double breakfast is explicitly stated (versus "无早餐" / "1 份早餐" / unexpanded folded rates), and whether conference/activity rooms carry separate daily charges.

## 4. Clean Photo Curation Rule
- Download HD scenery/architecture photos directly from static CDN URLs (e.g., Ctrip `dimg` `_W_1280_` JPGs) via plain HTTP GET rather than taking browser screenshots.
- **Always visually inspect every candidate photo** (`read_file`) before embedding into the report. Reject any image containing random social-media blogger portraits, watermarks, low resolution (< 600 px), or misleading seasonal clutter without caption clarification.
