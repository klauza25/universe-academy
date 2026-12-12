"""Tests des commandes retour et actualiser de l'application installée."""
from django.urls import reverse

from .base import BusinessTestBase


class BackNavigationTests(BusinessTestBase):
    def test_le_tableau_de_bord_affiche_le_bouton_retour(self):
        dashboard = reverse('core:dashboard:dashboard-router')
        for utilisateur, route in (
            (self.direction, 'core:dashboard:direction-dashboard'),
            (self.etudiant, 'core:dashboard:etudiant-dashboard'),
        ):
            with self.subTest(role=utilisateur.primary_role):
                page = self.client_for(utilisateur).get(reverse(route))
                self.assertContains(page, 'data-ua-back')
                self.assertContains(page, f'data-fallback="{dashboard}"')
                self.assertContains(page, 'data-ua-refresh')
                self.assertContains(page, 'js/back-navigation.js')

    def test_les_pages_publiques_proposent_le_retour_dans_l_application(self):
        page = self.client.get(reverse('core:login'))
        self.assertContains(page, 'ua-back-btn')
        self.assertContains(page, 'ua-refresh-btn')
        self.assertContains(page, f'data-fallback="{reverse("core:home")}"')

    def test_une_page_publique_connectee_revient_vers_le_tableau_de_bord(self):
        page = self.client_for(self.direction).get(
            reverse('core:dashboard:trainer-checkin'))
        self.assertContains(
            page,
            f'data-fallback="{reverse("core:dashboard:dashboard-router")}"',
        )

    def test_l_accueil_de_l_application_propose_aussi_les_commandes(self):
        page = self.client.get(reverse('core:home'))
        self.assertContains(page, 'ua-back-btn')
        self.assertContains(page, 'ua-refresh-btn')
        self.assertContains(page, f'data-fallback="{reverse("core:home")}"')
