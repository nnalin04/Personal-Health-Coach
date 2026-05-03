# ROADMAP.md — Aarogya AI Build Sequence

> Read this alongside CLAUDE.md. Use it to orient Claude Code sessions.
> Update the checkboxes as you complete tasks.

---

## How to Use This File

At the start of every Claude Code session, reference the current task:
```
"I'm working on Sprint 3, Task 2 in ROADMAP.md — food search with fuzzy matching.
Read CLAUDE.md for project context, then help me implement this."
```

---

## Phase 1 — India MVP (Sprints 1–8, ~16 weeks)

Goal: Fitness enthusiast in India can log food, track weight, count steps, and see daily nutrition.
Everything is hardcoded for India. Global architecture decisions are made but not yet active.

### Sprint 1 — Infrastructure (Week 1–2)
- [ ] **1.1** Expo app created with TypeScript template + expo-router configured
- [ ] **1.2** NativeWind v4 installed and configured (tailwind.config.js, babel.config.js)
- [ ] **1.3** Supabase project created (production + separate dev project)
- [ ] **1.4** All DB migrations applied: 00001_extensions through 00007_recipes
      Critical: add `country_code TEXT DEFAULT 'IN'` to `foods` and `recipes` even now
      Critical: add `timezone TEXT DEFAULT 'Asia/Kolkata'` to `profiles` now
- [ ] **1.5** i18n setup: expo-localization + i18n-js, `en.json` with placeholder keys, `useTranslation()` hook
      **DO NOT SKIP THIS** — retrofitting i18n later = full sprint of pain
- [ ] **1.6** Supabase generated types: `supabase gen types typescript --local > types/supabase.ts`
- [ ] **1.7** GitHub Actions: `supabase-deploy.yml` deploys Edge Functions on push to main
- [ ] **1.8** Sentry + PostHog initialized in `App.tsx` (error tracking from day 1)
- [ ] **1.9** _shared/ Edge Function utilities: `auth.ts` (JWT verify), `ai-router.ts` (withFallback + circuit breaker), `constants.ts` (emergency keywords in all supported languages)

**Verify:** `supabase start` → `npx expo start` → blank app loads on physical device

---

### Sprint 2 — Authentication (Week 3–4)
- [ ] **2.1** Supabase Auth configured: Phone provider (Twilio OTP) + Google OAuth
- [ ] **2.2** Auth screens: `(auth)/login.tsx` (phone input), `(auth)/verify-otp.tsx` (OTP input)
- [ ] **2.3** Google Sign-In via `expo-auth-session` → `supabase.auth.signInWithIdToken()`
- [ ] **2.4** Root `_layout.tsx`: `onAuthStateChange` listener → redirect to `(auth)` or `(tabs)/`
- [ ] **2.5** `useAuth` hook: session, signIn, signOut, isLoading
- [ ] **2.6** Profile auto-creation trigger fires on `auth.users` INSERT (migration already done)
- [ ] **2.7** Rate limiting: 3 failed OTPs → 5 min lockout (Supabase Auth rate limits in Dashboard)

**Verify:** OTP login works end-to-end on physical iOS + Android device

---

### Sprint 3 — Onboarding (Week 5–6)
- [ ] **3.1** `onboardingStore.ts` (Zustand): holds all 12 screens' data, persisted to MMKV
- [ ] **3.2** Onboarding `_layout.tsx`: progress bar component, back navigation
- [ ] **3.3** Screens 1–6: language, goal, name/age, height/weight, activity level, dietary pref
      All strings via `t()` — even though only English exists now
- [ ] **3.4** Screen 7: India state map (SVG with react-native-svg, tappable state paths)
      Column: `region_codes TEXT[]` — multi-select, store as `['MH', 'TG']`
- [ ] **3.5** Screens 8–12: conditions, allergies, target weight, permissions, welcome
- [ ] **3.6** `/calculate-targets` Edge Function: Mifflin-St Jeor BMR × activity multiplier ± goal
      Write unit tests for this — calorie targets must be correct
- [ ] **3.7** `onboarding_done = true` → redirect to `(tabs)/` → never show onboarding again

