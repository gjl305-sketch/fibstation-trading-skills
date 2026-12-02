---
name: cloudflare-agents
description: Build, deploy, and debug AI agents on Cloudflare using the Agents SDK (TypeScript). Covers Agent class, Durable Objects, state sync, WebSockets, scheduling, MCP, chat agents, patterns (prompt chaining/routing/parallelization/orchestrator-workers), memory/sessions, voice agents, and sub-agents. Use when building any Cloudflare Workers-based agent or MCP server.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [cloudflare, agents, durable-objects, MCP, workers, TypeScript, AI, WebSocket]
    homepage: https://developers.cloudflare.com/agents/
    related_skills: [cloudflare-pages-deploy]
prerequisites:
  npm: [wrangler]
---

# Cloudflare Agents SDK

Build stateful AI agents on Cloudflare Workers. Each agent runs on a Durable Object — a stateful micro-server with its own SQLite database, WebSocket connections, and scheduling. Deploy once, scale to millions of instances globally.

**Full docs**: https://developers.cloudflare.com/agents/
**MCP docs index**: https://developers.cloudflare.com/agents/llms.txt

## When to Use

- Building AI chat agents with persistent memory
- Creating stateful WebSocket-based applications
- Deploying remote MCP servers
- Multi-agent orchestration with sub-agents
- Scheduled/cron tasks that wake agents on demand
- Voice agents with STT/TTS
- Any Workers-based agent requiring state persistence

## Quick Start

```bash
npx create-cloudflare@latest --template cloudflare/agents-starter
cd agents-starter && npm install
npm run dev
```

No API keys required — uses Workers AI by default. Swap in OpenAI, Anthropic, Gemini, or any provider.

## Architecture

```
Agent (TypeScript class)
  └─ Durable Object (per-instance micro-server)
       ├─ SQLite database (embedded, per-instance)
       ├─ WebSocket connections (hibernation-aware)
       ├─ State sync (real-time to all clients)
       ├─ Scheduling (alarms, cron, intervals)
       └─ AI model calls (Workers AI, OpenAI, etc.)
```

**Mental model**: Define a TypeScript class, give each real-world thing a stable name, route requests/WebSocket connections to that named instance. Instance wakes on demand, does work, hibernates when idle.

## Core API

### Agent Class

```typescript
import { Agent, routeAgentRequest } from "agents";

export class MyAgent extends Agent<Env, State> {
  initialState = { count: 0 };

  onStart() { /* instance wakes up */ }
  onRequest(request) { /* HTTP request */ }
  onConnect(connection, ctx) { /* WebSocket connected */ }
  onMessage(connection, message) { /* WebSocket message */ }
  onClose(connection, code, reason, wasClean) { /* disconnected */ }
  onEmail(email) { /* inbound email */ }
  onStateChanged(state, source) { /* state changed */ }
}

export default {
  async fetch(request: Request, env: Env) {
    return (
      (await routeAgentRequest(request, env)) ||
      new Response("Not found", { status: 404 })
    );
  },
} satisfies ExportedHandler<Env>;
```

### Core Properties

| Property | Type | Description |
|----------|------|-------------|
| `this.env` | Env | Environment variables and bindings |
| `this.ctx` | ExecutionContext | Execution context for the request |
| `this.state` | State | Current persisted state |
| `this.sql` | Function | Execute SQL queries on embedded SQLite |

### Routing

URL pattern: `https://your-worker.dev/agents/{agent-name}/{instance-name}`

| URL | Agent Class | Instance |
|-----|-------------|----------|
| /agents/counter/user-123 | Counter | user-123 |
| /agents/chat-room/lobby | ChatRoom | lobby |

Class names auto-convert to kebab-case: `MyAgent` → `/agents/my-agent/...`

### Callable Methods

Methods marked with `@callable()` become typed RPC over WebSocket:

```typescript
import { Agent, callable } from "agents";

export class CounterAgent extends Agent<Env, { count: number }> {
  initialState = { count: 0 };

  @callable()
  increment() {
    this.setState({ count: this.state.count + 1 });
    return this.state.count;
  }
}
```

Client: `agent.stub.increment()`

### State Management

```typescript
// Define defaults
initialState = { players: [], score: 0, status: "waiting" };

// Update state (syncs to all connected clients)
this.setState({ ...this.state, score: this.state.score + 1 });

// React to changes
onStateChanged(state, source) {
  if (source !== "server") { /* client updated */ }
}
```

State is **persistent** (SQLite), **synchronized** (WebSocket broadcast), **bidirectional**, **type-safe**, and **thread-safe**.

### SQL API

```typescript
this.sql`CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, name TEXT)`;
this.sql`INSERT INTO users (id, name) VALUES (${id}, ${name})`;
const users = this.sql<User>`SELECT * FROM users WHERE id = ${id}`;
```

### Scheduling

