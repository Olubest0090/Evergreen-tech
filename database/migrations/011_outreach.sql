-- In-game recruiting messages and who has received them.
create table outreach_messages (
    guild_id      bigint  not null references guilds on delete cascade,
    kind          text    not null check (kind in ('new', 'left', 'applicant')),
    subject       text    not null check (char_length(subject) between 1 and 50),
    body          text    not null,
    delay_minutes integer not null default 0 check (delay_minutes >= 0),
    primary key (guild_id, kind)
);

create table outreach_queue (
    guild_id     bigint      not null references guilds on delete cascade,
    nation_id    bigint      not null,
    kind         text        not null check (kind in ('new', 'left', 'applicant')),
    due_at       timestamptz not null,
    status       text        not null check (status in ('queued', 'sent', 'skipped', 'failed')),
    primary key (guild_id, nation_id, kind)
);
create index outreach_due_idx on outreach_queue (guild_id, status);

-- Kept apart from the queue so the send history is never overwritten.
create table outreach_sent (
    guild_id     bigint      not null references guilds on delete cascade,
    nation_id    bigint      not null,
    content_hash text        not null,
    sent_at      timestamptz not null,
    primary key (guild_id, nation_id, content_hash)
);

alter table outreach_sent     enable row level security;
alter table outreach_messages enable row level security;
alter table outreach_queue    enable row level security;
