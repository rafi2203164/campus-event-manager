from unittest.mock import Mock

import pytest

from app.services.payment_service import FakePaymentGateway, PaymentService


def make_booking(**changes):
    booking = {
        "id": 11,
        "user_id": 3,
        "price": 200.0,
        "status": "pending_payment",
    }
    booking.update(changes)
    return booking


def make_service(booking, gateway_result=None):
    repo = Mock()
    repo.save.return_value = 5
    booking_service = Mock()
    booking_service.get_booking.return_value = booking
    gateway = Mock()
    gateway.charge.return_value = gateway_result or {"success": True, "reference": "TXN-1"}
    return PaymentService(repo, booking_service, gateway), repo, booking_service, gateway


def test_successful_payment_confirms_the_booking():
    service, repo, booking_service, gateway = make_service(make_booking())

    payment = service.pay(3, 11, "4111111111111111")

    assert payment["status"] == "success"
    gateway.charge.assert_called_once_with(200.0, "4111111111111111")
    booking_service.confirm.assert_called_once_with(11)
    booking_service.mark_payment_failed.assert_not_called()


def test_declined_payment_releases_the_seat_and_does_not_confirm():
    service, repo, booking_service, gateway = make_service(
        make_booking(), {"success": False, "reference": "", "error": "Card declined"}
    )

    payment = service.pay(3, 11, "4111111111110000")

    assert payment["status"] == "failed"
    booking_service.mark_payment_failed.assert_called_once_with(11)
    booking_service.confirm.assert_not_called()


def test_free_booking_skips_the_gateway():
    service, repo, booking_service, gateway = make_service(make_booking(price=0.0))

    payment = service.pay(3, 11, "")

    assert payment["status"] == "success"
    gateway.charge.assert_not_called()
    booking_service.confirm.assert_called_once_with(11)


def test_pay_for_someone_elses_booking_is_forbidden():
    service, repo, booking_service, gateway = make_service(make_booking(user_id=3))

    with pytest.raises(PermissionError):
        service.pay(99, 11, "4111111111111111")

    gateway.charge.assert_not_called()


def test_pay_for_booking_that_is_not_pending_is_rejected():
    service, repo, booking_service, gateway = make_service(
        make_booking(status="confirmed")
    )

    with pytest.raises(ValueError, match="not waiting"):
        service.pay(3, 11, "4111111111111111")


def test_pay_for_missing_booking_is_rejected():
    service, repo, booking_service, gateway = make_service(None)

    with pytest.raises(ValueError, match="not found"):
        service.pay(3, 11, "4111111111111111")


def test_cancelled_confirmed_booking_is_refunded():
    service, repo, _, _ = make_service(make_booking())
    repo.find_by_booking.return_value = {"id": 5, "status": "success", "amount": 200.0}

    service._refund_on_cancel({"booking": {"id": 11}, "was_confirmed": True})

    repo.update_status.assert_called_once_with(5, "refunded")


def test_cancelled_unpaid_booking_is_not_refunded():
    service, repo, _, _ = make_service(make_booking())

    service._refund_on_cancel({"booking": {"id": 11}, "was_confirmed": False})

    repo.update_status.assert_not_called()


def test_fake_gateway_accepts_normal_card_and_declines_card_ending_0000():
    gateway = FakePaymentGateway()

    assert gateway.charge(100, "4111111111111111")["success"] is True
    assert gateway.charge(100, "4111111111110000")["success"] is False
    assert gateway.charge(100, "abc")["success"] is False
