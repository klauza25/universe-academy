"""Le parcours « mot de passe oublié ».

Ce que ces tests protègent :
- la page se rejoint depuis la connexion et accepte une adresse ;
- la réponse ne dit jamais si l'adresse possède un compte (aucune fuite) ;
- l'e-mail part avec un lien signé, au nom de l'établissement ;
- le lien valide change réellement le mot de passe, et une seule fois ;
- un jeton invalide et un mot de passe trop faible sont refusés.
"""
import re

from django.contrib.auth import authenticate
from django.core import mail
from django.test import override_settings
from django.urls import reverse

from core import parametres

from .base import BusinessTestBase, TEST_PASSWORD

NOUVEAU_MOT_DE_PASSE = 'NouveauPass2026!'


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class MotDePasseOublieTests(BusinessTestBase):
    def lien_de_reinitialisation(self):
        """Le lien absolu contenu dans le dernier e-mail envoyé."""
        corps = mail.outbox[-1].body
        trouve = re.search(r'https?://testserver(/reinitialiser/\S+)', corps)
        self.assertIsNotNone(trouve, "l'e-mail doit contenir le lien de réinitialisation")
        return trouve.group(1)

    # -- Formulaires et page de demande --------------------------------

    def test_la_connexion_propose_le_lien(self):
        response = self.client.get(reverse('core:login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('core:password-reset'))
        self.assertContains(response, 'Mot de passe oublié')

    def test_la_page_de_demande_est_publique(self):
        response = self.client.get(reverse('core:password-reset'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'Envoyer le lien')

    # -- Envoi de l'e-mail --------------------------------------------

    def test_une_adresse_connue_recoit_un_lien_signe(self):
        response = self.client.post(
            reverse('core:password-reset'), {'email': self.etudiant.email})

        self.assertRedirects(response, reverse('core:password-reset-done'))
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertIn(parametres.nom(), message.subject)
        self.assertIn(parametres.nom(), message.body)
        self.assertNotIn('\n', message.subject)
        self.assertIn('/reinitialiser/', message.body)

    def test_une_adresse_inconnue_ne_revele_rien(self):
        """Même redirection, même page : aucun compte n'est trahi."""
        connue = self.client.post(
            reverse('core:password-reset'), {'email': self.etudiant.email})
        inconnue = self.client.post(
            reverse('core:password-reset'), {'email': 'inconnu@test.local'})

        self.assertRedirects(connue, reverse('core:password-reset-done'))
        self.assertRedirects(inconnue, reverse('core:password-reset-done'))
        self.assertEqual(len(mail.outbox), 1)

    # -- Aide au développement ----------------------------------------

    @override_settings(DEBUG=True)
    def test_le_lien_direct_est_affiche_en_developpement(self):
        """Sans SMTP, le lien s'affiche à l'écran pour rendre le parcours testable."""
        response = self.client.post(
            reverse('core:password-reset'),
            {'email': self.etudiant.email}, follow=True)

        self.assertContains(response, 'Mode développement')
        trouve = re.search(r'href="(/reinitialiser/[^"]+)"',
                           response.content.decode())
        self.assertIsNotNone(trouve)
        page = self.client.get(trouve.group(1), follow=True)
        self.assertContains(page, 'Choisissez un nouveau mot de passe')

    @override_settings(DEBUG=True)
    def test_adresse_inconnue_n_affiche_aucun_lien_direct(self):
        response = self.client.post(
            reverse('core:password-reset'),
            {'email': 'inconnu@test.local'}, follow=True)

        self.assertNotContains(response, 'Mode développement')
        self.assertNotContains(response, '/reinitialiser/')
        self.assertContains(response, 'Aucun compte actif')

    @override_settings(DEBUG=False)
    def test_aucun_lien_direct_en_production(self):
        response = self.client.post(
            reverse('core:password-reset'),
            {'email': self.etudiant.email}, follow=True)

        self.assertNotContains(response, 'Mode développement')
        self.assertNotContains(response, 'Aucun compte actif')
        self.assertEqual(len(mail.outbox), 1)

    # -- Réinitialisation ---------------------------------------------

    def test_le_lien_valide_change_le_mot_de_passe(self):
        self.client.post(
            reverse('core:password-reset'), {'email': self.etudiant.email})
        lien = self.lien_de_reinitialisation()

        # Le premier GET redirige vers le jeton de session « set-password ».
        page = self.client.get(lien, follow=True)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Choisissez un nouveau mot de passe')
        url_formulaire = page.redirect_chain[-1][0]

        response = self.client.post(url_formulaire, {
            'new_password1': NOUVEAU_MOT_DE_PASSE,
            'new_password2': NOUVEAU_MOT_DE_PASSE,
        })
        self.assertRedirects(response, reverse('core:password-reset-complete'))

        self.etudiant.refresh_from_db()
        self.assertTrue(self.etudiant.check_password(NOUVEAU_MOT_DE_PASSE))
        self.assertFalse(self.etudiant.check_password(TEST_PASSWORD))
        self.assertIsNotNone(authenticate(
            username=self.etudiant.email, password=NOUVEAU_MOT_DE_PASSE))

        # La connexion par l'écran maison fonctionne avec le nouveau secret.
        client = self.client_class()
        connexion = client.post(reverse('core:login'), {
            'identifier': self.etudiant.email,
            'password': NOUVEAU_MOT_DE_PASSE,
        })
        self.assertEqual(connexion.status_code, 302)
        self.assertIn('_auth_user_id', client.session)

    def test_le_lien_ne_sert_qu_une_fois(self):
        self.client.post(
            reverse('core:password-reset'), {'email': self.etudiant.email})
        lien = self.lien_de_reinitialisation()
        page = self.client.get(lien, follow=True)
        url_formulaire = page.redirect_chain[-1][0]

        self.client.post(url_formulaire, {
            'new_password1': NOUVEAU_MOT_DE_PASSE,
            'new_password2': NOUVEAU_MOT_DE_PASSE,
        })

        # Le jeton d'origine a été consommé : il ne vaut plus rien.
        reuse = self.client.get(lien, follow=True)
        self.assertContains(reuse, 'Lien invalide')

    def test_un_jeton_invalide_affiche_le_message_dedie(self):
        lien = reverse('core:password-reset-confirm', kwargs={
            'uidb64': 'ab', 'token': 'jeton-invalide',
        })
        response = self.client.get(lien)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lien invalide')
        self.assertNotContains(response, 'name="new_password1"')

    def test_un_mot_de_passe_trop_faible_est_refuse(self):
        self.client.post(
            reverse('core:password-reset'), {'email': self.etudiant.email})
        lien = self.lien_de_reinitialisation()
        page = self.client.get(lien, follow=True)
        url_formulaire = page.redirect_chain[-1][0]

        response = self.client.post(url_formulaire, {
            'new_password1': 'court',
            'new_password2': 'court',
        })

        self.assertEqual(response.status_code, 200)
        self.etudiant.refresh_from_db()
        self.assertTrue(self.etudiant.check_password(TEST_PASSWORD))
        self.assertFalse(self.etudiant.check_password('court'))
