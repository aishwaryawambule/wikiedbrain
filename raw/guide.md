---
tags: [guide, engineering, setup]
---

# 🛠️ The "Get My Machine Ready" Guide

Let's get your environment up and running so you can actually play with the code.

## First: The Basics
Most of us use **VS Code** or **Cursor**, but feel free to use whatever makes you productive. Just make sure you grab these:
- [ ] **pnpm** (we prefer this over npm/yarn for speed)
- [ ] **Docker Desktop** (essential for running our local DBs)
- [ ] **TablePlus** (or your favorite SQL client)

## Cloning the Repo
The main project lives in our monorepo. It’s a bit of a beast, so give it a minute to download:
```bash
git clone git@github.com:nexus-stream/monorepo.git
cd monorepo
pnpm install
```

[!important]
If you hit a permissions error with GitHub, make sure your SSH keys are set up. If you're stuck, check out the #eng-help channel on Slack.

Done with the terminal? Head over to [[How we work]] to see what happens after you hit "Submit" on a PR.

