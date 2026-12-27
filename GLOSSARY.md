# Glossary

Domain terms for the z906_api integration. Use these names in code, docs and reviews.

**Bridge** — the separate HTTP/REST service that drives the Z906 hardware. This integration only ever talks to the Bridge, never to the speakers directly.

**Snapshot** — the coordinator's `data` dict: the integration's single view of device state. Every entity reads its state from the Snapshot through its spec's state key. It holds both polled values and assumed values.

**Polled value** — a Snapshot entry the coordinator refreshes each cycle by GETting a Bridge read endpoint. Keyed by an `Endpoints` member.

**Assumed value** — a Snapshot entry for state the Bridge cannot report (e.g. mute). It is set only by a Command effect, starts as `None` — meaning *unknown*, not *unavailable* (a missing Polled value makes its entity unavailable; a missing Assumed value does not) — and is keyed by an `AssumedState` member. Entities reading one render with Home Assistant's `assumed_state`.

**Command effect** — the known consequence a successful Bridge command has on an Assumed value (e.g. `MUTE_OFF` ⇒ mute is `False`). Effects are recorded per command, whichever entity sent it, so power-on's `MUTE_OFF` updates mute too.
