"""Export the pre-filtered report; no new API calls."""
from .const import VERSION

async def async_get_config_entry_diagnostics(hass, entry):
    return {"test_version": VERSION, "report": dict(entry.data["report"])}
