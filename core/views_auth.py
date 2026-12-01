"""Mot de passe oublié : la porte de secours d'un compte.

Le parcours s'appuie sur les vues d'authentification de Django (jeton signé,
usage unique, expiration) et n'ajoute que ce que le projet exige : les
gabarits publics de la plateforme, un e-mail signé du nom de l'établissement
et des champs au style maison. La réponse est toujours la même, que l'adresse
existe ou non : on ne révèle jamais qui possède un compte.
"""
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.urls import reverse_lazy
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
        return super().form_valid(form)


class MotDePasseOublieEnvoyeView(auth_views.PasswordResetDoneView):
    template_name = 'public/password_reset_done.html'


class MotDePasseReinitialiserView(auth_views.PasswordResetConfirmView):
    template_name = 'public/password_reset_confirm.html'
    form_class = NouveauMotDePasseForm
    success_url = reverse_lazy('core:password-reset-complete')


class MotDePasseReinitialiseView(auth_views.PasswordResetCompleteView):
    template_name = 'public/password_reset_complete.html'
