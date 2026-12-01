from django.db import transaction

from booking.models import JobPost, JobReq
from chat.models import Room, RoomMember


def get_or_create_room(seeker_user, provider_user):

    rooms = Room.objects.filter(roommember__user=seeker_user).filter(
        roommember__user=provider_user
    )
    room = next((r for r in rooms if r.roommember_set.count() == 2), None)

    if room is None:
        with transaction.atomic():
            room = Room.objects.create()
            RoomMember.objects.create(
                room=room, user=seeker_user, role=RoomMember.Role.SEEKER
            )
            RoomMember.objects.create(
                room=room, user=provider_user, role=RoomMember.Role.PROVIDER
            )

    return room


def get_seeker(room):
    member = (
        RoomMember.objects.filter(
            room=room,
            role=RoomMember.Role.SEEKER,
        )
        .select_related("user")
        .first()
    )

    user = member.user if member else None

    profile = getattr(user, "seeker_profile", None) if user else None

    return {
        "user": user,
        "profile": profile,
    }


def get_provider(room):
    member = (
        RoomMember.objects.filter(
            room=room,
            role=RoomMember.Role.PROVIDER,
        )
        .select_related("user")
        .first()
    )

    user = member.user if member else None

    profile = getattr(user, "provider_profile", None) if user else None

    return {
        "user": user,
        "profile": profile,
    }


def get_room_job_context(room):
    members = RoomMember.objects.filter(
        room=room,
        role__in=[
            RoomMember.Role.SEEKER,
            RoomMember.Role.PROVIDER,
        ],
    ).select_related("user")

    participants = {member.role: member.user for member in members}

    seeker_user = participants.get(RoomMember.Role.SEEKER)
    provider_user = participants.get(RoomMember.Role.PROVIDER)

    if not seeker_user or not provider_user:
        return None

    seeker = getattr(seeker_user, "seeker_profile", None)
    provider = getattr(provider_user, "provider_profile", None)

    if not seeker or not provider:
        return None

    return {
        "seeker_requests": JobPost.objects.filter(
            seeker=seeker,
            provider=provider,
            status="open",
        ),
        "provider_requests": JobReq.objects.filter(
            job__seeker=seeker,
            provider=provider,
            job__status="open",
            dismissed=False,
            status="pending",
        ).select_related("job"),
        "accepted_bookings": JobPost.objects.filter(
            seeker=seeker,
            provider=provider,
            status="accepted",
        ),
    }
