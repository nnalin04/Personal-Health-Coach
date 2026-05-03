# Health OS: Technical Requirements Document (V2)

Based on the recent Aarogya AI Market Research and existing Health OS capabilities, this document outlines the finalized requirements and roadmap for the next evolution of the platform.

## 1. Core Philosophy
The platform must act as an "invisible tracker" with an empathetic interface, while relying on a **Multi-AI Routing Architecture** backend. Instead of passing all tasks to a single LLM, tasks are routed to the most benchmark-appropriate, specialized model to optimize for accuracy, speed, and unit economics.

## 2. Updated AI Architecture & Routing Table
The FastAPI Intelligence Engine will be refactored to support the following specific routing circuits. Each circuit must implement a Circuit Breaker fallback pattern.

| User Task / Feature | Primary AI Provider / Model | Fallback Provider / Model |
| :--- | :--- | :--- |
| **Indian Food Recognition** (Photo) | Logmeal API | Calorie Mama -> GPT-4o Vision |
| **Global Food Recognition** | GPT-4o Vision | Claude 3.5 Sonnet Vision |
| **Voice Logging STT (Indian)** | Sarvam Saarika v3 | Whisper (OpenAI) |
| **Medical Report Parsing (OCR)** | Sarvam Vision (For Indian PDFs) | Google Cloud Document AI |
| **Clinical Value Extraction** | Claude 3.5 Sonnet | GPT-4o |
| **Conversational Chat (Indian)** | Sarvam-105B | Claude 3.5 Haiku + Mayura Translation |
| **Daily Insights Generation** | Claude 3.5 Sonnet | - |

## 3. High-Value Requirements to Implement Next

### 3.1 Perceptual Hashing (pHash) for Image Caching
- **Problem:** Users eating repetitive meals cost significant Vision API tokens.
- **Requirement:** Implement a pHash filter in the FastAPI upload endpoint. Hash the incoming meal image and query Redis. If a >85% match exists from the last 24 hours, return the cached macronutrient response, bypassing the AI provider entirely.

### 3.2 True i18n & Regional Diet Seeds
- **Problem:** App currently defaults to English and generalized dietary patterns.
- **Requirement:**
  - Introduce `expo-localization` in the React Native / WatermelonDB frontend.
  - Implement standard Indian food measurement units natively (`katori`, `roti`, `bhakri`) in the Food Log UI.
  - Expose a `country_code` and `region_code` in the `Taste_Profiles` database entity to customize defaults per the user's demographic.

### 3.3 Enhanced Telemetry and Cost Tracking
- **Problem:** We lack deep visibility into AI usage costs per user and crash data.
- **Requirement:**
  - Integrate **PostHog** for feature flag progressive delivery and funnel analytics.
  - Integrate **Sentry** (Mobile + Backend) to capture runtime anomalies.
  - Create a `ai_call_logs` table in Postgres to track tokens, provider used, and latency for every routing event.

### 3.4 Feedback Loop for Model Optimization
- **Problem:** AI estimates will sometimes be wrong, and we need user corrections to build our own proprietary model dataset.
- **Requirement:** Add a Thumbs Up/Down interface UI to the `NutrientLog` cards. If the user edits the AI's estimation, save the original image + user correction tuple into a `user_feedback` table.

## 4. Monetization & Subscription Logic
- **Requirement:** Implement a robust paywall using **RevenueCat** or raw Stripe/Razorpay Webhooks on the Spring Boot backend.
- Define 3 Entitlement Tiers:
  - **Lite (Free):** Restricted to manual logging and basic macro estimation. Limit array of AI chat history.
  - **Pro:** Unlocks GPT-4o Vision food tracking, Medical PDF uploads, and unlimited Indian Language Native Voice tracking.
  - **Premium (Nutritionist Tier):** Unlocks 1-on-1 human verification and specialized dietary plans.

## 5. Development Prioritization & Execution Strategy

1. **Sprint 1 (Intelligence Routing Upgrade):** Refactor Python FastAPI to include Logmeal, Sarvam, pHash Redis Cache, and Fallback Handlers.
2. **Sprint 2 (Localization & Base Metrics):** Refactor Spring Boot entities to accept timezone, country_code, and roll out i18n to React Native app.
3. **Sprint 3 (Telemetry & Telemetry):** Embed Sentry + PostHog, roll out Feedback table.
4. **Sprint 4 (Monetization):** Build out the Paywall UX and Webhooks logic.

> **Note on Architecture:** The system retains its high-performance Spring Boot + WatermelonDB sync layer for offline resilience, but borrows the specialized inference models and economic optimizations of the Aarogya AI strategy.
