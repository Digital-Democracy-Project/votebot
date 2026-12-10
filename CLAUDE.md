# CLAUDE.md

Instructions for Claude Code sessions working in this repository.

## What this repo is

VoteBot 2.0 is an open-source chat API for the Digital Democracy Project. It is a RAG-powered chatbot (FastAPI, Pinecone, OpenAI) that gives context-aware answers about legislation, legislators and civic engagement, and it is designed to work with any chat interface. It is chat and retrieval only: content ingestion lives in the separate ddp-sync repo. See `README.md` for setup and `primitives.md` for what already exists (read it before building anything new).

## House rules

The rules every DDP session follows live in the ddp-infra repo as `HOUSE-RULES.md`. Until that file is there, the Project Manager session holds the current copy: ask it, and read the rules before you act. They cover, among other things: never change production, never merge your own work (Review Tickets merges), and always use `gh --repo`.

Also binding here: `primitives.md` bans behaviour that varies by state in this repo. State handling lives in the ETL, not in VoteBot.

## This repo is PUBLIC (house rule 14)

Anyone on the internet can read this repo. PR bodies, commit messages, tests, fixtures and notes must NOT contain:

- internal IAM role or account names
- database or replica names
- host or Mac names, or IP addresses
- ARNs or keys
- ids of private records
- any person's real name or email

Write "the scraper task role" or "the production database" instead. Counts and run ids are fine. Search your own diff and PR text for these before asking for review.

Notes on the `notes/ops-handoff` branch are committed with the git command line in a scratch worktree, using `git -c user.name=x -c user.email=x@x commit`. Never use a GitHub file-writing tool for them: it stamps the agent's own name on a public repo. Check `git log -1 --format=%an,%ae` before you push.

## Tests and PRs

- Tests: `pytest`. Lint: `ruff check src/`. Types: `mypy src/votebot`.
- Work on a branch and open a PR. Never push to `main`, and never merge your own PR.
