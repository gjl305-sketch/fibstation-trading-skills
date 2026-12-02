# Greeting Frequency Issue and Fix

## Issue
Hermes was sending unsolicited "hello" messages repeatedly during sessions, causing user frustration and noise in the communication channel.

## Root Cause Analysis
1. **Self-improvement/boot protocol**: The agent's self-improvement cycle was triggering greetings on every startup/proactive cycle
2. **Misconfigured cron/notification**: Potential heartbeat triggers sending unsolicited greetings
3. **Session multiplicity**: Multiple concurrent sessions each sending their own greetings

## Evidence from Session
- User observed: "you keeps sending hellos" and "there have been to new hello messages after this one"
- User pointed out: "the first 'hello' was not them and that the second 'hello' was from hermes"
- User noted: "there have been new hello messages after the one on 2026-08-05 at 05:40:36"

## Fix Applied
1. **Created communication protocols skill**: Established clear rules for greeting frequency
2. **Core rule**: Send unsolicited greetings ONLY once per session at conversation start
3. **Verification requirement**: Wait for explicit user input before responding after initial greeting
4. **Elimination of noise**: No periodic or repeated hello messages permitted

## Verification Steps
1. Check session logs for unsolicited hello messages
2. Verify only one greeting sent at session start (via prefill_boot.md or equivalent)
3. Confirm no cron jobs or scheduled tasks sending hello messages
4. Ensure agent awaits user initiation after initial greeting

## Prevention
- Load `comm-protocols` skill on boot via skill curator
- Review cron/jobs for any greeting-related entries
- Monitor session logs for repeated hello patterns
- Apply verification-first principle: always check actual behavior vs. expected

## Related Files
- `prefill_boot.md` - Session boot protocol (should contain only one greeting)
- `shared-notes.md` - Cross-agent communication (check for greeting spam)
- `personal.md` - Agent identity (verify session summary format)