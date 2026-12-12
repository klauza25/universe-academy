(function () {
    'use strict';

    // Complète les champs saisis à la main dans les gabarits : ils n'ont pas
    // de widget Django sur lequel poser un placeholder côté serveur. Le texte
    // vient du libellé déjà traduit présent dans la page.
    var EXCLUS = {
        hidden: true, submit: true, button: true, reset: true,
        checkbox: true, radio: true, file: true, image: true, color: true,
    };

    function candidat(champ) {
        if (champ.placeholder) return false;
        if (EXCLUS[champ.type]) return false;
        return champ.tagName === 'TEXTAREA' || champ.tagName === 'INPUT';
    }

    function nettoyer(texte) {
        return (texte || '').replace(/\s+/g, ' ').trim();
    }

    function appliquer() {
        var champs = document.querySelectorAll(
            'input:not([placeholder]), textarea:not([placeholder])');
        var i;

        for (i = 0; i < champs.length; i++) {
            if (!candidat(champs[i])) continue;
            var label = null;
            if (champs[i].id) {
                var etiquette = document.querySelector(
                    'label[for="' + champs[i].id + '"]');
                if (etiquette) label = nettoyer(etiquette.textContent);
            }
            if (!label) {
                var parent = champs[i].closest('label');
                if (parent) label = nettoyer(parent.textContent);
            }
            if (!label) label = nettoyer(champs[i].getAttribute('aria-label'));
            if (!label) label = nettoyer(champs[i].getAttribute('title'));
            if (!label && champs[i].name) {
                label = nettoyer(champs[i].name).replace(/[_-]+/g, ' ');
            }
            if (label) champs[i].placeholder = label;
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', appliquer);
    } else {
        appliquer();
    }
})();
