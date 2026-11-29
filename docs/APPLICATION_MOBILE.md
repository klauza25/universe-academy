# Application mobile Universe Academy

L’application mobile est une coque native **Android et iOS** autour de l’espace web déjà
responsive. Elle n’a pas de base de données locale : elle ouvre le site Django dans une
Web View, avec le même compte, les mêmes rôles et les mêmes autorisations. Le lien discret
vers l’admin Django n’apparaît donc que pour les comptes `is_superuser`.

État courant : le projet Android est généré et l’APK de développement a été compilé ; le
projet iOS est généré mais ne peut être compilé que sur macOS avec Xcode.

## Première ouverture

1. Lancer l’application.
2. Saisir l’adresse HTTPS du serveur, par exemple
   `https://VOTRE-COMPTE.pythonanywhere.com`.
3. Appuyer sur **Ouvrir mon espace** et se connecter avec son compte habituel.

L’adresse est conservée sur l’appareil (`localStorage`). Le bouton **Changer l’adresse**
permet de la remplacer si l’établissement change de serveur. Les identifiants ne sont jamais
stockés par l’application.

Pour distribuer une application à adresse fixe, renseigner `URL_PAR_DEFAUT` dans
`mobile/www/index.html` puis reconstruire. Sinon l’utilisateur saisit l’adresse lui-même.

## Contenu de la première version

- connexion avec les comptes existants, créés par l’utilisateur puis activés ;
- tableau de bord correspondant au rôle (direction, secrétariat, comptabilité,
  pédagogie, formateur, étudiant, super administrateur) ;
- consultations et actions courantes déjà présentes dans la version web mobile
  (listes, fiches, messagerie, notifications, encaissement, validation) ;
- mise à jour immédiate : aucune donnée métier n’est figée dans l’application.

Le périmètre suit les permissions du site : une action refusée sur le web l’est aussi dans
l’application. Aucun montant n’est inventé ni saisi localement.

## Construire l’APK Android

Sur la machine qui possède le SDK Android et un JDK 21 (Gradle 8.11 refuse Java 25) :

```powershell
cd mobile
npm.cmd install
npx cap sync android
cd android
.\gradlew.bat assembleDebug
```

Le APK de développement se trouve dans
`mobile/android/app/build/outputs/apk/debug/app-debug.apk` (une copie est déposée dans
`mobile/Universe-Academy-debug.apk`). `npx cap build android` construit une version
*release* et exige donc une signature ; l’utiliser uniquement une fois le keystore prêt.

Pour une distribution signée, utiliser Android Studio : **Build → Generate Signed Bundle /
APK**, avec une clé de signature conservée hors du dépôt. Ne jamais committer cette clé.

## Construire l’IPA iOS

La génération du projet peut se faire depuis Windows, mais la compilation exige un Mac avec
Xcode :

```powershell
cd mobile
npm.cmd install
npx cap add ios
npx cap sync ios
```

Puis, sur le Mac :

1. ouvrir `mobile/ios/App/App.xcworkspace` dans Xcode ;
2. choisir l’équipe de signature et l’identifiant `com.universacademy.app` ;
3. **Product → Archive**, puis distribuer via TestFlight ou l’App Store.

## Points de sécurité

- Seules les adresses `https://` sont acceptées, sauf `localhost` / `127.0.0.1` pour les
  essais locaux.
- `server.allowNavigation` est à `["*"]` dans `mobile/capacitor.config.json` parce que
  l’adresse est choisie au premier lancement. Pour une distribution à domaine fixe,
  remplacer `["*"]` par le domaine exact, par exemple
  `["https://VOTRE-COMPTE.pythonanywhere.com"]`.
- L’application n’écrit ni dans `db.sqlite3` ni dans les classeurs : elle affiche le serveur.
  Les imports restent pilotés par les commandes Django décrites dans
  `docs/SYNCHRONISATION_GOOGLE.md`.
