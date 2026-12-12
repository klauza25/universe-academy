"""Diagnostic en lecture seule des demandes d'accès incohérentes.

La commande ne modifie rien : elle liste les décisions à revoir en production
(écart entre rôle demandé et rôle attribué, rôle attribué absent des rôles
effectifs, approbation sans approbateur enregistré, note de doublon et comptes
importés homonymes porteurs de paiements).
"""
import re
import unicodedata
from collections import defaultdict

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import Sum

from core.models import AccessRequest, Payment, User, UserRole

NOTE_DOUBLON = re.compile(r'existant|d.jà un compte|rapprochez', re.IGNORECASE)


def normaliser_nom(nom):
    """Nom sans accents ni casse, pour rapprocher les comptes importés."""
    value = unicodedata.normalize('NFD', nom or '')
    value = ''.join(c for c in value if unicodedata.category(c) != 'Mn')
    return ' '.join(value.lower().replace('-', ' ').split())


class Command(BaseCommand):
    help = "Liste les demandes d'accès à revoir, sans rien modifier."

    def handle(self, *args, **options):
        demandes = list(
            AccessRequest.objects.select_related(
                'user', 'reviewed_by', 'requested_course'
            ).order_by('created_at')
        )
        roles_effectifs = defaultdict(set)
        for user_id, cle in UserRole.objects.values_list('user_id', 'role__key'):
            roles_effectifs[user_id].add(cle)

        noms = {
            normaliser_nom(ar.user.get_full_name())
            for ar in demandes if ar.user
        }
        homonymes = defaultdict(list)
        for user in User.objects.all().only('id', 'first_name', 'last_name', 'email'):
            cle = normaliser_nom(user.get_full_name())
            if cle in noms:
                homonymes[cle].append(user)

        comptes_payants = {}
        identifiers = [u.id for users in homonymes.values() for u in users]
        if identifiers:
            for ligne in Payment.objects.filter(
                enrollment__student_id__in=identifiers, status=Payment.Status.COMPLETED
            ).values('enrollment__student_id').annotate(total=Sum('amount')):
                comptes_payants[ligne['enrollment__student_id']] = ligne['total']

        signales = 0
        for demande in demandes:
            user = demande.user
            nom = (user.get_full_name() or user.email) if user else '—'
            signalements = []

            if demande.requested_role and demande.assigned_role \
                    and demande.requested_role != demande.assigned_role:
                signalements.append(
                    f"rôle demandé {demande.requested_role} / attribué "
                    f"{demande.assigned_role}")

            if demande.status == AccessRequest.Status.APPROVED:
                if demande.assigned_role and user \
                        and demande.assigned_role not in roles_effectifs[user.id]:
                    signalements.append(
                        f"rôle attribué {demande.assigned_role} absent des rôles "
                        f"effectifs ({', '.join(sorted(roles_effectifs[user.id])) or 'aucun'})")
                if not demande.reviewed_by:
                    signalements.append("approuvée sans approbateur enregistré")

            if NOTE_DOUBLON.search(demande.decision_note or ''):
                signalements.append(
                    f"note de doublon : {demande.decision_note.strip()}")

            cle = normaliser_nom(user.get_full_name()) if user else ''
            doublons = [
                autre for autre in homonymes.get(cle, [])
                if not user or autre.id != user.id
            ]
            if doublons:
                details = ', '.join(
                    f"{autre.email} ({comptes_payants.get(autre.id, 0)} FCFA)"
                    for autre in doublons
                )
                signalements.append(f"homonyme(s) : {details}")

            if not signalements:
                continue

            signales += 1
            self.stdout.write(
                f"[{demande.created_at:%d/%m/%Y}] {nom} <{user.email if user else ''}> "
                f"— {demande.get_status_display()} — {demande.id}")
            for signalement in signalements:
                self.stdout.write(f"    - {signalement}")
            self.stdout.write(
                f"    fiche : /{settings.ADMIN_URL_PREFIX}core/accessrequest/"
                f"{demande.id}/change/")

        self.stdout.write(
            f"\n{signales} demande(s) à examiner sur "
            f"{len(demandes)} ; aucune modification effectuée.")
