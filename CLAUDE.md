# Working rules for every session in this repo

- The plan, phases and task tracking live in Linear, project "Rose Tattoo
  remaster" (team LMY). Read the "Remaster plan" document and your phase's
  milestone before starting work.
- Track your own work as Linear issues: move to In Progress when starting,
  comment with results (numbers, commit IDs, where results docs are), Done when
  verified. Create issues for new findings in the right milestone.
- Decisions needing the user: create an issue labelled "Needs approval",
  assigned to the user, stating the provisional default you proceed on. Never
  block on it. The runner still writes `review/queue.md`; mirror new pending
  items into Linear.
- Detailed results stay in repo docs (`docs/bakeoff-results.md` etc.); Linear
  links to them.
- Never upload game files, game-derived images or extracted text to Linear;
  describe and point to local paths instead. No secrets in Linear.
- Before redrawing, judging or play-testing anything, read `docs/story-guide.md`:
  the story, the locations and what a remaster must keep true (darkness that is
  a puzzle, damage that is the plot, who is present, clue objects, writing).
- Version control is plain git (GitButler was dropped on 2026-11-23). The main
  checkout stays on branch `claude/integration`; sessions working in it commit
  there, staging only their own files or hunks (`git add <paths>`, or
  `git apply --cached` for part of a file), never `git add -A`, `git stash`,
  `git reset --hard` or `git checkout -- <file>` on others' work. Sessions in
  their own worktree commit on their own branch and merge it into
  `claude/integration` when done. Commit messages: `type(scope): summary`.
  `git diff` here goes through difftastic: use `git diff --no-ext-diff` for
  patches and checks, and `git show HEAD:<file>` to see what is committed.
- Usage is limited: every turn re-sends the whole session context, so keep
  sessions lean. Delegate routine coding, edits, scripted checks and test
  fixing to OpenCode on the local LLM on the second laptop
  (`uv run remaster delegate`); spend Claude turns on specs, review and
  decisions. Only one Opus session works at a time. There is no context-size
  hand-over limit (dropped 2026-12-02): sessions keep going and rely on
  Claude's auto-compact; hand over only when the work itself splits.
- Existing rules still apply: no push/PR unless asked, delegate implementation
  to OpenCode on local models via `uv run remaster delegate`, don't delete old
  pilot trees or model caches.
