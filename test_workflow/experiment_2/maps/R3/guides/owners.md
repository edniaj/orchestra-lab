# Ownership

The render service owns scheduling, delivery and reporting. Its worker and storage clients have separate interfaces.

Studio records live in `operations/`, worker records in `fleet/`, integration examples in `clients/` and field reports in `support/`.
