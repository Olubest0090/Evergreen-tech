"""Small Supabase REST client. Every failure raises, so none looks like 'no rows'."""
import aiohttp


class DatabaseError(Exception):
    pass


class Database:
    def __init__(self, session: aiohttp.ClientSession, url: str, service_key: str) -> None:
        self._session = session
        self._base = f"{url.rstrip('/')}/rest/v1"
        self._headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}

    async def _request(self, method: str, table: str, **kwargs):
        headers = {**self._headers, **kwargs.pop("headers", {})}
        url = f"{self._base}/{table}"
        async with self._session.request(method, url, headers=headers, **kwargs) as response:
            if response.status >= 300:
                raise DatabaseError(f"{method} {table} failed with status {response.status}")
            if method == "GET":
                return await response.json()
            return None

    async def select(self, table: str, **filters) -> list[dict]:
        """Rows where every column equals the given value (first 1000)."""
        params = {column: f"eq.{value}" for column, value in filters.items()}
        return await self._request("GET", table, params=params)

    async def delete(self, table: str, **filters) -> None:
        if not filters:
            raise DatabaseError(f"Refusing to delete every row of {table}")
        params = {column: f"eq.{value}" for column, value in filters.items()}
        await self._request("DELETE", table, params=params)

    async def upsert(self, table: str, row: dict, on_conflict: str) -> None:
        await self._request(
            "POST",
            table,
            params={"on_conflict": on_conflict},
            headers={"Prefer": "resolution=merge-duplicates"},
            json=row,
        )
