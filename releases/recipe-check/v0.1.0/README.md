# RecipeCheck v0.1.0

## About

RecipeCheck converts ordinary text chat turns to the prompt and token IDs expected by a pinned DeepSeek V4.1 Flash model revision. Serving engineers can verify a client request, reserve output space, and catch oversized prompts before sending them to inference. It also extracts plain assistant text from a completed non-thinking answer. The encoder is local and inspectable; it never opens model weights or calls an inference server.

**DS-CAP-07-04: Prompt encoding and model-specific runtime recipes**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+. Unpack the release, install the tokenizer library, and save the official tokenizer once:

```sh
python -m pip install -r requirements.txt
curl --fail --location 'https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/resolve/08c8657f02291e11b6f6b63e0e16014f8e748518/tokenizer.json' -o tokenizer.json
python prompt_recipe.py encode tokenizer.json messages.json --context-tokens 256 --output-tokens 32
python prompt_recipe.py decode completion.json
```

The example has 35 prompt tokens, reserves 32 output tokens, and fits within 256. Pass `--emit` to include actual prompt text and token IDs. The default reports only counts and hashes. The checksum gate accepts only tokenizer SHA-256 `c90dfa01249db1be4245780a052ede752e1361c612ac6d08e2bdada7d599476b`.

## Supported formats

Use one optional initial system message followed by alternating user and assistant text. The last message must be a user turn. The encoder emits one initial separator and one end marker per completed assistant turn, with automatic tokenizer separators disabled. Markup reserved for model control is rejected from user-supplied content. Check the editable context and output limits against your actual serving configuration; exit 1 means the supplied budget does not fit and exit 2 means invalid input.

The completion parser expects a JSON string containing ordinary non-thinking assistant text followed by exactly one end marker. Think traces, tool calls and images are outside these commands' text format. No inference is performed.

## Verification and credits

Run `RECIPECHECK_TOKENIZER="$PWD/tokenizer.json" python -m unittest -v` for all checks, including four byte-for-byte and token-for-token comparisons to the pinned [official encoder](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/encoding/README.md). The reference encoder was read and run separately during qualification and is not redistributed. The [pinned model repository](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/tree/08c8657f02291e11b6f6b63e0e16014f8e748518) supplies its MIT tokenizer independently; install [Hugging Face Tokenizers](https://pypi.org/project/tokenizers/0.22.2/) separately. Package code is MIT.
