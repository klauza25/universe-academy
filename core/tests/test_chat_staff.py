"""Tests du canal de discussion staff pour les réunions."""
from django.urls import reverse

from core.models import AccountStatus, Conversation, Message, RoleKey

from .base import BusinessTestBase


class ChatStaffTests(BusinessTestBase):
    def test_le_canal_est_unique_et_synchronise_les_postes_actifs(self):
        inactif = self.make_user(
            RoleKey.DIRECTION, 'inactif@test.local',
            status=AccountStatus.DISABLED,
        )
        conversation, cree = Conversation.pour_staff()
        self.assertTrue(cree)
        self.assertEqual(conversation.kind, Conversation.Kind.STAFF)

        participants = set(conversation.participants.values_list('pk', flat=True))
        for actif in (self.super_admin, self.admin, self.direction,
                      self.assistant, self.peda, self.formateur):
            self.assertIn(actif.pk, participants)
        self.assertNotIn(self.etudiant.pk, participants)
        self.assertNotIn(inactif.pk, participants)

        again, cree_again = Conversation.pour_staff()
        self.assertFalse(cree_again)
        self.assertEqual(again.pk, conversation.pk)
        self.assertEqual(Conversation.objects.filter(
            kind=Conversation.Kind.STAFF).count(), 1)

    def test_un_nouveau_staff_entre_dans_le_canal_sans_geste_manuel(self):
        conversation, _ = Conversation.pour_staff()
        nouveau = self.make_user(RoleKey.FORMATEUR, 'nouveau@test.local')

        self.assertNotIn(
            nouveau.pk, conversation.participants.values_list('pk', flat=True))
        self.client_for(nouveau).get(reverse('core:dashboard:messagerie'))
        self.assertIn(
            nouveau.pk, conversation.participants.values_list('pk', flat=True))

    def test_la_messagerie_propose_le_groupe_aux_staffs_seulement(self):
        Conversation.pour_staff()
        page = self.client_for(self.direction).get(
            reverse('core:dashboard:messagerie'))
        self.assertContains(page, 'Réunions staff')
        self.assertContains(page, 'Staff — réunions')
        self.assertContains(page, reverse('core:dashboard:messagerie-staff'))

        page = self.client_for(self.etudiant).get(
            reverse('core:dashboard:messagerie'))
        self.assertNotContains(page, 'Réunions staff')

    def test_un_staff_ouvre_le_canal_et_y_ecrit(self):
        conversation, _ = Conversation.pour_staff()
        self.assertRedirects(
            self.client_for(self.peda).get(
                reverse('core:dashboard:messagerie-staff')),
            reverse('core:dashboard:messagerie-detail', args=[conversation.id]),
            fetch_redirect_response=False,
        )
        self.client_for(self.peda).post(
            reverse('core:dashboard:messagerie-send', args=[conversation.id]),
            {'body': 'Ordre du jour de la réunion'},
        )
        self.assertTrue(Message.objects.filter(
            conversation=conversation,
            body='Ordre du jour de la réunion',
        ).exists())

    def test_un_etudiant_ne_peut_pas_ouvrir_le_canal(self):
        conversation, _ = Conversation.pour_staff()
        detail = reverse(
            'core:dashboard:messagerie-detail', args=[conversation.id])
        self.assertEqual(
            self.client_for(self.etudiant).get(detail).status_code, 404)
        self.assertEqual(
            self.client_for(self.etudiant).get(
                reverse('core:dashboard:messagerie-staff')).status_code, 404)
