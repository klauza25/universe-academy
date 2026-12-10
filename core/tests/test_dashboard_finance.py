"""Période financière des tableaux de bord : mois courant par défaut."""
from datetime import datetime, timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import CashAccount, CashTransaction

from .base import BusinessTestBase


class DashboardFinancePeriodeTest(BusinessTestBase):
    def setUp(self):
        self.cash.opening_balance = 1_000_000
        self.cash.save(update_fields=['opening_balance'])
        # Jour 1 : la date reste dans le mois courant même quand la suite tourne
        # le 1er du mois, sans créer d'opération future exclue des compteurs.
        mois_courant = self.today.replace(day=1)
        mois_passe = (self.today.replace(day=1) - timedelta(days=1)).replace(day=10)

        self.entree_courante = self._operation(
            CashTransaction.Type.IN, 5000, mois_courant, self.income_category)
        self.sortie_courante = self._operation(
            CashTransaction.Type.OUT, 2000, mois_courant, self.expense_category)
        self.entree_passee = self._operation(
            CashTransaction.Type.IN, 9000, mois_passe, self.income_category)

    def _operation(self, tx_type, montant, jour, categorie, compte=None):
        return CashTransaction.objects.create(
            tx_type=tx_type,
            label="Opération de test",
            amount=montant,
            account=compte or self.cash,
            category=categorie,
            status=CashTransaction.Status.VALIDATED,
            occurred_at=timezone.make_aware(
                datetime(jour.year, jour.month, jour.day, 10, 0)),
            created_by=self.admin,
        )

    def test_le_tableau_admin_part_du_mois_en_cours(self):
        page = self.client_for(self.admin).get(
            reverse('core:dashboard:admin-dashboard'))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context['finance_annee'], self.today.year)
        self.assertEqual(page.context['finance_mois'], self.today.month)
        self.assertEqual(page.context['finance_income'], 5000)
        self.assertEqual(page.context['finance_expense'], 2000)
        self.assertEqual(page.context['finance_net_principale'], 3000)
        self.assertContains(page, 'Entrées du mois')
        self.assertContains(page, 'Reste du mois')
        self.assertContains(page, 'id_finance_mois')

    def test_le_filtre_annee_et_mois_change_les_totaux_admin(self):
        passe = self.entree_passee.occurred_at.date()
        page = self.client_for(self.admin).get(
            reverse('core:dashboard:admin-dashboard'),
            {'annee': passe.year, 'mois': passe.month})
        self.assertEqual(page.context['finance_income'], 9000)
        self.assertEqual(page.context['finance_expense'], 0)
        self.assertContains(page, f'value="{passe.month}" selected')

    def test_un_filtre_absurde_revient_au_mois_en_cours(self):
        page = self.client_for(self.admin).get(
            reverse('core:dashboard:admin-dashboard'),
            {'annee': 'pas-un-chiffre', 'mois': '99'})
        self.assertEqual(page.context['finance_annee'], self.today.year)
        self.assertEqual(page.context['finance_mois'], self.today.month)
        self.assertEqual(page.context['finance_income'], 5000)

    def test_le_tableau_super_admin_suit_aussi_le_filtre(self):
        client = self.client_for(self.super_admin)
        page = client.get(reverse('core:dashboard:super-admin-dashboard'))
        self.assertEqual(page.context['finance_income'], 5000)
        self.assertEqual(page.context['finance_expense'], 2000)
        self.assertEqual(page.context['finance_transaction_count'], 2)
        self.assertContains(page, 'Entrées du mois')
        self.assertContains(page, 'id_finance_mois')

        passe = self.entree_passee.occurred_at.date()
        page = client.get(reverse('core:dashboard:super-admin-dashboard'),
                          {'annee': passe.year, 'mois': passe.month})
        self.assertEqual(page.context['finance_income'], 9000)
        self.assertEqual(page.context['finance_expense'], 0)
        self.assertEqual(page.context['finance_transaction_count'], 1)
        self.assertContains(page, 'Sorties du mois')

    def test_le_reste_du_mois_ne_compte_que_la_caisse_principale(self):
        self._operation(
            CashTransaction.Type.IN, 4000, self.today,
            self.income_category, compte=self.mobile,
        )
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'))
        self.assertEqual(page.context['finance_income'], 9000)
        self.assertEqual(page.context['finance_income_principale'], 5000)
        self.assertEqual(page.context['finance_expense_principale'], 2000)
        self.assertEqual(page.context['finance_net_principale'], 3000)
        self.assertContains(page, 'Reste du mois')
        self.assertContains(page, 'Caisse principale · entrées − sorties')

    def test_le_reste_du_mois_suit_le_filtre_de_periode(self):
        passe = self.entree_passee.occurred_at.date()
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'),
            {'annee': passe.year, 'mois': passe.month})
        self.assertEqual(page.context['finance_income_principale'], 9000)
        self.assertEqual(page.context['finance_expense_principale'], 0)
        self.assertEqual(page.context['finance_net_principale'], 9000)

    def test_les_caisses_affichent_les_entrees_du_mois(self):
        self._operation(
            CashTransaction.Type.IN, 4000, self.today,
            self.income_category, compte=self.mobile,
        )
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'))
        entrees = {
            row['account'].name: row['income_month']
            for row in page.context['cash_rows']
        }
        self.assertEqual(entrees['Caisse principale'], 5000)
        self.assertEqual(entrees['Mobile Money'], 4000)
        self.assertEqual(page.context['cash_income_total'], 9000)
        self.assertContains(page, 'Entrées du mois')
        self.assertContains(page, 'id_caisses_mois')

    def test_les_entrees_des_caisses_suivent_le_filtre(self):
        passe = self.entree_passee.occurred_at.date()
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'),
            {'annee': passe.year, 'mois': passe.month})
        entrees = {
            row['account'].name: row['income_month']
            for row in page.context['cash_rows']
        }
        self.assertEqual(entrees['Caisse principale'], 9000)
        self.assertEqual(entrees['Mobile Money'], 0)
        self.assertEqual(page.context['cash_income_total'], 9000)

    def test_sans_caisse_principale_la_carte_reste_est_absente(self):
        CashAccount.objects.filter(pk=self.cash.pk).update(
            name='Caisse secondaire', kind=CashAccount.Kind.BANK)
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'))
        self.assertIsNone(page.context['finance_caisse_principale'])
        self.assertEqual(page.context['finance_net_principale'], 0)
        self.assertNotContains(page, 'Reste du mois')

    def test_le_tableau_assistant_a_le_meme_filtre(self):
        client = self.client_for(self.assistant)
        page = client.get(reverse('core:dashboard:secretaire-dashboard'))
        self.assertEqual(page.context['finance_income'], 5000)
        self.assertEqual(page.context['finance_expense'], 2000)
        self.assertContains(page, 'Sorties du mois')

        passe = self.entree_passee.occurred_at.date()
        page = client.get(reverse('core:dashboard:secretaire-dashboard'),
                          {'annee': passe.year, 'mois': passe.month})
        self.assertEqual(page.context['finance_income'], 9000)
        self.assertContains(page, 'Solde du mois')

    def test_la_comptabilite_suit_le_meme_filtre(self):
        passe = self.entree_passee.occurred_at.date()
        page = self.client_for(self.assistant).get(
            reverse('core:dashboard:comptabilite-dashboard'),
            {'annee': passe.year, 'mois': passe.month})
        self.assertEqual(page.context['total_revenue_month'], 9000)
        self.assertEqual(page.context['total_expenses_month'], 0)
        self.assertEqual(page.context['net_month'], 9000)

    def test_un_intervalle_explicite_est_conserve_par_le_filtre(self):
        """Un lien arrivé avec from/to ne perd pas ces critères en changeant de mois."""
        page = self.client_for(self.super_admin).get(
            reverse('core:dashboard:super-admin-dashboard'),
            {'from': '2026-01-01', 'to': '2026-12-31'})
        self.assertContains(page, 'name="from" value="2026-01-01"')
        self.assertContains(page, 'name="to" value="2026-12-31"')
