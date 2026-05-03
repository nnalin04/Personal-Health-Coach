# CLAUDE.md — Aarogya AI Project Context

> This file is read by Claude Code at the start of every session.
> Keep it updated as the project evolves. Last updated: April 2026.

---

## What We're Building

**Aarogya AI** is an AI-powered health and fitness app for iOS and Android (Expo managed workflow).
It targets India first — fitness enthusiasts → general public — then expands globally.
The core differentiator: hyper-local AI (Indian food recognition, regional recipes, Indian language voice,
medical report parsing calibrated to Indian lab formats) built on a multi-AI architecture where
each task routes to the model with the best benchmark performance for it, not one model for everything.

**Current phase:** [UPDATE THIS AS YOU PROGRESS]
- [ ] MVP: Auth + Onboarding + Manual food log + Dashboard
- [ ] V1: Photo/voice logging + Fitness tracking + Subscriptions
- [ ] V2: Medical reports + Regional recipes + AI chat + Global expansion

---

## Tech Stack — Non-Negotiable Decisions

```
Mobile:     Expo SDK 53, React Native, TypeScript, expo-router (file-based navigation)
Styling:    NativeWind v4 (Tailwind classes — no StyleSheet objects unless Reanimated needs it)
State:      Zustand (global) + TanStack React Query v5 (server state)
Local DB:   MMKV (key-value, replaces AsyncStorage everywhere)
Backend:    Supabase (PostgreSQL + Auth + Storage + Realtime + Edge Functions)
AI Python:  FastAPI on Railway (OCR service + Whisper transcription)
Payments:   RevenueCat (IAP) + Razorpay (India UPI web) + Stripe (global web — Phase 2)
Analytics:  PostHog (events + feature flags)
Errors:     Sentry
```

**Do not:**
- Use `AsyncStorage` anywhere — MMKV only
- Use `StyleSheet.create()` for layout — NativeWind only (exception: Reanimated animated styles)
- Import from `react-native` directly for navigation — expo-router only
- Put API keys in mobile code — Supabase Edge Functions only
- Write auth middleware in Edge Functions — Supabase RLS handles authorization at DB level
- Call Gemini for caloric estimation (peer-reviewed MAPE: 64–110% — use GPT-4o or Claude)

---

## AI Routing — Which Model for Which Task

This is the most important architectural decision in the project.
**Always check this table before writing any AI call.**

| Task | Model | Why |
|------|-------|-----|
| Food dish identification from photo | Logmeal API → Calorie Mama (fallback) | Purpose-built food recognition. Top-5: 88% in PMC study. |
| Caloric/macro estimation from photo | GPT-4o Vision | MAPE 35.8% in peer-reviewed study. Claude equivalent fallback. |
| Indian portion estimation (katori, roti) | Claude Sonnet 4.6 | Superior Indian context reasoning for portion sizes. |
| Voice STT — Indian languages | Sarvam Saarika v3 | Native Indian language ASR, handles Hinglish/code-mixing. |
| Voice STT — English | Sarvam Saarika v3 | Also supports English-IN. Fallback: OpenAI Whisper API. |
| TTS — Indian languages | Sarvam Bulbul v3 | 30+ voices, 11 Indian languages, natural Indian prosody. |
| Translation (Indian ↔ English) | Sarvam Mayura | Code-mixed aware. NOT Google Translate. |
| Chat — Hindi/Telugu/Tamil/Marathi | Sarvam-105B | Native Indian LLM. Not English-then-translated. |
| Chat — English | Claude Haiku 4.5 | Fast (<1s), cheap (₹0.002/msg). |
| Meal plan generation (calorie-precise) | GPT-4o | Highest caloric adherence in DQI-I study (<5% deviation). |
| Condition-specific recommendations | Claude Sonnet 4.6 | Best multi-constraint reasoning (diabetes + region + ICMR). |
| Daily health insights (nightly cron) | Claude Sonnet 4.6 | Best adaptive reasoning across heterogeneous health data. |
| Medical report OCR (Indian lab PDFs) | Sarvam Vision | Outperforms Google Doc AI on Indian documents (olmOCR-Bench). |
| Medical value extraction from text | Claude Sonnet 4.6 | Unit normalization, LOINC mapping, medical reasoning. |
| Recipe recommendations | Claude Sonnet 4.6 | Complex constraint: region + condition + nutritional gap. |
| Embeddings (food/recipe/RAG search) | OpenAI text-embedding-3-small | Best quality/cost. Stored in pgvector HNSW. |
| Food entity NER from Hindi text | Sarvam-30B | Native Hindi NLP for food quantity extraction. |
| **Global users — chat (non-Indian lang)** | GPT-4o mini | Broadest language support for global expansion phase. |
| **Global users — STT (non-Indian lang)** | OpenAI Whisper API | 99-language support for global phase. |

