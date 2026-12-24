"""Static sensor: the last manually performed capability check."""
from homeassistant.components.sensor import SensorEntity

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ProbeSensor(entry)])

class ProbeSensor(SensorEntity):
    _attr_should_poll = False
    _attr_icon = "mdi:clipboard-check-outline"
    _attr_name = "Comelit LOGOS Testergebnis"

    def __init__(self, entry):
        self._attr_unique_id = f"{entry.entry_id}_report"
        report = entry.data["report"]
        self._attr_native_value = report["endpoint_count"]
        self._attr_extra_state_attributes = dict(report)
