# Lighthouse pilot: week-1 agent deployment plan

Lighthouse has 10 agents: engineer, product manager, growth, QA, chief of staff, performance marketer, dispute handler, operator, support lead, and researcher. For this pilot, I’d start with Dispute Handler, Support Lead, and Operator.

I wouldn’t start with the flashiest agents. This customer is a marketplace doing about $1.2M/year with 600 active sellers, a 3-person ops team, and no spare engineering bandwidth. Their problem probably isn’t “we need more ideas.” It’s that three people are trying to keep disputes, payouts, seller behavior, support tickets, tracking issues, and incomplete listings from becoming a daily pileup.

These three agents sit closest to that pain. The Dispute Handler helps with one high-risk case where money and fairness are involved. The Support Lead helps with one customer conversation where routing and a safe first draft matter. The Operator looks across a batch of records and says what actually deserves attention this morning.

The week-1 rule is simple: Lighthouse can classify, summarize, draft, and recommend. It should not refund orders, send messages, hold payouts, suspend sellers, or pretend it has Stripe, Slack, Zendesk, or marketplace integrations it doesn’t actually have.

## Agent 1: Dispute Handler

On day 1, I’d give the Dispute Handler a very specific job: turn a messy dispute into a review-ready case note.

Example workflow: an ops teammate opens a dispute for a $742 camera order. The buyer says, “I still havent got this, tracking says label made.” The seller says, “We shipped it same day.” Tracking hasn’t updated for eight days. There’s no delivery ETA. The buyer has four refunds in the last 90 days. The seller has a 4.8 rating, which sounds good, but also has five open disputes, which is less comforting.

The agent should classify this as `delivery_not_received`, summarize both sides, call out stale tracking and missing ETA, flag the buyer refund history and seller dispute pattern, and draft two messages. The buyer draft asks for address confirmation and any delivery notice. The seller draft asks for carrier receipt, tracking proof, and shipment context. The recommendation is not “refund the buyer.” It’s “collect evidence before deciding whether to refund, replace, or deny.”

That’s what makes it useful: it reduces the thinking load without taking the decision away from ops. The trust-killing failure mode is overconfident judgment. If the agent says “the seller is lying” or “refund this now” from partial data, the team will stop using it. I’d prevent that by making uncertainty visible every time: confidence score, evidence used, fields needing human review, and draft-only messages.

In week 1, I’d ship one endpoint. Input: order ID, buyer/seller IDs, buyer message, seller message, order value, tracking status, buyer refund count, seller rating, seller open disputes, and submitted timestamp. Output: dispute category, short summary, risk level, recommended next action, buyer draft, seller draft, confidence score, and fields needing human review.

I’d use ugly mock data on purpose: typo-heavy messages, stale tracking, missing ETA, repeated buyer refunds, high-value orders, and sellers with high ratings but several open disputes. I would cut refund automation, carrier API lookups, attachment parsing, screenshot analysis, and a full dispute inbox UI.

Metrics: leading metric is the percentage of disputes where the reviewer accepts the category and risk level without editing. Lagging metric is reduction in median time from dispute open to first human-approved response. Trust metric is the percentage of reviewed cases where ops agrees the missing-evidence list was complete and didn’t imply facts Lighthouse couldn’t know.

## Agent 2: Support Lead

On day 1, I’d start Support Lead with payout questions, because they’re common, emotional, and easy to mishandle.

Example workflow: a seller emails, “My payot is wrong again. Can someone check the depsoit?” The ticket has a seller ID and payout ID, but the expected amount and received amount are missing. A human support person now has to figure out whether this is a payout issue, account issue, refund issue, or just a confused seller. Small triage work, but it eats the day.

The Support Lead should classify the ticket as a payout question, list the required source fields, flag the missing payout amounts, mark human approval as required, and draft a safe reply: “Thanks for reaching out. I’m checking the payout record, scheduled date, and expected amount so our team can explain the difference clearly. We still need the expected payout amount and received amount.”

This is useful if it avoids polished nonsense. Support teams don’t need a nice paragraph that’s wrong. They need the correct category, a useful internal summary, a safe draft, and a list of missing source data. The trust-killing failure mode is unsupported claims: “your payout has been sent,” “your refund was processed,” or “your account is fixed” when Lighthouse doesn’t have the data to know that. I’d prevent it with category-specific required fields and human approval rules. Payout and account tickets require approval by default in week 1.

In week 1, I’d ship one triage endpoint. Input: ticket ID, customer ID, role, subject, message, channel, order fields, tracking fields, refund status, payout fields, account status, and listing fields. Output: ticket category, priority, internal summary, drafted support reply, required source fields, missing information, confidence score, and whether human approval is required.

I’d tune only five ticket types: payout question, late delivery, refund status, account issue, and listing problem. I’d cut sentiment scoring, multi-turn memory, help-center recommendations, auto-send, and anything that requires a real helpdesk integration.

