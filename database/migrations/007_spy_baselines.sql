-- Last known spy count of each member, to notice losses.
create table spy_baselines (
    guild_id    bigint      not null,
    alliance_id bigint      not null,
    nation_id   bigint      not null,
    spies       integer     not null check (spies >= 0),
    updated_at  timestamptz not null default now(),
    primary key (guild_id, nation_id),
    foreign key (guild_id, alliance_id)
        references guild_alliances on delete cascade
);

alter table spy_baselines enable row level security;
