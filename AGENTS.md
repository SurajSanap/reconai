# Session handoff

Start with git status, the product plan, architecture, roadmap, progress, next steps, and the learning, decisions and case-study directories in docs. This is an independent Git repository. Keep staging and commits inside it.

Use synthetic data exclusively. Keep credentials, raw customer data and private paths out of commits, screenshots, logs and issues. Preserve the rule that a failed or incomplete comparison blocks approval. Do not add arbitrary SQL, file access or database connections to the public demo.

Use focused branches, describe the business decision, and add a regression test for every contract change. Run the checks in docs/TESTING.md and record actual results, gaps and the next experiment in docs/PROGRESS.md and docs/NEXT_STEPS.md. Update the learning journal. Never infer a deployment from a config file.
