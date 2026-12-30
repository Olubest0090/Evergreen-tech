"""The community wiki, through its public MediaWiki API."""
import re
from urllib.parse import quote

import aiohttp

WIKI = "https://politicsandwar.fandom.com"
HEADERS = {"User-Agent": "EvergreenBot (https://github.com/Olubest0090/evergreen-tech)"}


class WikiClient:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, **params) -> dict:
        async with self._session.get(
            f"{WIKI}/api.php", params={**params, "format": "json"}, headers=HEADERS
        ) as response:
            response.raise_for_status()
            return await response.json()

    async def page(self, search: str) -> tuple[str, str, str] | None:
        """(title, plain text, link) of the best matching page."""
        found = await self._get(action="query", list="search", srsearch=search, srlimit=1)
        hits = found["query"]["search"]
        if not hits:
            return None
        title = hits[0]["title"]
        parsed = await self._get(action="parse", page=title, prop="wikitext", redirects=1)
        text = plain_text(parsed["parse"]["wikitext"]["*"])
        return title, text, f"{WIKI}/wiki/{quote(title.replace(' ', '_'))}"


def plain_text(wikitext: str) -> str:
    """Rough clean-up of wiki markup."""
    text = re.sub(r"<!--.*?-->|<ref[^>]*?/>|<ref.*?</ref>", "", wikitext, flags=re.S)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", "", text)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"<[^>]+>|'{2,}", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
