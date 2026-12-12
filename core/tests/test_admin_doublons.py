"""Tests de l'écran d'administration des doublons de comptes."""
from django.conf import settings
from django.urls import reverse

from core.models import (
    AccountStatus, AuditLog, Enrollment, Payment, User,
)

from .base import BusinessTestBase


class AdminDoublonsTests(BusinessTestBase):
    URL = '/' + settings.ADMIN_URL_PREFIX + 'doublons/'

    def setUp(self):
        super().setUp()
        self.super_admin.is_staff = True
        self.super_admin.is_superuser = True
        self.super_admin.save(update_fields=['is_staff', 'is_superuser'])

    def _doublons(self, email_importe):
        reel = User.objects.create_user(
            email='reel@test.local', password='x',
            first_name='Doublon', last_name='Test',
        )
        importe = User.objects.create_user(
            email=email_importe, password='x',
            first_name='Doublon', last_name='Test',
        )
        return reel, importe

    def _avec_paiement(self, compte):
        inscription = Enrollment.objects.create(
            student=compte, session=self.session, net_amount=1000,
        )
        Payment.objects.create(
            enrollment=inscription, amount=500,
            method=Payment.Method.CASH, status=Payment.Status.COMPLETED,
        )
        return inscription

    def test_l_url_admin_est_resolvable_et_reservee_au_super_admin(self):
        self.assertEqual(reverse('admin:ua-admin-doublons'), self.URL)
        self.assertEqual(reverse('admin:index'), '/adklaus@/')
        self.assertEqual(self.client.get('/admin/').status_code, 404)

        page = self.client_for(self.super_admin).get(self.URL)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Doublons de comptes')

        self.direction.is_staff = True
        self.direction.save(update_fields=['is_staff'])
        self.assertEqual(
            self.client_for(self.direction).get(self.URL).status_code, 403)

    def test_la_liste_montre_les_deux_comptes_homonymes(self):
        reel, importe = self._doublons('doublon@sans-adresse.local')
        self._avec_paiement(importe)

        page = self.client_for(self.super_admin).get(self.URL)
        self.assertContains(page, reel.email)
        self.assertContains(page, importe.email)
        self.assertContains(page, 'name="conserver"')
        self.assertContains(page, 'name="doublon"')

    def test_le_rapprochement_transfert_les_paiements_sans_rien_supprimer(self):
        reel, importe = self._doublons('doublon@sans-adresse.local')
        inscription = self._avec_paiement(importe)

        response = self.client_for(self.super_admin).post(self.URL, {
            'conserver': str(reel.id),
            'doublon': str(importe.id),
            'action': 'rapprocher',
        })
        self.assertRedirects(response, self.URL)

        importe.refresh_from_db()
        inscription.refresh_from_db()
        self.assertEqual(inscription.student_id, reel.id)
        self.assertEqual(inscription.payments.count(), 1)
        self.assertEqual(importe.account_status, AccountStatus.DISABLED)
        self.assertTrue(
            AuditLog.objects.filter(
                action='ACCOUNT_RECONCILE', entity_id=str(importe.id)
            ).exists()
        )

    def test_la_suppression_refuse_un_compte_qui_porte_un_paiement(self):
        reel, importe = self._doublons('doublon@sans-adresse.local')
        self._avec_paiement(importe)

        self.client_for(self.super_admin).post(self.URL, {
            'conserver': str(reel.id),
            'doublon': str(importe.id),
            'action': 'supprimer',
            'confirmation': 'oui',
        })
        self.assertTrue(User.objects.filter(pk=importe.id).exists())

    def test_la_suppression_d_un_compte_vide_est_tracee(self):
        reel, importe = self._doublons('doublon@sans-adresse.local')

        self.client_for(self.super_admin).post(self.URL, {
            'conserver': str(reel.id),
            'doublon': str(importe.id),
            'action': 'supprimer',
            'confirmation': 'oui',
        })
        self.assertFalse(User.objects.filter(pk=importe.id).exists())
        self.assertTrue(
            AuditLog.objects.filter(
                action='ACCOUNT_DELETE', entity_id=str(importe.id)
            ).exists()
        )

    def test_une_suppression_sans_confirmation_est_refusee(self):
        reel, importe = self._doublons('doublon@sans-adresse.local')

        self.client_for(self.super_admin).post(self.URL, {
            'conserver': str(reel.id),
            'doublon': str(importe.id),
            'action': 'supprimer',
        })
        self.assertTrue(User.objects.filter(pk=importe.id).exists())