**Fallback chain for every AI call — always implement:**
```typescript
// Every AI call has a primary → fallback → last-resort chain
// Use the withFallback() utility in src/lib/ai-router.ts
// If all providers fail: show user "Try again" — never silently return wrong data
```

---

## Supabase Architecture Rules

### RLS is your security layer — respect it

Every table has RLS enabled. The anon key (used in mobile) enforces policies automatically.
The service_role key (used in Edge Functions only) bypasses RLS — never expose it to mobile.

```sql
-- Every user-owned table follows this pattern:
CREATE POLICY "Users own their data"
ON table_name FOR ALL
USING (auth.uid() = user_id)
WITH CHECK (auth.uid() = user_id);
```

### Edge Functions are your API layer

All AI calls, payment webhooks, and data processing happen in Edge Functions (Deno/TypeScript).
Mobile client calls Edge Functions via `supabase.functions.invoke()` — never calls AI APIs directly.

### Realtime for live updates

Meal log → dashboard update chain:
```typescript
// Mobile subscribes once on mount:
supabase.channel('meal_logs')
  .on('postgres_changes', { event: 'INSERT', table: 'meal_logs',
      filter: `user_id=eq.${userId}` }, handleNewLog)
  .subscribe()
// No polling. No pull-to-refresh needed for new logs.
```

---

## Project File Structure

