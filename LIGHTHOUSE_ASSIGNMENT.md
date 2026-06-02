# Lighthouse Pilot: Week-1 Agent Deployment Plan

## Context

Lighthouse ships 10 AI agents that act like functional cofounders: engineer, product manager, growth, QA, chief of staff, performance marketer, dispute handler, operator, support lead, and researcher. For this pilot, the customer is an online marketplace doing about $1.2M/year with 600 active sellers, a 3-person ops team, and no spare engineering bandwidth.

I would not start with the flashiest agents. An engineer agent or growth agent sounds exciting, but this customer's pain is not "we need more ideas." It is "three people are holding together disputes, payouts, support, seller behavior, tracking, and listings with incomplete data." The first week should prove that Lighthouse can make real marketplace work more actionable without taking dangerous actions away from humans.

The three agents I would pick are:

- Dispute Handler: handles the highest-trust, highest-money moments.
- Support Lead: reduces triage and reply drafting time across the support queue.
- Operator: turns the morning mess into a prioritized worklist.

These three cover the daily operating rhythm: one risky case, one customer conversation, and one batch-level view of the business. If they work, the ops team feels immediate relief. If they fail, we learn quickly because the outputs are easy for humans to judge.

The rule for week 1: Lighthouse drafts, classifies, summarizes, and recommends. It does not refund, message customers, hold payouts, suspend sellers, or pretend to integrate with Stripe, Slack, Zendesk, or the marketplace backend.

## Agent 1: Dispute Handler

### a. What should this agent do on day 1?

Day-1 workflow: an ops teammate opens a delivery dispute on a $742 camera order. The buyer writes, "I still havent got this, tracking says label made," while the seller says, "We shipped it same day." Tracking has not updated for eight days, there is no delivery ETA, the buyer has four refunds in the last 90 days, and the seller has a 4.8 rating but five open disputes.

The Dispute Handler should turn that into a review-ready case note:

- Classify the dispute as `delivery_not_received`.
- Summarize the buyer claim, seller claim, order value, tracking state, buyer refund history, and seller risk.
- Flag missing evidence: delivery ETA, proof of handoff, and any carrier scan after label creation.
- Mark the risk as high because the order is high value, tracking is stale, the buyer has repeated refunds, and the seller has multiple open disputes.
- Draft a buyer reply asking for address confirmation and any delivery notice.
- Draft a seller reply asking for carrier receipt, tracking proof, and shipment context.
- Tell the ops teammate what to do next: collect evidence before any refund or denial decision.

The important part is not the label. The important part is that the agent gets the case from "messy thread" to "human reviewer knows exactly what evidence is missing."

### b. What would make it genuinely useful instead of ignorable?

It is useful if it catches the details humans miss when the queue is noisy: stale tracking, missing proof, conflicting buyer/seller messages, high order value, repeat refund history, and high-rated sellers who still have a worrying dispute pattern.

The week-1 trust-killing failure mode is overconfident judgment. If the agent says "refund the buyer" or "the seller is lying" from partial data, ops will stop trusting it immediately. I would prevent that by forcing every output to include human-review fields, confidence, evidence used, and draft-only messages. The agent can recommend the next evidence-gathering step, but the human owns the decision.

### c. What would you ship in week 1?

I would ship one API endpoint and one internal review format:

- Input: order ID, buyer/seller messages, order value, tracking status, buyer refund count, seller rating, seller open disputes, and submitted timestamp.
- Output: dispute category, short summary, risk level, next action, buyer draft, seller draft, confidence score, and fields needing human review.

The mock data should be deliberately ugly: typo-heavy messages, missing ETA, stale tracking, high-value orders, repeated buyer refunds, and sellers with strong ratings but several open disputes. I would not build refund automation, carrier lookups, attachment parsing, or a full dispute inbox in week 1.

### d. How would you measure whether it worked?

Leading metric: percentage of disputes where the reviewer accepts the category and risk level without editing.

