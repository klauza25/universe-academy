"""Espace d'administration des doublons de comptes.

Les écritures financières ne sont jamais supprimées ici : l'action principale
rapproche les comptes en transférant inscriptions et paiements vers le compte
choisi, puis désactive le doublon. La suppression définitive n'est proposée
que pour un compte sans inscription ni paiement, avec confirmation explicite.
"""
from django.contrib import admin, messages
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import path
from django.utils.translation import gettext_lazy as _

from .data_tools import niveau_ressemblance
from .models import Payment, RoleKey, User
from .utils import groupes_doublons, log_audit, rapprocher_comptes


def _meme_personne(premier, second):
    return niveau_ressemblance(
        f'{premier.first_name} {premier.last_name}',
        f'{second.first_name} {second.last_name}',
    ) in {'exact', 'probable'}


def _proteger(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden(
            _("Cette opération est réservée au super administrateur."))
    return None


def _resume(compte):
    return {
        'email': compte.email,
        'statut': compte.account_status,
        'roles': list(compte.roles.values_list('key', flat=True)),
        'inscriptions': compte.enrollments.count(),
        'paiements': Payment.objects.filter(
            enrollment__student=compte,
            status=Payment.Status.COMPLETED,
        ).count(),
    }


@admin.site.admin_view
def doublons(request):
    """Liste des homonymes et validation du compte à conserver."""
    refus = _proteger(request)
    if refus:
        return refus

    if request.method == 'POST':
        conserve_id = request.POST.get('conserver', '')
        doublon_id = request.POST.get('doublon', '')
        action = request.POST.get('action', '')
        try:
            conserver = User.objects.get(pk=conserve_id)
            doublon = User.objects.get(pk=doublon_id)
        except (User.DoesNotExist, ValueError):
            messages.error(request, _("Sélectionnez deux comptes valides."))
            return redirect('admin:ua-admin-doublons')

        if conserver.pk == doublon.pk or not _meme_personne(conserver, doublon):
            messages.error(
                request,
                _("Les deux comptes sélectionnés ne forment pas un doublon."),
            )
            return redirect('admin:ua-admin-doublons')

        if doublon.is_superuser or doublon.roles.filter(key=RoleKey.SUPER_ADMIN).exists():
            messages.error(
                request,
                _("Un super administrateur ne peut pas être traité comme un doublon."),
            )
            return redirect('admin:ua-admin-doublons')

        avant = _resume(doublon)

        if action == 'rapprocher':
            with transaction.atomic():
                transfert = rapprocher_comptes(conserver, doublon)
                log_audit(
                    request, 'ACCOUNT_RECONCILE', 'User', str(doublon.id),
                    before=avant,
                    after={
                        **_resume(doublon),
                        'compte_conserve': str(conserver.id),
                        **transfert,
                    },
                )
            messages.success(
                request,
                _("Compte %(email)s rapproché de %(cible)s : %(paiements)d paiement(s) transférés.")
                % {
                    'email': doublon.email,
                    'cible': conserver.email,
                    'paiements': transfert['paiements'],
                },
            )
        elif action == 'supprimer':
            if request.POST.get('confirmation') != 'oui':
                messages.error(
                    request,
                    _("Cochez la confirmation de suppression définitive."),
                )
                return redirect('admin:ua-admin-doublons')
            if avant['inscriptions'] or avant['paiements']:
                messages.error(
                    request,
                    _("Ce compte porte des inscriptions ou des paiements : rapprochez-le plutôt que de le supprimer."),
                )
                return redirect('admin:ua-admin-doublons')
            identifiant = str(doublon.id)
            with transaction.atomic():
                doublon.delete()
                log_audit(
                    request, 'ACCOUNT_DELETE', 'User', identifiant,
                    before=avant,
                    after={'compte_conserve': str(conserver.id), 'supprime': True},
                )
            messages.success(
                request, _("Compte %(email)s supprimé sans perte de paiement.") % {
                    'email': avant['email']}
            )
        else:
            messages.error(request, _("Action inconnue."))

        return redirect('admin:ua-admin-doublons')

    return render(request, 'admin/doublons.html', {
        'title': _("Doublons de comptes"),
        'opts': User._meta,
        'groupes': groupes_doublons(),
    })


def urlpatterns():
    return [
        path('doublons/', doublons, name='ua-admin-doublons'),
    ]
