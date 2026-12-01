from django.test import TestCase

from chat.models import RoomMember
from chat.rooms import get_or_create_room

from .mixins import ChatTestMixin


class ChatRoomsTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # get_or_create_room

    def test_creates_new_room(self):
        """Creates new room"""
        seeker_user = super().new_user("seeker")
        provider_user = super().new_user("provider")

        room = get_or_create_room(seeker_user, provider_user)

        self.assertEqual(room.roommember_set.count(), 2)
        self.assertTrue(
            room.roommember_set.filter(
                user=seeker_user,
                role=RoomMember.Role.SEEKER,
            ).exists()
        )
        self.assertTrue(
            room.roommember_set.filter(
                user=provider_user,
                role=RoomMember.Role.PROVIDER,
            ).exists()
        )

    def test_finds_existing_room(self):
        """Finds existing room"""
        seeker_user = super().new_user("seeker")
        provider_user = super().new_user("provider")

        room1 = get_or_create_room(seeker_user, provider_user)
        room2 = get_or_create_room(seeker_user, provider_user)

        self.assertEqual(room1.pk, room2.pk)
