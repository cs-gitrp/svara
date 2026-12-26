# ADR 0005: A stateless MCP server with MCP Apps, OAuth 2.1 and CIMD

**Status:** accepted (planning), 24 Dec 2026

## Context

Chandan asked for an MCP server so assistants (Claude, ChatGPT) and DAW workflows can use Svara. MCP spec 2026-07-28
supports stateless Streamable HTTP; MCP Apps (`io.modelcontextprotocol/ui`, `ui://` resources served as
`text/html;profile=mcp-app` in sandboxed iframes) let a tool return an interactive UI.

## Decision

- Stateless Streamable HTTP: no session affinity, any pod serves any request; long jobs return `job_id` and are polled
  with `get_job`.
- OAuth 2.1 + PKCE with Client ID Metadata Documents for client identity; per-tool scopes; a limited anonymous mode.
- Audio enters by `create_upload` (pre-signed URL) or a short base64 clip; never a YouTube/streaming URL.
- Tools always return sets for recognisers (`detect_raga` never returns a bare label), plus a `ui://` resource where an
  interactive view helps (ladder, taal wheel, score, compare).
- MCP Apps UIs are single-file bundles that use `postMessage` instead of SharedArrayBuffer (host iframes are not
  cross-origin isolated); live mic listening stays in the Svara app.
- DAW integration is through exports and documented recipes with community DAW MCP servers, not our own DAW code in v1.

## Consequences

- Horizontal scaling and canaries are simple (HPA, Argo Rollouts).
- The same tool schemas back WebMCP and the public API.
- Host support for MCP Apps and audio playback in iframes must be verified per host; text fallbacks always exist.
