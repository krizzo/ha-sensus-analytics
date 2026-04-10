"""Test Sensus Analytics setup/unload."""
from custom_components.sensus_analytics.const import DOMAIN


async def test_setup_unload_entry(hass, mock_config_entry):
    """Test setting up and unloading the config entry."""
    mock_config_entry.add_to_hass(hass)

    # Trigger the setup
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state == "loaded"

    # Trigger the unload
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state == "not_loaded"