**Verify:** Full onboarding saves to `profiles` table correctly, calorie target computed

---

### Sprint 4 — Food Database + Manual Search (Week 7–8)
- [ ] **4.1** INDB import script (Python): parse CSV → insert into `foods` table with `country_code='IN'`
- [ ] **4.2** IFCT 2017 supplement: 542 foods with 151 nutrients — merge with INDB
- [ ] **4.3** Postgres functions:
      `fuzzy_food_search(query TEXT, threshold FLOAT, country_code TEXT, limit INT)`
      Uses: `similarity(name_en, query) > threshold OR name_embedding <=> embedding < 0.5`
- [ ] **4.4** Food search screen: debounced 300ms → React Query → results list
- [ ] **4.5** Food detail: all serving sizes in Indian units (katori, roti, glass, piece, cup, tbsp, custom)
- [ ] **4.6** Portion picker: visual selector + gram input
- [ ] **4.7** Meal log insert: `supabase.from('meal_logs').insert({...})` with `log_date: getISTDate()`
      ⚠️ `getISTDate()` from `_shared/constants.ts` — NOT `new Date().toISOString().split('T')[0]`
- [ ] **4.8** Barcode scan: `expo-barcode-scanner` → lookup `foods.barcode` column
- [ ] **4.9** Recent foods: last 10 `meal_logs` by user → shown before user types
- [ ] **4.10** Favorites: `user_favorite_foods` table, star toggle in UI

**Verify:** Search finds 'daal' → returns 'dal', 'dhal', 'dal makhani'. Log dal → appears in DB.

---

### Sprint 5 — Daily Dashboard (Week 9–10)
- [ ] **5.1** `daily_nutrition` view working: `SELECT` returns today's aggregated macros
- [ ] **5.2** Calorie ring component: Reanimated 3 animated `VictoryPie`-based ring
      Fills from 0 → current% on mount. Color: green < 80% target, orange 80–100%, red > 100%
- [ ] **5.3** Macro progress bars (Protein, Carbs, Fat): `consumed / target`
- [ ] **5.4** Meal timeline: grouped by `meal_type`, thumbnails for photo logs
- [ ] **5.5** Water tracker: tap glass icons, each = 250ml, stored as `meal_type = 'water'`
- [ ] **5.6** Supabase Realtime subscription: new `meal_logs` INSERT → invalidate React Query cache
      Do NOT use polling — Realtime only
- [ ] **5.7** Streak component: reads `profiles.current_streak`, fire emoji + count
- [ ] **5.8** Streak logic: Edge Function `update-streak` — called on meal log INSERT
      Checks `last_logged_date` vs today (IST). If new day: increment `current_streak`, update `last_logged_date`
- [ ] **5.9** `todays_insights` placeholder: static card for now, AI fills this in Sprint 12
- [ ] **5.10** Dashboard load time < 1.5s: cache `daily_nutrition` in React Query (staleTime: 30s)

**Verify:** Log a meal → ring animates up → streak increments. Dashboard loads < 1.5s cold.

---

### Sprint 6 — Weight + Steps + Workouts (Week 11–12)
- [ ] **6.1** Weight logging: scroll-wheel picker → `health_metrics` INSERT (`metric_type: 'weight'`)
- [ ] **6.2** Weight chart: Victory Native, 7-day moving average (Postgres window function)
      `AVG(value) OVER (ORDER BY recorded_at ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`
- [ ] **6.3** BMI badge: Indian population cutoffs (overweight ≥ 23.0, obese ≥ 27.5)
- [ ] **6.4** Step counting hook `useWearable.ts`:
      iOS: `expo-health` → `readSamples('StepCount', startDate, endDate)`
      Android: `react-native-health-connect` → `readRecords('Steps', timeRangeFilter)`
      Unified interface — caller doesn't need to know platform
- [ ] **6.5** Background step sync: `expo-background-fetch` every 30 min → upsert `health_metrics`
- [ ] **6.6** Workout logging: type picker → exercise library search → sets/reps/duration entry
- [ ] **6.7** Exercises seed: 300 exercises with MET values, 50+ Indian-specific (yoga, Surya Namaskar, Dand-Baithak)
- [ ] **6.8** Calorie burn: `MET × weight_kg × duration_hours` (computed client-side, stored server-side)
- [ ] **6.9** Progress tab: weight chart + step ring + workout history list

