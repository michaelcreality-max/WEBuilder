# AI Training Data

This directory is intentionally lightweight in git. Build synthetic website-building datasets locally with:

```bash
python scripts/build_curriculum.py \
  --config ./configs/training/agentic.json \
  --output-dir ./data/generated
```

Each generated JSONL row contains:

- `prompt`
- `target`
- `mode`
- `site_type`
- `tone`
- `html`
- `css`
- `js`
- `spec`

The curriculum is optimized around website-building briefs, conversion goals, revenue-driving sections, and the unique behavior expected from Agentic, Regular, and Efficiency modes.
