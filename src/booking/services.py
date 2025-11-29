from datetime import time
from django.core.exceptions import ValidationError
from booking.models import Room, Reservation

class ReservationService:


    @staticmethod
    def check_conflicts(room, date, time_from, time_to):
        return room.reservation_set.filter(
            date=date,
            time_from__lt=time_to,
            time_to__gt=time_from,
            status=Reservation.ReservationStatus.ACTIVE,
        ).exists()
    
    @staticmethod
    def create_reservation(user, room, date, time_from, time_to):

        # 1. Sala musi być dostępna
        if not room.is_available():
            raise ValidationError("Sala jest niedostępna.")

        # 2. Konflikt zajętości sali
        if Reservation.objects.filter(
            room=room,
            date=date,
            time_from__lt=time_to,
            time_to__gt=time_from,
            status=Reservation.ReservationStatus.ACTIVE
        ).exists():
            raise ValidationError("Sala jest zajęta w wybranym przedziale czasu.")

        # 3. Tworzymy
        return Reservation.objects.create(
            room=room,
            date=date,
            time_from=time_from,
            time_to=time_to,
            created_by=user
        )
    
    @staticmethod
    def cancel_reservation(reservation, user):
        if reservation.status != Reservation.ReservationStatus.ACTIVE:
            raise ValidationError("Rezerwacja już anulowana.")

        reservation.status = Reservation.ReservationStatus.CANCELLED
        reservation.save()
        return reservation
    
    @staticmethod
    def modify_reservation(reservation, date, time_from, time_to, user):
        room = reservation.room

        if not (time(8, 0) <= time_from < time_to <= time(16, 0)):
            raise ValidationError("Dozwolone godziny: 08:00–16:00.")

        conflict = ReservationService.check_conflicts(
            room, date, time_from, time_to
        )

        if conflict:
            raise ValidationError("Pokój zarezerwowany w tym okresie.")

        reservation.date = date
        reservation.time_from = time_from
        reservation.time_to = time_to
        reservation.created_by = user
        reservation.save()
        return reservation
    

    @staticmethod
    def get_user_reservations(user):
        return Reservation.objects.filter(created_by=user).order_by('-date', '-time_from')
    
    @staticmethod
    def get_available_rooms(date, time_from, time_to):
        reserved_rooms = Reservation.objects.filter(
            date=date,
            time_from__lt=time_to,
            time_to__gt=time_from,
            status=Reservation.ReservationStatus.ACTIVE
        )

        return Room.objects.exclude(id__in=reserved_rooms).filter(
            status=Room.RoomStatus.AVAILABLE
        )
