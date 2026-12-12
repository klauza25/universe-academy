(function () {
    'use strict';

    var boutons = document.querySelectorAll('[data-ua-back]');
    var rafraichissements = document.querySelectorAll('[data-ua-refresh]');
    if (!boutons.length && !rafraichissements.length) return;

    // En application installée, `document.referrer` est souvent vide : on garde
    // nous-mêmes la pile des pages internes visitées dans la session.
    var CLE_HISTORIQUE = 'ua-nav-historique';

    function pile() {
        try {
            var valeur = JSON.parse(sessionStorage.getItem(CLE_HISTORIQUE) || '[]');
            return Array.isArray(valeur) ? valeur : [];
        } catch (erreur) {
            return [];
        }
    }

    function enregistrer(historique) {
        try {
            sessionStorage.setItem(
                CLE_HISTORIQUE, JSON.stringify(historique.slice(-20)));
        } catch (erreur) { /* stockage indisponible : retour par repli */ }
    }

    var courant = window.location.href;
    var historique = pile();
    if (historique[historique.length - 1] !== courant) {
        historique.push(courant);
        enregistrer(historique);
    }

    function applicationInstallee() {
        return window.matchMedia('(display-mode: standalone)').matches
            || window.navigator.standalone === true;
    }

    function precedentInterne() {
        var passe = pile();
        var precedent = passe.length > 1 ? passe[passe.length - 2] : null;
        if (!precedent || precedent === window.location.href) return false;
        try {
            return new URL(precedent).origin === window.location.origin;
        } catch (erreur) {
            return false;
        }
    }

    function revenir(evenement) {
        evenement.preventDefault();
        var bouton = evenement.currentTarget;

        // L'historique du navigateur reste le plus naturel quand une page
        // interne précède celle-ci ; sinon on rejoint l'espace de repli.
        if (window.history.length > 1 && precedentInterne()) {
            window.history.back();
            return;
        }

        var repli = bouton.getAttribute('data-fallback');
        if (repli) window.location.assign(repli);
    }

    function rafraichir(evenement) {
        evenement.preventDefault();
        // Le service worker n'intercepte aucune requête : un rechargement
        // normal récupère bien la page la plus récente côté serveur.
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
