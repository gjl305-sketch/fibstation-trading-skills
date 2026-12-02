# Cloudflare Workers AI — Streaming Quirks & Debugging

## The ReadableStream Gotcha

When `ai.run()` is called with `stream: true`, the return type is `ReadableStream`, NOT `Response`.
This means:
- No `.ok` property
- No `.status` property  
- No `.text()` method
- No `.body` property (it IS the body)

The stream directly yields `Uint8Array` chunks.

## Chunk Format

CF AI streams newline-delimited JSON. Each line is either:
- `data: {"response": "token text"}\n\n` — token chunk
- Just raw bytes without the `data: ` prefix in some implementations

The `response` field contains the token text, NOT `choices[0].delta.content`.

## Debugging Recipe

If CF AI returns `[DONE]` with no content:
1. Check if `ai.run()` returned a ReadableStream (it probably did)
2. Check if you're parsing `parsed.response` (CF format) vs `parsed.choices[0].delta.content` (OpenAI format)
3. Check if tools were passed — CF AI ignores them and may output tool definitions as text

## Function Calling

CF AI models do NOT support the `tools` parameter. Consequences:
- Passing `tools` causes the model to output JSON tool definitions as literal text
- The `tool_choice` parameter is also ignored
- Only use tools with OpenRouter or other OpenAI-compatible providers

## Verified Working Pattern

```typescript
const stream = await ai.run('@cf/meta/llama-3.1-8b-instruct', {
  messages: [{ role: 'user', content: 'Hello' }],
  stream: true,
  // NO tools parameter
});

if (stream instanceof ReadableStream) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';
    
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || !trimmed.startsWith('data: ')) continue;
      const data = trimmed.slice(6);
      if (data === '[DONE]') continue;
      
      try {
        const parsed = JSON.parse(data);
        if (parsed.response) {
          // CF AI format
          process.stdout.write(parsed.response);
        }
      } catch { /* skip */ }
    }
  }
}
```

## OpenAI-Compatible Models on CF

Some newer CF AI models DO support OpenAI-compatible streaming format with `choices[0].delta.content`. Check the model documentation. The `response` format is the safe default for most models.