Lagging metric: reduction in median time from dispute open to first human-approved response.

Trust metric: percentage of reviewed cases where ops agrees that the missing-evidence list was complete and did not imply facts the system could not know.

## Agent 2: Support Lead

### a. What should this agent do on day 1?

Day-1 workflow: a seller emails, "My payot is wrong again. Can someone check the depsoit?" The ticket has a seller ID and payout ID, but the expected amount and received amount are missing. A human support person could spend several minutes figuring out whether this is finance, account status, or general support.

The Support Lead should classify it as a payout question, identify required source fields, flag missing payout amounts, mark human approval as required, and draft a safe reply:

"Thanks for reaching out. I am checking the payout record, scheduled date, and expected amount so our team can explain the difference clearly. We still need the expected payout amount and received amount."

It should also handle the other week-1 ticket classes: late delivery, refund status, account issue, and listing problem. The goal is not to answer everything. The goal is to route the ticket correctly, write a safe first draft, and show what information is missing.

### b. What would make it genuinely useful instead of ignorable?

Support teams ignore AI when it writes beautiful nonsense. This agent is useful if it is boring in the right way: correct category, useful internal summary, safe draft, and no invented status.

The trust-killing failure mode is unsupported claims: "your payout has been sent," "your refund was processed," or "your account is fixed" when Lighthouse has no source data proving that. I would prevent it with category-specific required fields and human approval rules. Payout and account tickets should require human approval by default in week 1. If required fields are missing, the draft should say what the team is checking, not what happened.

### c. What would you ship in week 1?

I would ship one triage endpoint:

- Input: ticket ID, customer role, subject, message, channel, order fields, tracking fields, refund status, payout fields, account status, and listing fields.
- Output: ticket category, priority, internal summary, drafted support reply, required source fields, missing information, confidence score, and human approval requirement.

I would tune only five ticket types in week 1: payout question, late delivery, refund status, account issue, and listing problem. I would explicitly cut sentiment scoring, multi-turn conversation memory, help-center article recommendations, and auto-send. The week-1 agent should help the human move faster, not pretend to be the support team.

### d. How would you measure whether it worked?

Leading metric: percentage of tickets where the first assigned category matches the human's final category.

Lagging metric: reduction in median first-response drafting time for the five supported ticket types.

Trust metric: reviewer score on whether the drafted reply avoided unsupported claims.

## Agent 3: Operator

### a. What should this agent do on day 1?

Day-1 workflow: at 9 a.m., the ops lead sends Lighthouse a batch of recent orders, sellers, listings, payouts, and open disputes. The Operator returns a morning digest with the top issues:

- High-value order with stale tracking and no ETA.
- Dispute open for four days with no reviewer action.
- Seller with a 4.8 rating but five open disputes.
- Live listing missing images, category, description, and shipping profile.
- Payout where expected and actual amounts differ by $175.

The digest should pick the highest priority item, explain why each alert is actionable, recommend the next human step, and list noisy records it ignored. For example, it should ignore delivered orders, closed disputes, draft listings, and payout differences under $1.

The Operator should feel like a good ops lead wrote the morning note: "Start here, here is the evidence, here is what not to worry about yet."

### b. What would make it genuinely useful instead of ignorable?

It is useful if it suppresses noise. A small team does not need another dashboard full of red badges. It needs a prioritized worklist where every alert has IDs, evidence, and a clear human action.

The week-1 trust-killing failure mode is alert fatigue. If the Operator flags every late package, every incomplete draft listing, and every tiny payout rounding difference, the team will stop reading it by Wednesday. I would prevent that with explicit thresholds, closed-record suppression, ignored/noisy item explanations, and no automatic escalation.

### c. What would you ship in week 1?

I would ship one morning digest endpoint:

- Input: batch of orders, sellers, listings, payouts, disputes, and run timestamp.
- Output: digest title, top issues, recommended actions, highest priority item, ignored/noisy items, and trust notes.

