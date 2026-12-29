# Evergreen

A Discord bot for Politics & War alliances. One bot serves many servers and many alliances.

## Setup

1. In a new Supabase project, run the files in `database/migrations/` in number order.
2. Copy `.env.example` to `.env` and fill it in. Create `ENCRYPTION_KEY` with:

```
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

3. Install and start:

```
pip install -r requirements.txt
python -m evergreen.main
```

4. In Discord, a server administrator runs `/setup`.

See [docs/STRUCTURE.md](docs/STRUCTURE.md) for how the code is organized.

## Features

- War alerts (offensive and defensive), as war cards with a Refresh button
- Milcom server: `/server code`, `link`, `unlink`
- Nation linking: `/link`, `/unlink`, `/whois`
- Government roles: `/govrole set`, `/govrole list`
- Coalitions: `/coalition add`, `remove`, `list`
- Do-Not-Raid: `/dnr top`, `/dnr check`
- Counters: `/counter`
- War rooms: `/warroom enable`, `disable` (the bot needs Manage Channels and Manage Roles)
- War orders: `/order`
- Automatic counter DMs: `/counterdm` (off by default)
- Target finders: `/raid`, `/warfind`
- Battle simulator and advice: `/simulate`, `/waradvice`
- Spy loss alerts: `/spyalerts enable`, `disable`
- Spy target finder: `/spyfinder setup`
- Reminders: `/remind add`, `list`, `cancel`
- Self-roles: `/selfrole create`, `add`
- Member messages: `/massdm`
- Interview tickets: `/ticket setup`
- Alliance audit: `/audit`
- Member rooms: `/memberrooms` (previews by default), `/activity`
- New members: `/newmember setup`, `/accept`
- Revenue: `/revenue`
- Chat: mention the bot or use `/ask` (stored answers first, then friendly chat)
- Verified answers: `/knowledge` commands: `/knowledge add`, `import`, `list`, `remove`
- In-game recruiting messages: `/recruiting setup`, `output`, `list`, `stop`, `test`

## License

GNU AGPL v3. See `LICENSE` and `NOTICE`. `/source` gives users the code.
