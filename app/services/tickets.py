"""Factory pattern: creates the right ticket object for a ticket type name."""


class Ticket:
    name = "ticket"

    def price(self, base_price):
        raise NotImplementedError


class FreeTicket(Ticket):
    name = "free"

    def price(self, base_price):
        return 0.0


class StandardTicket(Ticket):
    name = "standard"

    def price(self, base_price):
        return float(base_price)


class VIPTicket(Ticket):
    name = "vip"

    def price(self, base_price):
        return round(float(base_price) * 1.5, 2)


class TicketFactory:
    _types = {
        "free": FreeTicket,
        "standard": StandardTicket,
        "vip": VIPTicket,
    }

    @classmethod
    def create(cls, ticket_type):
        try:
            return cls._types[ticket_type]()
        except KeyError:
            raise ValueError("Unknown ticket type")

    @classmethod
    def register(cls, ticket_type, ticket_class):
        """Add a new ticket type without changing any existing code."""
        cls._types[ticket_type] = ticket_class

    @classmethod
    def available_types(cls):
        return list(cls._types)
