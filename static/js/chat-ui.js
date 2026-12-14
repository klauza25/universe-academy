(function () {
    'use strict';

    var recherche = document.getElementById('ua-filtrer-conversations');
    var listeVide = null;
    if (!recherche) return;

    var lignes = Array.prototype.slice.call(
        document.querySelectorAll('[data-chat-ligne]'));
    if (!lignes.length) return;

    var section = document.getElementById('ua-chat-liste-fils');
    if (section) {
        listeVide = section.querySelector('.ua-chat-liste-vide');
    }

    function normaliser(texte) {
        return (texte || '').toLowerCase().normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '');
    }

    function filtrer() {
        var terme = normaliser(recherche.value.trim());
        var visibles = 0;
        lignes.forEach(function (ligne) {
            var correspond = !terme
                || normaliser(ligne.textContent).indexOf(terme) !== -1;
            ligne.hidden = !correspond;
            if (correspond) visibles += 1;
        });
        if (listeVide) listeVide.hidden = visibles > 0;
    }

    recherche.addEventListener('input', filtrer);
    filtrer();
})();
