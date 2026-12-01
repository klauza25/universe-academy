"""Suppression d'un compte depuis la fiche super administrateur.

La suppression est une opération sensible : elle n'est ouverte qu'au
super administrateur, jamais sur soi-même, jamais sur le dernier super
administrateur actif, et elle est refusée dès qu'un paiement ou un certificat
engage l'historique financier. Chaque suppression réussie est auditée.
"""
from django.urls import reverse

from core.models import (
    AuditLog, Enrollment, Payment, RoleKey, User,
)

from .base import BusinessTestBase

LIST_URL = 'core:dashboard:user-list'
DETAIL_URL = 'core:dashboard:user-detail'
DELETE_URL = 'core:dashboard:user-delete'


class SuppressionUtilisateurTests(BusinessTestBase):
    def setUp(self):
        super().setUp()
        self.client_super = self.client_for(self.super_admin)

    def detail_url(self, user):
        return reverse(DETAIL_URL, args=[user.id])

    def delete_url(self, user):
        return reverse(DELETE_URL, args=[user.id])

    # -- Visibilité ---------------------------------------------------

    def test_le_bouton_est_reserve_au_super_administrateur(self):
        response = self.client_super.get(self.detail_url(self.secretaire))
        self.assertTrue(response.context['can_delete_user'])
        self.assertContains(response, self.delete_url(self.secretaire))
        self.assertContains(response, 'Supprimer ce compte')

        for acteur in (self.assistant, self.admin):
            with self.subTest(acteur=acteur.email):
                page = self.client_for(acteur).get(
                    self.detail_url(self.secretaire))
                self.assertFalse(page.context['can_delete_user'])
                self.assertNotContains(page, self.delete_url(self.secretaire))

    def test_aucun_bouton_sur_sa_propre_fiche(self):
        response = self.client_super.get(self.detail_url(self.super_admin))
        self.assertFalse(response.context['can_delete_user'])
        self.assertNotContains(response, self.delete_url(self.super_admin))

    # -- Suppression réussie ------------------------------------------

    def test_super_administrateur_supprime_un_compte_sans_historique(self):
        cible = self.make_user(RoleKey.ETUDIANT, 'supprimable@test.local')
        dossier = Enrollment.objects.create(
            student=cible,
            session=self.session,
            status=Enrollment.Status.ACTIVE,
            start_date=self.today,
            tariff_amount=1000,
            discount_amount=0,
            net_amount=1000,
            registered_by=self.secretaire,
        )

        response = self.client_super.post(self.delete_url(cible))

        self.assertRedirects(
            response, reverse(LIST_URL), fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(id=cible.id).exists())
        # L'inscription liée part en cascade, comme l'annonce la fiche.
        self.assertFalse(Enrollment.objects.filter(id=dossier.id).exists())
        self.assert_audited('USER_DELETE', cible.id)

    def test_get_ne_supprime_pas(self):
        cible = self.make_user(RoleKey.ASSISTANT_ADMIN, 'cible@test.local')

        response = self.client_super.get(self.delete_url(cible))

        self.assertRedirects(response, self.detail_url(cible))
        self.assertTrue(User.objects.filter(id=cible.id).exists())

    # -- Garde-fous ----------------------------------------------------

    def test_assistant_et_admin_ne_peuvent_pas_supprimer(self):
        cible = self.make_user(
            RoleKey.RESPONSABLE_PEDAGOGIQUE, 'protege@test.local')

        for acteur in (self.assistant, self.admin):
            with self.subTest(acteur=acteur.email):
                response = self.client_for(acteur).post(self.delete_url(cible))
                self.assertEqual(response.status_code, 403)

        self.assertTrue(User.objects.filter(id=cible.id).exists())
        self.assertFalse(AuditLog.objects.filter(action='USER_DELETE').exists())

    def test_le_super_administrateur_ne_peut_pas_se_supprimer(self):
        response = self.client_super.post(self.delete_url(self.super_admin))

        self.assertRedirects(response, self.detail_url(self.super_admin))
        self.assertTrue(User.objects.filter(id=self.super_admin.id).exists())

    def test_suppression_refusee_si_paiement(self):
        Payment.objects.create(
            enrollment=self.enrollment,
            amount=7000,
            method=Payment.Method.CASH,
            recorded_by=self.assistant,
        )

        response = self.client_super.post(
            self.delete_url(self.etudiant), follow=True)

        self.assertContains(response, 'paiements ou des certificats')
        self.assertTrue(User.objects.filter(id=self.etudiant.id).exists())
        self.assertFalse(AuditLog.objects.filter(
            action='USER_DELETE', entity_id=str(self.etudiant.id)).exists())

    def test_django_admin_ne_contourne_pas_les_garde_fous(self):
        """La suppression n'a qu'une porte : l'action auditée du tableau de bord."""
        from django.contrib import admin

        modele_admin = admin.site._registry[User]
        self.assertFalse(modele_admin.has_delete_permission(
            self._requete_super_admin()))
        self.assertNotIn('delete_selected', modele_admin.get_actions(
            self._requete_super_admin()))

    def _requete_super_admin(self):
        request = self.client_super.get(
            reverse('admin:index')).wsgi_request
        request.user = self.super_admin
        return request
