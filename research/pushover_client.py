import os
from dataclasses import dataclass, field

import aiohttp


@dataclass
class PushoverConfig:
    user_key: str
    api_key: str = field(repr=False)

    @classmethod
    def from_env(cls):
        return PushoverConfig(
            user_key=os.environ['PUSHOVER_USER_KEY'],
            api_key=os.environ['PUSHOVER_API_KEY'],
        )


class PushoverClient:

    def __init__(
        self,
        config: PushoverConfig,
        http_session: aiohttp.ClientSession,
    ):
        self.config = config
        self.http = http_session

    async def send_message(self, message: str) -> None:
        base_url = 'https://api.pushover.net/1/messages.json'
        post_body = {"token": self.config.api_key, "user": self.config.user_key, "message": message}
        async with self.http.post(base_url, data=post_body) as response:
            response.raise_for_status()


def send_message(message: str):
    """
    Helper function to send a message via Pushover.
    """
    import asyncio
    config = PushoverConfig.from_env()
    
    async def _send():
        async with aiohttp.ClientSession() as session:
            client = PushoverClient(config, session)
            await client.send_message(message)
    
    asyncio.run(_send())


async def send_message_async(message: str):
    """
    Helper function to send a message via Pushover.
    """
    config = PushoverConfig.from_env()
    async with aiohttp.ClientSession() as session:
        client = PushoverClient(config, session)
        await client.send_message(message)
