// Titre de l'onglet du navigateur. router.afterEach le fixe d'après meta.titre ;
// les vues dont le titre dépend des données l'appellent une fois celles-ci connues.
export function titreOnglet (titre) {
  document.title = (titre ? titre + ' — ' : '') + 'Intranet'
}
