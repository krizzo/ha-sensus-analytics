"""Root-level pytest configuration for the Sensus Analytics test suite.

Test layout
-----------
tests/
├── unit/           Pure-Python tests; no HA runtime.  All I/O is mocked.
│   └── test_api.py
└── integration/    Full HA-stack tests; require the ``hass`` fixture.
    ├── conftest.py  Fixtures: auto_enable_custom_integrations,
    │               mock_config_entry, mock_coordinator_data
    ├── test_config_flow.py
    └── test_init.py

Fixtures that are scoped to a specific tier live in the conftest.py of that
sub-package.  Nothing is defined here to avoid leaking HA-specific fixtures
(such as ``auto_enable_custom_integrations``) into the unit test tier.
"""