"""Chat model, through any OpenAI-compatible endpoint set in the environment."""
import aiohttp


class AiError(Exception):
    pass


class AiClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, key: str, model: str) -> None:
        self._session, self._url, self._key, self._model = session, url, key, model

    @property
    def ready(self) -> bool:
        return bool(self._url and self._key and self._model)

    async def complete(self, messages: list[dict]) -> str:
        body = {"model": self._model, "messages": messages, "max_tokens": 600}
        headers = {"Authorization": f"Bearer {self._key}"}
        try:
            async with self._session.post(self._url, json=body, headers=headers) as response:
                if response.status != 200:
                    raise AiError(f"Status {response.status}")
                data = await response.json()
            return data["choices"][0]["message"]["content"].strip()
        except (aiohttp.ClientError, TimeoutError, KeyError, IndexError, ValueError) as error:
            raise AiError(type(error).__name__) from None
