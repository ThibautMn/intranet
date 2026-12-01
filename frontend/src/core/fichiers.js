// Fichiers téléversés (static/upload/…) : adresse et genre, d'après le nom.

export const PREFIXE_UPLOAD = '/static/upload/'

// adresse d'un fichier d'après son chemin sous static/upload/, décodé
export const urlUpload = (chemin) =>
  PREFIXE_UPLOAD + chemin.split('/').map(encodeURIComponent).join('/')

// chemin sous static/upload/ d'une adresse du site, ou null si elle n'y mène pas
export const cheminUpload = (pathname) =>
  pathname.startsWith(PREFIXE_UPLOAD) ? pathname.slice(PREFIXE_UPLOAD.length) : null

const GENRES = {
  image: ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'bmp', 'avif'],
  video: ['mp4', 'webm', 'ogv', 'mov'],
  son: ['mp3', 'wav', 'oga', 'ogg', 'm4a', 'flac'],
  // affichés par le navigateur dans un cadre
  document: ['pdf', 'txt', 'htm', 'html'],
  // Word : converti en HTML par le front (ApercuDocx.vue)
  docx: ['docx']
}

// fichier qui pourrait exécuter du script sous le domaine de l'intranet : il
// s'affiche isolé (iframe sandbox). Mêmes extensions que la CSP « sandbox » de
// nginx (installation/deploy/generate_configs.py) ; pas les PDF, que Chrome
// refuse d'afficher dans un cadre isolé.
export const estIsole = (nom) => /\.(x?html?|xml|svgz?)$/i.test(nom)

// 'image' | 'video' | 'son' | 'document' | 'docx' | 'autre'
export function genreFichier (nom) {
  const extension = (nom.match(/\.([^./]+)$/)?.[1] || '').toLowerCase()
  return Object.keys(GENRES).find((genre) => GENRES[genre].includes(extension)) || 'autre'
}
