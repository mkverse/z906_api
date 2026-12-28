# Changelog

All notable changes to this project are documented here.

## [Unreleased]

## [0.4.0] - 2026-12-28

### Changed
- **Breaking:** volume entities (Main, Subwoofer, Center, Rear) now use the device's own levels, 0-43, instead of 0-100%. Update automations, scripts and dashboard cards that set or compare volume values.

### Fixed
- The Mute switch now turns off when Power is switched on. Power-on also unmutes the speakers, but the Mute switch kept showing "on" until it was toggled. Mute's state is now kept by the integration and updated by any mute command, whichever switch sent it.
- Volume no longer changes after being set (for example 50% reading back as 49%), which was caused by the bridge rounding down when converting between 0-255 and device levels.

## [0.3.1] - 2026-08-04

### Added
- Local brand icons/logos (`custom_components/z906_api/brand/`) so the integration shows a logo in the Home Assistant UI without a `home-assistant/brands` submission (requires HA 2026.3.0+).

## [0.3.0] - 2026-07-06

### Changed
- Volume entities (Main, Subwoofer, Center, Rear) now display and accept 0-100% in the Home Assistant UI instead of the raw 0-255 device range. The bridge protocol and REST endpoints are unchanged internally; only the entity's displayed range/unit changed, so no re-adding of entities is needed.

## [0.2.0]

### Changed
- Moved polling to a shared `DataUpdateCoordinator` instead of per-entity updates.
- Standardized internal imports to the relative form.
- Hardened the config flow, including support for reconfiguring an existing entry's host.

## [0.1.0]

### Added
- Initial release: switch, number, select, and sensor entities for controlling a Logitech Z906 speaker system through its HTTP/REST bridge.
