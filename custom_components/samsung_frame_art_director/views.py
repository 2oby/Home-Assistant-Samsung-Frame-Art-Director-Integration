import logging
from http import HTTPStatus

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    DATA_CLIENT,
    CONF_INBOX_DIR,
    CONF_LIBRARY_DIR,
    DEFAULT_INBOX_DIR,
    DEFAULT_LIBRARY_DIR,
)

_LOGGER = logging.getLogger(__name__)

class SamsungFrameThumbnailView(HomeAssistantView):
    """View to serve artwork thumbnails.

    Unauthenticated on purpose so Lovelace ``<img>`` tags can load thumbnails
    without a signed URL, but reads are strictly confined to the configured
    inbox/library directories (see ``async_get_thumbnail``) to prevent the
    endpoint from being abused to read arbitrary files.
    """

    url = "/api/samsung_frame_art_director/thumbnail/{content_id:.+}"
    name = "api:samsung_frame_art_director:thumbnail"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize view."""
        self.hass = hass

    def _allowed_dirs(self) -> list[str]:
        """Directories any thumbnail is allowed to be read from."""
        dirs: set[str] = set()
        for entry in self.hass.config_entries.async_entries(DOMAIN):
            opts = entry.options or {}
            dirs.add(opts.get(CONF_LIBRARY_DIR) or DEFAULT_LIBRARY_DIR)
            dirs.add(opts.get(CONF_INBOX_DIR) or DEFAULT_INBOX_DIR)
        return [d for d in dirs if d]

    async def get(self, request: web.Request, content_id: str) -> web.Response:
        """Handle GET request for thumbnail."""
        # Find loaded config entry
        entries = self.hass.config_entries.async_entries(DOMAIN)
        if not entries:
            return web.Response(status=HTTPStatus.NOT_FOUND)

        # Use the first loaded one to reach a DB/client; path is validated
        # against the allow-list below regardless of which client answers.
        entry = entries[0]
        data = self.hass.data.get(DOMAIN, {}).get(entry.entry_id)
        client = data.get(DATA_CLIENT) if data else None
        if not client:
             return web.Response(status=HTTPStatus.NOT_FOUND)

        image_data = await client.async_get_thumbnail(content_id, allowed_dirs=self._allowed_dirs())

        if not image_data:
            return web.Response(status=HTTPStatus.NOT_FOUND)

        return web.Response(body=image_data, content_type="image/jpeg")