**Verify:** Log weight → chart updates with moving average. Steps sync from Apple Health or Health Connect.

---

### Sprint 7 — Beta Preparation (Week 13–14)
- [ ] **7.1** TestFlight (iOS): EAS build `eas build --platform ios --profile preview`
- [ ] **7.2** Google Play Internal Track: `eas build --platform android --profile preview`
- [ ] **7.3** Crash-free rate baseline: Sentry dashboard, target > 99%
- [ ] **7.4** Performance: cold start < 2s on Redmi Note 10 (test on actual device, not simulator)
- [ ] **7.5** Offline behavior: airplane mode → food search returns cached results → logs queue → sync on reconnect
- [ ] **7.6** Recruit 50–100 beta users (friends, fitness groups, Reddit r/FitnessIndia)
- [ ] **7.7** Feedback collection: one-tap in-app feedback button → PostHog survey

**Verify:** App doesn't crash for 1 hour of normal use. Metrics in Sentry + PostHog flowing.

---

### Sprint 8 — Subscriptions (Week 15–16)
- [ ] **8.1** RevenueCat: configure products in App Store Connect + Google Play Console
      Products: com.aarogyaai.lite.monthly, .pro.monthly, .premium.monthly, and annual variants
- [ ] **8.2** RevenueCat entitlements: `lite`, `pro`, `premium`
- [ ] **8.3** `useSubscription.ts` hook: `Purchases.getCustomerInfo()` → current entitlements
- [ ] **8.4** Paywall component: plan cards, annual default-selected, purchase flow
- [ ] **8.5** Feature gates: wrap premium features with `useSubscription().hasEntitlement('pro')`
- [ ] **8.6** `/revenuecat-webhook` Edge Function: verify signature → update `profiles.plan_type`
- [ ] **8.7** Razorpay web billing: for India UPI users who prefer web checkout
      Separate Next.js page → Razorpay Subscription → webhook → same Edge Function
- [ ] **8.8** Grace period: 3-day access on payment failure, daily notification
- [ ] **8.9** Restore purchases: one-tap in Profile → Settings

**Verify:** Purchase Pro plan → entitlement active immediately → premium features unlocked.

---

## Phase 2 — AI Features + V1 Launch (Sprints 9–18, ~20 weeks)

Goal: Photo logging, voice logging, medical reports, AI insights, AI chat, regional recipes.
Launch on App Store and Play Store at end of this phase.

### Sprint 9–10 — Food Photo Recognition (Week 17–20)
- [ ] **9.1** Supabase Storage: `food-photos` bucket (private, user-RLS policy)
- [ ] **9.2** Camera flow: `expo-camera` → capture → upload to Storage → get URL
- [ ] **9.3** `/recognize-food` Edge Function with full fallback chain:
      Logmeal → Calorie Mama → GPT-4o Vision → Claude Sonnet (last resort)
      Each step logged to `ai_call_logs` table for debugging and cost tracking
- [ ] **9.4** Perceptual hash cache: pHash of image → Redis cache (24h TTL)
      If similar image seen before: return cached result, no API call
- [ ] **9.5** Results screen: dish card, confidence indicator, portion picker
- [ ] **9.6** `is_estimated` flag: orange badge when nutrition is AI-estimated, green when from verified DB
- [ ] **9.7** User correction flow: "Wrong food?" → correct it → write to `user_feedback` table
- [ ] **9.8** Multi-item detection: Logmeal segmentation endpoint for thali plates

---

### Sprint 11 — Voice Logging (Week 21–22)
- [ ] **11.1** `expo-av` audio recording: hold-to-record UI
- [ ] **11.2** Audio upload to Supabase Storage temp path
- [ ] **11.3** `/voice-log` Edge Function:
      Sarvam Saarika v3 (STT) → Sarvam-30B (food entity NER) → DB lookup
