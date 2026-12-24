# Deployment circular · regional stores

The installer shares the existing tables with the conversion workstation. No table changes in the winter release. The handheld HTTP endpoints, staff portal response keys, journal installer, overnight Python calls and invoice gateway are partner interfaces. Partners update independently and use their existing entry points.

One stock writer serves each shop. It serializes checkout, depot intake and the evening invoice retry. The importer's transaction can contain several forwarder calls and its supervisor decides whether to commit the shift. Once the shift completes, no process memory is guaranteed to survive.
