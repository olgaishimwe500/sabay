from django.db import transaction

from chat.models import Room, RoomMember


def get_or_create_room(seeker_user, provider_user):

    rooms = Room.objects.filter(roommember__user=seeker_user).filter(
        roommember__user=provider_user
    )
    room = next((r for r in rooms if r.roommember_set.count() == 2), None)

    if room is None:
        with transaction.atomic():
            room = Room.objects.create()
            RoomMember.objects.create(room=room, user=seeker_user)
            RoomMember.objects.create(room=room, user=provider_user)

    return room
