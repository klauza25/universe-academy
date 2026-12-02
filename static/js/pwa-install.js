(function () {
    'use strict';

    var card = document.getElementById('pwa-install');
    if (!card) return;

    var DEFI = 'ua-pwa-install-v1';
    var INSTALLEE = 'ua-pwa-installed-v1';
    var DELAI = 1200;
    var RAPPEL = 30 * 24 * 60 * 60 * 1000;

    var invitation = null;
    var minuterie = null;

    function lire(cle) {
        try { return window.localStorage.getItem(cle); } catch (erreur) { return null; }
    }

    function ecrire(cle, valeur) {
        try { window.localStorage.setItem(cle, valeur); } catch (erreur) {}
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

    function ajusterPosition() {
        // Le bandeau de cookies occupe le bas de l'écran : la suggestion se
        // place juste au-dessus au lieu de le recouvrir.
        var bandeau = document.getElementById('cookie-consent');
        if (bandeau && !bandeau.hidden && bandeau.offsetHeight > 0) {
            card.style.bottom = (bandeau.offsetHeight + 16) + 'px';
        } else {
            card.style.bottom = '';
        }
    }

    function afficher() {
        if (dejaInstallee() || dejaReportee()) return;
        ajusterPosition();
        card.hidden = false;
    }

    function planifier() {
        window.clearTimeout(minuterie);
        minuterie = window.setTimeout(afficher, DELAI);
    }

    function aideManuelle() {
        var bouton = card.querySelector('[data-pwa-install]');
        var aide = card.querySelector('[data-pwa-manual]');
        if (bouton) bouton.hidden = true;
        if (aide) aide.hidden = false;
    }

    function installer() {
        // Sans invitation native, on explique où se trouve l'installation :
        // la carte reste utile sur les navigateurs qui ne l'émettent pas.
        if (!invitation) {
            aideManuelle();
            return;
        }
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
            .catch(function () { /* la suggestion reste simplement informative */ });
    }

    if (dejaInstallee()) return;

    if (estIosSafari()) consignesIos();

    if (window.MutationObserver) {
        var bandeau = document.getElementById('cookie-consent');
        if (bandeau) {
            new MutationObserver(ajusterPosition).observe(
                bandeau, { attributes: true, attributeFilter: ['hidden'] });
        }
    }
    window.addEventListener('resize', ajusterPosition);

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
        var bouton = card.querySelector('[data-pwa-install]');
        var aide = card.querySelector('[data-pwa-manual]');
        if (bouton) {
            bouton.hidden = false;
            bouton.disabled = false;
        }
        if (aide) aide.hidden = true;
        planifier();
    });

    window.addEventListener('appinstalled', marquerInstallee);

    // La suggestion est permanente : elle apparaît même quand le navigateur
    // n'a pas encore émis beforeinstallprompt.
    planifier();
})();
