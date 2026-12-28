-- Verified answers for /ask. guild_id 0 holds game facts every server shares.
create table knowledge (
    guild_id bigint not null default 0,
    keywords text   not null,          -- comma separated phrases
    answer   text   not null,
    source   text   not null default '',
    primary key (guild_id, keywords)
);

alter table knowledge enable row level security;

insert into knowledge (guild_id, keywords, answer, source) values
    (0, 'mmr, minimum military requirement', 'MMR means Minimum Military Requirement: the fewest military buildings an alliance asks you to keep in each city, written as Barracks/Factories/Hangars/Drydocks. For example, 4/3/2/1.', ''),
    (0, 'map, military action point', 'MAP means Military Action Points, which you spend on attacks. Both sides usually start a war with 6 (war policy can change this), gain 1 per turn (2 hours) and cap at 12.', 'https://politicsandwar.fandom.com/wiki/War'),
    (0, 'airstrike cost, airstrike map', 'An airstrike costs 4 MAP.', ''),
    (0, 'ground cost, ground map, ground attack cost', 'A ground attack costs 3 MAP.', 'https://politicsandwar.fandom.com/wiki/Ground_Battles'),
    (0, 'gc, ground control', 'Ground control comes from an Immense Triumph in a ground battle. While you hold it, your tanks also destroy enemy aircraft in later ground attacks. The enemy breaks it with any ground result better than Utter Failure.', 'https://politicsandwar.fandom.com/wiki/War'),
    (0, 'beige', 'When you lose a war your nation turns beige for 2 days. Nobody can declare a new war on you then, so rebuild.', 'https://politicsandwar.fandom.com/wiki/Victory'),
    (0, 'vacation mode, vm', 'Vacation Mode freezes your nation: no actions and no new wars. You can set it from 14 days up to 12 months.', 'https://politicsandwar.fandom.com/wiki/Frequently_Asked_Questions'),
    (0, 'war range, declare score, declare range', 'You can declare on nations with 75% to 250% of your score.', ''),
    (0, 'defensive war, defensive slot', 'A nation can have up to 3 defensive wars at once.', 'https://politicsandwar.com/pwpedia/article/Terminology-Glossary'),
    (0, 'offensive war, offensive slot', 'You normally have 5 offensive war slots. Pirate Economy and Advanced Pirate Economy add one each.', '');
