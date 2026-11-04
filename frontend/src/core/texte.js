// '3 capsules', '1 page' (accord au pluriel dès que le nombre dépasse 1)
export function pluriel (nombre, mot, motPluriel = mot + 's') {
  return `${nombre} ${nombre > 1 ? motPluriel : mot}`
}

export const ECHEC_ENREGISTREMENT = "L'enregistrement a échoué. Votre texte est conservé ici : réessayez."
