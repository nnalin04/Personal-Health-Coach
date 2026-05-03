# Personal Health Coach: Implementation Gap Analysis and Production Roadmap

Date: 2026-04-12
Owner: Product + Engineering
Source docs reviewed: `files/ROADMAP.md`, `files/CLAUDE.md`, `files/AarogyaAI_MultiAI_Architecture.docx`, `files/AarogyaAI_PRD_Developer.docx`, `files/AarogyaAI_PRD_SoloDev.docx`, `files/AarogyaAI_SoloDev_PRD.docx`

## 1) What we learned from the `files/` docs

The `files/` docs define a strong India-first product direction:
- Multi-AI routing (task-specific providers, fallback chains, circuit breakers)
- Regional personalization (Indian units, region-aware recommendations)
- Observability + cost tracking (Sentry, PostHog, AI call logs)
- Feedback loops (thumbs up/down, correction capture)
- Monetization (entitlements, paywall, webhook-driven plan state)

## 2) Current implementation reality (this repo)

Current project stack is not the same as the docs' target stack:
- Current: Spring Boot orchestrator + Python FastAPI AI engine + React Native app + WatermelonDB sync
- Docs target: Expo Router + Supabase-centric backend and edge functions

This mismatch is the core reason progress feels "stuck": roadmaps/tasks are being pulled from a different architecture baseline.

## 3) Gap matrix (Implemented vs Missing)

### 3.1 AI routing and reliability
Implemented:
- Basic model routing exists in AI engine (`Groq/Gemini/Claude`) with fallbacks and retries.
- Domain routes exist for health, nutrient, medical parsing.

Missing:
- Task-specialized provider chains from docs (Logmeal/CalorieMama/Sarvam pathways).
- Explicit circuit breaker state + telemetry per provider.
- Provider-level policy config (which model per task in DB/config, not hardcoded).

### 3.2 Regionalization and i18n
Implemented:
- `region`, `cuisine_style`, `dietary_restrictions` fields are present in user/taste profile flow.
- Indian unit parsing exists in AI engine (e.g., katori/roti conversions in service code).

Missing:
- Full i18n framework in mobile UI.
- `country_code`, `region_code`, `timezone` fields in core profile/taste profile entities.
- Structured region-specific recipe and recommendation rules in DB.

### 3.3 Telemetry and cost visibility
Implemented:
- Mobile Sentry initialization exists.
- Logs and tests exist across core services.

Missing:
- Backend Sentry wiring.
- PostHog events and feature flags.
- `ai_call_logs` table with tokens/cost/latency/provider/task dimensions.
- Dashboard/report for per-user AI cost and failure rates.

### 3.4 Feedback loop and model quality flywheel
Implemented:
- No production feedback data loop today.

Missing:
- Thumbs up/down on AI insight/nutrient cards.
- Storage of original AI output + user edits for retraining/evaluation (`user_feedback`).
- Offline-safe feedback sync and review tooling.

### 3.5 Monetization and tiering
Implemented:
- No entitlements/paywall/webhook flow in current code.

Missing:
- Plan model + entitlement middleware.
- RevenueCat/Stripe/Razorpay webhook integration.
- Feature gates for Lite/Pro/Premium.

## 4) Production roadmap (architecture-preserving)

Important decision: **Do not rewrite to Supabase now.** Build the doc vision on top of current Spring/FastAPI/RN architecture.

## Phase 0 (Week 0-1): Re-baseline and unblock
Goal: align plan to real stack and remove ambiguity.

- Freeze this roadmap as the single execution source of truth.
- Create `product/feature_matrix.md` with each feature tagged: `Now`, `Later`, `Dropped`.
- Add architecture decision record: "No stack rewrite before V1 production".

Exit criteria:
- Team agrees on one roadmap.
- No tasks referencing incompatible architecture assumptions.

## Phase 1 (Weeks 1-3): Observability + AI economics (highest leverage)
Goal: measure reliability and cost before adding complexity.

- Add DB migration for `ai_call_logs`:
  - Fields: user_id, task_type, provider, model, success, latency_ms, input_tokens, output_tokens, estimated_cost, fallback_depth, created_at.
