# Project structure

```
├── evergreen/
│   ├── main.py            start the bot
│   ├── config.py          environment variables
│   ├── api/               Politics & War API only
│   ├── db/                database access only
│   │   └── repositories/  one file per table group
│   ├── models/            plain data classes (Nation, War, ...)
│   ├── services/          game logic, no Discord code
│   ├── commands/          Discord slash commands, one folder per feature
│   ├── tasks/             background loops (war and spy alerts)
│   └── utils/             small shared helpers
├── database/migrations/   001_core.sql, 002_wars.sql, ...
├── tests/                 mirrors evergreen/
└── docs/
```

## Rules

1. `commands/` and `tasks/` use `services/` for game logic and API data. Simple settings
   may go straight to a repository.
2. Only `db/` talks to Supabase. Only `api/` talks to Politics & War.
3. Every server-specific query filters by `guild_id`.
4. Keep files under about 400 lines. Split them when they grow.
5. Tables use plural snake_case. Feature tables get a prefix (`war_`, `spy_`).
6. Schema changes are new numbered migrations. Never edit one that has run.
7. No patch scripts in the repo, and no server, channel or alliance IDs in code.
