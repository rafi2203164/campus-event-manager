import uuid


class FakePaymentGateway:
    """Stands in for a real payment provider (bKash, Stripe...).

    A card number ending in 0000 is declined, so failure can be demonstrated.
    """

    def charge(self, amount, card_number):
        digits = str(card_number).replace(" ", "")
        if not digits.isdigit() or len(digits) < 12:
            return {"success": False, "reference": "", "error": "Invalid card number"}
        if digits.endswith("0000"):
            return {"success": False, "reference": "", "error": "Card declined"}
        return {"success": True, "reference": "TXN-" + uuid.uuid4().hex[:8]}


class PaymentService:
    def __init__(self, repository, booking_service, gateway, publisher=None):
        self.repository = repository
        self.booking_service = booking_service
        self.gateway = gateway
        self.publisher = publisher

    def register(self, publisher):
        """Observer: refund the payment when a paid booking is cancelled."""
        publisher.subscribe("booking_cancelled", self._refund_on_cancel)

    def pay(self, user_id, booking_id, card_number):
        booking = self.booking_service.get_booking(booking_id)
        if booking is None:
            raise ValueError("Booking not found")
        if booking["user_id"] != user_id:
            raise PermissionError("This is not your booking")
        if booking["status"] != "pending_payment":
            raise ValueError("Booking is not waiting for payment")

        amount = booking["price"]
        if amount == 0:
            result = {"success": True, "reference": "FREE"}
        else:
            result = self.gateway.charge(amount, card_number)

        payment = {
            "booking_id": booking_id,
            "amount": amount,
            "status": "success" if result["success"] else "failed",
            "reference": result.get("reference", ""),
        }
        payment["id"] = self.repository.save(payment)

        if result["success"]:
            self.booking_service.confirm(booking_id)
        else:
            self.booking_service.mark_payment_failed(booking_id)
        return payment

    def get_payment(self, booking_id):
        return self.repository.find_by_booking(booking_id)

    def _refund_on_cancel(self, payload):
        if not payload["was_confirmed"]:
            return
        payment = self.repository.find_by_booking(payload["booking"]["id"])
        if payment and payment["status"] == "success" and payment["amount"] > 0:
            self.repository.update_status(payment["id"], "refunded")
