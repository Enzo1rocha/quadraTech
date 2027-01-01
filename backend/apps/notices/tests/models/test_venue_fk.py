from datetime import date

from django.test import TestCase

from apps.notices.models import Notice, NoticeDuration, NoticeType
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class NoticeVenueFKTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='u@t.com', password='x', name='U', role='ADMIN',
            position='P', telephone='1',
        )
        self.nt = NoticeType.objects.create(name='Manutenção')
        self.nd = NoticeDuration.objects.create(name='1 dia', duration_hours=24)

        vt = VenueType.objects.create(name='Quadra')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='Q1', icon='@', venue_type=vt, venue_status=vs,
        )

    def _notice(self, **overrides):
        defaults = {
            'title': 'T', 'description': 'D',
            'author': self.user,
            'type': self.nt, 'duration': self.nd,
        }
        defaults.update(overrides)
        return Notice.objects.create(**defaults)

    def test_venue_is_optional(self):
        n = self._notice()
        self.assertIsNone(n.venue)

    def test_venue_can_be_set(self):
        n = self._notice(venue=self.venue)
        self.assertEqual(n.venue, self.venue)

    def test_venue_related_name(self):
        self._notice(venue=self.venue)
        self.assertEqual(self.venue.notices.count(), 1)

    def test_venue_protected_from_delete_when_has_notice(self):
        """PROTECT: venue com avisos não pode ser fisicamente deletado."""
        from django.db.models.deletion import ProtectedError
        self._notice(venue=self.venue)
        with self.assertRaises(ProtectedError):
            self.venue.delete()