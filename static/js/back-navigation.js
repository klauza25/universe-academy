(function () {
    'use strict';

    var boutons = document.querySelectorAll('[data-ua-back]');
    var rafraichissements = document.querySelectorAll('[data-ua-refresh]');
    if (!boutons.length && !rafraichissements.length) return;

    function applicationInstallee() {
        return window.matchMedia('(display-mode: standalone)').matches
            || window.navigator.standalone === true;
    }

    function provenanceInterne() {
        if (!document.referrer) return false;
        try {
            return new URL(document.referrer).origin === window.location.origin;
        } catch (erreur) {
            return false;
        }
    }

    function revenir(evenement) {
        evenement.preventDefault();
        var bouton = evenement.currentTarget;

        // Dans l'application installée, l'historique ne montre pas de barre
        // de navigation : on utilise celui du navigateur quand il reste dans
        // le site, sinon on rejoint l'espace de repli.
        if (window.history.length > 1 && provenanceInterne()) {
            window.history.back();
            return;
        }

        var repli = bouton.getAttribute('data-fallback');
        if (repli) window.location.assign(repli);
    }

    function rafraichir(evenement) {
        evenement.preventDefault();
        // Le service worker ne met pas les pages en cache : un rechargement
        // normal récupère bien la liste la plus récente côté serveur.
        window.location.reload();
    }

    for (var i = 0; i < boutons.length; i++) {
        boutons[i].addEventListener('click', revenir);
    }
    for (var j = 0; j < rafraichissements.length; j++) {
        rafraichissements[j].addEventListener('click', rafraichir);
    }

    if (applicationInstallee()) {
        document.documentElement.dataset.pwa = 'on';
    }

    // Les commandes flottantes des pages publiques restent au-dessus du
    // bandeau de cookies tant que celui-ci est affiché.
    var bandeau = document.getElementById('cookie-consent');
    function ajusterPosition() {
        var hauteur = bandeau && !bandeau.hidden ? bandeau.offsetHeight : 0;
        document.documentElement.style.setProperty(
            '--ua-back-bottom', (16 + hauteur) + 'px');
    }

    ajusterPosition();
    window.addEventListener('resize', ajusterPosition);
    if (bandeau && window.MutationObserver) {
        new MutationObserver(ajusterPosition).observe(
            bandeau, { attributes: true, attributeFilter: ['hidden'] });
    }
})();