Metrics: leading metric is category match rate between Lighthouse and the human’s final category. Lagging metric is reduction in median first-response drafting time for the five supported ticket types. Trust metric is reviewer score on whether the draft avoided unsupported claims.

## Agent 3: Operator

On day 1, I’d make the Operator responsible for the morning digest.

Example workflow: at 9 a.m., the ops lead sends Lighthouse a batch of recent orders, sellers, listings, payouts, and open disputes. The Operator returns the short list of things worth caring about today: a high-value order with stale tracking and no ETA, a dispute open for four days with no reviewer action, a seller with a 4.8 rating but five open disputes, a live listing missing buyer-facing data, and a payout where expected and actual amounts differ by $175.

The digest should pick the highest priority item, explain why each alert is actionable, recommend the next human step, and say what it ignored: delivered orders, closed disputes, draft listings, and payout differences under $1. That last part matters. A digest that only screams is just another queue.

The Operator is useful if it suppresses noise. “Stale tracking alert” is weak. “ORD-48192 is $742, has an open dispute, tracking hasn’t moved in eight days, and there is no ETA” is actionable. The trust-killing failure mode is alert fatigue. If it flags every late package, incomplete draft listing, and tiny payout rounding issue, the team will stop reading it by Wednesday. I’d prevent that with thresholds, closed-record suppression, ignored/noisy item explanations, and no automatic escalation.

In week 1, I’d ship one digest endpoint. Input: run timestamp plus batches of orders, sellers, listings, payouts, and disputes. Output: digest title, top issues, recommended actions, highest priority item, ignored/noisy items, and trust notes explaining why alerts are actionable.

The first detectors should cover stale tracking, unresolved disputes, risky sellers, missing live listing data, and payout anomalies. I’d cut live dashboards, recurring jobs, Slack posting, seller scoring models, payout-hold automation, and anything that forces ops to change their whole morning routine.

Metrics: leading metric is percentage of digest alerts ops marks as actionable. Lagging metric is reduction in high-priority issues older than two business days. Trust metric is alert dismissal reason rate, especially “already known,” “wrong evidence,” and “not important.”

## Week-1 technical design

I’d keep the data model boring and close to the actual work. `DisputePayload` contains order ID, buyer/seller IDs, messages, order value, tracking status, buyer refund count, seller rating, and seller open disputes. `SupportTicketPayload` contains ticket text, customer role, order fields, tracking fields, refund status, payout fields, account status, and listing fields. `OperatorBatchPayload` contains recent orders, sellers, listings, payouts, and disputes.

Responses should be structured, not free-form chat. Each agent returns category, summary, recommendation, confidence, and human-review flags. That makes the output easier to test and keeps the approval boundary visible.

Week 1 should be API-only. The prototype exposes `GET /mock/dispute`, `GET /mock/support-ticket`, `GET /mock/operator-batch`, `POST /agents/dispute-handler/analyze`, `POST /agents/support-lead/triage`, and `POST /agents/operator/digest`. Later, Lighthouse could read from the marketplace admin database, helpdesk, payment ledger, carrier provider, and internal notification channel. I wouldn’t touch those in week 1 unless the customer already has clean read-only exports.

The deterministic rules should compute safety-critical facts first: missing fields, stale tracking, payout mismatch, conflicting messages, human approval requirement, and alert thresholds. The LLM should sit behind one function, `generate_structured_recommendation(context)`. In week 1, that function can return rule-derived context. Later, it can call an LLM for better summaries and drafts. I would not let the LLM decide whether money moves, a seller is suspended, or a customer message is sent.

I’d evaluate output quality with a small case set: 15 disputes across delivery, damaged item, not-as-described, and refund scenarios; 25 support tickets across payout, delivery, refund, account, and listing issues; and 10 operator batches with stale tracking, payout mismatch, closed-record noise, incomplete live listings, and risky seller patterns. Each output gets reviewed for category correctness, evidence completeness, draft safety, actionability, and confidence calibration. Reviewer edits are the fastest week-1 learning signal.

I built the bonus prototype as a small FastAPI slice: Pydantic models, separate agent functions, realistic mock data, no LLM key, no external services, deterministic heuristics, and human-in-the-loop responses only. The tests cover the three trust cases I care most about: stale tracking produces a high-priority Operator alert, missing tracking proof requires human review, and missing payout fields require human approval.

## What I would not build

I wouldn’t build the other seven agents in this pilot slice. Not because they’re bad ideas, but because they don’t relieve this customer as directly in week 1.

I wouldn’t build auto-refunds, auto-sent replies, payout holds, seller suspensions, live Slack alerts, or production integrations. Those are exactly the actions that can destroy trust if the first week is wrong.

I also wouldn’t build a general chat surface. A blank box makes the demo feel flexible, but it makes quality hard to measure. Structured workflows are less glamorous and much easier to trust.

And I wouldn’t hide uncertainty. This product earns trust by being clear about what it knows, what it doesn’t know, and what a human still needs to decide.
