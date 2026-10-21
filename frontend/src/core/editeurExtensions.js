import { Node } from '@tiptap/core'
import Image from '@tiptap/extension-image'
import Link from '@tiptap/extension-link'

// Extensions de l'éditeur visuel propres à l'intranet : elles font conserver
// à Tiptap ce qu'il supprimerait faute de le connaître (vidéos, cadres
// intégrés, ancres), tel que le contenu repris de l'ancien intranet l'écrit.

// Le contenu ancien désigne les fichiers joints par une adresse relative
// (« static/upload/… »), qui ne mène nulle part depuis les pages d'édition.
export const adresseAbsolue = (adresse) =>
  /^static\/upload\//.test(adresse || '') ? '/' + adresse : adresse

// tous les attributs d'un élément, repris tels quels
function attributs (element) {
  const liste = Object.fromEntries([...element.attributes].map((a) => [a.name, a.value]))
  if (liste.src) liste.src = adresseAbsolue(liste.src)
  return liste
}

// bloc non modifiable affiché dans un cadre, qui permet de le sélectionner
// (pour le déplacer ou le supprimer)
function vueBloc (balise, { fige = false } = {}) {
  return ({ node }) => {
    const dom = document.createElement('div')
    dom.className = 'bloc-integre'
    const element = document.createElement(balise)
    Object.entries(node.attrs.attributs).forEach(([nom, valeur]) => element.setAttribute(nom, valeur))
    ;(node.attrs.sources || []).forEach((source) => {
      const enfant = document.createElement('source')
      Object.entries(source).forEach(([nom, valeur]) => enfant.setAttribute(nom, valeur))
      element.append(enfant)
    })
    // un cadre capterait les clics, qui ne sélectionneraient plus le bloc
    if (fige) element.style.pointerEvents = 'none'
    dom.append(element)
    return { dom }
  }
}

const attributsBruts = {
  default: {},
  parseHTML: attributs,
  renderHTML: (attrs) => attrs.attributs
}

// <video> et ses <source>
export const Video = Node.create({
  name: 'video',
  group: 'block',
  atom: true,
  draggable: true,

  addAttributes () {
    return {
      attributs: attributsBruts,
      sources: {
        default: [],
        parseHTML: (element) => [...element.querySelectorAll('source')].map(attributs),
        rendered: false
      }
    }
  },

  parseHTML () {
    return [{ tag: 'video' }]
  },

  renderHTML ({ node, HTMLAttributes }) {
    return ['video', HTMLAttributes, ...node.attrs.sources.map((source) => ['source', source])]
  },

  addNodeView () {
    return vueBloc('video')
  }
})

// <iframe> (vidéo d'un site externe, présentation…)
export const Cadre = Node.create({
  name: 'cadre',
  group: 'block',
  atom: true,
  draggable: true,

  addAttributes () {
    return { attributs: attributsBruts }
  },

  parseHTML () {
    return [{ tag: 'iframe' }]
  },

  renderHTML ({ HTMLAttributes }) {
    return ['iframe', HTMLAttributes]
  },

  addNodeView () {
    return vueBloc('iframe', { fige: true })
  }
})

// <a name="…"></a> : cible d'un lien « #nom » vers un endroit de la page
export const Ancre = Node.create({
  name: 'ancre',
  group: 'inline',
  inline: true,
  atom: true,

  addAttributes () {
    return {
      name: {
        default: null,
        parseHTML: (element) => element.getAttribute('name') || element.getAttribute('id')
      }
    }
  },

  parseHTML () {
    return [{ tag: 'a[name]:not([href])' }, { tag: 'a[id]:not([href])' }]
  },

  renderHTML ({ HTMLAttributes }) {
    return ['a', HTMLAttributes]
  }
})

// Seule l'adresse d'un lien est enregistrée : l'ouverture des liens externes
// dans un nouvel onglet est décidée à l'affichage, pas à la saisie.
export const Lien = Link.extend({
  addAttributes () {
    return {
      href: { default: null, parseHTML: (element) => adresseAbsolue(element.getAttribute('href')) }
    }
  }
})

// images dans le texte, comme celles issues du Markdown
export const ImageTexte = Image.extend({
  addAttributes () {
    return {
      ...this.parent(),
      src: { default: null, parseHTML: (element) => adresseAbsolue(element.getAttribute('src')) }
    }
  }
}).configure({ inline: true })

// icône PrimeIcons ou Tabler dans le texte : <i class="pi pi-…"> ou
// <i class="ti ti-…">, vide (le glyphe vient de la police), qui prend la
// couleur et la taille du texte qui l'entoure
const CLASSE_ICONE = /^(pi pi|ti ti)-[a-z0-9-]+$/

export const Icone = Node.create({
  name: 'icone',
  group: 'inline',
  inline: true,
  atom: true,

  addAttributes () {
    return {
      classe: { default: null, parseHTML: (element) => element.className.trim() }
    }
  },

  parseHTML () {
    // passe avant l'italique, qui lit aussi les <i>
    return [{
      tag: 'i',
      priority: 60,
      getAttrs: (element) => CLASSE_ICONE.test(element.className.trim()) ? null : false
    }]
  },

  renderHTML ({ node }) {
    return ['i', { class: node.attrs.classe, 'aria-hidden': 'true' }]
  }
})
