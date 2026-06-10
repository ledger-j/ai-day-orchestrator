# Token price table

Per 1,000 tokens in USD, treated as roughly equal to EUR for planning. Source of truth
for the Financial Engineer agent. Update when providers change rates.

| Tool id | Input /1k | Output /1k | Peak x | Role |
| --- | --- | --- | --- | --- |
| claude_opus | 0.005 | 0.025 | 1.7 | hardest reasoning, agentic orchestration |
| claude_sonnet | 0.003 | 0.015 | 1.7 | core complex coding, multi file edits |
| claude_haiku | 0.001 | 0.005 | 1.7 | cheap Claude, light agentic glue |
| gemini_flash | 0.0003 | 0.0025 | 1.0 | cheapest standardised coder |
| deepseek_v4flash | 0.00014 | 0.00028 | 1.0 | library and package structure |
| deepseek_v4pro | 0.00174 | 0.00348 | 1.0 | harder reasoning at low cost |
| perplexity_sonar | 0.001 | 0.001 | 1.0 | research, current facts, citations |
| kimi_2_6 | 0.0006 | 0.0025 | 1.0 | benchmark and second opinion coder |
| free_models | 0 | 0 | 1.0 | non critical drafts, scaffolds |

Caching levers: Claude prompt cache about 90 percent off input, DeepSeek cache hit about
98 percent off, Gemini and Claude batch 50 percent off. Reuse stable context to cut
tokens by about 40 percent.
