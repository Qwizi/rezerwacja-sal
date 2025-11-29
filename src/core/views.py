from datetime import date, time as dt_time
from django.contrib import messages
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required

from booking.models import Reservation, Room
from booking.services import ReservationService


@login_required
def index(request):

    # Pobranie daty z filtra lub dzisiejsza
    date_str = request.GET.get("date")
    if date_str:
        selected_date = date.fromisoformat(date_str)
    else:
        selected_date = date.today()

    # Pobranie godzin (opcjonalne)
    time_from_str = request.GET.get("time_from")
    time_to_str = request.GET.get("time_to")

    # Jeśli nie wybrano godzin → pełny zakres
    if not time_from_str:
        time_from_str = "08:00"
    if not time_to_str:
        time_to_str = "16:00"

    # Konwersja stringów na obiekty time
    time_from = dt_time.fromisoformat(time_from_str)
    time_to = dt_time.fromisoformat(time_to_str)

    # Sala zajęta WYBRANEGO DNIA + GODZIN (nakładanie się przedziałów)
    busy_rooms = Reservation.objects.filter(
        date=selected_date,
        time_from__lt=time_to,
        time_to__gt=time_from,
        status="ACTIVE"
    ).values_list("room_id", flat=True)

    # Dostępne sale (tylko te, które nie są zajęte w wyfiltrowanym czasie)
    rooms = Room.objects.filter(status="AVAILABLE").exclude(id__in=busy_rooms)

    # Dla każdej sali pobierz zajęte godziny
    rooms_with_availability = []
    for room in rooms:
        # Pobierz wszystkie rezerwacje dla tej sali
        room_reservations = Reservation.objects.filter(
            room=room,
            status="ACTIVE"
        ).values('date', 'time_from', 'time_to')
        
        rooms_with_availability.append({
            'room': room,
            'reservations': list(room_reservations)
        })

    # Rezerwacje użytkownika (bez zmian)
    reservations = Reservation.objects.filter(
        created_by=request.user,
        status="ACTIVE"
    ).order_by("date", "time_from")

    # 🔥 GENERUJEMY LISTĘ GODZIN CO 15 MINUT
    hours = []
    for h in range(8, 17):  # 08 → 16
        for m in (0, 15, 30, 45):
            if h == 16 and m > 0:  
                break
            hours.append(f"{h:02d}:{m:02d}")

    return render(request, "index.html", {
        "rooms_with_availability": rooms_with_availability,
        "reservations": reservations,
        "selected_date": selected_date,
        "selected_time_from": time_from_str,
        "selected_time_to": time_to_str,
        "hours": hours,
    })



def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("/")
        else:
            return render(request, "login.html", {"invalid": True})

    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("/")
