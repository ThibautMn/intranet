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
  return ({ node, editor, getPos }) => {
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

    // poignée d'angle : glisser la souris change la largeur, la hauteur suit
    // les proportions ; la taille est enregistrée au relâchement
    if (editor.isEditable) {
      const poignee = document.createElement('span')
      poignee.className = 'poignee-bloc'
      poignee.title = 'Glisser pour redimensionner'
      poignee.addEventListener('pointerdown', (event) => {
        event.preventDefault()
        event.stopPropagation()
        poignee.setPointerCapture(event.pointerId)
        const depart = element.getBoundingClientRect()
        const x0 = event.clientX
        let largeur = Math.round(depart.width)
        let hauteur = Math.round(depart.height)
        const surMouvement = (e) => {
          largeur = Math.max(MIN_BLOC, Math.round(depart.width + e.clientX - x0))
          hauteur = Math.round(largeur * depart.height / depart.width)
          element.style.width = largeur + 'px'
          element.style.height = hauteur + 'px'
        }
        const surRelache = () => {
          poignee.removeEventListener('pointermove', surMouvement)
          poignee.removeEventListener('pointerup', surRelache)
          poignee.removeEventListener('pointercancel', surRelache)
          const position = getPos()
          if (position == null) return
          const { style, ...autres } = node.attrs.attributs
          // un style en ligne reprenait peut-être l'ancienne taille
          const reste = (style || '').split(';').filter((r) => r.trim() && !/^\s*(width|height)\s*:/.test(r)).join(';')
          const attributs = { ...autres, width: String(largeur), height: String(hauteur) }
          if (reste) attributs.style = reste
          editor.view.dispatch(editor.state.tr.setNodeMarkup(position, undefined, { ...node.attrs, attributs }))
        }
        poignee.addEventListener('pointermove', surMouvement)
        poignee.addEventListener('pointerup', surRelache)
        poignee.addEventListener('pointercancel', surRelache)
      })
      dom.append(poignee)
    }
    return { dom }
  }
}

const MIN_BLOC = 100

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
}).configure({
  inline: true,
  // poignées aux angles ; largeur et hauteur enregistrées dans l'<img>
  resize: { enabled: true, directions: ['top-left', 'top-right', 'bottom-left', 'bottom-right'], minWidth: 40, minHeight: 40, alwaysPreserveAspectRatio: true }
})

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

// HTML saisi tel quel (bouton « HTML ») : enregistré dans <div data-html>, son
// intérieur n'est pas interprété par Tiptap, qui en supprimerait les balises
// qu'il ne connaît pas. L'élément est créé dans un document inerte, qui ne
// charge et n'exécute rien.
function elementHtml (contenu) {
  const element = document.implementation.createHTMLDocument('').createElement('div')
  element.innerHTML = contenu
  return element
}

// HTML tel que le navigateur le comprend (balises refermées…)
export const htmlNormalise = (saisie) => elementHtml(saisie).innerHTML.trim()

export const BlocHtml = Node.create({
  name: 'blocHtml',
  group: 'block',
  atom: true,
  draggable: true,

  addAttributes () {
    return {
      contenu: { default: '', parseHTML: (element) => element.innerHTML, rendered: false }
    }
  },

  parseHTML () {
    // passe avant les règles qui liraient le <div>
    return [{ tag: 'div[data-html]', priority: 100 }]
  },

  renderHTML ({ node }) {
    const element = elementHtml(node.attrs.contenu)
    element.setAttribute('data-html', '')
    return element
  },

  // aperçu dans l'éditeur : le résultat est affiché, les clics sélectionnent
  // le bloc entier (voir le style .bloc-html)
  addNodeView () {
    return ({ node }) => {
      const dom = document.createElement('div')
      dom.className = 'bloc-html'
      const apercu = document.createElement('div')
      apercu.innerHTML = node.attrs.contenu
      dom.append(apercu)
      return { dom }
    }
  }
})