```
aarogya-ai/
├── apps/mobile/
│   ├── app/
│   │   ├── (auth)/           # login.tsx, verify-otp.tsx
│   │   │   └── _layout.tsx   # auth-only layout (no tab bar)
│   │   ├── (tabs)/           # main app with bottom tabs
│   │   │   ├── index.tsx     # Home / Dashboard
│   │   │   ├── log.tsx       # Food & workout logging hub
│   │   │   ├── recipes.tsx   # Recipe discovery
│   │   │   ├── progress.tsx  # Charts & metrics
│   │   │   └── profile.tsx   # Profile, Health Vault, settings
│   │   ├── onboarding/       # _layout.tsx + screen-1.tsx through screen-12.tsx
│   │   ├── chat.tsx          # AI health chat (full screen, no tabs)
│   │   └── _layout.tsx       # Root layout: auth guard + session listener
│   │
│   ├── components/
│   │   ├── ui/               # Primitives: Button, Card, Input, Badge, Sheet
│   │   ├── food/             # FoodCard, NutritionBadge, PortionPicker, ThaliGrid
│   │   ├── charts/           # CalorieRing, MacroBar, WeightChart, StepRing
│   │   ├── health/           # ReportCard, ConditionBadge, InsightCard
│   │   └── chat/             # MessageBubble, TypingIndicator, VoiceRecorder
│   │
│   ├── hooks/
│   │   ├── useAuth.ts         # Session, signIn, signOut
│   │   ├── useProfile.ts      # Profile CRUD + completeness score
│   │   ├── useNutrition.ts    # Daily totals, meal log, food search
│   │   ├── useHealthMetrics.ts # Weight, steps, workouts
│   │   ├── useStreak.ts       # Streak logic, IST midnight boundary
│   │   ├── useWearable.ts     # HealthKit + Health Connect unified hook
│   │   ├── useAIChat.ts       # Streaming chat, history, rate limits
│   │   └── useSubscription.ts # RevenueCat entitlements, paywall trigger
│   │
│   ├── stores/
│   │   ├── onboardingStore.ts  # Zustand: buffers onboarding state
│   │   ├── userStore.ts        # Zustand: profile, plan, language
│   │   └── foodLogStore.ts     # Zustand: today's logs (optimistic UI)
│   │
│   ├── lib/
│   │   ├── supabase.ts         # Supabase client singleton (anon key only)
│   │   ├── ai-router.ts        # withFallback() + circuit breaker
│   │   ├── revenuecat.ts       # RevenueCat init + entitlement checks
│   │   └── i18n/
│   │       ├── index.ts        # expo-localization setup
│   │       ├── en.json         # English strings
│   │       ├── hi.json         # Hindi strings
│   │       ├── te.json         # Telugu strings
│   │       ├── ta.json         # Tamil strings
│   │       └── mr.json         # Marathi strings
│   │
│   └── constants/
│       ├── indianPortions.ts   # katori=150g, roti=30g, glass=200ml, etc.
│       ├── indianStates.ts     # State codes + display names in 5 languages
│       └── conditions.ts       # Medical condition codes + display labels
│
├── supabase/
│   ├── migrations/             # 00001_extensions.sql, 00002_profiles.sql, ...
│   ├── functions/              # One folder per Edge Function
│   │   ├── _shared/
│   │   │   ├── ai-router.ts    # withFallback, circuit breaker (shared across functions)
│   │   │   ├── auth.ts         # JWT verification helper
│   │   │   └── constants.ts    # Emergency keywords (multilingual)
│   │   ├── recognize-food/     # Logmeal → GPT-4o → Claude chain
│   │   ├── voice-log/          # Sarvam Saarika → Sarvam-30B
│   │   ├── ai-chat/            # Language routing → Sarvam-105B or Claude Haiku
│   │   ├── process-report/     # Sarvam Vision → Claude Sonnet
│   │   ├── generate-insights/  # Cron: Claude Sonnet nightly batch
│   │   ├── recipe-recommend/   # Claude Sonnet constraint-based ranking
│   │   ├── calculate-targets/  # BMR/TDEE/macro targets (pure computation)
│   │   ├── revenuecat-webhook/ # Plan sync
│   │   └── streak-check/       # Cron: 11:30 PM IST notifications
│   └── seed/
│       ├── foods_indb.sql      # INDB base data (1095 raw + 1014 recipes)
│       ├── foods_ifct.sql      # IFCT 2017 (542 foods, 151 nutrients)
│       └── exercises.sql       # 300 exercises with MET values
│
├── services/ai-python/         # FastAPI on Railway (backup OCR + Whisper)
└── apps/web/                   # Next.js 15 admin dashboard on Vercel
```

---

## Coding Standards — Enforced in Every PR

### TypeScript
```typescript
// Always generate Supabase types after schema changes:
// supabase gen types typescript --local > apps/mobile/types/supabase.ts

// Use generated types everywhere:
import type { Database } from '@/types/supabase'
type Profile = Database['public']['Tables']['profiles']['Row']

// No 'any' — if you think you need any, you need a type
// No non-null assertions (!.) without a comment explaining why it's safe
```

### Data fetching pattern
```typescript
// All Supabase queries go through React Query hooks, not useEffect:
export function useTodayNutrition(userId: string) {
  return useQuery({
    queryKey: ['nutrition', 'today', userId],
    queryFn: async () => {
      const { data, error } = await supabase
        .from('daily_nutrition')
        .select('*')
        .eq('user_id', userId)
        .eq('log_date', new Date().toISOString().split('T')[0])
        .single()
      if (error) throw error
      return data
    },
    staleTime: 30_000,  // 30s before background refetch
  })
}
// Mutations use useMutation + queryClient.invalidateQueries
```

### Edge Function pattern
```typescript
// Every Edge Function:
// 1. Verify JWT first (use _shared/auth.ts helper)
// 2. Validate input with zod
// 3. Call AI with withFallback() from _shared/ai-router.ts
// 4. Return typed response

import { verifyAuth } from '../_shared/auth.ts'
import { withFallback } from '../_shared/ai-router.ts'
import { z } from 'npm:zod'

const schema = z.object({ storage_path: z.string() })

serve(async (req) => {
  const user = await verifyAuth(req)  // throws 401 if invalid
  const input = schema.parse(await req.json())  // throws 400 if invalid
  const result = await withFallback(FOOD_RECOGNITION_CHAIN, input)
  return Response.json(result)
})
```

