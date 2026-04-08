---
title: Support Ticket OpenEnv
emoji: "🤖"
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
---

# support_ticket_env

## Environment Overview and Motivation

`support_ticket_env` is a lightweight, deterministic support-operations environment for evaluating agents on ticket triage and first-response behavior. The environment models a compact but realistic customer-support workflow: classify the issue, set urgency, route it to the right team, decide whether to escalate, and draft a useful reply.

The motivation is to provide a benchmark that is simple enough to run on constrained hackathon hardware while still exercising several core agent skills at once:

- structured classification
- urgency estimation
- routing and escalation decisions
- concise, safe customer communication
- reward shaping with visible partial progress

Because the environment is deterministic, the same action on the same task always produces the same reward and state transition. That makes it well suited for reproducible local testing, offline grading, and hackathon submissions.

## Action Space

Each `step()` call expects a typed `SupportAction` with five fields:

- `category`: one of `account_access` or `billing`
- `priority`: one of `low`, `medium`, `high`, or `urgent`
- `team`: one of `auth_support`, `billing_ops`, or `vip_support`
- `escalate`: `true` or `false`
- `reply`: a free-form draft response string

At the API layer, the same fields are sent to `POST /step` as JSON.

## Observation Space

`reset()` and `step()` return a `SupportObservation` containing:

- `task_id`
- `difficulty`
- `title`
- `objective`
- `customer_tier`
- `subject`
- `message`
- `steps_taken`
- `max_steps`
- `allowed_categories`
- `allowed_priorities`
- `allowed_teams`

The mutable internal environment state is exposed separately through `state()` and `GET /state`. It includes reward history, best-so-far component scores, the last action, cumulative score, repetition tracking, and completion status.

## Task Descriptions and Difficulty

The environment ships with three deterministic tasks:

| Task ID | Difficulty | Scenario | What the agent needs to handle |
| --- | --- | --- | --- |
| `forgot_password` | Easy | A standard user cannot log in after forgetting their password. | Basic account-access triage and a practical reset-oriented reply. |
| `payment_deducted_subscription_not_active` | Medium | A user was charged, but the subscription did not activate. | Billing classification, stronger urgency, routing, escalation, and a reply that addresses activation or refund handling. |
| `vip_locked_out_before_meeting` | Hard | A VIP user is locked out right before an important meeting. | High-stakes access triage with urgent priority, VIP routing, escalation, and an immediate, confidence-building response. |

## Reward Model

Rewards are incremental and capped so total score stays within `0.0` to `1.0` per episode.

Positive reward components:

- correct classification
- correct priority
- correct team routing
- correct escalation decision
- useful reply drafting based on expected keyword coverage

Penalties:

- invalid action penalty
- repetitive action penalty
- destructive or unsafe reply penalty

An agent can improve over multiple steps, but it only receives credit for new progress relative to the best score already achieved in the current episode.

## Setup and Usage

### Local Python Setup

```bash
pip install -e .
```

### Run the FastAPI Server Locally

```bash
uvicorn support_ticket_env.api.server:app --host 0.0.0.0 --port 7860
```

Useful endpoints:

- `GET /health`
- `GET /tasks`
- `POST /reset`
- `GET /state`
- `POST /step`

Example local session:

```bash
curl -X POST http://127.0.0.1:7860/reset \
  -H "Content-Type: application/json" \
  -d "{\"task_id\":\"forgot_password\"}"

curl -X POST http://127.0.0.1:7860/step \
  -H "Content-Type: application/json" \
  -d "{\"category\":\"account_access\",\"priority\":\"medium\",\"team\":\"auth_support\",\"escalate\":false,\"reply\":\"I will send a password reset link and verify identity before restoring access.\"}"
```

### Run the Hackathon Submission Script

The root-level `inference.py` is a deterministic submission runner. It instantiates `OpenAI`, reads runtime settings from environment variables, resets the environment once, and emits one submission-formatted episode log with `[START]`, `[STEP]`, and `[END]`.

Environment variables:

- `API_BASE_URL` with a default of `https://router.huggingface.co/v1`
- `MODEL_NAME` with a default of `meta-llama/Llama-3.1-8B-Instruct`
- `HF_TOKEN` with no default and required at runtime

Run it with:

```bash
HF_TOKEN=your_token_here python inference.py
```

## Docker Build and Run

Build the image:

```bash
docker build -t support-ticket-env .
```

Run the API container locally:

```bash
docker run --rm -p 7860:7860 support-ticket-env
```

Run it on a different port:

```bash
docker run --rm -e PORT=8000 -p 8000:8000 support-ticket-env
```

Smoke test the running container:

```bash
curl http://127.0.0.1:7860/health
```

## Hugging Face Space Deployment Notes

This repository is set up to work well as a Docker Space:

- The README includes the `sdk: docker` and `app_port: 7860` front matter expected by Docker Spaces.
- The container binds to `0.0.0.0` and respects `PORT`, defaulting to `7860`.
- The Dockerfile runs as a non-root user with UID `1000`, which helps avoid common Spaces permission issues.
- Runtime secrets and variables such as `HF_TOKEN`, `API_BASE_URL`, and `MODEL_NAME` should be configured in the Space Settings.
- If you enable persistent storage, use `/data` for persisted runtime files. Otherwise, assume filesystem writes are ephemeral across restarts.
- Each git push to the Space repository triggers a rebuild and restart.

Recommended deployment flow:

1. Create a new Hugging Face Space with the Docker SDK.
2. Push this repository to the Space.
3. Add any required runtime secrets or variables in Space Settings.
4. Wait for the build to complete, then test `/health`, `/tasks`, and `/reset`.

## Baseline Performance

The included `inference.py` acts as a deterministic sanity-check baseline. It emits the expected gold action for each of the three current tasks, so on the current environment definition its expected performance is:

For the default deterministic episode selected by `reset()`, the expected submission output characteristics are:

- steps: `1`
- rewards list: `1.00`
- final success: `true`

The same gold-action pattern also reaches `1.00` on each of the three built-in tasks when those tasks are evaluated individually through the environment or API.

This baseline is intentionally optimistic and mainly serves as a wiring check for the environment, reward logic, and submission log format.
