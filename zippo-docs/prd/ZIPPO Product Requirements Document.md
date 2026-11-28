# ZIPPO: Product Requirements Document

**Zip your pick. We make it quick.**

Version 1.0 (Production Product, supersedes the CSP323 prototype) | Status: Draft for review | Owner: CTO (Adriaan Dimate) | Date: November 28, 2026

---

## 1. Document Purpose and How to Read It

This PRD defines ZIPPO as a real, launchable product for Olongapo City and nearby Zambales, not a classroom demo. The CSP323 prototype (React + Vite, FastAPI, Supabase, CSV-derived seed data, three algorithm modules) is treated as a **validated concept and reusable algorithm source**, not as the production codebase. Anything the prototype hand-waved (live GPS, payments, real vendors, real riders, security hardening, legal compliance) is a first-class requirement here.

**Mandated stack:** React framework (Next.js or TanStack Start; decision in Section 9), FastAPI (Python) backend, **PostgreSQL as the only datastore**.

**Payment assumption:** every order in every release is paid in cash on delivery (COD). There is no card, e-wallet, bank-transfer, or prepaid-balance payment, and no payment gateway, anywhere in this document. Sections that earlier assumed online payment are rewritten around cash handling, and Section 16 lists the open COD questions.

**Priority legend:** P0 = required for launch, P1 = required within 90 days of launch, P2 = later roadmap. Requirement IDs (e.g., FR-M1-03) are stable so they can map to issues and tests.

## 2. Product Vision and Positioning

**Vision.** Be the default way to send a thoughtful gift in Olongapo City: pick the right thing for the right person within budget, from a local vendor, delivered at a promised time.

**One-line pitch.** An intelligent gifting and on-demand delivery marketplace that decides *what* to give, *where* to get it, and *who* delivers it.

**Why it wins locally.**

- Grab/Lalamove move parcels but offer no gift intelligence and no local catalog.
- Pickaroo-style premium platforms serve Metro Manila's upper market; no equivalent serves every budget in Olongapo.
- Local bakeries, pasalubong shops, and small food producers lack any digital gifting channel.

**Product principles.**

1. **Punctuality is the product.** A gift that arrives late is a failed gift. Delivery promises are hard commitments, and the system must say "no" honestly rather than promise what it cannot keep.
2. **Budget is sacred.** Zero results above the buyer's stated budget, ever.
3. **Local first, fair always.** Local vendors get visibility by design, and the recommender must not just amplify popularity.
4. **Few choices, good choices.** Three curated picks beat three hundred listings.
5. **Boring, owned infrastructure.** One Postgres, one API, minimal moving parts a small team can operate.

## 3. Goals, Non-Goals, and Success Metrics

### 3.1 Goals

- G1: Let a buyer go from "I need a gift" to a confirmed, scheduled COD order in under 3 minutes.
- G2: Give local vendors a simple way to list products, receive orders, and get paid.
- G3: Deliver scheduled gifts on time at a consistently high rate with a small rider fleet.
- G4: Operate sustainably: positive contribution margin per order by month 9 (assumption to validate).

### 3.2 Non-Goals (v1)

- Expansion outside Zambales (design for it, do not build for it).
- Native iOS/Android apps (v1 is a mobile-first web app and PWA).
- Cross-border or international gifting.
- A full logistics platform for third-party shippers.
- Any online payment: card, e-wallet, bank transfer, prepaid wallet, or gift card (v1 is COD only; revisit once the cash operation is stable).

### 3.3 Success Metrics (North Star and Guardrails)

| Metric | Definition | Launch target (90 days) |
| --- | --- | --- |
| **North Star: Gifts delivered on time** | Orders delivered within the committed window / orders delivered | ≥ 92% (≥ 96% by month 6) |
| Recommendation conversion | Orders placed / recommendation sessions | ≥ 18% |
| Top-3 click-through | Sessions with a click on a top-3 card | ≥ 55% |
| Time to order | Median from form start to order placement | ≤ 3 min |
| Budget violations | Recommended items priced above stated budget | 0 (hard invariant) |
| Local vendor GMV share | GMV from Zambales vendors / total GMV | ≥ 70% |
| Vendor exposure Gini | Inequality of recommendation impressions across active vendors | Trend down month over month |
| Rider utilization | Active delivery minutes / online minutes | 45–65% |
| Order cancellation (vendor-caused) | Vendor cancels or fails to prepare / orders | ≤ 3% |
| Repeat buyers | Buyers with 2+ orders within 60 days | ≥ 25% |
| COD refusal / no-show rate | Orders refused at the door or with an unreachable payer / orders dispatched | ≤ 4% |
| Cash remittance variance | Unexplained gap between cash collected and cash remitted / cash collected | ≤ 0.5% |

Targets are initial hypotheses and should be recalibrated after the first 4 weeks of real data.

## 4. Users and Personas

