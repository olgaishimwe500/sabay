from datetime import timedelta
from functools import wraps
from unittest.mock import patch
from uuid import uuid7

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from chat.models import Message, Room, RoomMember

from .mixins import ChatTestMixin


def expect_login_required(func):
    @wraps(func)
    def wrapper(self):
        response = func(self)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    return wrapper


def expect_200_ok(func):
    @wraps(func)
    def wrapper(self):
        response = func(self)
        self.assertEqual(response.status_code, 200)

    return wrapper


def expect_404_not_found(func):
    @wraps(func)
    def wrapper(self):
        response = func(self)
        self.assertEqual(response.status_code, 404)

    return wrapper


def expect_405_method_not_allowed(func):
    @wraps(func)
    def wrapper(self):
        response = func(self)
        self.assertEqual(response.status_code, 405)

    return wrapper


class ChatIndexTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # Authentication

    @expect_login_required
    def test_index_requires_login(self):
        """Authentication: Index requires login"""
        return self.client.get(reverse("chat:index"))


class ChatConversationTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # Authentication

    @expect_login_required
    def test_requires_login(self):
        """Authentication: Conversation requires login"""
        return self.client.get(reverse("chat:conversation", args=[self.room_shared.pk]))

    # Room Membership

    @expect_200_ok
    def test_member_can_access_conversation(self):
        """Membership: can access room"""
        self.client.force_login(self.user_prishe)

        return self.client.get(reverse("chat:conversation", args=[self.room_shared.pk]))

    @expect_404_not_found
    def test_non_member_room_returns_404(self):
        """Membership: cannot access room"""
        self.client.force_login(self.user_ulmia)

        return self.client.get(reverse("chat:conversation", args=[self.room_prishe.pk]))

    @expect_404_not_found
    def test_nonexistent_room_returns_404(self):
        """Membership: room does not exist"""
        self.client.force_login(self.user_prishe)

        return self.client.get(reverse("chat:conversation", args=[uuid7()]))


class ChatProfileCardTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # Authentication

    @expect_login_required
    def test_requires_login(self):
        """Authentication: Profile card requires login"""
        return self.client.get(
            reverse(
                "chat:profile_card", args=[self.room_shared.pk, RoomMember.Role.SEEKER]
            )
        )

    # Room Membership

    @expect_404_not_found
    def test_non_member_room_returns_404(self):
        """Membership: cannot access profile card in other room"""
        self.client.force_login(self.user_ulmia)

        return self.client.get(
            reverse(
                "chat:profile_card", args=[self.room_prishe.pk, RoomMember.Role.SEEKER]
            )
        )

    # Profile card

    @patch("chat.views.get_seeker")
    def test_seeker(self, mock_get_seeker):
        """Returns seeker when asked for seeker"""
        self.client.force_login(self.user_prishe)

        person = object()
        mock_get_seeker.return_value = person

        response = self.client.get(
            reverse(
                "chat:profile_card", args=[self.room_shared.pk, RoomMember.Role.SEEKER]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.context["person"], person)
        self.assertEqual(response.context["role"], "seeker")

        mock_get_seeker.assert_called_once_with(self.room_shared)

    @patch("chat.views.get_provider")
    def test_provider(self, mock_get_provider):
        """Returns provider when asked for provider"""
        self.client.force_login(self.user_prishe)

        person = object()
        mock_get_provider.return_value = person

        response = self.client.get(
            reverse(
                "chat:profile_card",
                args=[self.room_shared.pk, RoomMember.Role.PROVIDER],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.context["person"], person)
        self.assertEqual(response.context["role"], "provider")

        mock_get_provider.assert_called_once_with(self.room_shared)


class ChatMobileBannerTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # Authentication

    @expect_login_required
    def test_requires_login(self):
        """Authentication: Mobile banner requires login"""
        return self.client.get(
            reverse("chat:mobile_banner", args=[self.room_shared.pk])
        )


class ChatNewTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()

    # Authentication

    @expect_login_required
    def test_requires_login(self):
        """Authentication: New chat requires login"""
        return self.client.post(
            reverse("chat:new"),
            {"user_id": self.user_prishe.pk},
        )

    # Method

    @expect_405_method_not_allowed
    def test_requires_post(self):
        """Method: Requires POST"""
        self.client.force_login(self.user_prishe)

        return self.client.get(reverse("chat:new"))

    # New conversation

    def test_creates_room(self):
        """Creates new room"""
        self.client.force_login(self.user_prishe)

        count_before = Room.objects.count()

        other_user = super().new_user("new_user")

        response = self.client.post(
            reverse("chat:new"),
            {"user_id": other_user.pk},
        )

        room = Room.objects.all().order_by("-created_at").first()

        self.assertRedirects(
            response,
            reverse("chat:conversation", args=[room.pk]),
        )
        self.assertEqual(Room.objects.count(), count_before + 1)
        self.assertEqual(room.roommember_set.count(), 2)

    def test_redirects_to_existing_room(self):
        """Redirects to existing room"""
        self.client.force_login(self.user_prishe)

        count_before = Room.objects.count()

        response = self.client.post(
            reverse("chat:new"),
            {"user_id": self.user_ulmia.pk},
        )

        self.assertRedirects(
            response,
            reverse("chat:conversation", args=[self.room_shared.pk]),
        )
        self.assertEqual(Room.objects.count(), count_before)

    def test_cannot_chat_with_self(self):
        """Redirects to chat index when trying to chat with self"""
        self.client.force_login(self.user_prishe)

        count_before = Room.objects.count()

        response = self.client.post(
            reverse("chat:new"),
            {"user_id": self.user_prishe.pk},
        )

        self.assertRedirects(response, reverse("chat:index"))
        self.assertEqual(Room.objects.count(), count_before)


class ChatRenderTestCase(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user_prishe)

    # Room Queryset

    def test_active_joined_rooms_in_queryset(self):
        """Joined rooms with messages returned in room_queryset"""
        response = self.client.get(reverse("chat:index"))

        self.assertCountEqual(
            response.context["room_queryset"],
            [self.room_shared, self.room_prishe],
        )

    def test_rooms_without_messages_excluded_from_queryset(self):
        """Rooms with null last_message_at not in room_queryset"""
        room = super().new_shared_room(self.user_prishe, self.user_ulmia)

        response = self.client.get(reverse("chat:index"))

        self.assertNotIn(
            room,
            response.context["room_queryset"],
        )

    def test_request_room_in_queryset(self):
        """Rooms in the request path are included in room_queryset"""
        room = super().new_shared_room(self.user_prishe, self.user_ulmia)
        uuid = room.pk

        response = self.client.get(reverse("chat:conversation", args=[uuid]))

        self.assertIn(
            room,
            response.context["room_queryset"],
        )

    def test_rooms_ordered_by_activity(self):
        """Rooms ordered by activity in room_queryset"""
        now = timezone.now()

        Room.objects.filter(pk=self.room_shared.pk).update(
            last_message_at=now - timedelta(hours=1)
        )
        Room.objects.filter(pk=self.room_prishe.pk).update(last_message_at=now)

        response = self.client.get(reverse("chat:index"))
        rooms = list(response.context["room_queryset"])

        self.assertEqual(
            [room.pk for room in rooms],
            [self.room_prishe.pk, self.room_shared.pk],
        )

    def test_annotates_rooms_with_unread_messages(self):
        """Annotate rooms unread in room_queryset"""
        Message.objects.create(
            room=self.room_shared,
            user=self.user_ulmia,
            message="Hello!",
        )

        response = self.client.get(reverse("chat:index"))

        rooms = {room.pk: room for room in response.context["room_queryset"]}

        self.assertTrue(rooms[self.room_shared.pk].has_unread)
        self.assertFalse(rooms[self.room_prishe.pk].has_unread)