- [ ] **11.4** Language auto-detection: Sarvam returns `language_detected` → store on log
- [ ] **11.5** Food item chips: user sees extracted items, can edit before logging
- [ ] **11.6** Hindi quantity normalization: 'ek katori' → 150g, 'do roti' → 60g (use `indianPortions.ts`)

---

### Sprint 12 — AI Daily Insights (Week 23–24)
- [ ] **12.1** `/generate-insights` Edge Function: cron `30 14 * * *` (8 PM IST)
- [ ] **12.2** Prompt template in DB table (admin-editable without redeployment):
      `ai_prompts` table: `{prompt_key, template, model, version, active}`
- [ ] **12.3** Batch processing: max 5,000 users per cron run, 100ms delay between calls
- [ ] **12.4** Store in `profiles.todays_insights` (JSONB array of insight cards)
- [ ] **12.5** Dashboard swipeable insight cards (Reanimated gesture handler)
- [ ] **12.6** Insight feedback: thumbs up/down → `insight_feedback` table

---

### Sprint 13–14 — Medical Reports (Week 25–28)
- [ ] **13.1** `reports` Supabase Storage bucket: private, strict RLS
- [ ] **13.2** Report upload UI: file picker (PDF) + camera (photo of report)
- [ ] **13.3** Supabase Webhook: `medical_reports` INSERT → triggers `/process-report` Edge Function
- [ ] **13.4** `/process-report` Edge Function:
      Sarvam Vision (OCR) → Claude Sonnet (value extraction + normalization) → store `report_values`
- [ ] **13.5** Retry mechanism: `processing_started_at` column → cron checks stuck reports → retry 3x → mark failed
- [ ] **13.6** Lab template registry: Thyrocare, Dr Lal PathLabs, SRL, Metropolis format hints in system prompt
- [ ] **13.7** Health Vault screen: list of reports, tap to see extracted values table + Claude summary
- [ ] **13.8** Condition flagging: if report shows HbA1c > 6.5 → auto-add 'diabetes' to `profiles.conditions`
      Show notification: "We noticed your HbA1c suggests diabetes. Update your health profile?"

---

### Sprint 15–16 — Regional Recipes (Week 29–32)
- [ ] **15.1** Recipe seed: 2,000 recipes across 28 Indian states (use Claude Opus for generation, verify manually)
      Each recipe: `country_code='IN'`, `region_codes=['BR']`, `condition_safe_for=['diabetes']`
- [ ] **15.2** Embeddings: generate and store `recipes.embedding` for all seeded recipes
- [ ] **15.3** Recipe discovery tab: filter by region, meal type, diet, condition-safe, cook time
- [ ] **15.4** `/recipe-recommend` Edge Function: Claude Sonnet with nutritional gaps + user profile
- [ ] **15.5** Recipe detail: ingredients with Indian measures, steps, full nutrition, swap ingredient feature
- [ ] **15.6** Log recipe as meal: creates `meal_logs` entry for each ingredient × portion

---

### Sprint 17 — AI Chat (Week 33–34)
- [ ] **17.1** `chat_messages` table: `{user_id, role, content, language, created_at}`
- [ ] **17.2** `/ai-chat` Edge Function with language routing:
      Indian languages → Sarvam-105B
      English → Claude Haiku 4.5 (streaming)
      Emergency keywords checked before any LLM call (see `_shared/constants.ts`)
- [ ] **17.3** RAG setup: ICMR-NIN guidelines chunked → embeddings → pgvector HNSW index
      Retrieve top-3 chunks per query → inject into system prompt
- [ ] **17.4** Streaming UI: word-by-word response via Supabase Realtime channel
- [ ] **17.5** Rate limiting: Redis counter `chat:${userId}:daily` → 20/day free, unlimited premium
- [ ] **17.6** Chat history: last 8 messages always included in context

---

