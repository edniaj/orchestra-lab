# `django/contrib/gis/db/backends/postgis/`
[Up](../DIRECTORY.md)

- [`__init__.py`](__init__.py) — empty
- [`adapter.py`](adapter.py) — `PostGISAdapter`
- [`base.py`](base.py) — `DatabaseWrapper`
- [`const.py`](const.py) — `GDAL_TO_POSTGIS, POSTGIS_TO_GDAL, POSTGIS_HEADER_STRUCTURE` +4
- [`features.py`](features.py) — `DatabaseFeatures`
- [`introspection.py`](introspection.py) — `PostGISIntrospection`
- [`models.py`](models.py) — `PostGISGeometryColumns, PostGISSpatialRefSys`
- [`operations.py`](operations.py) — `PostGISOperator, ST_Polygon, PostGISOperations`
- [`pgraster.py`](pgraster.py) — `pack, unpack, chunk` +2
- [`schema.py`](schema.py) — `PostGISSchemaEditor`
