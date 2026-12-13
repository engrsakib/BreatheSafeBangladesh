# BreatheSafe Bangladesh — Business and Product Plan

## Product promise

BreatheSafe Bangladesh turns local air-quality observations and explainable forecasts into safer decisions for families, schools, clinics and workplaces. It is not a government warning replacement and does not provide medical diagnosis.

## Primary customers and validation

Primary segments are families, schools, clinics and offices. The first validation cycle is a Dhaka pilot with 5–10 customers.

Interview goals:

- Identify the exact daily air-quality decision and current workaround.
- Learn which alerts, forecast horizons and reports are valuable enough to pay for.
- Test location, current AQI, next-hour forecast, explanation, recommendation and alert flows.
- Record willingness to pay, objections, trust requirements and retention signals.

## Core user value

```text
Select location → Current AQI → Next-hour forecast → Risk explanation
→ Action recommendation → Alert subscription
```

Differentiation:

- Bangladesh-focused locations and data
- Explainable LightGBM forecast
- Local health and activity guidance
- School, clinic and workplace decision support
- Clear measured-versus-predicted provenance

## Commercial model

| Plan | Entitlement |
|---|---|
| Free | One location, current AQI, limited history |
| Pro | Multiple locations, forecast, alerts, full history |
| Team | Shared institutional dashboard, multiple users, reports |

Required revenue features: server-side coupon redemption, expiry, entitlement checks, payment integration, invoices/receipts and cancellation. `BREATHEFREE` is a launch coupon, not a substitute for payment infrastructure.

## Trust and safety contract

Every observation or prediction must expose source, location/station, timestamp, timezone, unit, freshness, model version, horizon, confidence and measured/predicted status. RAG answers require citations. The product must show health disclaimers, privacy policy, terms of use, retention policy and consent controls.

## Operations and platform requirements

- Secure server-side guest authentication with expiry, rate limits and HTTP-only sessions
- Role-protected admin operations and audit logs
- Model registry, artifact validation, activation and rollback
- Feature validation, prediction logging, health checks, API versioning, CORS and rate limiting
- Data freshness, prediction failure and API usage monitoring
- pgvector knowledge base with Ollama answers and source citations

## Alert product

Initial alert types:

- AQI threshold
- PM2.5 spike
- Forecast deterioration

Delivery order: in-app/browser notification, email, then WhatsApp/SMS after consent, provider and cost validation.

## Admin operations

Admin must manage users, plans, subscriptions, coupons, model versions, data freshness, prediction failures, API usage, audit logs and RAG documents. Model activation must require validated artifacts and support rollback.

## Business analytics

Track DAU/WAU, forecast views, alert open rate, saved locations, guest-to-account conversion, coupon redemption, free-to-paid conversion, churn, forecast error by city/season and API cost per user. Analytics must be consent-aware and privacy-preserving.

## Rollout

1. Dhaka internal demo
2. 5–10 school/clinic pilots
3. Free public launch with coupon
4. Pro subscription
5. Team dashboard for institutions

## Immediate priorities

1. Verify the production LightGBM prediction API with real observations and provenance.
2. Complete server-side authentication and user/admin authorization.
3. Run Dhaka pilot interviews and measure willingness to pay.

## Definition of business readiness

The product is not production-ready until the three immediate priorities, alert delivery, entitlement enforcement, data freshness, Docker build, automated tests, legal pages and pilot evidence are verified. UI polish or model count alone is not evidence of product-market fit.

## Current implementation boundary

Implemented foundations include Docker services, FastAPI, PostgreSQL/pgvector, guest sessions, locations, historical data, LightGBM artifacts, prediction logging, model registry foundations, RAG foundations and admin UI. Payment processing, real station integration, alert delivery, full admin operations, legal pages and customer validation remain explicit workstreams until verified.
