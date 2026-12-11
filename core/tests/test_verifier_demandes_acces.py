"""Tests du diagnostic en lecture seule des demandes d'accès."""
from io import StringIO

from django.core.management import call_command

from core.models import AccessRequest, RoleKey

from .base import BusinessTestBase


class VerifierDemandesAccesTests(BusinessTestBase):
    def test_signale_les_decisions_incoherentes_sans_modifier_les_donnees(self):
        demande = AccessRequest.objects.create(
            user=self.formateur,
            requested_role=RoleKey.FORMATEUR,
            assigned_role=RoleKey.ETUDIANT,
            status=AccessRequest.Status.APPROVED,
            decision_note='existant',
        )

        sortie = StringIO()
        call_command('verifier_demandes_acces', stdout=sortie)
        rapport = sortie.getvalue()

        self.assertIn(str(demande.id), rapport)
        self.assertIn('rôle demandé', rapport)
        self.assertIn('approuvée sans approbateur', rapport)
        self.assertIn('note de doublon', rapport)
        self.assertIn('aucune modification effectuée', rapport)

        demande.refresh_from_db()
        self.assertEqual(demande.assigned_role, RoleKey.ETUDIANT)
        self.assertIsNone(demande.reviewed_by)

    def test_une_decision_coherente_n_est_pas_signalee(self):
        demande = AccessRequest.objects.create(
            user=self.direction,
            requested_role=RoleKey.DIRECTION,
            assigned_role=RoleKey.DIRECTION,
            status=AccessRequest.Status.APPROVED,
            reviewed_by=self.super_admin,
        )

        sortie = StringIO()
        call_command('verifier_demandes_acces', stdout=sortie)
        self.assertNotIn(str(demande.id), sortie.getvalue())
