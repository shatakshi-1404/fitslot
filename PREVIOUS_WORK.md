# Previous work: Voxera

An AI customer-support and voice agent. Repository: https://github.com/shatakshi-1404/voxera

## Decision: the graph, not the LLM, decides which tools run
Code:
[`backend/app/agents/graph.py`](https://github.com/shatakshi-1404/voxera/blob/main/backend/app/agents/graph.py),
[`backend/app/tools/support_tools.py`](https://github.com/shatakshi-1404/voxera/blob/main/backend/app/tools/support_tools.py)

The agent can cancel orders and create refund requests. In Voxera the LLM only classifies the
message and words the reply. A LangGraph state machine routes to the tool (`route_after_intent`),
account actions require identity verification first, and cancel or refund wait for the customer to
confirm (`pending_action`, executed in `action_node`). Each tool checks ownership again in the
backend.

## Alternative
Give the LLM tool-calling access and let it choose the tools and arguments.

## Trade-offs
| | Explicit graph (chosen) | LLM chooses tools |
|---|---|---|
| Safety | A prompt injection cannot pick a tool directly | Depends on prompt and per-tool guards |
| Testing | Routes are ordinary code paths | Behaviour varies between runs |
| Flexibility | Each new capability needs a node and a route | Handles unplanned requests better |
| Without an LLM | Heuristic intent and fallback replies still work | Agent stops working |

The LLM still influences routing through the intent label, so a wrong classification can start the
wrong flow. Verification, confirmation and backend checks limit what that can do.

## Why
Refunds and cancellations should be predictable and auditable, so I accepted less flexibility.
