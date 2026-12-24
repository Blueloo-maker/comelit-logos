"""Collect credentials transiently and persist only the capability report."""
try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.selector import (
    TextSelector, TextSelectorConfig, TextSelectorType,
)

from .api import ProbeError, run_probe
from .const import DOMAIN

class LogosTestConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            try:
                report = await run_probe(
                    user_input[CONF_EMAIL].strip(), user_input[CONF_PASSWORD]
                )
            except ProbeError as err:
                errors["base"] = err.key
            else:
                return self.async_create_entry(
                    title="Comelit LOGOS",
                    data={"report": report},
                )
        # No previous inputs or password defaults in the returned schema.
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_EMAIL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.EMAIL)
                ),
                vol.Required(CONF_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }),
            errors=errors,
        )
