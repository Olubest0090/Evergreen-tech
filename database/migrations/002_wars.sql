-- War alerts already posted, so each war is announced once per server.
begin;

create table war_alerts_sent (
    guild_id    bigint      not null,
    alliance_id bigint      not null,
    war_id      bigint      not null,
    side        text        not null check (side in ('offense', 'defense')),
    sent_at     timestamptz not null default now(),
    primary key (guild_id, war_id, side),
    foreign key (guild_id, alliance_id)
        references guild_alliances on delete cascade
);

alter table war_alerts_sent enable row level security;

commit;