### i18n — use it everywhere from day 1
```typescript
// Never hardcode user-facing strings:
// ❌ <Text>Log your meal</Text>
// ✅ <Text>{t('log.meal.cta')}</Text>

import { useTranslation } from '@/lib/i18n'
const { t } = useTranslation()
```

### Streak timezone — IST always
```typescript
// Streak resets at midnight IST (UTC+5:30)
// log_date must always be stored in IST, not UTC
const getISTDate = () => {
  const now = new Date()
  const istOffset = 5.5 * 60 * 60 * 1000
  return new Date(now.getTime() + istOffset).toISOString().split('T')[0]
}
// For global users: store in user's local timezone
// profiles.timezone column (default: 'Asia/Kolkata')
```

---

## Key Invariants — Never Break These

1. **No AI key in mobile code** — always via Edge Function
2. **No direct DB write without RLS** — all writes from mobile go through Supabase client (RLS enforced); service_role only in Edge Functions
3. **No Gemini for caloric estimation** — GPT-4o or Claude only (see AI routing table)
4. **Emergency keywords checked server-side before LLM** — never trust LLM to catch emergencies
5. **`is_estimated: true` flag on all AI-sourced nutrition** — user must always know if data is AI-estimated vs verified DB
6. **All strings must go through i18n from day 1** — no hardcoded user-facing text
7. **log_date stored in user's local timezone** — never UTC for date-bound queries

---

## Database Quick Reference

```sql
-- Core tables:
profiles          -- extends auth.users, one-to-one
foods             -- INDB + IFCT + crowdsourced (country_code, region_codes)
food_servings     -- portion sizes per food (Indian measures + global)
meal_logs         -- hypertable partitioned by log_date (user_id, log_date index)
health_metrics    -- hypertable (weight, steps, HR, sleep) partitioned by recorded_at
medical_reports   -- uploaded reports (status: pending → processing → done → failed)
report_values     -- extracted lab values with LOINC codes
recipes           -- with pgvector embedding for semantic search
exercises         -- library with MET values + yoga asanas
workouts          -- logged workout sessions
chat_messages     -- AI chat history per user
user_feedback     -- food recognition corrections (feeds future model improvement)

-- Key views:
daily_nutrition   -- aggregated daily macros per user (SUM over meal_logs)

-- Key RPC functions:
fuzzy_food_search(query, threshold, country_code) -- trgm + pgvector hybrid
get_nutritional_gaps(user_id, date)               -- today's macros vs targets
```

---

## Environment Variables Reference

```bash
# Mobile (.env.local) — all EXPO_PUBLIC_ prefix (readable in app code)
EXPO_PUBLIC_SUPABASE_URL=
EXPO_PUBLIC_SUPABASE_ANON_KEY=
EXPO_PUBLIC_REVENUECAT_IOS_KEY=
EXPO_PUBLIC_REVENUECAT_ANDROID_KEY=
EXPO_PUBLIC_POSTHOG_KEY=
EXPO_PUBLIC_SENTRY_DSN=

# Edge Functions (set via: supabase secrets set KEY=value)
SUPABASE_SERVICE_ROLE_KEY=    # Auto-injected by Supabase runtime
ANTHROPIC_API_KEY=            # Claude Haiku + Sonnet + Opus
OPENAI_API_KEY=               # GPT-4o + embeddings
SARVAM_API_KEY=               # All Sarvam models (ASR/TTS/LLM/Vision/Translation)
LOGMEAL_API_KEY=              # Food recognition primary
CALORIE_MAMA_API_KEY=         # Food recognition fallback
REVENUECAT_WEBHOOK_SECRET=    # Subscription event verification
STRIPE_SECRET_KEY=            # Global web payments (Phase 2)
STRIPE_WEBHOOK_SECRET=        # Stripe event verification (Phase 2)
RESEND_API_KEY=               # Transactional emails
RAILWAY_OCR_URL=              # Python FastAPI service on Railway (fallback OCR)
```

