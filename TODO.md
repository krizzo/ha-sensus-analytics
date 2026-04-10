# Project Roadmap: Sensus Analytics Home Assistant Integration

## 🟢 Phase 1: Core API & Authentication
- [x] Initialize repository with `uv` (Python 3.14).
- [x] Define `manifest.json` and `const.py` with subdomain support.
- [x] Basic `SensusApiClient` in `api.py` with login logic.
- [ ] Refine `async_authenticate` to handle portal redirects/CSRF tokens.
- [ ] Implement `async_get_data` in `api.py` to fetch consumption JSON.
- [ ] Create `tests/test_api.py` to verify multi-meter JSON parsing.

## 🟡 Phase 2: Configuration & Validation
- [x] Create `config_flow.py` for UI-based setup.
- [x] Create `__init__.py` with basic `async_setup_entry`.
- [ ] Integrate `api.async_authenticate` into `config_flow.py` for real-time credential validation.
- [ ] Verify `tests/test_config_flow.py` passes with mocked successful/failed logins.
- [ ] Ensure `unique_id` in config flow prevents duplicate account setups.

## 🔵 Phase 3: The Data Coordinator (The "Brain")
- [ ] Create `coordinator.py` inheriting from `DataUpdateCoordinator`.
- [ ] Implement data logic: Fetch global account JSON and map it into a dictionary keyed by `meter_id`.
- [ ] Add graceful error handling for portal timeouts or "Maintenance Mode" responses.
- [ ] Set `update_interval` (default 60 minutes) to prevent portal IP banning.
- [ ] Update `__init__.py` to initialize and store the coordinator in `entry.runtime_data`.

## 🟠 Phase 4: Dynamic Sensor Entities
- [ ] Create `sensor.py` with `SensusWaterSensor` class.
- [ ] Implement dynamic entity discovery: Loop through `coordinator.data` to spawn sensors for every detected meter.
- [ ] Configure `TOTAL_INCREASING` state class for Energy Dashboard compatibility.
- [ ] Configure `WATER` (or Gas/Electric) device classes based on Sensus `service_type`.
- [ ] Ensure `unique_id` is a composite of `entry.entry_id` and `meter_id`.
- [ ] Add `binary_sensor.py` for leak detection flags (if provided by API).

## 🟣 Phase 5: Testing & Quality Assurance
- [ ] Achieve >80% code coverage with `pytest`.
- [ ] Run `ruff check . --fix` to ensure PEP8 and HA style compliance.
- [ ] Test in a Podman/Docker sandbox environment with a real Sensus account.
- [ ] Verify sensors appear correctly in the Home Assistant Energy Dashboard.

## ⚪ Phase 6: HACS & Public Release
- [ ] Create `hacs.json` metadata file.
- [ ] Finalize `README.md` with "How to find your subdomain" instructions.
- [ ] Remove all hardcoded location-specific references.
- [ ] Publish v1.0.0 Release.