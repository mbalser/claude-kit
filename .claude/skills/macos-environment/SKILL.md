---
name: macos-environment
description: Use when launching long-running processes on macOS (background scripts, multi-hour LLM jobs, batch pipelines). Wraps commands in `caffeinate -i` to prevent idle sleep from severing TCP connections — workers can hang well past their httpx timeout otherwise.
when_to_use: When launching a long-running process (multi-minute or longer) on macOS, especially HTTP/LLM workers exposed to idle-sleep TCP severance.
user-invocable: false
---

# macOS Environment

## Long-running processes — wrap in `caffeinate -i`

When the platform is `darwin` (macOS), wrap any background command expected to run for more than a few minutes in `caffeinate -i` to prevent the system from sleeping. The relevant threshold is the user's idle-sleep / screensaver timeout, which is often 1–5 minutes — not 10+. When in doubt, wrap it.

**Symptom.** Workers hang past their timeout when running multi-hour jobs. `httpx` requests appear stuck; logs show no error.

**Cause.** macOS idle sleep severs open TCP connections (notably to remote LLM hosts). The client library is left with half-open sockets; `httpx` may not detect this until well past its timeout — workers can hang indefinitely.

**Fix.** Wrap the command in `caffeinate -i`. The `-i` flag prevents idle sleep specifically (display can still dim). `caffeinate -i` keeps the system awake while the wrapped process runs, then exits cleanly when it finishes — no manual cleanup needed.

```bash
caffeinate -i uv run python your_long_running_script.py \
  > /tmp/run.stdout.log 2> /tmp/run.stderr.log
```

Adding `caffeinate` removes the failure cause rather than just recovering from it after the fact.

## When to add new environment lessons here

Each time the agent (or you) spends meaningful time debugging something that turns out to be the OS, the runtime, or the network rather than your code, append a short note here. Each entry has three parts:

1. **Symptom** — the observable effect that should make a reader recognize the issue next time.
2. **Cause** — the underlying mechanism, in one sentence.
3. **Fix** — the exact command or settings to apply.
