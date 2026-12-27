import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from evergreen.errors import UserError
from evergreen.services.server_links import ServerLinkService, hash_code, is_live


def test_code_expiry_and_hash():
    now = datetime(2027, 1, 1, tzinfo=timezone.utc)
    assert is_live((now + timedelta(minutes=1)).isoformat(), now)
    assert not is_live((now - timedelta(minutes=1)).isoformat(), now)
    assert not is_live(None, now)
    assert hash_code(" abc ") == hash_code("abc")


class FakeGuilds:
    def __init__(self):
        self.keys = {1: [{"alliance_id": 9, "api_key_enc": "x"}]}
        self.link = None

    async def main_of(self, guild_id):
        return self.link["main_guild_id"] if self.link and self.link["m"] == guild_id else None

    async def milcom_of(self, guild_id):
        return self.link["m"] if self.link else None

    async def credentials(self, guild_id):
        return self.keys.get(guild_id, [])

    async def save_link(self, main_id, milcom_id, code_hash, expires):
        self.link = {"main_guild_id": main_id, "m": milcom_id,
                     "code": code_hash, "code_expires_at": expires}

    async def link_by_code(self, code_hash):
        return self.link if self.link and self.link["code"] == code_hash else None

    async def link_alliance(self, guild_id, name, alliance_id, alliance_name, key):
        self.keys[guild_id] = [{"alliance_id": alliance_id, "api_key_enc": key}]

    async def alliance_name(self, alliance_id):
        return "A"

    async def ensure(self, *args):
        pass

    async def set_channel(self, *args):
        pass

    async def remove_alliances(self, guild_id):
        self.keys.pop(guild_id)


def test_link_once_then_unlink():
    async def run():
        guilds = FakeGuilds()
        service = ServerLinkService(guilds)
        code = await service.new_code(1)
        await service.join(2, "milcom", code, 10, 11)
        assert guilds.keys[2] == guilds.keys[1]
        with pytest.raises(UserError):
            await service.join(3, "other", code, 10, 11)
        await service.unlink(2)
        assert 2 not in guilds.keys

    asyncio.run(run())
