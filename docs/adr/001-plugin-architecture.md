# ADR 001: Package-scanned plugins
We choose package scanning with an explicit `PLUGIN` export over a central registry or router branches. It makes a dropped-in plugin discoverable at startup and derives schemas from the contract, accepting startup import errors as an operational risk; production can add entry-point isolation for third-party plugins.
