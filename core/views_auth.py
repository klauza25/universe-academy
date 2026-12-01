"""Mot de passe oublié : la porte de secours d'un compte.

Le parcours s'appuie sur les vues d'authentification de Django (jeton signé,
usage unique, expiration) et n'ajoute que ce que le projet exige : les
gabarits publics de la plateforme, un e-mail signé du nom de l'établissement
et des champs au style maison. La réponse est toujours la même, que l'adresse
existe ou non : on ne révèle jamais qui possède un compte.
"""
from django.conf import settings
from django.contrib.auth import get_user_model, views as auth_views
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _

from . import parametres
from .forms import INPUT_CLASS


class MotDePasseOublieForm(PasswordResetForm):
    """Le champ e-mail au style des formulaires publics."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].label = _("Adresse e-mail")
        self.fields['email'].widget.attrs.update({
            'class': INPUT_CLASS,
            'autocomplete': 'email',
            'autofocus': True,
        })


class NouveauMotDePasseForm(SetPasswordForm):
    """Les deux champs du nouveau mot de passe, au même style."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nom in ('new_password1', 'new_password2'):
            self.fields[nom].widget.attrs.update({
                'class': INPUT_CLASS,
                'autocomplete': 'new-password',
            })


class MotDePasseOublieView(auth_views.PasswordResetView):
    template_name = 'public/password_reset_form.html'
    email_template_name = 'emails/password_reset_email.html'
    subject_template_name = 'emails/password_reset_subject.txt'
    form_class = MotDePasseOublieForm
    success_url = reverse_lazy('core:password-reset-done')

    def form_valid(self, form):
        # Le nom de l'établissement signe l'e-mail ; la ligne de réglages est
        # lue au moment de l'envoi, jamais à l'import du module.
        self.extra_email_context = {'plateforme': parametres.ligne()}
        reponse = super().form_valid(form)
        if settings.DEBUG:
            # En développement, aucun SMTP n'est configuré : le lien qui vient
            # d'être « envoyé » est gardé pour l'afficher sur la page suivante.
            self.request.session['lien_reinitialisation_dev'] = \
                self.lien_de_developpement(form.cleaned_data['email'])
        return reponse

    @staticmethod
    def lien_de_developpement(email):
        """Le lien direct, réservé au mode DEBUG (aucune fuite en production)."""
        utilisateur = get_user_model().objects.filter(
            email__iexact=email, is_active=True).first()
        if utilisateur is None or not utilisateur.has_usable_password():
            return ''
        return reverse('core:password-reset-confirm', kwargs={
            'uidb64': urlsafe_base64_encode(force_bytes(utilisateur.pk)),
            'token': default_token_generator.make_token(utilisateur),
        })


class MotDePasseOublieEnvoyeView(auth_views.PasswordResetDoneView):
    template_name = 'public/password_reset_done.html'

    def get_context_data(self, **kwargs):
        contexte = super().get_context_data(**kwargs)
        # La session ne sert qu'une fois : le lien disparaît après affichage.
        contexte['lien_dev'] = self.request.session.pop(
            'lien_reinitialisation_dev', '')
        contexte['mode_developpement'] = settings.DEBUG
        return contexte


class MotDePasseReinitialiserView(auth_views.PasswordResetConfirmView):
    template_name = 'public/password_reset_confirm.html'
    form_class = NouveauMotDePasseForm
    success_url = reverse_lazy('core:password-reset-complete')


class MotDePasseReinitialiseView(auth_views.PasswordResetCompleteView):
    template_name = 'public/password_reset_complete.html'
