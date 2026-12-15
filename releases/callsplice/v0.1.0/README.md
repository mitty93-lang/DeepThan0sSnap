# CallSplice v0.1.0

Review proposed structured tool calls from a saved Chat Completions SSE stream. CallSplice rebuilds interleaved calls by choice and tool index, verifies terminal markers and argument JSON, and returns a digest receipt or a readable argument review. It never invokes the named functions or connects to a provider.

```sh
python callsplice.py example.sse
python callsplice.py example.sse --include-arguments
```

The original example splits two benign proposed calls across several events, retains argument ordering and restores the studio and weekday inputs. It is a protocol fixture, not an actual provider recording. Capture text is bounded to 8 MiB. By default only names, call IDs, exact argument byte counts and hashes are emitted, not argument bodies. A terminal marker without completed choice reasons is not accepted. Legacy function-call deltas, mixed IDs, repeated identities, trailing events and ambiguous argument objects are rejected. This targets OpenAI-format Chat Completions tool deltas, not Responses API events. Tool proposal validity does not authorize execution.

Python 3.11+, standard library only. Verify with `python -m unittest -v` and rebuild using `python package.py ../CallSplice.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
