# Harness comparison attempt

Date: 2026-12-10. All tools received the same prompt and were run from the project directory. The request was read-only and instructed each harness not to alter files. Each invocation had a hard 60-second process timeout. These runs did not produce comparable chemistry answers, so no route/condition/yield quality comparison is possible.

| Harness | Installed version | Connected model | Skill identity | Outcome | Output / failure |
|---|---|---|---|---|---|
| OpenCode | 1.19.5 | Not identifiable from the timed-out run | No project Skill file was found in `.agents/skills/gefitinib-synthesis-report`, `skill/gefitinib-synthesis-report`, or `.opencode/skills/gefitinib-synthesis-report`; hash unavailable | 60-second timeout; process tree terminated | `opencode_attempt.log`; no response payload was captured. |
| Pi | 1.8.0 | Configured `models/gemini-4-argon` | Same absent project Skill file; hash unavailable | Failed, exit code 1 | `pi_attempt.log` reports provider 404: configured model is no longer available to new users. |
| Feynman | 0.5.80 | `deep-research-pro-preview` | Same absent project Skill file; hash unavailable | Failed, exit code 1 | `feynman_attempt.log` reports provider 429: free-tier quota limit is zero/exceeded. |

Shared prompt and timestamps are in `attempt_status.json`; raw process output is in the per-harness logs. No 401/503 was observed. The Pi and Feynman provider errors ended immediately. OpenCode returned no response within its permitted window.

## Controls and limitations

- Controlled: working directory, user prompt, task scope, read-only instruction, and maximum runtime.
- Uncontrolled/unknown: provider/model for OpenCode; model/API settings differed for Pi and Feynman; authentication/quota state; hidden system prompts, tool permissions, installed plugins and model versions behind any provider aliases.
- The project-specific Skill directory was empty in the inspected locations, so no common Skill could be hashed or claimed as shared.
- Because only errors or timeout were returned, this is an availability/configuration comparison, not an answer-quality comparison. No substitute or simulated model outputs were created.
