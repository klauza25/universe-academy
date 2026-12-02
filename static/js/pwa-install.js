(function () {
    'use strict';

    var card = document.getElementById('pwa-install');
    if (!card) return;

    var DEFI = 'ua-pwa-install-v1';
    var INSTALLEE = 'ua-pwa-installed-v1';
    var VUE = 'ua-pwa-shown-v1';
    var DELAI = 6000;
    var RAPPEL = 30 * 24 * 60 * 60 * 1000;

    var invitation = null;
    var minuterie = null;
    var observateur = null;

    function lire(cle) {
        try { return window.localStorage.getItem(cle); } catch (erreur) { return null; }
    }

    function ecrire(cle, valeur) {
        try { window.localStorage.setItem(cle, valeur); } catch (erreur) {}
    }

    function lireSession(cle) {
        try { return window.sessionStorage.getItem(cle); } catch (erreur) { return null; }
    }

    function ecrireSession(cle, valeur) {
        try { window.sessionStorage.setItem(cle, valeur); } catch (erreur) {}
    }

    function dejaInstallee() {
        return window.matchMedia('(display-mode: standalone)').matches
            || window.navigator.standalone === true
            || lire(INSTALLEE) === '1';
    }

    function dejaReportee() {
        var date = parseInt(lire(DEFI) || '0', 10);
        return !!date && (Date.now() - date) < RAPPEL;
    }

    function consentementEnAttente() {
        var bandeau = document.getElementById('cookie-consent');
        return !!bandeau && !bandeau.hidden;
    }

    function masquer() {
        window.clearTimeout(minuterie);
        card.hidden = true;
    }

    function reporter() {
        masquer();
        ecrire(DEFI, String(Date.now()));
    }

    function marquerInstallee() {
        masquer();
        ecrire(INSTALLEE, '1');
    }

    function afficher() {
        if (dejaInstallee() || dejaReportee()) return;
        if (consentementEnAttente()) {
            // Le bandeau de cookies occupe déjà le bas de l'écran : la
            // suggestion attend sa réponse au lieu de se superposer.
            var bandeau = document.getElementById('cookie-consent');
            if (!bandeau || !window.MutationObserver || observateur) return;
            observateur = new MutationObserver(function () {
                if (!consentementEnAttente()) {
                    observateur.disconnect();
                    observateur = null;
                    afficher();
                }
            });
            observateur.observe(bandeau, { attributes: true, attributeFilter: ['hidden'] });
            return;
        }
        // Une seule apparition par visite : ignorer la carte ne doit pas la
        // faire resurgir à chaque page.
        if (lireSession(VUE) === '1') return;
        ecrireSession(VUE, '1');
        card.hidden = false;
    }

    function planifier() {
        window.clearTimeout(minuterie);
        minuterie = window.setTimeout(afficher, DELAI);
    }

    function installer() {
        if (!invitation) return;
        var bouton = card.querySelector('[data-pwa-install]');
        if (bouton) bouton.disabled = true;
        invitation.prompt();
        invitation.userChoice.then(function (choix) {
            invitation = null;
            if (choix && choix.outcome === 'accepted') {
                marquerInstallee();
            } else {
                reporter();
            }
        }).catch(function () {
            invitation = null;
            reporter();
        });
    }

    function consignesIos() {
        var texte = card.querySelector('[data-pwa-text]');
        var consignes = card.querySelector('[data-pwa-ios]');
        var bouton = card.querySelector('[data-pwa-install]');
        if (texte) texte.hidden = true;
        if (consignes) consignes.hidden = false;
        if (bouton) bouton.hidden = true;
    }

    function estIosSafari() {
        var agent = window.navigator.userAgent || '';
        var ios = /iPad|iPhone|iPod/.test(agent)
            || (window.navigator.platform === 'MacIntel'
                && window.navigator.maxTouchPoints > 1);
        return ios && !/(CriOS|FxiOS|EdgiOS|OPiOS)/.test(agent);
    }

    // Le service worker ne sert qu'à rendre la page installable : sans lui,
    // Chrome n'émet jamais beforeinstallprompt. Il est enregistré dès que le
    // document est analysé, sans attendre `load`, pour que le navigateur
    // dispose d'un worker actif avant sa première évaluation.
    if ('serviceWorker' in window.navigator
            && (window.location.protocol === 'https:'
                || /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname))) {
        window.navigator.serviceWorker
            .register(card.getAttribute('data-sw-url') || '/sw.js', { scope: '/' })
            .catch(function () { /* la suggestion reste simplement absente */ });
    }

    if (dejaInstallee()) return;

    card.addEventListener('click', function (evenement) {
        if (evenement.target.closest('[data-pwa-dismiss]')) {
            reporter();
            return;
        }
        if (evenement.target.closest('[data-pwa-install]')) {
            installer();
        }
    });

    window.addEventListener('beforeinstallprompt', function (evenement) {
        evenement.preventDefault();
        invitation = evenement;
        if (!dejaInstallee() && !dejaReportee()) planifier();
    });

    window.addEventListener('appinstalled', marquerInstallee);

    if (estIosSafari()) {
        consignesIos();
        planifier();
    }
})();