---

## Current Architecture Risks — Know These Before You Code

### Risk 1: Food photo caching (HIGH — implement early)
The same user photographing the same dal makhani every day will trigger Logmeal + GPT-4o on each photo.
**Fix:** Hash the image (perceptual hash via pHash) → cache result in Redis with 24h TTL.
If hash matches within 85% similarity → return cached nutrition without AI call.
Location: implement in `/recognize-food` Edge Function before calling Logmeal.

### Risk 2: Streak timezone edge case (HIGH — implement at start)
If `log_date` is stored in UTC and the user logs at 11:30 PM IST, the UTC date is already tomorrow.
This breaks streaks for users logging late at night.
**Fix:** Always derive `log_date` from `profiles.timezone` (default 'Asia/Kolkata'), not server UTC.
Use the `getLocalDate(timezone)` utility in `_shared/constants.ts`.

### Risk 3: Medical report retry/failure (MEDIUM)
If Sarvam Vision or Claude Sonnet fails mid-processing, the report stays at `status: 'processing'` forever.
**Fix:** Add `processing_started_at TIMESTAMPTZ` to `medical_reports`. Edge Function cron every 30 min
checks for reports stuck in 'processing' for >5 mins → retries up to 3 times → marks 'failed' with error_message.

### Risk 4: No AI result feedback loop (MEDIUM — needed for model improvement)
We have no mechanism to collect user corrections on AI-estimated nutrition.
**Fix:** `user_feedback` table: `{meal_log_id, original_food_name, corrected_food_name, original_nutrition, corrected_nutrition_g}`.
Every corrected log writes here. This data trains the next version of the Indian food model.

### Risk 5: Offline meal log conflicts (MEDIUM)
MMKV queues offline logs. If user logs the same meal twice (once offline, once online after sync),
there's no deduplication.
**Fix:** Client-generated UUID for each meal log (created on device before network call).
Supabase insert with `ON CONFLICT (id) DO NOTHING` → idempotent sync.

### Risk 6: i18n retrofit pain (HIGH — must do from day 1)
If you write even 50 screens with hardcoded English strings, retrofitting i18n is a full sprint.
**Fix:** Set up expo-localization + i18n-js in Week 1 before writing any screen content.
Even if you only have English translations initially, the architecture must be in place.

---

## Common Claude Code Prompts for This Project

Use these exact phrasings for best results:

```
"Following the architecture in CLAUDE.md, implement [feature]. 
Use the file structure defined in the project layout. 
Apply the coding standards section. Don't hardcode any strings — use i18n."

"Write the Supabase Edge Function for [task] following the Edge Function pattern 
in CLAUDE.md. Use withFallback() from _shared/ai-router.ts. Route to [model] 
as primary per the AI routing table."

"Write the React Query hook for [feature] following the data fetching pattern 
in CLAUDE.md. Include optimistic updates for the mutation."

"Write the database migration SQL for [feature] following the schema in CLAUDE.md.
Include RLS policies, relevant indexes, and a brief comment explaining each policy."

"Review this code for violations of the invariants listed in CLAUDE.md.
Flag any hardcoded strings, any direct AI calls from mobile, and any missing i18n usage."
```

---

## What to Tell Claude Code When Starting Each Session

Paste this at the start of complex sessions:

```
Context: I'm building Aarogya AI per CLAUDE.md in the repo root.
Current task: [what you're building today]
Relevant files: [list the specific files involved]
Known constraints: 
- All AI calls via Edge Functions, not mobile directly
- No Gemini for caloric estimation (use GPT-4o or Claude per routing table)  
- i18n for all strings via useTranslation()
- Supabase RLS handles auth — no manual user ID checks in queries
- log_date always in user's local timezone (profiles.timezone)
Don't refactor unrelated code. Only touch files needed for this task.
```

---

## Global Expansion — Architecture That Enables It

The following decisions in the MVP phase directly enable global expansion later.
Make them now — changing them after launch is expensive.

