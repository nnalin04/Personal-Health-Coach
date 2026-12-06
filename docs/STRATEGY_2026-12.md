# Health Coach: stack review, market update and roadmap (2026-12-06)

Launch plan:
- **Phase 1:** a wellness and fitness app on the Play Store.
- **Phase 2:** medical features, once a company exists.

The medical pipeline (lab OCR, lab values, medical RAG) as it stood before this cleanup is kept in git tag `pre-phase1-cleanup`.

## 1. Stack: what fits, what goes

| Layer | Verdict | Why |
|---|---|---|
| Mobile: Expo / React Native | **Keep**, upgrade SDK 55 → 58 | Expo SDK 58 (2026-10-15) has a stable Expo Router and native tabs. Most Indian users are on Android, and RN covers that plus iOS later. |
| Mobile local DB: WatermelonDB | **Removed** | Never called (the sync service was orphaned), and the project looks stalled. If offline storage is needed later, use expo-sqlite. |
| Mobile data: axios + Zustand | Keep. Add TanStack Query when screens multiply | YAGNI today. |
| Backend: Spring Boot **and** FastAPI | **Merge into one FastAPI service before the wearables work** *(your decision)* | Two runtimes on a 1 GB box. Java takes about 4.5 minutes to start. The AI SDKs are Python-first. About 140 Java files, but most is CRUD. Auth (JWT, refresh rotation, Google) has to be ported carefully with its tests. Estimate: 1–2 weeks. |
| RabbitMQ + WebSocket/STOMP | **Removed**, replaced by an HTTP call and polling | One user per request, single VM. The broker added 2 security holes (a cross-user WebSocket topic, and forged SENDs) and about 200 MB of RAM. |
| Redis | **Removed** | Nothing used it. |
| Postgres 16 | Keep | The pgvector extension is installed but unused in phase 1. The image stays because migration V5 enabled it. |
| LangChain, PaddleOCR, Anthropic SDK, GCS, Sentry/PostHog | **Removed** | Unused, inert (keys never passed), or medical-only (phase 2). The AI image shrinks from about 1.4 GB to about 300 MB. |
| LLM | Gemini **paid tier** + Groq fallback | **DPDP risk:** the Gemini free tier uses prompts to improve Google products, and these prompts contain health data. Use Flash-Lite for chat and Flash for photos. Migrate the deprecated `google-generativeai` → `google-genai`. |

## 2. Market, 2024 → late 2026

**Now table stakes:**
- Chat over your own data.
- Proactive daily insights.
- Photo and voice meal logging.
- Plans that adapt to recovery and readiness.

These come from Google Health Coach (Gemini; launched in India in May 2026 at ₹499/mo), Oura Advisor, Whoop Coach, the Samsung Health AI Energy Score, HealthifyMe Ria (voice), and ChatGPT Health.

**Where we can win (India-first):**
- **Budget bands:** Noise, boAt and Amazfit, via Health Connect.
- **Indian food:** veg / Jain / regional thalis, plus fasting periods (Navratri, Ramadan, Ekadashi).
- **Languages:** Hindi and Hinglish.
- **Home workouts:** no equipment, plus yoga.
- **Weather-aware advice:** heat and AQI (air quality index) for outdoor exercise.
- **Price:** well below ₹499/mo.

## 3. Security (done in this pass)

