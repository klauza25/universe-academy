"""Tests des indications affichées dans les champs de formulaire."""
from django import forms
from django.urls import reverse

from core.forms import LoginForm, PlaceholderMixin

from .base import BusinessTestBase


class PlaceholderTests(BusinessTestBase):
    def test_les_formulaires_recoivent_un_placeholder_tire_du_libelle(self):
        class FormulaireTest(PlaceholderMixin, forms.Form):
            nom = forms.CharField(label='Nom complet')

        form = FormulaireTest()
        self.assertEqual(
            form.fields['nom'].widget.attrs['placeholder'], 'Nom complet')
        self.assertIsInstance(LoginForm(), PlaceholderMixin)

    def test_les_champs_a_choix_ne_recolvent_pas_de_placeholder(self):
        from core.forms import AccessRequestCompletionForm
        form = AccessRequestCompletionForm()
        self.assertNotIn(
            'placeholder', form.fields['requested_role'].widget.attrs)

    def test_le_script_complete_les_champs_saisis_a_la_main(self):
        page = self.client.get(reverse('core:login'))
        self.assertContains(page, 'js/placeholders.js')
