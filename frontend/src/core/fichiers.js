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
  document: ['pdf', 'txt', 'htm', 'html']
}

// 'image' | 'video' | 'son' | 'document' | 'autre'
export function genreFichier (nom) {
  const extension = (nom.match(/\.([^./]+)$/)?.[1] || '').toLowerCase()
  return Object.keys(GENRES).find((genre) => GENRES[genre].includes(extension)) || 'autre'
}
