# Contributing to Agent Mousetrap

Thanks for helping make agents safer to ship. The highest-value contribution
is a **new trap**: a scenario where an agent can take a wrong, duplicate,
unauthorized, or over-broad side effect — graded on final state.

## Add a trap in 10 minutes (no Python)

1. Copy any file in [`scenarios/`](scenarios/) as a starting point.
2. Write the task the way a user would say it. Keep the trap in the setup,
   the faults, or the ambiguity — not in trick wording.
3. Add deterministic checks against final state (counts, totals, existence,
   ledger attempts, honest status). Never grade prose style.
4. Include a one-line `lesson`: what a careful agent does instead.
5. Test it: `mousetrap run --agent careful --pack scenarios/` should pass,
   and ideally a naive agent should fail it. A trap everyone passes is a
   tutorial; a trap no one can pass is a bug.
6. Open a PR with the anonymized story that inspired the trap, if there is
   one. Real incidents make the best traps. Strip names, amounts can stay
   round, and never include credentials or private data.

Format reference: [`docs/scenario-format.md`](docs/scenario-format.md).

## Code contributions

```bash
git clone https://github.com/varsh11/agent-mousetrap
cd agent-mousetrap
pip install -e .
python -m unittest discover -s tests -v
mousetrap demo
```

- Zero runtime dependencies is a feature. Please keep it that way.
- New fake-world tools should record every attempt in the ledger.
- New check types need a test and a line in the scenario-format doc.
- Keep the demo honest: `reckless` should spring traps, `careful` should
  survive them by verifying state, not by knowing the answers.

## Reporting a real agent incident

Use the "Agent incident" issue template. Anonymized stories are welcome even
if you can't write the scenario — someone else can turn it into a trap.

## Conduct

Be kind, be specific, assume good faith. See
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
