from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required

from booking.models import Room, Reservation
from booking.services import ReservationService


@login_required
def new_reservation(request):
    if request.method != "POST":
        return redirect("/")

    room_id = request.POST.get("room")
    date = request.POST.get("date")
    time_from = request.POST.get("time_from")
    time_to = request.POST.get("time_to")

    room = get_object_or_404(Room, id=room_id)

    try:
        ReservationService.create_reservation(
            user=request.user,
            room=room,
            date=date,
            time_from=time_from,
            time_to=time_to
        )
        messages.success(request, "Rezerwacja została utworzona.")
    except Exception as e:
        messages.error(request, str(e))

    return redirect("/")


@login_required
def cancel_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id)

    # Użytkownik może anulować TYLKO własne rezerwacje
    if reservation.created_by != request.user and not request.user.is_superuser:
        messages.error(request, "Nie masz uprawnień do anulowania tej rezerwacji.")
        return redirect("/")

    reservation.status = Reservation.ReservationStatus.CANCELLED
    reservation.save()

    messages.success(request, "Rezerwacja została anulowana.")
    return redirect("/")