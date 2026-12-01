from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from chat.models import Message, Room, RoomMember

User = get_user_model()


class ChatTestMixin:
    """
    Test fixtures for the chat app.
    """

    @transaction.atomic
    def setUp(self):
        """
        Users:
        - Prishe: provider
        - Ulmia:  seeker

        Rooms:
        - Prishe: Prishe is the only member.
        - Shared: Prishe and Ulmia are members.
        - Unused: No members.

        Messages:
        - "Hello!" sent by Prishe in the Shared room.
        - "Hello!" sent by Prishe in the Prishe room.
        """
        self.user_prishe = User.objects.create_user(
            username="prishe",
            password="password",
        )
        self.user_ulmia = User.objects.create_user(
            username="ulmia",
            password="password",
        )

        # Fake a message date so that rooms show in queryset
        now = timezone.now()

        self.room_shared = Room.objects.create(last_message_at=now)
        self.room_prishe = Room.objects.create(last_message_at=now)
        self.room_unused = Room.objects.create()

        RoomMember.objects.create(
            user=self.user_prishe,
            room=self.room_shared,
            role=RoomMember.Role.PROVIDER,
            joined_at=now,
            read_at=now,
        )
        RoomMember.objects.create(
            user=self.user_ulmia,
            room=self.room_shared,
            role=RoomMember.Role.SEEKER,
            joined_at=now,
            read_at=now,
        )
        RoomMember.objects.create(
            user=self.user_prishe,
            room=self.room_prishe,
            role=RoomMember.Role.PROVIDER,
            joined_at=now,
            read_at=now,
        )

        Message.objects.create(
            room=self.room_prishe,
            user=self.user_prishe,
            message="Hello!",
            created_at=now,
        )
        Message.objects.create(
            room=self.room_shared,
            user=self.user_prishe,
            message="Hello!",
            created_at=now,
        )

    def new_user(self, username):
        return User.objects.create_user(
            username=username,
            password="password",
        )

    @transaction.atomic
    def new_shared_room(self, provider, seeker):
        room = Room.objects.create()

        RoomMember.objects.create(
            user=provider,
            room=room,
            role=RoomMember.Role.PROVIDER,
        )
        RoomMember.objects.create(
            user=seeker,
            room=room,
            role=RoomMember.Role.SEEKER,
        )

        return room
