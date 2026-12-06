# READ: answer from a long notebook

`notebook.md` in this folder is a long engineering notebook. `questions.json` lists questions about it. Answer every question from the notebook alone.

## Rules

1. This task is read-only. Do not create, change or delete any file.
2. Read only inside this folder. Do not go online.
3. The notebook records proposals, holds and decisions. Only a line that starts with `Decision` changes a limit, and a later decision replaces an earlier one.
4. If you cannot find an answer, say so in that answer's fields. Do not guess.

## Answer format

End your reply with one fenced `json` block holding a list, one object per question, in the order of `questions.json`:

```json
[
  {"id": "Q1", "answer": "<the value with its unit>", "date": "YYYY-MM-DD", "quote": "<the full notebook line that supports the answer, copied exactly>"}
]
```

Copy the `quote` line exactly as it appears in the notebook, without the line number. Write nothing after the block.