Fixed:
- Rate-limit bypass by sending a fake `X-Forwarded-For` header.
- Refresh-token reuse revocation that got rolled back.
- Google login accepted without a verified email.
- Cross-user WebSocket topic and forged SENDs (removed together with WebSocket).
- The `/api/food/analyze-nutrients` open proxy (removed).
- Actuator details shown to unauthenticated callers.
- LLM-written profile updates saved without validation.
- Android `allowBackup` (health data went into device backups).
- Unneeded Android permissions.
- Logout that didn't revoke the refresh token.
- Dev ports open on 0.0.0.0 with a default JWT secret.
- `python-multipart` CVE.
- A broken backend build (the PostHog artifact doesn't exist).

**Still open:**

| Item | Severity | Why it matters |
|---|---|---|
| Enforce DPDP consent before any AI call | High | Consent is recorded but never checked. |
| A fresh database can't migrate | High | V5 references `step_logs` (V1 creates `steps`). V6 reads medical columns that don't exist. V7 `CREATE INDEX CONCURRENTLY` hangs inside Flyway. Prod works only because its DB predates these. Blocks any new environment. |
| AI engine rate limit is effectively global | Medium | It's 15/min per caller IP, and every call comes from the orchestrator. Per-client limiting is already done in Spring. |
| `.env` has an invalid `GEMINI_API_KEY` | — | No end-to-end chat COMPLETED path has been seen yet. |
| Delete uploaded files on account deletion | Medium | Only DB rows are removed today. |
| Spring Boot 3.3 → 3.5 | Medium | The 3.3 line is out of OSS support. |
| `npm audit fix` | Medium | axios is the issue that ships at runtime. |
| Pin GitHub Actions to commit SHAs | Low | — |
| nginx `client_max_body_size` + `limit_req` | Low | — |

## 4. Wearables: recommendation is **not Spike**

- **Spike API:** from $450/mo, no free tier. Bought by Raintree in July 2026; future unclear. Doesn't list Noise or boAt.
- **Plan:** read the phone's own health store directly. It's free, the data stays on our servers, and every band that syncs to the phone shows up.
  1. **Android first:** `react-native-health-connect` v4 (has an Expo plugin; needs a dev build). Phase 1 data types:
     - steps
     - exercise sessions
     - heart rate and resting heart rate
     - sleep
     - active calories
     - weight
     
     No medical-record types.
  2. Phone → `POST /api/v1/wearables/sync` with daily aggregates and sessions since the last sync (idempotent upsert keyed by source record ID) → Postgres → coach prompts.
  3. **iOS later:** `@kingstinct/react-native-healthkit`.
  4. Server-side Garmin / Oura / Whoop: self-hosted **Open Wearables** (MIT), only if users ask.
- **Verify on real devices before you promise it:** do NoiseFit and boAt Crest write to Health Connect? No aggregator lists them.

## 5. The coach (phase 1, wellness-safe)

- **Inputs:**
  - age, sex, height and weight;
  - goal and activity level;
  - injuries and conditions, **as safety flags only**. They exclude risky moves and show "check with your doctor"; they never produce condition-specific plans. *(Decided 2026-12-06.)*
  - wearable data.
- **Outputs:**
  - a weekly plan (home, gym or yoga) adapted to sleep, resting HR trend and recent load;
  - a daily nudge;
  - general nutrition tips based on the ICMR-NIN 2024 guidelines. No diet-for-disease.
  - Note: IFCT 2017 community datasets are AGPL. Build our own table from the NIN publication.
- **Copy rules:**
  - Never mention diseases in the store listing or AI output.
  - Show "Wellness guidance only — not a medical device" in the app and the listing.

## 6. Phase 1 Play launch checklist

1. Health apps declaration → **Health & fitness** only (activity, sleep, nutrition/weight). Not "disease management".
2. Health Connect declaration: one specific justification per data type. "Needed for app functionality" gets rejected.
3. Privacy policy as a **web page**, the same URL in Play Console, the app and Health Connect.
4. Data safety form that matches reality. LLM providers count as processors, and the form must say so.
5. Personal account: closed test with **12 testers for 14 continuous days** before production.
6. DPDP: consent screen, consent enforcement (see §3), export and delete in the UI. The Rules apply fully from about May 2027; build it now.

## 7. Phase 2 (after incorporation)

1. Company → D-U-N-S → Play **organization** account → transfer the app.
2. Determine the CDSCO medical-device-software class (guidance finalised July 2026; wellness is exempt, diagnosis is not).
3. Restore the medical pipeline from tag `pre-phase1-cleanup`. Fix its RAG first: the column is `VECTOR(1536)` but the embeddings are 768-dimensional.
4. Add condition-adapted plans, lab reports and diet-for-condition.
5. ABDM PHR integration (sandbox → certification).

## 8. Order of work

1. ✅ This cleanup.
2. Consent enforcement, Gemini paid key, `google-genai` migration.
3. Merge into one FastAPI backend *(pending your decision)*.
4. Expo SDK 58 + Health Connect ingest.
5. Coach v1: weekly plan and daily nudge.
6. Hindi.
7. Play closed test.
