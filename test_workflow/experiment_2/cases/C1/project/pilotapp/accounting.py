"""Counter sales billed the entire basket in a single shipment."""


def amounts(packet):
    if packet.op == "cancel":
        return None
    goods = tax = 0
    for move in packet.moves.select_related("hold__line"):
        line = move.hold.line
        goods += round(line.gross * move.units / line.ordered)
        tax += round(line.tax * move.units / line.ordered)
    return {"goods": goods, "tax": tax, "freight": packet.order.freight}
