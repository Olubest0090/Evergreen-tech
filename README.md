# Evergreen

A Discord bot for Politics & War alliances. One bot serves many servers and many alliances.

## Setup

1. Create a new Supabase project and run `database/migrations/001_core.sql` in the SQL Editor.
2. Copy `.env.example` to `.env` and fill it in.
3. Install and start:

```
pip install -r requirements.txt
python -m evergreen.main
```

See [docs/STRUCTURE.md](docs/STRUCTURE.md) for how the code is organized.

## Status

Project skeleton and core tables. Features are being added one at a time.
