# Remote and Multi-Branch Adoption

WPS currently stores data locally in SQLite and serves the desktop app over localhost. Branch and supervisor ownership fields, deployment settings, and a server URL are in place, but cloud synchronization is intentionally not built.

## Local
Use this for one workstation or one office. It is the simplest deployment and requires no shared network infrastructure.

## LAN
Run the API on a trusted office server and point desktop clients to that server. This supports multiple Windows workstations while remaining within the organisation network.

## Cloud
Use when branches must connect over the internet. It requires hosted FastAPI, PostgreSQL or another shared database, HTTPS, authentication hardening, backups, and operational monitoring.

Cloud sync is not enabled in this version. The Settings page records the intended deployment mode and server URL only. Until a shared database is configured, data remains local to the workstation and should be backed up regularly.
