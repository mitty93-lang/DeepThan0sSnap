# ToolReceipt v0.1.0

DS-CAP-03-02 Anthropic Messages API compatibility. Audit the local, saved messages array for client tool-call and result lineage. This is useful when a saved integration transcript appears to lose a returned record, repeat an ID, or report a tool error. The receipt preserves message/block coordinates and outcome without copying input arguments, tool names or results. It never calls any saved tool, contacts a provider, or executes the supplied transcript.

    python toolreceipt.py example.json
    python qualify.py

Client tool-use and tool-result rules are based on the [official Messages reference](https://platform.claude.com/docs/en/api/messages/create). The self-contained original fixture uses fictional library lookups. The independently declared result pairs resolve reverse-order returns correctly by ID and retain an explicit reported failure. Exit 0 means matched, 1 means transcript ended with outstanding calls, and 2 means an invalid or unsupported transcript. Only ordinary text and client tool-use/results are accepted. Server-side tools, streaming events, thinking, images, provider credentials, real tool execution and full API parity are out of scope. MIT; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