### Food database: country-aware from day 1
```sql
-- foods table MUST have these columns even in MVP:
country_code     TEXT DEFAULT 'IN',   -- ISO 3166-1 alpha-2
region_codes     TEXT[] DEFAULT '{}', -- sub-national regions
health_authority TEXT DEFAULT 'ICMR', -- nutrition data source (ICMR/USDA/EFSA/FSA)
-- This makes adding US foods (USDA FoodData Central) a data import, not a schema change
```

### Health guidelines: abstracted, not hardcoded
```sql
-- nutrition_standards table (NOT hardcoded in code):
CREATE TABLE nutrition_standards (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  country_code  TEXT NOT NULL,        -- 'IN', 'US', 'GB', 'AU', etc.
  authority     TEXT NOT NULL,        -- 'ICMR', 'USDA', 'EFSA', 'NHS'
  nutrient      TEXT NOT NULL,        -- 'protein', 'iron', 'vitamin_d', etc.
  gender        TEXT,                 -- 'male', 'female', null (any)
  age_min       SMALLINT,
  age_max       SMALLINT,
  rda_value     NUMERIC(10,3),
  rda_unit      TEXT,
  effective_from DATE DEFAULT '2024-01-01',
  PRIMARY KEY (country_code, authority, nutrient, gender, age_min)
);
-- When recommending nutrients: query by user's country_code, not hardcoded ICMR values
```

### Payments: Razorpay (India) + Stripe (global) from day 1
```typescript
// paymentRouter.ts — decides which payment provider based on user's country
export function getPaymentProvider(countryCode: string) {
  if (countryCode === 'IN') return 'razorpay'
  return 'stripe'  // global
}
// RevenueCat handles IAP for both iOS/Android globally
// Razorpay for India web UPI, Stripe for global web card/PayPal
```

### Language routing: extensible provider map
```typescript
// Not hardcoded to Sarvam — maps language to best available provider:
const STT_PROVIDER_MAP: Record<string, STTProvider> = {
  'hi': 'sarvam', 'te': 'sarvam', 'ta': 'sarvam',
  'mr': 'sarvam', 'bn': 'sarvam', 'kn': 'sarvam',
  'ml': 'sarvam', 'gu': 'sarvam', 'pa': 'sarvam',
  // Global languages fall back to Whisper:
  'en': 'whisper', 'es': 'whisper', 'fr': 'whisper',
  'de': 'whisper', 'pt': 'whisper', 'ar': 'whisper',
  // Add new providers here as they emerge for other regions
}
```

### Regulatory consent: country-aware flows
```sql
-- consent_log table (DPDP India + GDPR EU + CCPA US + others)
CREATE TABLE consent_log (
  user_id         UUID REFERENCES auth.users(id),
  country_code    TEXT NOT NULL,
  regulation      TEXT NOT NULL,  -- 'DPDP', 'GDPR', 'CCPA', 'PDPA', 'PIPL'
  consent_type    TEXT NOT NULL,  -- 'health_data', 'marketing', 'analytics'
  granted         BOOLEAN NOT NULL,
  granted_at      TIMESTAMPTZ,
  ip_address      INET,           -- for GDPR audit trail
  version         TEXT NOT NULL   -- privacy policy version user consented to
);
```

---

## Sarvam AI — Startup Program (Apply Before Launch)
URL: sarvam.ai/startup
Provides: 6–12 months free API credits + priority engineering support
Deadline: Apply early — acceptance not guaranteed
This covers Saarika (ASR) + Bulbul (TTS) + Mayura + Sarvam Vision + Sarvam-105B

---

## Pre-Commit Checklist (Run Mentally Before Every Commit)

- [ ] No hardcoded user-facing strings (all via `t('key')`)
- [ ] No AI keys in mobile code
- [ ] New tables have RLS policies
- [ ] New Edge Functions use `verifyAuth()` first
- [ ] AI calls use `withFallback()` not direct API calls
- [ ] No Gemini for caloric estimation
- [ ] `log_date` derived from `profiles.timezone` not server UTC
- [ ] `is_estimated: true` set on AI-sourced nutrition data
- [ ] New DB columns include `country_code` where user data varies by region