```typescript
// Delayed (seconds)
await this.schedule(60, "sendReminder", { message: "Check email" });

// Specific time
await this.schedule(new Date("2025-02-01T09:00:00Z"), "sendReminder", {});

// Cron
await this.schedule("0 8 * * *", "dailyDigest", { userId: "123" });

// Interval (every 30 seconds)
await this.scheduleEvery(30, "checkStatus", {});

// Manage schedules
await this.getScheduleById("schedule-id");
const schedules = await this.listSchedules();
```

## Chat Agents

`AIChatAgent` provides streaming AI chat with automatic message persistence:

```typescript
// Server
import { AIChatAgent } from "@cloudflare/ai-chat";
import { createWorkersAI } from "workers-ai-provider";
import { streamText, convertToModelMessages } from "ai";

export class ChatAgent extends AIChatAgent {
  async onChatMessage() {
    const workersai = createWorkersAI({ binding: this.env.AI });
    const result = streamText({
      model: workersai("@cf/zai-org/glm-4.7-flash"),
      messages: await convertToModelMessages(this.messages),
    });
    return result.toUIMessageStreamResponse();
  }
}
```

```tsx
// Client (React)
import { useAgent } from "agents/react";
import { useAgentChat } from "@cloudflare/ai-chat/react";

function Chat() {
  const agent = useAgent({ agent: "ChatAgent" });
  const { messages, sendMessage, status } = useAgentChat({ agent });

  return (
    <div>
      {messages.map((msg) => (
        <div key={msg.id}>
          <strong>{msg.role}:</strong>
          {msg.parts.map((p, i) => p.type === "text" ? <span key={i}>{p.text}</span> : null)}
        </div>
      ))}
      <form onSubmit={(e) => { e.preventDefault(); sendMessage({ text: e.target.input.value }); }}>
        <input name="input" />
        <button disabled={status !== "ready"}>Send</button>
      </form>
    </div>
  );
}
```

### Wrangler Config for Chat

```jsonc
{
  "ai": { "binding": "AI" },
  "durable_objects": {
    "bindings": [{ "name": "ChatAgent", "class_name": "ChatAgent" }]
  },
  "migrations": [{ "tag": "v1", "new_sqlite_classes": ["ChatAgent"] }]
}
```

**Critical**: `new_sqlite_classes` migration is required for AIChatAgent.

## Patterns (Anthropic-style)

### Prompt Chaining

Sequential LLM calls where each processes the previous output:

```typescript
const { text: copy } = await generateText({ model, prompt: `Write copy for: ${input}` });
const { object: quality } = await generateObject({
  model,
  schema: z.object({ hasCallToAction: z.boolean(), emotionalAppeal: z.number() }),
  prompt: `Evaluate: ${copy}`,
});
if (!quality.hasCallToAction || quality.emotionalAppeal < 7) {
  // Regenerate with feedback
}
```

### Routing

Classify input, route to specialized handlers:

```typescript
const { object: classification } = await generateObject({
  model,
  schema: z.object({ type: z.enum(["general", "refund", "technical"]) }),
  prompt: `Classify: ${query}`,
});
const handler = { general: generalAgent, refund: refundAgent, technical: techAgent }[classification.type];
```

### Parallelization

Run multiple independent LLM calls simultaneously:

```typescript
const [securityReview, performanceReview, maintainabilityReview] = await Promise.all([
  generateObject({ model, system: "Security reviewer", prompt: code }),
  generateObject({ model, system: "Performance reviewer", prompt: code }),
  generateObject({ model, system: "Maintainability reviewer", prompt: code }),
]);
```

### Orchestrator-Workers

Central orchestrator delegates to specialized sub-agents:

```typescript
// Orchestrator
const plan = await generatePlan(task);
const results = await Promise.all([
  subAgent1.execute(plan.step1),
  subAgent2.execute(plan.step2),
]);
return aggregate(results);
```

## MCP Integration

### Build Remote MCP Server

```typescript
import { McpAgent } from "agents/mcp";
import { z } from "zod";

export class MathMcp extends McpAgent {
  server = new McpServer({ name: "Math", version: "1.0.0" });

  async init() {
    this.server.tool(
      "add", "Add two numbers",
      { a: z.number(), b: z.number() },
      async ({ a, b }) => ({ content: [{ type: "text", text: String(a + b) }] })
    );
  }
}
```

### MCP Client (connect to external servers)

```typescript
import { McpClient } from "agents/mcp-client";

const client = new McpClient({ serverUrl: "https://mcp.example.com/mcp" });
await client.connect();
const tools = await client.listTools();
const result = await client.callTool("search", { query: "hello" });
```

### MCP Tool Best Practices

- Build focused tools optimized for specific user goals (fewer > many)
- Write clear descriptions — the LLM reads them to decide when/how to call
- Use Zod for input validation
- Set `isError: true` for tool failures so LLM can decide how to proceed
- Deploy scoped MCP servers (one per concern) to reduce over-privilege