- Instrument AI engine and orchestrator AI client calls.
- Add backend Sentry and key alert thresholds.
- Add PostHog events:
  - onboarding_complete, meal_logged, insight_generated, ai_call_failed, correction_submitted.

Exit criteria:
- 100% AI calls logged.
- We can answer: "top 3 expensive AI features" and "provider failure rate by task".

## Phase 2 (Weeks 3-6): Regionalization foundation
Goal: deliver the regional value proposition promised in docs.

- Add schema fields:
  - `users`/`taste_profiles`: `country_code`, `region_code`, `timezone`.
- Backfill current users with defaults (`IN`, inferred region, `Asia/Kolkata`).
- Mobile onboarding/profile update flows for new fields.
- Add regional recommendation policy layer (rules/config, not prompt-only).
- Expand Indian unit UX in food logging and display.

Exit criteria:
- New and existing users have valid locale profile.
- Recommendations vary by region context in tests.

## Phase 3 (Weeks 6-9): Multi-AI routing upgrade + pHash cache
Goal: reduce cost and improve food/medical reliability.

- Implement provider abstraction with pluggable chains per task:
  - Food recognition: provider chain + fallback.
  - OCR/report parsing: provider chain + fallback.
- Add per-provider circuit breaker (open/half-open/closed).
- Add image perceptual hash caching (Redis 24h TTL, similarity threshold configurable).
- Add A/B-safe feature flags (PostHog) for rollout.

Exit criteria:
- Documented fallback chains active in production.
- Measurable drop in repeated-image inference calls.

## Phase 4 (Weeks 9-12): Feedback loop + monetization
Goal: turn product into a learning and revenue system.

- Add `user_feedback` table and correction APIs.
- Add thumbs up/down + edit-correction UX on insights/nutrient cards.
- Implement plan/entitlement model (Lite/Pro/Premium).
- Integrate subscription provider + webhooks; gate premium features.

Exit criteria:
- Feedback data captured for >=20% of AI insight sessions.
- Paid tier activation and entitlement checks functional end-to-end.

## 5) Priority backlog (next 10 execution tickets)

1. Create `V9__AI_Call_Logs.sql` migration and JPA/entity models.
2. Add AI call instrumentation wrapper in orchestrator `AiServiceClient`.
3. Add AI call instrumentation middleware in FastAPI services.
4. Add backend Sentry setup + DSN/env wiring.
5. Add PostHog client + event contract doc.
6. Add `country_code/region_code/timezone` migration and DTO updates.
7. Update mobile onboarding/profile to collect and persist locale fields.
8. Add provider-policy config (`task -> providers[]`) in AI engine.
9. Implement Redis-backed pHash cache for food image analyze endpoints.
10. Add feedback schema/API and mobile thumbs UX.

## 6) Risks and mitigations

- Risk: continuing to mix Supabase-style tasks with current stack tasks.
  - Mitigation: every ticket must declare target service/file path in this repo.
- Risk: adding new AI providers without observability explodes cost.
  - Mitigation: no provider integration merges without `ai_call_logs` instrumentation.
- Risk: monetization before quality can hurt retention.
  - Mitigation: gate paywall rollout behind insight quality + crash-rate thresholds.

## 7) Production readiness gates

Gate A (Reliability):
- Crash-free sessions >= 99.5%
- AI request success >= 98%
- p95 API latency thresholds defined and met

Gate B (Trust):
- Feedback capture live
- Clear disclaimer + correction paths in app
- Regional personalization validated by test scenarios

Gate C (Revenue):
- Entitlement checks enforced server-side
- Webhook retries and idempotency validated
- Subscription lifecycle tested (start/renew/cancel/fail)

## 8) Immediate decision points (must decide this week)

- Provider strategy for food recognition in Phase 3:
  - Option A: integrate Logmeal first.
  - Option B: harden current Groq/Gemini/Claude route first and defer Logmeal.
- Subscription stack:
  - Option A: RevenueCat first.
  - Option B: direct Stripe/Razorpay first.

Recommendation:
- Food: Option B first for speed, then Option A behind flags.
- Subscriptions: Option A first to reduce implementation risk across iOS/Android.
