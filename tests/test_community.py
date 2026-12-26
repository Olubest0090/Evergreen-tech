from datetime import timedelta

import discord

from evergreen.services.role_rules import has_staff_powers
from evergreen.utils.duration import parse_duration


def test_parse_duration():
    assert parse_duration("2d 3h 15m") == timedelta(days=2, hours=3, minutes=15)
    for bad in ("", "0m", "soon", "5", "400d", "999999d999999d"):
        assert parse_duration(bad) is None


def test_staff_roles_are_refused():
    assert has_staff_powers(discord.Permissions(ban_members=True))
    assert not has_staff_powers(discord.Permissions(send_messages=True))
