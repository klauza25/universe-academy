"""Tests du pointage quotidien des formateurs."""
from django.urls import reverse
from django.utils import timezone

from core.models import AccountStatus, RoleKey, TrainerCheckIn

from .base import BusinessTestBase

CHECKIN_URL = 'core:dashboard:trainer-checkin'


class TrainerCheckInTests(BusinessTestBase):
    def setUp(self):
        self.formateur.generate_internal_code(RoleKey.FORMATEUR)
        self.formateur.save(update_fields=['internal_code'])
        self.code = self.formateur.internal_code
        self.nom = self.formateur.get_full_name()
        # Le poste de la direction sert de borne de pointage aux formateurs.
        self.kiosk = self.client_for(self.direction)

    def _pointer(self, nom=None, identifiant=None, follow=False):
        return self.kiosk.post(
            reverse(CHECKIN_URL),
            {
                'name': nom or self.nom,
                'identifier': identifiant or self.code,
            },
            follow=follow,
        )

    def test_le_bouton_est_sur_les_tableaux_de_bord_de_l_administration(self):
        lien = reverse(CHECKIN_URL)
        cas = (
            (self.direction, 'core:dashboard:direction-dashboard', True),
            (self.assistant, 'core:dashboard:comptabilite-dashboard', True),
            (self.peda, 'core:dashboard:resp-peda-dashboard', True),
            (self.admin, 'core:dashboard:admin-dashboard', True),
            (self.super_admin, 'core:dashboard:super-admin-dashboard', True),
            (self.assistant, 'core:dashboard:secretaire-dashboard', False),
            (self.formateur, 'core:dashboard:formateur-dashboard', False),
        )
        for utilisateur, nom_route, visible in cas:
            with self.subTest(route=nom_route):
                page = self.client_for(utilisateur).get(reverse(nom_route))
                self.assertEqual(page.status_code, 200)
                if visible:
                    self.assertContains(page, lien)
                else:
                    self.assertNotContains(page, lien)

    def test_la_page_de_pointage_exige_une_connexion(self):
        response = self.client.get(reverse(CHECKIN_URL))
        self.assertRedirects(
            response, reverse('core:login'), fetch_redirect_response=False)

    def test_les_roles_administratifs_ouvrent_la_page(self):
        for utilisateur in (
            self.direction, self.assistant, self.peda,
            self.admin, self.super_admin,
        ):
            with self.subTest(role=utilisateur.primary_role):
                page = self.client_for(utilisateur).get(reverse(CHECKIN_URL))
                self.assertEqual(page.status_code, 200)
                self.assertContains(page, 'Valider ma présence')
                self.assertContains(page, 'name="name"')
                self.assertContains(page, 'name="identifier"')

    def test_un_formateur_ne_peut_pas_pointer_depuis_son_compte(self):
        client = self.client_for(self.formateur)
        page = client.get(reverse(CHECKIN_URL))
        self.assertEqual(page.status_code, 403)

        response = client.post(reverse(CHECKIN_URL), {
            'name': self.nom,
            'identifier': self.code,
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(TrainerCheckIn.objects.exists())

    def test_un_etudiant_ne_peut_pas_ouvrir_la_page(self):
        response = self.client_for(self.etudiant).get(reverse(CHECKIN_URL))
        self.assertEqual(response.status_code, 403)

    def test_un_formateur_valide_sa_presence(self):
        response = self._pointer()
        self.assertRedirects(response, reverse(CHECKIN_URL))

        pointage = TrainerCheckIn.objects.get(trainer=self.formateur)
        self.assertEqual(pointage.date, timezone.localdate())
        self.assert_audited('TRAINER_CHECK_IN', pointage.pk)

    def test_le_nom_est_reconnu_sans_accents_et_sans_ordre_impose(self):
        self.formateur.first_name = 'Jean-Éric'
        self.formateur.last_name = 'Kouassi'
        self.formateur.save(update_fields=['first_name', 'last_name'])

        response = self._pointer(
            nom='kouassi jean eric', identifiant=self.code.lower(),
        )
        self.assertRedirects(response, reverse(CHECKIN_URL))
        self.assertTrue(
            TrainerCheckIn.objects.filter(trainer=self.formateur).exists())

    def test_un_nom_ou_un_identifiant_inconnu_est_refuse(self):
        for nom, identifiant in (
            (self.nom, 'UA-FRM-9999'),
            ('Personne Inconnue', self.code),
        ):
            with self.subTest(nom=nom):
                response = self._pointer(nom=nom, identifiant=identifiant)
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response, "Nom ou identifiant incorrect")
        self.assertFalse(TrainerCheckIn.objects.exists())

    def test_un_etudiant_ne_peut_pas_pointer_comme_formateur(self):
        response = self._pointer(
            nom=self.etudiant.get_full_name(),
            identifiant=self.etudiant.internal_code,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nom ou identifiant incorrect")
        self.assertFalse(TrainerCheckIn.objects.exists())

    def test_un_formateur_desactive_ne_peut_pas_pointer(self):
        self.formateur.account_status = AccountStatus.SUSPENDED
        self.formateur.save(update_fields=['account_status'])

        response = self._pointer()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nom ou identifiant incorrect")
        self.assertFalse(TrainerCheckIn.objects.exists())

    def test_un_second_pointage_ne_cree_pas_de_doublon(self):
        self._pointer()
        self.assertEqual(TrainerCheckIn.objects.count(), 1)

        response = self._pointer(follow=True)
        self.assertEqual(TrainerCheckIn.objects.count(), 1)
        self.assertContains(response, "déjà pointé")

    def test_la_liste_des_presents_est_visible_par_les_roles_administratifs(self):
        autre = self.make_user(RoleKey.FORMATEUR, 'formateur2@test.local')
        autre.first_name = 'Aline'
        autre.last_name = 'Mabiala'
        autre.save(update_fields=['first_name', 'last_name'])
        TrainerCheckIn.objects.create(trainer=autre, date=timezone.localdate())

        for utilisateur in (
            self.direction, self.assistant, self.peda,
            self.admin, self.super_admin,
        ):
            with self.subTest(role=utilisateur.primary_role):
                page = self.client_for(utilisateur).get(reverse(CHECKIN_URL))
                self.assertEqual(page.status_code, 200)
                self.assertContains(page, autre.display_label)
