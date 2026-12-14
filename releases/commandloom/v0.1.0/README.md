# CommandLoom v0.1.0

Turn a reviewed collection of reusable writing and review prompts into an OpenCode project command pack. Teams can keep prompts in one JSON file, inspect predictable Markdown output, and choose which commands to adopt.

```sh
python commandloom.py example.json .
python -m unittest -q
```

The first command returns a fresh staging directory containing `.opencode/commands/docs/review.md` and `.opencode/commands/release-notes.md`. Review the files, then copy selected files into an approved project's `.opencode/commands/` directory. OpenCode documents nested names such as `/docs/review` in its [native command format](https://opencode.ai/docs/commands/). This release verifies the generated format against the published contract; it does not launch OpenCode or submit a prompt.

Each command has a description and static prompt text. Lowercase names support up to four path segments. No agent, model, background task, shell, file substitution or argument expansion is generated. The static input profile rejects `$`, `@`, and `!` in prompts to prevent accidents with native expansions. It stages rather than changes any existing project, and does not configure providers or permissions.

Python 3.10+, no dependencies. Package is one initial offline OpenCode prompt workflow for **DS-CAP-06-09, Named coding-product integrations**. Does not cover CodeBuddy/WorkBuddy, model access, or runtime behavior. MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