### Sprint 18 — App Store Launch (Week 35–36)
- [ ] **18.1** Privacy policy + Terms of service published on your domain
- [ ] **18.2** Grievance officer contact in app (DPDP compliance)
- [ ] **18.3** EAS Build production: `eas build --platform all --profile production`
- [ ] **18.4** App Store Connect submission: health disclaimer in description, privacy policy URL
- [ ] **18.5** Google Play: Internal → Closed → Production progressive rollout (10% → 50% → 100%)
- [ ] **18.6** Sarvam Startup Program: apply at sarvam.ai/startup before launch
- [ ] **18.7** PostHog events verified for: install, onboarding_complete, first_meal_log,
      first_photo_log, subscription_started, ai_chat_used
- [ ] **18.8** Test on: iPhone SE (smallest screen), Redmi Note 10 (budget Android), Samsung Galaxy S24

**🎉 Phase 2 complete: Public launch**

---

## Phase 3 — Global Expansion (Sprints 19–30, ~24 weeks)

Goal: Expand to US, UK, UAE, Southeast Asia. Each adds a new food database, health guidelines,
payment method, and language support. The architecture decisions made in Phase 1 make this possible.

### Sprint 19–20 — Global Infrastructure (Week 37–40)
- [ ] **19.1** `nutrition_standards` table populated with USDA RDA (US), EFSA (EU), NHS (UK)
      The DB schema already supports this — now populate the data
- [ ] **19.2** `foods` table populated with USDA FoodData Central (US foods, 300K+ items)
      `country_code='US'`, `health_authority='USDA'`
- [ ] **19.3** Food search updated: `fuzzy_food_search()` now filters by `country_code`
      Mobile sends `user.country_code` with every search query
- [ ] **19.4** Stripe integration: `/stripe-webhook` Edge Function (same pattern as RevenueCat)
      `getPaymentProvider(countryCode)` routes India → Razorpay, all others → Stripe/RevenueCat
- [ ] **19.5** Geolocation-based onboarding: auto-detect country from IP → pre-fill country
- [ ] **19.6** Consent flows: country-aware consent collection (GDPR for EU, CCPA for US, DPDP for India)
      `consent_log` table records which regulation, version, and timestamp
- [ ] **19.7** Supabase multi-region: evaluate enabling read replicas for US and EU (latency)

---

### Sprint 21–22 — US Market (Week 41–44)
- [ ] **21.1** US food database: USDA FoodData Central full import (API available at api.nal.usda.gov)
- [ ] **21.2** US portion sizes: oz, fl oz, cup (US), tablespoon, teaspoon — add to `food_servings`
- [ ] **21.3** US health guidelines: USDA Dietary Guidelines 2020–2025 in RAG knowledge base
- [ ] **21.4** Calorie display: option for kcal or kJ (UK/AU preference)
- [ ] **21.5** US-specific features: MyPlate alignment, US nutrition label format
- [ ] **21.6** AI chat for US: Claude Haiku (English) already works — ensure USDA RDA used for US users

---

### Sprint 23–24 — UAE / Middle East (Week 45–48)
- [ ] **23.1** Halal food certification: `is_halal BOOLEAN` on `foods` table
      Filter option in food search for halal users
- [ ] **23.2** Arabic language support: RTL layout (React Native supports RTL with I18nManager)
      `ar.json` translations + RTL layout testing
- [ ] **23.3** Arabic STT/TTS: OpenAI Whisper (Arabic) for STT, Azure Cognitive Services for Arabic TTS
      Update `STT_PROVIDER_MAP` and `TTS_PROVIDER_MAP` in `ai-router.ts`
- [ ] **23.4** Ramadan mode: fasting schedule integration — log Suhoor (pre-dawn) + Iftar (sunset)
      `meal_type` options extended: add 'suhoor', 'iftar'
- [ ] **23.5** Middle East food database: Arabic dishes with Gulf/Levant/Egyptian regional variants
- [ ] **23.6** UAE payment: Apple Pay + Google Pay via Stripe (already set up)

---

### Sprint 25–26 — Southeast Asia (Week 49–52)
- [ ] **25.1** SEA food databases: Indonesian (TKPI), Thai (INMU), Vietnamese, Filipino (FNRI)
- [ ] **25.2** Languages: Bahasa Indonesia, Thai, Vietnamese, Tagalog
      All via Whisper (STT) + Google Translate API (until a better SEA-native model emerges)
