# Contributing

This repository holds the Daraz Clone application and the group's SE3002 Assignment 3 testing work. These are the rules the group follows when adding work to it.

## Branching model

- `main` always holds reviewed, merged work. Nobody pushes feature work straight to `main`.
- Each task gets **one feature branch**, created from an up-to-date `main`. Branch names are listed in [`GROUP_CONTRIBUTIONS.md`](GROUP_CONTRIBUTIONS.md).
- Each branch changes only its own task's folder under `testing/` (for example `testing/task-5-postman/`). It doesn't touch the application code in `app/` or `database/`, or another member's task folder.

```bash
git checkout main
git pull origin main
git checkout -b <branch-name>
```

## Commit message style

- Short, lowercase, imperative: say what the commit does, e.g. `add black-box test case TC-EP-001` or `fix expected total in TC-SB-002`.
- Split a branch's work into **2–4 commits** that each make sense alone (for example setup, helpers, tests), not one giant drop.
- Stage specific paths (`git add testing/task-4-selenium/tests/`), never `git add .` or `git add -A`, so nothing outside the task folder slips in.
- Never commit secrets (`.env`), `node_modules/`, or generated logs and screenshots. The root `.gitignore` excludes them.

## Pull request process

1. Push the branch: `git push -u origin <branch-name>`.
2. Open a pull request into `main`. The PR template asks for a summary, the task, and a checklist.
3. Request a review from at least one other group member.
4. When it's approved, it gets merged. **Ahmad Kazmi (Person B) owns the repository and performs all merges.**
5. Delete the branch after the merge, and `git pull origin main` before starting the next branch.

Use the issue templates to report a defect found during testing (**Defect Report**) or to track a task (**Task Progress**).

## Code of conduct

Be respectful and professional in commits, pull requests, reviews and issues. Review the work, not the person, and keep feedback specific and constructive. Harassment of any kind isn't tolerated.