| Persona | Description | Key needs |
| --- | --- | --- |
| **Buyer: Student ("Mika")** | 18–24, low budget (₱150–₱600), gifts for friends, partners, classmates | Cheap, fast, cute options; GCash/Maya; hates fees |
| **Buyer: Family ("Tita Rowena")** | 30–55, buys for occasions (birthdays, Christmas, thanksgiving) | Trusted vendors, scheduling ahead, reminders |
| **Buyer: Professional ("Jerome")** | 25–40, mid budget, time-poor, wants a good gift without researching | Fast curated picks, same-day delivery, surprise delivery |
| **Buyer: Corporate ("HR/Admin")** | Bulk gifts for staff and clients | Multi-recipient orders, invoices, brand-appropriate hampers |
| **Vendor Owner ("Aling Mila" bakery)** | Small local seller, low digital literacy, phone-first | Easy listing, order alerts, predictable payouts, no big upfront cost |
| **Rider ("Kuya Bong")** | Independent motorcycle rider | Clear job offers, fair pay, simple app, low data usage |
| **Ops Admin** | ZIPPO staff | Dispatch visibility, vendor onboarding, disputes, reporting |

## 5. Core User Journeys

**J1: Buyer sends a gift (primary).** Land on the site → enter occasion, recipient profile, budget, delivery date/time window → see the top 3 picks plus "see more within budget" → choose a pick, add a card message, choose the recipient address method and who will hand over the cash → place the COD order → receive confirmation with the committed window → track the rider → recipient receives and the rider collects the exact cash amount from the agreed payer; buyer is notified with proof of delivery.

**J2: Surprise delivery.** Buyer does not know the recipient's address. Buyer sends the recipient a private link; the recipient confirms the address and an acceptable time window without learning what the gift is or who it is from (unless the buyer allows it).

**J3: Vendor fulfills.** Vendor receives an order alert → accepts within the acceptance window → prepares → marks ready → rider picks up → the order appears in the vendor's next payout statement, paid by ZIPPO after the rider remits the cash.

**J4: Rider delivers.** Rider goes online → receives an offer with pickup, drop-off, pay, and deadline → accepts → navigates to the vendor → confirms pickup → navigates to the drop-off → confirms delivery with proof (photo and/or recipient code) → collects the exact cash amount and records it in the app → remits the cash to ZIPPO at end of shift.

**J5: Ops intervenes.** A late-risk alert fires → dispatcher reassigns the rider or contacts the buyer → outcome is logged.

## 6. Product Scope by Release

| Release | Scope headline |
| --- | --- |
| **R1: Beachhead (launch, P0)** | Buyer web app, vendor portal, rider PWA, admin console, COD cash handling, M1/M2/M3 in production form, scheduled delivery, notifications |
| **R2: Consolidation (P1)** | Occasion reminders, surprise delivery links, bundles/hampers builder, vendor analytics, ratings and reviews, promo codes |
| **R3: Expansion (P2)** | Corporate accounts and bulk gifting, hybrid recommender, multi-batch rider routing, neighboring municipalities (Subic, Castillejos, etc.), native app shells |

## 7. Functional Requirements

### 7.1 Accounts, Identity, and Roles

- **FR-AUTH-01 (P0):** Email + password sign-up for buyers with a mandatory verified phone number (OTP) before the first COD order; passwords hashed with Argon2id.
- **FR-AUTH-02 (P0):** Roles: `buyer`, `vendor_owner`, `vendor_staff`, `rider`, `ops_admin`, `super_admin`. One user may hold multiple roles.
- **FR-AUTH-03 (P0):** Session management with short-lived access tokens and rotating refresh tokens stored in httpOnly, secure cookies; device/session list with revoke.
- **FR-AUTH-04 (P1):** Social login (Google, Facebook) via OAuth, implemented in FastAPI (no third-party BaaS dependency).
- **FR-AUTH-05 (P0):** Authorization enforced in the FastAPI service layer **and** reinforced with Postgres row-level security as defense in depth for vendor- and rider-scoped tables.
- **FR-AUTH-06 (P0):** Vendor and rider onboarding requires verification (business permit or barangay clearance for vendors; valid ID, license, and vehicle documents for riders) approved by ops.

### 7.2 Buyer Experience: Gift Request and Catalog

- **FR-BUY-01 (P0):** A gift request form captures occasion (controlled list with "other"), recipient profile (age band, gender optional, relationship), budget range in PHP, delivery date, and time window.
- **FR-BUY-02 (P0):** Results page shows exactly three recommendation cards, each with an "explain why" line (e.g., "Matches birthday + close friend + under ₱500"), and a secondary "browse all matches" list.
- **FR-BUY-03 (P0):** Item pages show photos, price, vendor, preparation lead time, availability, and ingredient/allergen notes for food items.
- **FR-BUY-04 (P0):** Cart supports a single vendor per order in R1 (simplifies prep and delivery SLA); multi-vendor bundling is R2.
- **FR-BUY-05 (P0):** Gift message card (max 300 chars), optional "hide sender name".
- **FR-BUY-06 (P0):** Order checkout shows an itemized breakdown (item subtotal, delivery fee, service fee, discount) and the exact cash amount due on delivery, all in PHP, plus who will pay it.
- **FR-BUY-07 (P0):** Order tracking page with status timeline and live rider location once picked up (Section 7.5).
- **FR-BUY-08 (P1):** Saved recipients and addresses; occasion calendar with reminders ("Nanay's birthday in 5 days").
- **FR-BUY-09 (P1):** Ratings and reviews on vendor and delivery experience after completion.
- **FR-BUY-10 (P1):** Surprise delivery link flow (J2).

### 7.3 Vendor Portal

