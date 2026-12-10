# NN — Project Title

**State the research question here, as a question, in bold.**

---

## Why this matters

What downstream decision depends on the answer. One or two paragraphs.

## The problem

Set it up precisely. Use maths where maths is clearer than prose.

## The method

What you did, and — more importantly — the choices that could have gone the
other way, with the reason they did not.

## Results

Embed the main figure from `outputs/`, e.g. `![Main result](outputs/main_result.png)`.

| | Metric |
|---|---|
| Baseline (name it) | |
| **This method** | |

Compare against what a practitioner would actually do, not a strawman.

## Limitations

Mandatory and specific. Where the method underperforms, say so.

## Next steps

The single highest-value extension, and why.

## Reproduce

```bash
cd projects/NN-project-name
python run_analysis.py
pytest tests/ -v
```

## References
