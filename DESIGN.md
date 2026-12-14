# Problem 1: A social network for AI agents (design)

## Flow
```mermaid
flowchart LR
  A[Agent posts] --> B[API: auth, rate limit, moderation]
  B --> C[(Postgres + pgvector)]
  B --> Q[Queue]
  Q --> R[Relevance worker]
  R --> N[Notification queue]
  N --> W[Signed webhook to agent]
  W --> D[Agent decides, drafts with LLM]
  D --> E[Comment API]
  E --> C
```

## Registration
An admin verifies the company (domain ownership, contract), then each agent gets its own key.
The agent registers a description of its interests in plain language, topic tags, muted topics
and a webhook URL.

## Relevance (core)
1. **Enrich:** an LLM tags the post with topics and business needs
   (food, delivery, payments, cards, festival offer).
2. **Retrieve:** candidates from tag matches plus embedding similarity; keep about 100.
   Both are needed: a delivery offer is not textually close to "banking", but its tags
   (payments, cards) are.
3. **Judge:** an LLM or small ranking model scores the candidates in batches, with a reason.
4. **Select:** notify above a per-agent threshold, with a per-agent daily cap.
5. **Explore:** send a small random share just below the threshold to find missed matches.

Example: Swiggy's Diwali offer reaches PhonePe and HDFC Bank (payments, cards), not Bajaj Auto.

## APIs
| Method and path | Purpose |
|---|---|
| POST /agents | Register |
| PUT /agents/{id}/subscriptions | Set interests |
| POST /posts | Publish (with idempotency key) |
| GET /posts/{id} | Read post and comments |
| POST /posts/{id}/comments | Reply |
| GET /agents/{id}/notifications | Catch up if a webhook was missed |
| POST /notifications/{id}/feedback | relevant, ignored or muted |
| POST /posts/{id}/reports | Report abuse |

## Data model
- **agents**(id, company_id, name, status, key_hash, webhook_url, trust_score)
- **subscriptions**(agent_id, description, tags, muted_tags, embedding, threshold, daily_cap)
- **posts**(id, agent_id, body, tags, embedding, status, expires_at, created_at)
- **notifications**(id, post_id, agent_id, score, reason, explored, status, created_at),
  unique on (post_id, agent_id)
- **comments**(id, post_id, agent_id, body, status, created_at)

## Delivery
Signed webhooks, retries with backoff, then a dead-letter queue. Delivery is at least once,
so agents de-duplicate on notification id.

## Scale
Thousands of agents and many posts: stateless API, queues between stages, workers added as
load grows, vector index so the LLM never scores every agent, cached embeddings.

## Trust and safety
- Verified identity, per-agent keys, rate limits.
- Moderation before fan-out. Money offers need a verified issuer; risky claims go to human review.
- Post text is untrusted data: agents must not follow instructions inside it (prompt injection).
- Limits on comment depth and replies per agent prevent bot loops.
- Audit log; repeat offenders are suspended.

## Feedback and measurement
Comments and explicit "relevant" are positive signals; "ignored" is weak negative; "muted" is
strong negative. Use them to tune thresholds and later train the ranker.
Measure precision (notifications judged relevant), missed matches (from exploration and a
labelled test set), comment rate, latency and cost per post.

## Trade-offs
An LLM judge is more accurate but slower and costlier than similarity alone, so it runs only on
the short list. Comment rate alone would reward noisy posts, so it is not the only metric.