The detectors should cover stale tracking, unresolved disputes, risky sellers, missing live listing data, and payout anomalies. I would not build live dashboards, recurring jobs, Slack posting, seller scoring models, or payout-hold automation in week 1. The digest can be manually triggered from API docs or a simple script.

### d. How would you measure whether it worked?

Leading metric: percentage of digest alerts ops marks as actionable.

Lagging metric: reduction in high-priority issues older than two business days.

Trust metric: alert dismissal reason rate, especially "already known," "wrong evidence," and "not important."

## Week-1 Technical Design

### Data model

I would keep the data model boring and close to marketplace operations:

- `DisputePayload`: order ID, buyer ID, seller ID, buyer/seller messages, order value, tracking status, buyer refund count, seller rating, seller open disputes.
- `SupportTicketPayload`: ticket text, customer role, order fields, tracking fields, refund status, payout fields, account status, listing fields.
- `OperatorBatchPayload`: arrays of recent orders, sellers, listings, payouts, and disputes.

Responses should be structured, not free-form chat. Each agent returns category, summary, recommendation, confidence, and human-review flags. That makes the output testable and keeps the human approval boundary visible.

### Integration points

Week 1 is API-only. The prototype exposes:

- `GET /mock/dispute`
- `GET /mock/support-ticket`
- `GET /mock/operator-batch`
- `POST /agents/dispute-handler/analyze`
- `POST /agents/support-lead/triage`
- `POST /agents/operator/digest`

Real integration points for a later week are the marketplace admin database, helpdesk, payment ledger, carrier/tracking provider, and internal notification channel. I would not touch those in week 1 unless the customer already has clean read-only exports. Manual CSV/API payloads are enough to prove the workflow.

### Where the LLM call sits

The deterministic rules should compute safety-critical facts first: missing fields, stale tracking, payout mismatch, conflicting messages, human approval requirement, and alert thresholds.

The LLM call should sit behind one function, `generate_structured_recommendation(context)`, after the facts are assembled. Its job later would be better summarization, clearer message drafts, and cleaner prioritization language. It should not decide whether money moves, a seller is suspended, or a customer message is sent.

### Evaluating output quality

Before using it live, I would run a small evaluation set:

- 15 disputes across delivery, damaged item, not-as-described, and refund cases.
- 25 support tickets across payout, delivery, refund, account, and listing issues.
- 10 operator batches with known stale tracking, payout mismatch, closed-record noise, and missing listing data.

Each output gets reviewed for category correctness, evidence completeness, draft safety, actionability, and confidence calibration. I would track where reviewers edit the output. Edits are the fastest week-1 learning signal.

### Prototype

I built the bonus prototype as a FastAPI slice rather than a one-file sketch because the assignment's constraints map cleanly to request models, agent functions, mock data, and tests. It is still intentionally lightweight: no LLM key, no external services, deterministic heuristics, realistic mock payloads, and human-in-the-loop responses only.

The prototype tests the three most important week-1 trust cases:

- Stale tracking produces a high-priority Operator alert.
- Dispute with missing tracking proof requires human review.
- Support ticket with missing payout fields requires human approval.

## What I Would Not Build

I would not build the other seven agents in this pilot slice. Engineer, product manager, growth, QA, chief of staff, performance marketer, and researcher may matter later, but they do not relieve the 3-person ops team as directly in week 1.

I would not build auto-refunds, auto-sent support replies, payout holds, seller suspensions, live Slack alerts, or production integrations. Those are exactly the actions that can destroy trust if the first week is wrong.

I would not build a general chat surface. A blank box makes the demo feel flexible but makes quality hard to measure. Structured workflows are less glamorous and much easier to trust.

I would not train or fine-tune a model. The first useful version can be rules plus structured outputs. Once the workflow is trusted, an LLM can improve writing and synthesis inside the same safety boundaries.
