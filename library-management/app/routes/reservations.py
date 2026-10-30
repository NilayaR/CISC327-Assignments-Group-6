from datetime import date

from flask import Blueprint, jsonify, request

from app import store
from app.models.reservation import Reservation

reservations_bp = Blueprint("reservations", __name__, url_prefix="/reservations")


def queue_for_book(book_id):
    waiting = []

    for r in store.reservations.values():
        if r.book_id == book_id and not r.fulfilled:
            waiting.append(r)
            
    return sorted(waiting, key=lambda r: (r.reservation_date, r.id))


@reservations_bp.route("", methods=["GET"])
def list_reservations():
    results = list(store.reservations.values())
    book_id = request.args.get("book_id", type=int)
    member_id = request.args.get("member_id", type=int)
    if book_id is not None:
        results = [r for r in results if r.book_id == book_id]
    if member_id is not None:
        results = [r for r in results if r.member_id == member_id]
    return jsonify([r.to_dict() for r in results])


@reservations_bp.route("", methods=["POST"])
def create_reservation():
    data = request.get_json()
    book = store.books.get(data["book_id"])
    if book is None:
        return jsonify({"error": "Book not found"}), 404
    member = store.members.get(data["member_id"])
    if member is None:
        return jsonify({"error": "Member not found"}), 404
    for r in queue_for_book(book.id):
        if r.member_id == member.id:
            return jsonify({"error": "Member already has an open reservation for this book"}), 400
        
    reservation_id = store.next_id("reservation")
    reservation = Reservation(
        id=reservation_id,
        book_id=data["book_id"],
        member_id=data["member_id"],
        reservation_date=date.today(),
        fulfilled=False,
    )
    store.reservations[reservation_id] = reservation
    return jsonify(reservation.to_dict()), 201


@reservations_bp.route("/<int:reservation_id>", methods=["DELETE"])
def cancel_reservation(reservation_id):
    reservation = store.reservations.get(reservation_id)
    if reservation is None:
        return jsonify({"error": "Reservation not found"}), 404
    if reservation.fulfilled:
        return jsonify({"error": "Reservation already fulfilled"}), 400

    del store.reservations[reservation_id]
    return "", 204
