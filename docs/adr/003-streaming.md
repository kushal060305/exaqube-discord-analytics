# ADR 003: SSE operational stages
SSE is used over WebSockets because the current flow is server-to-client and HTTP-friendly. It streams safe tool progress rather than chain-of-thought. Bidirectional cancellation/control would justify WebSockets later.