- [ ] **25.3** Buddhist dietary preferences: add 'buddhist_vegetarian' to diet preference options
- [ ] **25.4** SEA payment: GrabPay, GoPay, DANA integration via Stripe or regional gateways

---

### Sprint 27–28 — AI Model Improvement Loop (Week 53–56)
- [ ] **27.1** `user_feedback` table has accumulated corrections — use to audit food recognition accuracy
- [ ] **27.2** If Indian food recognition accuracy (from feedback) < 85% top-5:
      Begin fine-tuning pipeline: Khana dataset + NutriSense dataset + user corrections
      Train EfficientNetV2 on RunPod (GPU rental, ~$0.40/hr) → deploy to Railway as `/food-classify`
      Replace Logmeal with custom model when custom model > Logmeal accuracy
- [ ] **27.3** Global food model: similar pipeline for US/UAE/SEA foods using their regional datasets
- [ ] **27.4** Recipe model: fine-tune embeddings on user recipe interaction data (logs, favorites, skips)

---

### Sprint 29–30 — Feature Parity + Corporate Wellness (Week 57–60)
- [ ] **29.1** Corporate wellness B2B: employer dashboard (Next.js admin), bulk user invite
- [ ] **29.2** Family accounts: one premium plan for up to 5 family members (shared billing, separate profiles)
- [ ] **29.3** Export to health records: FHIR R4 export (for users who want to share with doctors)
- [ ] **29.4** Wearable expansion: Garmin Connect API, Fitbit API, Whoop API
- [ ] **29.5** Camera-based rep counting: MediaPipe Pose for gym exercises (feature flag: experimental)

---

## Global Expansion — AI Provider Map by Region

As you expand, add to `STT_PROVIDER_MAP` and `CHAT_PROVIDER_MAP` in `ai-router.ts`:

```typescript
// Indian languages: Sarvam (best-in-class, native)
// Global languages: OpenAI Whisper (STT), GPT-4o mini (chat)
// Arabic: Whisper + Azure TTS
// East Asian: Whisper works well; consider Baidu for Chinese users
// Emerging: Watch for regional-native models as Sarvam-equivalents emerge in other regions

// The architecture is ready — just extend the maps, no structural changes needed
```

---

## Decision Log — Record Your Reasoning Here

> Every significant architectural decision should be logged here with date and reason.
> This helps Claude Code understand why things are the way they are.

| Date | Decision | Reason |
|------|----------|--------|
| Apr 2026 | Multi-AI routing (not single model) | Benchmark data shows task-specific models outperform general models significantly (Gemini 109% MAPE for calories, Sarvam best for Indian languages) |
| Apr 2026 | Supabase over Spring Boot | Solo developer — managed infra reduces operational overhead; RLS handles auth at DB layer |
| Apr 2026 | `country_code` on foods table from MVP | Global expansion goal — adding this later requires full migration |
| Apr 2026 | `timezone` on profiles from MVP | Streak system must use local date, not UTC |
| Apr 2026 | i18n setup in Sprint 1 | Retrofitting i18n after 50 screens is a full sprint — must be structural from the start |
| Apr 2026 | Perceptual hash cache for food photos | Same photo re-analyzed repeatedly = wasted API cost. pHash + Redis 24h TTL prevents this. |
| Apr 2026 | user_feedback table from Sprint 10 | User corrections are training data for the future custom Indian food model |
| | | |
| | | |

---

## Known Technical Debt — Track It Here

> Don't ignore these. Schedule them before they become production incidents.

| Item | Severity | Added | Sprint to Fix |
|------|----------|-------|---------------|
| Stripe not integrated — global web payments blocked | High | Apr 2026 | Sprint 19 |
| No retry mechanism for stuck medical report processing | Medium | Apr 2026 | Sprint 13 |
| No pHash cache for food photo recognition | Medium | Apr 2026 | Sprint 9 |
| Emergency keywords list only in English | Medium | Apr 2026 | Sprint 11 |
| Sarvam Vision API pricing needs verification | Low | Apr 2026 | Before Sprint 13 |
| | | | |
