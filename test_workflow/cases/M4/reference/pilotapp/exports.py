import csv


class Echo:
    def write(self, chunk):
        return chunk


def release(cursor):
    if not cursor.closed:
        cursor.close()


def rows(cursor):
    try:
        writer = csv.writer(Echo())
        yield writer.writerow(("order", "label"))
        while batch := cursor.fetch():
            for row in batch:
                yield writer.writerow(row)
    finally:
        release(cursor)


async def async_rows(cursor):
    try:
        writer = csv.writer(Echo())
        yield writer.writerow(("order", "label"))
        while batch := await cursor.afetch():
            for row in batch:
                yield writer.writerow(row)
    finally:
        release(cursor)
