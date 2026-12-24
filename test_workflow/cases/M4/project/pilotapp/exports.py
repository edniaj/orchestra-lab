import csv


class Echo:
    def write(self, chunk):
        return chunk


def rows(cursor):
    writer = csv.writer(Echo())
    yield writer.writerow(("order", "label"))
    while batch := cursor.fetch():
        for row in batch:
            yield writer.writerow(row)
    cursor.close()


async def async_rows(cursor):
    writer = csv.writer(Echo())
    yield writer.writerow(("order", "label"))
    while batch := await cursor.afetch():
        for row in batch:
            yield writer.writerow(row)
    cursor.close()
