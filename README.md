# agent-verified-qa

Multi-agent test runner for web applications, with **adversarial verification** of every reported failure. Built around a simple idea: an AI agent is good at *finding* suspicious behavior and bad at *being sure* about it, so a finding is only reported after a second, independent agent has tried and failed to disprove it.

Target for the demo runs is [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/), a deliberately vulnerable web app built for exactly this kind of practice.

> **Scope and safety.** This project only runs against a local, disposable Juice Shop container that you start yourself. It is a QA / defensive-testing exercise, not an attack tool: there is no autonomous exploitation, no lateral movement, and no network target discovery. Point it at anything you do not own and have permission to test, and you are on your own.

## Why this exists

Agents that test software tend to over-report. They flag a flaky timeout as a bug, a redirect as a vulnerability, a slow response as a denial of service. The cost of that noise is paid by whoever reads the report.

This runner adds a second role whose only job is to **refute**. A failure survives into the final report only if the refuter cannot reproduce a passing run, cannot explain the result as environmental, and cannot find a benign cause. Everything else is dropped and logged as filtered.

## How it works

```
                 ┌─────────────┐
   test plan ──▶ │   PLANNER   │  breaks the goal into concrete checks
                 └──────┬──────┘
                        │ one task per check
            ┌───────────┼───────────┐
            ▼           ▼           ▼
        ┌───────┐   ┌───────┐   ┌───────┐
        │WORKER │   │WORKER │   │WORKER │  runs the check, records evidence
        └───┬───┘   └───┬───┘   └───┬───┘
            │ candidate findings    │
            └───────────┬───────────┘
                        ▼
                 ┌─────────────┐
                 │  REFUTER ×2 │  tries to disprove each finding
                 └──────┬──────┘
                        │ survivors only
                        ▼
                   final report
```

- **Planner** turns a plain-language objective ("check the login and password-reset flows") into a list of discrete, checkable tasks.
- **Workers** execute one task each against the running app, capture evidence (request, response, screenshot, timing) and emit a *candidate* finding — never a confirmed one.
- **Refuters** take each candidate and attempt to make it go away: re-run it, vary the inputs, check whether the same result happens on a known-good path. A finding needs **two** independent refuters to fail before it is reported.

Model routing is pluggable: the planner, workers and refuters can each point at a different LLM (configured in `config/models.yaml`), so you can give the cheap, high-volume worker role a smaller model and reserve a stronger one for refutation.

## Repository layout

```
agent-verified-qa/
├── README.md
├── config/
│   └── models.yaml          # which model each role uses
├── src/
│   ├── planner.py           # objective -> list of tasks
│   ├── worker.py            # task -> candidate finding + evidence
│   ├── refuter.py           # candidate -> survives / filtered
│   └── report.py            # survivors -> markdown report
├── targets/
│   └── juice-shop/
│       └── docker-compose.yml   # the disposable target
├── evidence/                # run artifacts (gitignored)
├── tests/                   # tests for the runner itself
└── .github/workflows/ci.yml
```

## Running it

```bash
# 1. start the disposable target
docker compose -f targets/juice-shop/docker-compose.yml up -d

# 2. run the suite
python -m src.run --objective "check auth and password-reset flows"

# 3. read the report
cat evidence/latest/report.md
```

## What to look for in the report

Each reported finding carries:

- the task it came from,
- the evidence the worker captured,
- **what each refuter tried** and why it failed to disprove the finding.

The run summary also reports how many candidate findings were **filtered** by refutation. On these demo runs that filter number is the interesting metric — it is the noise you did *not* have to read.

## Status

Scaffold. The agent roles and routing are defined; the refutation loop is the part under active work. See issues for what is and isn't wired up yet.

## License

MIT
