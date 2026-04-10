# hacs-sensus-analytics

A modern Home Assistant integration for Sensus Analytics water, gas, and electric meters with full multi-meter support.

## Overview

The Sensus Analytics integration for Home Assistant provides a modern, asynchronous way to monitor utility usage (Water, Gas, and Electric) provided through the Sensus Analytics (Xylem) customer portal. Unlike previous implementations, this integration is built from the ground up using Config Flow for easy setup and a DataUpdateCoordinator for efficient, multi-meter support.

This project was born out of a need for reliable multi-meter tracking—specifically for residents in cities like Spanish Fork, Utah, who manage both Culinary (Indoor) and Pressurized Irrigation (PI) meters on a single utility account.

## Key Features

- Simple Configuration: No more editing YAML files. Use the native Home Assistant UI to securely enter your portal credentials.

- Multi-Meter Support: Automatically detects and creates separate entities for every meter linked to your account (e.g., Culinary Water, Irrigation, and Gas).

- Energy Dashboard Integration: Exports usage as total_increasing sensors, allowing you to use Home Assistant’s native Energy Dashboard for advanced tracking, cost analysis, and tier-based pricing.

- Leak Detection: Exposes diagnostic sensors (where supported by the meter) to alert you to continuous flow or unusual usage patterns.

- Asynchronous & Efficient: Built on aiohttp to ensure your Home Assistant instance stays fast and responsive, even when the Sensus portal is slow to respond.

## Technical Specifications

- Domain: sensus_analytics

- Core Library: aiohttp (Asynchronous HTTP Client)

- Architecture: DataUpdateCoordinator pattern for unified data fetching.

- Device Classes: Correctly implements water, gas, and energy device classes for native UI support.

- Native Units: Supports automatic conversion between Gallons, Cubic Feet, and CCF based on your portal settings.

## Why this version?

Existing HACS integrations for Sensus Analytics often struggle with a "race condition" where multiple meters overwrite each other's data. This version uses the Meter ID as the primary unique identifier, ensuring that your indoor water usage and your lawn irrigation are tracked as distinct, stable entities.

## Folder Structure

```ascii
ha-sensus-analytics/
├── custom_components/
│   └── sensus_analytics/
│       ├── __init__.py      # Setup the integration & coordinator
│       ├── api.py           # aiohttp logic to talk to Sensus
│       ├── sensor.py        # Define usage and battery sensors
│       ├── const.py         # Domain, scan intervals, etc.
│       ├── manifest.json    # HACS info and requirements
│       └── config_flow.py   # The UI popup for username/password
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Global test fixtures
│   ├── test_api.py          # Logic tests
│   ├── test_config_flow.py  # Tests the UI setup
│   └── test_init.py         # Tests setup/unload
├── README.md
└── LICENSE
```