## Memory & Sessions

```typescript
import { Session } from "agents/experimental/memory/session";

// Conversation history
await session.appendMessage({ id: "user-1", role: "user", parts: [{ type: "text", text: "Hello" }] });
const history = await session.getHistory();
const results = await session.search("keyword", { limit: 10 });

// Context memory (injected into system prompt)
const session = Session.create(this).withContext("soul", {
  provider: { get: async () => "You are a helpful assistant." },
});
```

Four context types: **read-only** (system prompt), **writable** (short-term facts), **searchable** (knowledge base), **on-demand** (skills loaded when needed).

## Sub-Agents

```typescript
// Spawn child agent with isolated storage
const child = await this.subAgent("worker-1", WorkerAgent, { task: "analyze data" });
const result = await child.rpc.analyze(data);
await this.abortSubAgent("worker-1");
await this.deleteSubAgent("worker-1");
```

## Durable Execution

Work that survives DO eviction:

```typescript
// Long-running work that persists across hibernation
await this.runFiber(async () => {
  await longRunningTask();
  this.setState({ done: true });
});
```

## Voice Agents

```typescript
import { VoiceAgent } from "agents/voice";

export class MyVoiceAgent extends VoiceAgent {
  async onSpeechRecognition(text: string) {
    // Process transcribed text
    const response = await generateText({ model, prompt: text });
    await this.speak(response.text);
  }
}
```

## Configuration (wrangler.jsonc)

```jsonc
{
  "name": "my-agent",
  "main": "src/index.ts",
  "compatibility_date": "2025-03-07",
  "compatibility_flags": ["nodejs_compat"],
  "durable_objects": {
    "bindings": [
      { "name": "MY_AGENT", "class_name": "MyAgent" }
    ]
  },
  "migrations": [{ "tag": "v1", "new_sqlite_classes": ["MyAgent"] }],
  "ai": { "binding": "AI" },
  "observability": { "enabled": true, "head_sampling_rate": 1 }
}
```

## Limits

| Feature | Limit |
|---------|-------|
| Max concurrent Agents | Tens of millions+ |
| Max state per Agent | 1 GB |
| Compute time per Agent | 30s (refreshed per request/message) |
| Wall clock per step | Unlimited (waiting on DB, LLM, etc.) |
| Max definitions per account | ~250,000+ |
| Scripts per account | 500 |

## Pitfalls

8. **Telegram notification spam from cron jobs** — `sendTelegramNotification` has no dedup. Always use `sendTelegramNotificationOnce` for automated/cron-driven notifications. For position monitors running every minute, batch related messages (e.g., multiple concentration trims) into a single Telegram message and dedupe with a TTL of 3600s or more. See `references/telegram-notify-patterns.md` for code examples.

9. **Renaming a DO class**

2. **Class name → kebab-case routing** — `MyAgent` routes to `/agents/my-agent/...`. Both original and kebab-case work in client code.

3. **State vs Props** — Props are one-time init args (don't persist). State persists across restarts. Use State for anything that needs to survive.

4. **30s compute limit** — Per-request CPU cap refreshes on next request/message. For longer work, use `runFiber()` or `schedule()` to break work into steps.

5. **MCP tool descriptions matter** — The LLM reads them to decide when to call. Vague descriptions = bad tool usage.

6. **`new_sqlite_classes` vs `new_classes`** — SQLite-backed agents need `new_sqlite_classes`, not `new_classes`. Mixing them up causes silent failures.

7. **Renaming a DO class** — Cannot use `new_sqlite_classes` on a renamed class that was previously deployed with `new_classes`. Must use `renamed_classes` migration first:
   ```toml
   [[migrations]]
   tag = "v6"
   renamed_classes = [{ from = "OldName", to = "NewName" }]
   ```
   Error 10074 = "already depended on by existing Durable Objects". The old class MUST still be exported from the Worker.

7. **Wrangler config format** — Use `wrangler.jsonc` (not `wrangler.toml`) for new Agents projects. The prompt spec defaults to JSONC.

8. **Hibernation awareness** — Agents sleep when idle. WebSocket connections survive via hibernation API. Don't hold in-memory state that isn't in `this.state` or SQLite.

## Useful Links

- Quick start: https://developers.cloudflare.com/agents/getting-started/quick-start/
- Build chat agent: https://developers.cloudflare.com/agents/getting-started/build-a-chat-agent/
- Agents API ref: https://developers.cloudflare.com/agents/api-reference/agents-api/
- Patterns: https://developers.cloudflare.com/agents/patterns/
- MCP tools: https://developers.cloudflare.com/agents/model-context-protocol/tools/
- Memory: https://developers.cloudflare.com/agents/concepts/memory/
- Limits: https://developers.cloudflare.com/agents/platform/limits/
- Full docs index: https://developers.cloudflare.com/agents/llms.txt