- **FR-VEN-01 (P0):** Vendor profile: shop name, description, logo, address (geocoded), operating hours, preparation capacity (orders per hour or per day).
- **FR-VEN-02 (P0):** Product management: create, edit, archive; images, price, stock/availability, lead time, categories, occasion tags, recipient tags, tier (budget, standard, premium), allergen info.
- **FR-VEN-03 (P0):** Order inbox with audible alerts and push/SMS fallback; accept/reject within a configurable window (default 5 minutes) or auto-expire and notify the buyer.
- **FR-VEN-04 (P0):** Order state controls: accepted → preparing → ready for pickup; vendor can report a delay, which triggers re-evaluation of the delivery promise.
- **FR-VEN-05 (P0):** Payout statements with per-order commission breakdown; payouts by outbound bank or e-wallet transfer after the order's cash has been remitted by the rider (default weekly, twice weekly as an option).
- **FR-VEN-06 (P1):** Bulk catalog import via CSV (reuses the prototype's `products.csv` schema as the import template), and simple analytics (views, recommendation impressions, conversion).
- **FR-VEN-07 (P0):** Vendor UI must be usable on a low-end Android phone with a poor connection; every core action available in Filipino and English.

### 7.4 Intelligence Layer (M1, M2, M3 in Production)

The three-module sequential pipeline is retained because the problems are genuinely dependent. Each module is now a versioned service with logged inputs and outputs, a defined fallback, and an evaluation harness.

#### M1: Gift Intelligence Filter

- **Purpose:** Convert a gift request into a ranked, **budget-safe**, **available** candidate set.
- **Hard constraints (never relaxed):** `price ≤ budget_max`; product `is_active`; vendor open and capable of fulfilling by the requested time; product lead time + delivery time ≤ requested window; delivery address inside the serviceable zone.
- **Soft scoring (weighted):** occasion match, recipient match (age band, relationship), tier fit, local-vendor bonus (prototype value +0.15, now a tunable config), freshness boost for new products.
- **Scoring formula:** `score = w_occ·occasion_match + w_rec·recipient_match + w_tier·tier_fit + w_local·is_local + w_new·freshness`, with weights in a versioned config table so they can be tuned without redeploys.
- **Relaxation behavior:** if hard-constraint-passing results are fewer than 3, relax soft criteria in a defined order (occasion first, then recipient) and tell the buyer what was relaxed. Never relax budget.
- **Implementation:** a SQL-first filter (indexed predicates in Postgres) followed by in-memory scoring of the survivors. Complexity stays O(N) over the filtered set; target p95 ≤ 150 ms (the prototype's 0.5 s ceiling is tightened).
- **FR-M1-01 to FR-M1-05 (P0):** hard constraints enforced in SQL and re-asserted in code; explainable score breakdown stored per candidate; relaxation messaging; invariant test "zero budget violations" in CI against randomized inputs; fallback to a purely rule-based list if the scoring config fails to load.

#### M2: Recommendation Engine

- **Purpose:** From M1's candidates, return the **top 3** most relevant gifts for this buyer and request.
- **Method (R1):** content-based filtering using cosine similarity between an item feature vector and a request/user preference vector. Item vectors are built from occasion tags, recipient tags, category, tier, and flavor/style attributes; stored in Postgres with the **pgvector** extension for similarity, with a plain-SQL fallback.
- **Preference vector construction:** from the current request (strongest signal), plus (when available) the buyer's order history and clicks with exponential time decay. New buyers use the request only (cold-start safe, consistent with the original design rationale).
- **Exclusions:** items the buyer purchased for the same recipient recently; out-of-stock items.
- **Fairness layer (required, not optional):** (a) diversity constraint: top 3 must span at least 2 categories and at least 2 vendors when candidates allow; (b) exposure balancing: a bounded boost for vendors below their exposure share; (c) exploration slot: with probability ε (default 10%), one slot is filled from low-impression items that still pass M1; (d) every impression is logged for fairness audits.
- **Latency:** p95 ≤ 400 ms for M2 alone; end-to-end form-to-results p95 ≤ 1.5 s (tighter than the prototype's 4 s window).
- **R3 (P2):** hybrid recommender (content + collaborative signals) once there are enough orders; the interface stays identical so M2 can be swapped behind a feature flag.
- **Note on documentation drift:** the manuscript describes M2 as collaborative filtering in some sections and content-based in others. This PRD formally specifies **content-based** for R1; collaborative filtering is explicitly deferred.

#### M3: Delivery Optimizer

- **Purpose:** Decide whether a delivery promise can be made, and if so, assign the best rider and route.
- **Honest framing:** greedy nearest-neighbor with a time-window feasibility check is a heuristic. It cannot *guarantee* zero late deliveries, so the product enforces the guarantee at **promise time** (quote only slots the fleet can serve) and monitors risk **after** assignment.
- **Promise-time logic (the key production addition):** when a buyer picks a delivery window, M3 runs a feasibility check against current rider supply, vendor prep time, and travel-time estimates. Infeasible windows are not offered.
- **Assignment logic (R1):** for each candidate rider, compute estimated arrival at the vendor, then the drop-off, using routing-engine travel times (not straight-line distance). Filter riders for which `ETA_dropoff ≤ window_end`. Among feasible riders choose by lowest incremental travel time with a tie-break on fairness of recent job distribution. Complexity is O(R·D) per assignment, acceptable at pilot scale.
- **Multi-stop routing (R3):** insertion heuristic over a rider's pending stops with time windows, evaluated against Google OR-Tools or a similar VRPTW solver once volume justifies batching.
- **Late-risk monitor (P0):** a background job recomputes ETA every 60 seconds for active orders; if predicted slack drops below a threshold, it triggers the `late_warning` protocol: notify ops, auto-offer to a standby rider, and proactively message the buyer.
- **Rider offer flow:** offers are sent to the top-ranked rider with a timeout (default 45 s), then cascade to the next. Unaccepted orders escalate to ops.
- **Routing data:** road-network travel times from an OSM-based engine (self-hosted OSRM or Valhalla) or a commercial Maps API, abstracted behind a `TravelTimeProvider` interface.
- **Capacity:** parcel size classes per rider/vehicle; a rider's carrying capacity cannot be exceeded. Orders using the pre-pickup cash option add a cash-collection stop to the route, and its travel time is included in the feasibility check.

#### Intelligence cross-cutting requirements

- **FR-IS-01 (P0):** Every pipeline run is logged (request, candidate counts, scores, final picks, model/config version, latency) in an append-only table for debugging and audit.
- **FR-IS-02 (P0):** Graceful degradation: if M2 fails, show M1's top 3; if M3 cannot find a rider, hold the order in `needs_dispatch` and alert ops rather than failing silently.
- **FR-IS-03 (P1):** Offline evaluation harness replaying historical requests against candidate configs, reporting precision@3, diversity, vendor exposure, and budget-violation count.
- **FR-IS-04 (P1):** A/B testing framework for scoring weights and ranking variants, with assignment stored per session.

### 7.5 Orders, Payments, and Fulfillment

- **Order state machine:** `draft → pending_confirmation → awaiting_vendor → accepted → preparing → ready → rider_assigned → picked_up → delivered → cash_collected → cash_remitted`, plus `cancelled`, `refused_at_door`, `failed_delivery`, `needs_dispatch`. Transitions are enforced server-side with an allowed-transition table and an immutable event log.
- **FR-ORD-01 (P0):** Idempotent order creation (idempotency keys) so a retried submit never creates a duplicate COD order.
- **FR-PAY-01 (P0):** **COD is the only payment method.** Every order is paid in Philippine pesos in cash on delivery. No payment gateway is integrated, and the total shown at checkout is exactly what the rider collects.
- **FR-PAY-02 (P0):** **Cash ledger.** A double-entry ledger records every peso: the rider's cash balance rises when collection is confirmed and clears when the rider remits to ZIPPO. Vendor payouts, rider earnings, and ZIPPO fees are computed from this ledger. Vendors are paid by outbound transfer on a fixed schedule after the related cash is remitted.
- **FR-PAY-03 (P0):** **Cancellation and failed-COD policy.** Free cancellation before vendor acceptance. After acceptance, a buyer cancellation or refusal at the door counts as a strike, because cash cannot be charged afterwards; repeated strikes lower the buyer's COD limit and then disable ordering. If the promised window is missed beyond the threshold, the delivery fee is waived at collection and the miss is logged.
- **FR-PAY-04 (P0):** **Who pays at the door.** Checkout asks who will hand over the cash. (a) *Buyer at the drop-off*: for deliveries to a home or office where the buyer will be. (b) *Pay-first*: the rider meets the buyer at the buyer's pin to collect the cash before pickup, which adds a stop and a fee and is the default for gifts sent elsewhere. (c) *Recipient pays*: only if the recipient accepts a pay-on-receipt request through a link before dispatch; off by default for gifts because it can spoil a surprise. This is the main COD risk for a gifting product (Section 16).
- **FR-PAY-05 (P0):** **COD risk controls.** Verified phone required; per-order cap for new buyers (starting hypothesis ₱1,500) raised after successful deliveries; confirmation by SMS or call before the vendor prepares perishable or custom items; a buyer reliability score from completed versus refused orders; a blocklist for repeat no-shows.
- **FR-PAY-06 (P0):** **Rider cash handling.** Each rider has a live cash balance and a carry cap (starting hypothesis ₱5,000) that forces remittance when reached; remittance at end of shift or the daily cut-off, reconciled by ops; a variance tolerance and a shortage policy reviewed by counsel; alerts for riders holding cash beyond the cut-off.
- **FR-PAY-07 (P0):** **Receipts.** A digital receipt is sent at delivery for every order; official receipt and invoice requirements are confirmed with an accountant before launch.
- **FR-DEL-01 (P0):** Proof of delivery via photo and a 4-digit recipient code (suppressed for surprise gifts where a photo only is used).
- **FR-DEL-02 (P0):** Live tracking: rider app posts location every 5–10 s while on a job; buyers see location only after pickup and only until delivery completes.
- **FR-DEL-03 (P0):** Failed delivery flow: attempt log, contact attempts, defined waiting time, and return-to-vendor or reschedule outcomes. 'Recipient refused' and 'no cash available' count as COD strikes, and perishable items are returned to the vendor with loss allocation set in the vendor terms.
- **FR-DEL-04 (P1):** Rider earnings view; earnings are netted against the cash the rider owes ZIPPO at remittance, and any surplus is paid weekly.

### 7.6 Notifications

- **FR-NOT-01 (P0):** Transactional notifications for every status change via email and SMS (OTP and critical alerts) and web push (PWA).
- **FR-NOT-02 (P0):** Vendor new-order alerts have a guaranteed escalation path (push → SMS → ops call task).
- **FR-NOT-03 (P1):** Occasion reminders and re-engagement messages with an easy opt-out; compliant with PH data privacy and anti-spam expectations.

### 7.7 Admin and Operations Console

- **FR-ADM-01 (P0):** Dispatch board: live map of riders and active orders, late-risk flags, manual assign/reassign.
- **FR-ADM-02 (P0):** Vendor and rider onboarding queues, document review, suspension tools.
- **FR-ADM-03 (P0):** Order search and detail with the full event log, cancellation and strike tools, cash reconciliation and shortage handling, dispute notes.
- **FR-ADM-04 (P0):** Configuration: serviceable zones (polygons), delivery fee rules, commission rates, COD order caps and strike thresholds, rider cash limits, M1 weights, ε exploration rate, rider offer timeouts.
- **FR-ADM-05 (P1):** Dashboards for the metrics in Section 3.3, including a **fairness panel** (vendor exposure distribution).
- **FR-ADM-06 (P0):** Every admin action is written to an audit log with actor, timestamp, and before/after values.

## 8. Business Model and Pricing (Assumptions to Validate)

| Stream | Model | Initial assumption |
| --- | --- | --- |
| Vendor commission | % of item subtotal | 10–15% (lower for the first 3 months to attract vendors) |
| Delivery fee | Base + distance band + time-slot surcharge | Flat bands within Olongapo; surcharge for tight or peak windows |
| Service fee | Small flat fee per order | ₱10–₱20 |
| Featured placement | Paid boost, **capped and labeled** | P2; must never override the budget hard constraint or the fairness layer |
| Corporate | Bulk orders paid COD (no invoicing or credit terms while COD-only) | R3 |

All numbers are placeholders; unit economics must be modeled with real rider pay, cash-handling losses (shortages and door refusals), and payout transfer fees before launch (see Open Questions).

## 9. Technical Architecture

### 9.1 Architecture Overview

- **Clients:** Next.js web app (buyer, vendor portal, admin console as separate route groups or apps) and a rider PWA.
- **API:** FastAPI (Python 3.12+), async, REST with OpenAPI as the contract; one service in R1 organized as a **modular monolith** (domains: identity, catalog, intelligence, orders, cash and settlement, dispatch, notifications, admin).
- **Database:** **PostgreSQL only.** No Redis, no Elasticsearch, no separate queue broker in R1.
- **Workers:** the same FastAPI codebase run as worker processes pulling jobs from Postgres.
- **Realtime:** Server-Sent Events (or WebSocket) from FastAPI; fan-out driven by Postgres `LISTEN/NOTIFY`.
- **Object storage:** S3-compatible storage for images and proof-of-delivery photos (the only non-Postgres store; files are not database material). Only URLs and metadata live in Postgres.
- **Deployment:** containerized (Docker), a single region close to the Philippines, managed Postgres with automated backups and PITR, CI/CD via GitHub Actions.

### 9.2 Frontend Framework Decision: Next.js vs TanStack Start

| Criterion | Next.js (App Router) | TanStack Start |
| --- | --- | --- |
| Maturity and ecosystem | Very mature, large talent pool and library support | Newer; smaller ecosystem and fewer production references |
| SEO and SSR for catalog pages | Excellent (SSR/ISR/streaming) | Good, still maturing |
| Data fetching with a separate Python API | Works; server components can call FastAPI directly | Strong: TanStack Query/Router integration is a natural fit |
| Type-safe routing | Improving | Best-in-class |
| Hiring and student-team onboarding | Easier | Steeper |
| Lock-in risk | Moderate (Vercel-optimized but self-hostable) | Low |

**Recommendation: Next.js (App Router), with TanStack Query for client-side server state.** Rationale: catalog and landing pages need strong SEO for local discovery, the ecosystem is the safest for a small team shipping to production, and FastAPI stays the single source of business logic (Next.js is a presentation layer, never a second backend). Revisit TanStack Start after R1 if its ecosystem has matured. This is a recommendation, not a locked decision; the team should confirm in a short spike.

**Frontend rules:** TypeScript strict mode; generated API client from FastAPI's OpenAPI schema (no hand-written fetch wrappers); Tailwind + a component library; accessibility target WCAG 2.1 AA; mobile-first; performance budget of LCP ≤ 2.5 s on a mid-range Android on 4G.

#### Color Scheme (Current App)

The UI uses a light, warm-neutral palette anchored in deep burgundy, implemented via Tailwind CSS v4 `@theme` tokens (`zippo-frontend/src/index.css`) and component utility classes:

| Role | Token / Usage | Hex / Value | Where used |
| --- | --- | --- | --- |
| **Primary brand** | `--color-burgundy` | `#8b1520` | App headers, primary buttons, brand mark, links, eyebrow labels, active navigation/step states, count badges, map pins, featured cards |
| **Interactive accent** | `--color-crimson` | `#c0192a` | Primary/secondary button hover states, keyboard focus ring (`rgba(192, 25, 42, 0.24)`), high-priority alert indicator, map zone fill (`8%` opacity) |
| **Soft brand tint** | `--color-rose` | `#fff1f2` | Hero section surface, selected wizard option cards, active sidebar navigation background, secondary/white button hover |
| **Dark burgundy surfaces** | Footer & auth backdrop | `#520c13` (footer); gradient `rgba(91, 8, 17, 0.97)` → `rgba(139, 21, 32, 0.87)` → `rgba(75, 7, 14, 0.94)` (auth aside) | Public footer and login/auth split panel, paired with `#ffffff` and soft rose text tints (`#ffd9dd`, `#f2d7da`, `#f4dce0`, `#f5d8dc`, `#efcbd0`, `#ecc8cc`, `#e6bdc1`, `#dfb8bd`) |
| **Page & card surfaces** | `body`, white, `--color-warm` | `#fafafa` (page), `#ffffff` (cards/panels/drawers), `#fbf8f7` (`warm`) | Off-white page canvas, crisp white elevated cards/headers/sidebars, warm-tinted summary tiles, table headers (`#faf8f7`), hover rows (`#faf5f5`), segmented control track (`#eeeae9`), and map canvas (`#eeeae5`) |
| **Text hierarchy** | `--color-ink`, `--color-muted` | `#1a1a1a` (`ink`), `#68707d` (`muted`) | Primary headings, body copy, and inputs (`ink`); secondary metadata, timestamps, and column headers (`muted`) |
| **Borders & dividers** | `--color-line` | `#e7e2e1` (`#dcd9d8` for form inputs) | Card borders, table row dividers, section rules, and input outlines |
| **Positive / active status** | `--color-forest` | `#21744b` | Verified, open-store, online-rider, and balanced-cash indicators; paired with soft green banners (`#eff8f2`, `#f0f8f3`), border `#c7dfd0`, muted green `#4f6e5b`, and dark green toast notifications (`#173e2b`) |
| **Warning / pending status** | `--color-ochre` | `#a96810` | Pending-review and end-of-shift cash reminders; paired with warm amber banners/pills (`#fff2dc`, `#fff8e9`, `#fff9ee`), borders (`#eedcb9`, `#eed8af`), and amber text (`#8b5808`, `#754a04`) |
| **Standard status badge** | `StatusPill` | `#f7e8e9` bg / `#8b1520` text | Default non-urgent status pills across buyer, vendor, rider, and admin views |
| **Gift illustration tones** | `GiftVisual` card backdrops | `#f2ece4` (cream), `#e7d8d0` (cocoa), `#e1e8df` (sage), `#ecd7d9` (red), `#efe4ca` (gold), `#f8e6e8` (default) | Product illustration backdrops behind a `#8b1520` gift box (`#a9212e` lid, `#f6dfc8` ribbon) |

### 9.3 Strictly-PostgreSQL Design

Because Postgres is the only datastore, it carries several jobs. Each has a defined mechanism and a defined exit ramp.

| Need | Postgres mechanism | Exit ramp if scale demands |
| --- | --- | --- |
| Relational data and integrity | Normalized schema, FKs, CHECK constraints, enums | n/a |
| Geospatial (zones, distance, nearest rider) | **PostGIS** (`geography` points, GiST indexes) | n/a |
| Vector similarity (M2) | **pgvector** (HNSW index) | Dedicated vector DB (unlikely needed) |
| Text and fuzzy search | `tsvector` + `pg_trgm` | Dedicated search engine |
| Background jobs | Jobs table with `FOR UPDATE SKIP LOCKED` workers | Dedicated queue |
| Caching | Materialized views and short-TTL rows; HTTP caching at the edge | Redis |
| Realtime fan-out | `LISTEN/NOTIFY` | Message broker |
| Scheduling | `pg_cron` or an app scheduler | Dedicated scheduler |
| Multi-tenant safety | Row-level security on vendor/rider scoped tables | n/a |
| Audit and events | Append-only event tables, optional partitioning by month | Event stream |

**Conventions:** UUIDv7 primary keys; `timestamptz` everywhere (store UTC, display Asia/Manila); money as integer centavos in `bigint`; soft delete only where legally needed; migrations with Alembic, reviewed and run in CI against a disposable database; no vendor-specific Postgres features that prevent moving hosts. The prototype's use of Supabase Auth and Supabase-hosted RLS is replaced by FastAPI-owned auth plus plain Postgres RLS, removing the BaaS dependency.

### 9.4 Core Data Model (Logical)

- **identity:** `users`, `user_roles`, `sessions`, `phone_verifications`, `addresses`
- **vendors:** `vendors`, `vendor_members`, `vendor_hours`, `vendor_documents`
- **catalog:** `products`, `product_variants`, `product_images`, `categories`, `occasion_tags`, `recipient_tags`, `product_tag_map`, `product_embeddings` (pgvector)
- **gifting:** `gift_requests`, `recommendation_runs`, `recommendation_items`, `recipients`, `occasion_reminders`
- **orders:** `orders`, `order_items`, `order_events` (append-only), `gift_messages`, `delivery_proofs`
- **dispatch:** `riders`, `rider_documents`, `rider_shifts`, `rider_locations` (partitioned time series), `delivery_assignments`, `dispatch_offers`, `serviceable_zones` (PostGIS polygons)
- **money:** `cod_collections, rider_cash_balances, cash_remittances, ledger_accounts, ledger_entries (double-entry), payouts, buyer_cod_strike``s`
- **platform:** `config_versions`, `feature_flags`, `jobs`, `notifications`, `audit_log`, `consents`

**Key invariants enforced in the database:** the recommended item's price never exceeds the request's budget (checked at recommendation time and again at order creation); ledger entries always balance (deferred constraint trigger); an order has at most one active assignment; riders cannot hold overlapping active shifts.

### 9.5 API Surface (Representative)

- `POST /v1/gift-requests` → runs M1 + M2, returns the top 3 and the run id
- `GET /v1/products/{id}`, `GET /v1/vendors/{id}`
- `POST /v1/delivery/quote` → M3 feasibility; returns offered windows and fees
- `POST /v1/orders``  (COD only; verified phone and limits enforced), POST /v1/rider/jobs/{id}/collect-cash, POST /v1/rider/remittances `
- `GET /v1/orders/{id}/track` (SSE stream)
- Vendor: `GET/PATCH /v1/vendor/orders`, `CRUD /v1/vendor/products`
- Rider: `POST /v1/rider/shift`, `POST /v1/rider/location`, `POST /v1/rider/offers/{id}/accept`, `POST /v1/rider/jobs/{id}/pickup|deliver`
- Admin: `/v1/admin/*` under strict role checks and audit logging

Versioned paths, consistent error envelope, pagination on every list endpoint, rate limiting (per IP and per user), and OpenAPI published for the generated client.

### 9.6 Third-Party Integrations

| Capability | Approach |
| --- | --- |
| Payments | None in R1 (COD only). Outbound vendor payouts by bank or e-wallet transfer, manual or through the bank's bulk-transfer tool |
| SMS/OTP | PH-capable SMS provider; email provider for receipts |
| Maps and routing | OSM-based engine (OSRM/Valhalla) behind `TravelTimeProvider`, or Maps API |
| Geocoding | Provider with strong PH address coverage; manual pin-drop fallback is mandatory (informal addresses are common) |
| Push | Web Push (PWA) |
| Error and perf monitoring | Sentry-class tooling plus OpenTelemetry traces |

## 10. Non-Functional Requirements

| Area | Requirement |
| --- | --- |
| **Performance** | Gift request API p95 ≤ 1.5 s end to end; M1 p95 ≤ 150 ms; M2 p95 ≤ 400 ms; page LCP ≤ 2.5 s on mid-range Android over 4G |
| **Availability** | 99.5% monthly for buyer and order APIs at launch (99.9% target by month 9); ops console degraded-mode runbook |
| **Scalability** | Pilot: 500 orders/day, 100 concurrent riders, 5,000 products; design headroom for 10× via indexing, read replica, and partitioning |
| **Reliability** | Idempotent order creation and cash-collection recording; at-least-once job processing with deduplication; PITR backups, RPO ≤ 5 min, RTO ≤ 1 hour; restore drill every quarter |
| **Security** | OWASP ASVS Level 2 baseline; TLS everywhere; secrets in a secrets manager; dependency and container scanning in CI; no card or e-wallet credentials are collected or stored (COD only); third-party penetration test before public launch and annually after |
| **Privacy** | Compliant with the Philippine Data Privacy Act of 2012 (RA 10173) and its implementing rules; consent records, data subject request handling, retention schedule; registration/notification obligations with the National Privacy Commission to be confirmed by counsel |
| **Location data** | Rider tracking only during active jobs; buyers see rider location only after pickup; precise recipient addresses visible only to the assigned rider while the order is active, then masked; location history older than 90 days aggregated or deleted; encryption at rest for address fields |
| **Accessibility and language** | WCAG 2.1 AA; English and Filipino UI |
| **Observability** | Structured logs with request IDs, RED metrics per endpoint, business metric dashboards, alerting tied to the North Star (on-time rate) |
| **Maintainability** | Test pyramid (unit, API contract, a few end-to-end journeys); ≥ 80% coverage on intelligence and money code; trunk-based development with required reviews |

## 11. Ethics, Fairness, and Compliance

**Recommendation bias.** Popularity bias was the prototype's named ethical risk. In production it is mitigated by the diversity constraint, exposure balancing, the exploration slot, and a monthly fairness review of vendor exposure. Paid placements may never bypass these controls and must be labeled.

**Location misuse.** Addressed by role-scoped access, masking after completion, retention limits, encryption, and an access audit trail on address reads.

**Additional production concerns.**

- *Rider welfare and fairness:* transparent pay, fair offer distribution, no penalties for declining unsafe or unreasonable jobs, and rest-period safeguards.
- *Food safety:* vendor attestation and, where required, permits; allergen fields mandatory for food products; clear liability allocation in vendor terms.
- *Consumer protection:* clear pricing, refund policy, and complaint channel; legal review of terms for e-commerce and consumer law compliance.
- *Tax and business registration:* the entity, VAT/percentage tax treatment, and receipt/invoice requirements must be confirmed with an accountant and the relevant agencies before launch.
- *Rider classification:* independent contractor versus employee implications and insurance (accident coverage) need legal review.

This section is not legal advice; each item above needs sign-off from qualified counsel or an accountant.

## 12. Analytics and Experimentation

- Event schema: `gift_request_submitted`, `recommendation_shown`, `recommendation_clicked`, `checkout_started`, `order_paid`, `delivery_late_risk`, `delivery_completed`, and so on, stored in Postgres event tables and surfaced via SQL dashboards (Metabase or Superset on a read replica).
- Fairness metrics computed nightly from `recommendation_items`.
- Experiments (score weights, ε, diversity rules) require a pre-registered hypothesis and a guardrail on the budget-violation and on-time metrics.

## 13. Rollout Plan

| Phase | Window (indicative) | Exit criteria |
| --- | --- | --- |
| **Phase 0: Foundation** | Weeks 1–6 | Repo restructure, Postgres schema and migrations, auth, CI/CD, design system, catalog and vendor portal skeleton, M1 ported with tests |
| **Phase 1: Closed Alpha** | Weeks 7–12 | 10–15 onboarded vendors, 5–8 riders, end-to-end COD order flow with a cash-remittance dry run, M2 and M3 live, internal and friends-and-family orders |
| **Phase 2: Pilot Beachhead** | Weeks 13–20 | Real COD orders with live cash remittance, one or two Olongapo districts, capped daily orders, on-time rate ≥ 90%, dispatch runbook proven |
| **Phase 3: City Launch (R1 complete)** | Weeks 21–28 | Citywide, marketing launch, North Star ≥ 92%, support SLAs met |
| **Phase 4: Consolidation (R2)** | Months 8–12 | Reminders, surprise links, bundles, reviews, vendor analytics |
| **Phase 5: Expansion (R3)** | Year 2 | Corporate accounts, hybrid recommender, VRPTW solver, nearby municipalities |

Timelines assume a small full-time core team and external services for payments and maps; adjust once team capacity is known.

## 14. Team and Operating Model (Proposed)

- Product/Engineering: CTO-led, with frontend, backend, and data/intelligence ownership.
- Operations: dispatcher(s) and a vendor/rider success lead are required roles, not afterthoughts, because on-time performance depends on human backstops in the early months.
- Support: in-app chat plus a mobile number for urgent delivery issues during operating hours.

## 15. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Not enough riders for on-time promises | High | High | Quote only feasible windows; recruit before launch; standby rider; ops dispatch |
| Chicken-and-egg marketplace (vendors vs buyers) | High | High | Vendor-first onboarding with zero setup cost; seed catalog; launch in dense districts |
| Informal Philippine addresses break geocoding | High | Medium | Mandatory pin-drop; recipient confirmation link; landmark field |
| Cold-start recommendations feel generic | Medium | Medium | Strong catalog metadata; onboarding preference prompts; request-driven vectors |
| COD refusals and no-shows (nobody pays at the door) | Medium | Medium | Verified phones, caps for new buyers, confirmation before preparing perishables, strike system, pre-pickup cash option |
| Vendor fails to prepare on time | Medium | High | Acceptance windows, prep-time modeling, vendor reliability score affecting ranking |
| Postgres becomes a bottleneck as the single datastore | Low (pilot) | High | Indexing discipline, read replica, partitioning, documented exit ramps (Section 9.3) |
| Regulatory gaps (privacy, tax, food, rider status) | Medium | High | Counsel review before Phase 2; compliance checklist as a launch gate |
| Scope creep (the prototype's own stated failure mode) | High | High | Strict P0/P1/P2 discipline; any P0 addition must remove another P0 or move the date |
| Rider cash loss, theft, or shortage | Medium | High | Rider cash cap, end-of-shift remittance, daily reconciliation, safety guidance, shortage policy reviewed by counsel |

## 16. Open Questions and Assumptions

1. How is cash collected for gifts when the buyer is usually not at the drop-off? Validate the three payer modes in FR-PAY-04 during the closed alpha, and decide later whether a non-COD option is ever added.
2. Rider engagement model (contractor vs employee), pay scheme, insurance, and the cash policy (carry limit, remittance cut-off, shortage deductions, theft cover).
3. Do we self-host a routing engine or pay for a Maps API at pilot volume?
4. Legal entity, tax registration, and NPC registration timeline.
5. Commission rates and delivery fee bands that keep unit economics positive in a small, dense city.
6. Is a single-vendor cart acceptable for R1, or do corporate and hamper use cases force multi-vendor sooner?
7. How will the team handle peak seasons (Christmas, Valentine's, Mother's Day) in staffing and rider supply?
8. Final frontend decision: confirm Next.js after a short TanStack Start spike.

## 17. Prototype-to-Product Migration Notes

| Prototype artifact | Production treatment |
| --- | --- |
| `backend/old/` algorithm modules | Port into the `intelligence` domain with tests, typing, and versioned configs; keep only logic, drop CSV coupling |
| CSV "source of truth" (`products.csv`, `orders.csv`, `riders.csv`, `users.csv`) | Replaced by Postgres tables; CSVs retained only as seed data and as the vendor import template |
| Supabase Auth + hosted RLS | Replaced by FastAPI auth and plain Postgres RLS |
| Synthetic dataset and demo accounts | Seed scripts for staging only; never present in production |
| React + Vite SPA | Rebuilt in Next.js with SSR for catalog pages and a generated API client |
| Straight-line "nearest rider" | Real road travel times through `TravelTimeProvider` |
| Manuscript claim of "zero late deliveries" | Reframed as a promise-time feasibility guarantee plus a monitored on-time rate |
| Demo credentials in the access guide | Must not be reused; rotate everything and remove them from the repository history before any production work |

## 18. Acceptance Criteria for Launch (Go/No-Go Gate)

- All P0 functional requirements implemented and covered by automated tests.
- Invariant test suite shows zero budget violations across at least 100,000 randomized requests.
- Load test at 3× expected pilot peak passes the Section 10 latency targets.
- A restore from backup is demonstrated successfully.
- Third-party penetration test completed with no open critical or high findings.
- Legal, tax, and privacy checklist signed off.
- Dispatch runbook rehearsed, with at least 50 real pilot deliveries and an on-time rate of ≥ 90%, and a cash-reconciliation drill that closes with zero unexplained variance across those deliveries.
