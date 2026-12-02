<script setup>
import { computed, ref, watch } from 'vue'
import { useEditor, EditorContent } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Popover from 'primevue/popover'
import Textarea from 'primevue/textarea'
import TextAlign from '@tiptap/extension-text-align'
import { Color, FontSize, TextStyle } from '@tiptap/extension-text-style'
import { TableKit } from '@tiptap/extension-table'
import { TextSelection } from '@tiptap/pm/state'

import { envoieFichier, messageEnvoi } from '@/core/api'
import ChoixIcone from '@/components/ChoixIcone.vue'
import { ECHANGE } from '@/config'
import { lienEchange } from '@/core/echange'
import { Ancre, BlocHtml, Cadre, htmlNormalise, Icone, ImageTexte, Lien, Video } from '@/core/editeurExtensions'
import { genreFichier } from '@/core/fichiers'

// Éditeur visuel (Tiptap) : le texte est mis en forme directement, comme dans
// un traitement de texte, et le modèle reçoit le HTML correspondant.
const contenu = defineModel({ type: String, default: '' })

const props = defineProps({
  id: { type: String, default: 'contenu' },
  // identifiant du libellé du champ (le <label> ne peut pas cibler l'éditeur)
  libellePar: { type: String, default: null },
  // niveaux de titre proposés dans la barre d'outils
  niveaux: { type: Array, default: () => [1, 2, 3] },
  // envoi d'une image choisie sur l'ordinateur : fonction (File) => Promise de
  // son adresse ; sans elle, une image ne s'insère que par son adresse
  // adresse de l'API qui reçoit les images choisies sur l'ordinateur (absente : pas de bouton)
  adresseImages: { type: String, default: null }
})

// sans les paragraphes vides de fin (l'éditeur en garde toujours un après un
// tableau ou une image, pour pouvoir y placer le curseur)
const html = (editor) => editor.isEmpty ? '' : editor.getHTML().replace(/(<p><\/p>)+$/, '')

const editeur = useEditor({
  content: contenu.value,
  extensions: [
    StarterKit.configure({ link: false }),
    Lien.configure({ openOnClick: false, HTMLAttributes: { target: null, rel: null } }),
    ImageTexte,
    Video,
    Cadre,
    BlocHtml,
    Ancre,
    Icone,
    TextAlign.configure({ types: ['heading', 'paragraph'] }),
    TextStyle,
    FontSize,
    Color,
    TableKit.configure({ table: { resizable: true } })
  ],
  editorProps: {
    attributes: {
      id: props.id,
      class: 'contenu-md',
      role: 'textbox',
      'aria-multiline': 'true',
      ...(props.libellePar ? { 'aria-labelledby': props.libellePar } : {})
    }
  },
  // le contenu repris de l'ancienne application est remis au format de
  // l'éditeur dès le chargement
  onCreate: ({ editor }) => { contenu.value = html(editor) },
  onUpdate: ({ editor }) => { contenu.value = html(editor) }
})

// contenu remplacé par le parent (chargement d'un autre texte)
watch(contenu, (valeur) => {
  const editor = editeur.value
  if (!editor || valeur === html(editor)) return
  editor.commands.setContent(valeur, { emitUpdate: false })
  contenu.value = html(editor)
})

const commande = () => editeur.value.chain().focus()

// --- style du paragraphe ---
const styles = computed(() => [
  { libelle: 'Paragraphe', valeur: 0 },
  ...props.niveaux.map((niveau, rang) => ({ libelle: 'Titre ' + (rang + 1), valeur: niveau }))
])

// (la liste garde le focus après un choix : il est rendu à l'éditeur à sa
// fermeture, voir @hide)
const style = computed({
  get () {
    const editor = editeur.value
    if (!editor) return null
    if (editor.isActive('paragraph')) return 0
    return props.niveaux.find((niveau) => editor.isActive('heading', { level: niveau })) ?? null
  },
  set (valeur) {
    if (valeur) commande().setHeading({ level: valeur }).run()
    else commande().setParagraph().run()
  }
})

// --- taille du texte ---
// relative (em) : le texte agrandi suit la taille de son paragraphe ou titre
const tailles = [
  { libelle: 'Petit', valeur: '0.85em' },
  { libelle: 'Normal', valeur: null },
  { libelle: 'Grand', valeur: '1.25em' },
  { libelle: 'Très grand', valeur: '1.5em' },
  { libelle: 'Énorme', valeur: '2em' }
]

const taille = computed({
  get () {
    const editor = editeur.value
    if (!editor) return null
    return editor.getAttributes('textStyle').fontSize ?? null
  },
  set (valeur) {
    if (valeur) commande().setFontSize(valeur).run()
    else commande().unsetFontSize().run()
  }
})

// --- couleur du texte ---
const COULEURS = [
  '#000000', '#4d4d4d', '#808080', '#b3b3b3',
  '#c0392b', '#e74c3c', '#e67e22', '#f39c12',
  '#f1c40f', '#27ae60', '#16a085', '#2ecc71',
  '#2980b9', '#3498db', '#8e44ad', '#d81b60'
]

const choixCouleur = ref(null)

const couleurActuelle = computed(() => editeur.value?.getAttributes('textStyle').color || null)

function appliqueCouleur (couleur) {
  if (couleur) commande().setColor(couleur).run()
  else commande().unsetColor().run()
}

// --- lien ---
const lienOuvert = ref(false)
const adresse = ref('')
// ancres du texte en cours d'édition (enregistré ou non) ; l'une d'elles peut
// être choisie comme cible, à la place d'une adresse
const ancres = ref([])
const ancreChoisie = ref(null)

function ancresDuTexte () {
  const noms = new Set()
  editeur.value.state.doc.descendants((noeud) => {
    if (noeud.type.name === 'ancre' && noeud.attrs.name) noms.add(noeud.attrs.name)
  })
  return [...noms]
}

function ouvreLien () {
  const href = editeur.value.getAttributes('link').href || ''
  ancres.value = ancresDuTexte()
  // le lien repris vise une ancre du texte : elle est présélectionnée
  ancreChoisie.value = ancres.value.find((nom) => href === '#' + nom) ?? null
  adresse.value = ancreChoisie.value ? '' : href
  lienOuvert.value = true
}

function choisitAncre (nom) {
  ancreChoisie.value = nom
  if (nom) adresse.value = ''
}

function appliqueLien () {
  const cible = ancreChoisie.value ? '#' + ancreChoisie.value : adresse.value.trim()
  let href = cible
  lienOuvert.value = false
  if (!href) return retireLien()
  // « www.exemple.fr » : adresse externe saisie sans son protocole
  if (!/^([a-z][a-z0-9+.-]*:|\/|#)/i.test(href)) href = 'https://' + href
  const editor = editeur.value
  if (editor.state.selection.empty && !editor.isActive('link')) {
    // rien de sélectionné : l'adresse elle-même sert de texte au lien
    commande().insertContent({ type: 'text', text: cible, marks: [{ type: 'link', attrs: { href } }] }).run()
    return
  }
  commande().extendMarkRange('link').setLink({ href }).run()
}

function retireLien () {
  lienOuvert.value = false
  commande().extendMarkRange('link').unsetLink().run()
}

// --- fichier joint : image ou vidéo affichée dans le texte, ou lien vers le fichier ---
// Un texte sélectionné est conservé et devient un lien vers le fichier, quel
// que soit son genre. Retourne false si rien n'a pu être inséré (aucun lien
// possible dans un bloc de code).
function insereFichier ({ nom, url }) {
  const { doc, selection: { from, to } } = editeur.value.state
  if (doc.textBetween(from, to)) return commande().setLink({ href: url }).run()
  const genre = genreFichier(nom)
  if (genre === 'image') {
    commande().setImage({ src: url, alt: nom }).run()
  } else if (genre === 'video') {
    commande().insertContent({ type: 'video', attrs: { attributs: { controls: '' }, sources: [{ src: url }] } }).run()
  } else {
    commande().insertContent({ type: 'text', text: nom, marks: [{ type: 'link', attrs: { href: url } }] }).run()
  }
  return true
}

defineExpose({ insereFichier })

// --- image (par son adresse ou téléversée), cadre intégré, ancre, code HTML ---
// Si un élément du même type est sélectionné, la boîte de dialogue le reprend
// et l'insertion le remplace.
const INSERTIONS = {
  image: { titre: 'Image', libelle: 'Adresse de l\'image', exemple: 'https://… ou /static/upload/…' },
  cadre: { titre: 'Vidéo ou cadre intégré', libelle: 'Adresse ou code d\'intégration', exemple: 'https://www.youtube.com/watch?v=… ou <iframe …></iframe>' },
  ancre: { titre: 'Ancre', libelle: 'Nom de l\'ancre', exemple: 'programme' },
  blocHtml: { titre: 'Code HTML', libelle: 'Code HTML', exemple: '<div style="…">…</div>' }
}
const insertion = ref(null)
const saisie = ref('')
const texteAlternatif = ref('')
const nomSelectionne = (type) => editeur.value.state.selection.node?.type.name === type

function ouvreInsertion (type) {
  const attrs = nomSelectionne(type) ? editeur.value.state.selection.node.attrs : {}
  saisie.value = { image: attrs.src, cadre: attrs.attributs?.src, ancre: attrs.name, blocHtml: attrs.contenu }[type] || ''
  texteAlternatif.value = attrs.alt || ''
  erreurEnvoi.value = ''
  insertion.value = type
}

// image choisie sur l'ordinateur : envoyée tout de suite, son adresse remplit
// le champ (l'image n'est insérée qu'à la validation)
const choixImage = ref(null)
const envoiEnCours = ref(false)
const erreurEnvoi = ref('')

async function envoieImage (event) {
  const fichier = event.target.files[0]
  event.target.value = ''
  if (!fichier) return
  envoiEnCours.value = true
  erreurEnvoi.value = ''
  try {
    saisie.value = (await envoieFichier(props.adresseImages, fichier)).url
  } catch (err) {
    erreurEnvoi.value = messageEnvoi(err, { image: true })
  } finally {
    envoiEnCours.value = false
  }
}

// adresse d'une vidéo YouTube (page de la vidéo, lien court ou « shorts »)
// changée en adresse de son lecteur intégrable
function adresseIntegrable (adresse) {
  const youtube = adresse.match(/^(?:https?:\/\/)?(?:www\.|m\.)?(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/)|youtu\.be\/)([\w-]{6,})/i)
  return youtube ? 'https://www.youtube.com/embed/' + youtube[1] : adresse
}

// attributs du cadre : ceux du code d'intégration collé, ou des valeurs
// usuelles autour d'une simple adresse
function attributsCadre (texte) {
  if (/^<iframe[\s>]/i.test(texte)) {
    const cadre = new DOMParser().parseFromString(texte, 'text/html').querySelector('iframe')
    return cadre?.getAttribute('src')
      ? Object.fromEntries([...cadre.attributes].map((a) => [a.name, a.value]))
      : null
  }
  const src = adresseIntegrable(texte)
  // le cadre sélectionné garde ses autres attributs (dimensions…)
  const anciens = nomSelectionne('cadre') ? editeur.value.state.selection.node.attrs.attributs : null
  return anciens
    ? { ...anciens, src }
    : { src, width: '560', height: '315', frameborder: '0', allowfullscreen: '' }
}

// le curseur est placé après le bloc, qui resterait sinon sélectionné (et
// serait remplacé par la frappe suivante), dans un paragraphe ajouté si le bloc
// termine le texte
function insereBloc (bloc) {
  commande()
    .insertContent(bloc)
    .command(({ tr, state }) => {
      const apres = tr.selection.to
      if (!tr.doc.resolve(apres).nodeAfter?.isTextblock) tr.insert(apres, state.schema.nodes.paragraph.create())
      tr.setSelection(TextSelection.create(tr.doc, apres + 1))
      return true
    })
    .run()
}

function appliqueInsertion () {
  const texte = saisie.value.trim()
  const type = insertion.value
  if (!texte || envoiEnCours.value) return
  const echange = type === 'cadre' ? lienEchange(texte, ECHANGE) : null
  if (echange && !echange.video) {
    erreurEnvoi.value = 'Ce lien Échange n\'est visible que par les personnes ayant accès au fichier. ' +
      'Dans Échange, créez un lien de partage public de la vidéo (« Partager » puis « Lien public ») et collez-le ici.'
    return
  }
  if (type === 'image') {
    commande().setImage({ src: texte, alt: texteAlternatif.value.trim() || null }).run()
  } else if (type === 'cadre') {
    // un partage Échange est lu par le lecteur vidéo du navigateur (Échange
    // refuse d'être affiché dans le cadre d'un autre site)
    let bloc
    if (echange) {
      bloc = { type: 'video', attrs: { attributs: { controls: '', preload: 'metadata' }, sources: [{ src: echange.video }] } }
    } else {
      const attributs = attributsCadre(texte)
      if (!attributs) return
      bloc = { type: 'cadre', attrs: { attributs } }
    }
    insereBloc(bloc)
  } else if (type === 'blocHtml') {
    const contenu = htmlNormalise(texte)
    if (!contenu) return
    insereBloc({ type: 'blocHtml', attrs: { contenu } })
  } else {
    // le nom sert dans les liens « #nom » : sans espace
    commande().insertContent({ type: 'ancre', attrs: { name: texte.replace(/\s+/g, '-') } }).run()
  }
  insertion.value = null
}

// --- icône PrimeIcons ou Tabler ---
// (l'icône sélectionnée est reprise par la boîte de dialogue et remplacée)
const iconeOuverte = ref(false)
const iconeChoisie = ref(null)

function ouvreIcone () {
  iconeChoisie.value = nomSelectionne('icone') ? editeur.value.state.selection.node.attrs.classe : null
  iconeOuverte.value = true
}

function insereIcone () {
  if (!iconeChoisie.value) return
  iconeOuverte.value = false
  commande().insertContent({ type: 'icone', attrs: { classe: iconeChoisie.value } }).run()
}

// --- smiley (émoji) : simple caractère inséré dans le texte ---
const EMOJIS = [
  { libelle: 'Visages', liste: '😀 😃 😄 😁 😆 😅 😂 🤣 🙂 😉 😊 😇 🥰 😍 😘 😋 😜 🤪 😎 🤓 🥳 🤩 🤔 🤨 😐 😑 😶 🙄 😏 😬 😌 😴 🤒 🤧 🥶 🥵 😵 🤯 😕 😟 🙁 😮 😲 😳 🥺 😢 😭 😱 😩 😤 😡 🤬 🤗 🤭 🤫 😷' },
  { libelle: 'Gestes', liste: '👍 👎 👌 ✌️ 🤞 🤝 👏 🙌 👐 🙏 💪 👋 👉 👈 👆 👇 ✋ ✍️ 👀 💡 ❤️ 🧡 💛 💚 💙 💜 💔' },
  { libelle: 'Nature', liste: '🌲 🌳 🌿 🍀 🍁 🍂 🌸 🌻 🌼 🍄 🌱 🦋 🐝 🐞 🐦 🦅 🦉 🐺 🦊 🐻 🐗 🦌 🐑 🐄 🐴 🐟 🐸 🐍 ⛰️ 🏔️ 🌄 🏞️ ☀️ ⛅ 🌧️ ⛈️ ❄️ 🌈 💧 🔥' },
  { libelle: 'Objets', liste: '📅 📌 📎 📝 📄 📁 📊 📢 📣 📞 📧 💻 🖨️ 📷 🔍 🔒 🔑 ⏰ ⌛ 🎁 🎉 🎂 ☕ 🍽️ 🚗 🚲 🥾 🎒 🏠 🏢' },
  { libelle: 'Symboles', liste: '✅ ☑️ ✔️ ❌ ❗ ❓ ⚠️ ⛔ 🚫 ℹ️ ⭐ 🌟 ✨ 💯 🆕 🆗 ➡️ ⬅️ ⬆️ ⬇️ ▶️ 🔴 🟠 🟡 🟢 🔵' }
].map(({ libelle, liste }) => ({ libelle, emojis: liste.split(' ') }))

const choixEmoji = ref(null)

function insereEmoji (emoji) {
  choixEmoji.value.hide()
  commande().insertContent(emoji).run()
}

// --- barre d'outils ---
const actif = (...args) => editeur.value.isActive(...args)

const groupes = [
  [
    { titre: 'Annuler', icone: 'pi pi-undo', action: () => commande().undo().run(), inactif: () => !editeur.value.can().undo() },
    { titre: 'Rétablir', icone: 'pi pi-undo retourne', action: () => commande().redo().run(), inactif: () => !editeur.value.can().redo() }
  ],
  [
    { titre: 'Gras', texte: 'G', classe: 'gras', actif: () => actif('bold'), action: () => commande().toggleBold().run() },
    { titre: 'Italique', texte: 'I', classe: 'italique', actif: () => actif('italic'), action: () => commande().toggleItalic().run() },
    { titre: 'Souligné', texte: 'S', classe: 'souligne', actif: () => actif('underline'), action: () => commande().toggleUnderline().run() },
    { titre: 'Barré', texte: 'ab', classe: 'barre', actif: () => actif('strike'), action: () => commande().toggleStrike().run() },
    { titre: 'Couleur du texte', icone: 'pi pi-palette', actif: () => !!couleurActuelle.value, action: (event) => choixCouleur.value.toggle(event) },
    { titre: 'Effacer la mise en forme', icone: 'pi pi-eraser', action: () => commande().unsetAllMarks().run() }
  ],
  [
    { titre: 'Liste à puces', icone: 'pi pi-list', actif: () => actif('bulletList'), action: () => commande().toggleBulletList().run() },
    { titre: 'Liste numérotée', texte: '1.', actif: () => actif('orderedList'), action: () => commande().toggleOrderedList().run() },
    { titre: 'Citation', icone: 'pi pi-comment', actif: () => actif('blockquote'), action: () => commande().toggleBlockquote().run() },
    { titre: 'Bloc de code', icone: 'pi pi-code', actif: () => actif('codeBlock'), action: () => commande().toggleCodeBlock().run() },
    { titre: 'Ligne de séparation', icone: 'pi pi-minus', action: () => commande().setHorizontalRule().run() }
  ],
  [
    { titre: 'Aligner à gauche', icone: 'pi pi-align-left', actif: () => actif({ textAlign: 'left' }), action: () => commande().setTextAlign('left').run() },
    { titre: 'Centrer', icone: 'pi pi-align-center', actif: () => actif({ textAlign: 'center' }), action: () => commande().setTextAlign('center').run() },
    { titre: 'Aligner à droite', icone: 'pi pi-align-right', actif: () => actif({ textAlign: 'right' }), action: () => commande().setTextAlign('right').run() }
  ],
  [
    { titre: 'Lien', icone: 'pi pi-link', actif: () => actif('link'), action: ouvreLien },
    { titre: 'Ancre (cible d\'un lien « #nom »)', icone: 'pi pi-bookmark', actif: () => nomSelectionne('ancre'), action: () => ouvreInsertion('ancre') },
    { titre: 'Insérer une image', icone: 'pi pi-image', actif: () => nomSelectionne('image'), action: () => ouvreInsertion('image') },
    { titre: 'Vidéo (YouTube, Échange) ou cadre intégré', icone: 'pi pi-youtube', actif: () => nomSelectionne('cadre'), action: () => ouvreInsertion('cadre') },
    {
      titre: 'Insérer un tableau',
      icone: 'pi pi-table',
      action: () => commande().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run(),
      inactif: () => actif('table')
    },
    { titre: 'Code HTML', texte: 'HTML', actif: () => nomSelectionne('blocHtml'), action: () => ouvreInsertion('blocHtml') },
    { titre: 'Insérer une icône', icone: 'pi pi-gift', actif: () => nomSelectionne('icone'), action: ouvreIcone },
    { titre: 'Insérer un smiley', icone: 'pi pi-face-smile', action: (event) => choixEmoji.value.toggle(event) }
  ]
]

// proposées seulement quand le curseur est dans un tableau
const outilsTableau = [
  { libelle: 'Ligne', icone: 'pi pi-plus', titre: 'Ajouter une ligne en dessous', action: () => commande().addRowAfter().run() },
  { libelle: 'Colonne', icone: 'pi pi-plus', titre: 'Ajouter une colonne à droite', action: () => commande().addColumnAfter().run() },
  { libelle: 'Ligne', icone: 'pi pi-minus', titre: 'Supprimer la ligne', action: () => commande().deleteRow().run() },
  { libelle: 'Colonne', icone: 'pi pi-minus', titre: 'Supprimer la colonne', action: () => commande().deleteColumn().run() },
  { libelle: 'Ligne de titre', titre: 'Mettre ou retirer la ligne de titre', action: () => commande().toggleHeaderRow().run() },
  { libelle: 'Supprimer le tableau', icone: 'pi pi-trash', titre: 'Supprimer le tableau', action: () => commande().deleteTable().run() }
]
</script>

<template>
  <div v-if="editeur" class="editeur">
    <div class="outils" role="toolbar" aria-label="Mise en forme">
      <Select
        v-model="style"
        :options="styles"
        option-label="libelle"
        option-value="valeur"
        placeholder="Style"
        class="style"
        aria-label="Style du paragraphe"
        @hide="editeur.commands.focus()"
      />
      <Select
        v-model="taille"
        v-tooltip.top="{ value: 'Taille du texte sélectionné', class: 'infobulle-large' }"
        :options="tailles"
        option-label="libelle"
        option-value="valeur"
        placeholder="Normal"
        scroll-height="22rem"
        class="taille"
        aria-label="Taille du texte"
        @hide="editeur.commands.focus()"
      >
        <template #option="{ option }">
          <span :style="{ fontSize: option.valeur || undefined }">{{ option.libelle }}</span>
        </template>
      </Select>
      <div v-for="(groupe, rang) in groupes" :key="rang" class="groupe">
        <Button
          v-for="outil in groupe"
          :key="outil.titre"
          v-tooltip.top="{ value: outil.titre, class: 'infobulle-large' }"
          type="button"
          severity="secondary"
          text
          :icon="outil.icone"
          :label="outil.texte"
          :class="[outil.classe, { actif: outil.actif?.() }]"
          :aria-label="outil.titre"
          :aria-pressed="outil.actif ? outil.actif() : undefined"
          :disabled="outil.inactif?.()"
          @click="outil.action"
        />
      </div>
      <div v-if="editeur.isActive('table')" class="groupe tableau">
        <Button
          v-for="outil in outilsTableau"
          :key="outil.titre"
          v-tooltip.top="{ value: outil.titre, class: 'infobulle-large' }"
          type="button"
          severity="secondary"
          text
          :icon="outil.icone"
          :label="outil.libelle"
          @click="outil.action"
        />
      </div>
    </div>

    <EditorContent :editor="editeur" class="zone" />

    <Dialog v-model:visible="lienOuvert" modal header="Lien" class="dialogue-large">
      <form class="champ" @submit.prevent="appliqueLien">
        <label :for="id + '-lien'">Adresse</label>
        <InputText
          :id="id + '-lien'"
          v-model="adresse"
          placeholder="https://… ou /nom_de_page"
          size="large"
          :disabled="!!ancreChoisie"
          autofocus
          fluid
        />
        <template v-if="ancres.length">
          <label :for="id + '-lien-ancre'">Ou une ancre de cette page</label>
          <Select
            :model-value="ancreChoisie"
            :input-id="id + '-lien-ancre'"
            :options="ancres"
            placeholder="Choisir une ancre"
            size="large"
            show-clear
            fluid
            @update:model-value="choisitAncre"
          />
        </template>
      </form>
      <template #footer>
        <Button v-if="editeur.isActive('link')" type="button" severity="secondary" text size="large" label="Retirer le lien" @click="retireLien" />
        <Button type="button" label="Appliquer" icon="pi pi-check" size="large" @click="appliqueLien" />
      </template>
    </Dialog>

    <Popover ref="choixCouleur" @hide="editeur.commands.focus()">
      <div class="couleurs">
        <div class="grille">
          <button
            v-for="couleur in COULEURS"
            :key="couleur"
            type="button"
            :style="{ backgroundColor: couleur }"
            :class="{ choisie: couleur === couleurActuelle }"
            :aria-label="'Couleur ' + couleur"
            @click="appliqueCouleur(couleur)"
          />
        </div>
        <label class="libre">
          Autre couleur
          <input type="color" :value="couleurActuelle || '#000000'" @input="appliqueCouleur($event.target.value)">
        </label>
        <Button type="button" severity="secondary" text size="small" label="Couleur par défaut" @click="appliqueCouleur(null); choixCouleur.hide()" />
      </div>
    </Popover>

    <Popover ref="choixEmoji">
      <div class="emojis">
        <section v-for="categorie in EMOJIS" :key="categorie.libelle">
          <h3>{{ categorie.libelle }}</h3>
          <div class="grille">
            <button
              v-for="emoji in categorie.emojis"
              :key="emoji"
              type="button"
              :aria-label="'Insérer ' + emoji"
              @click="insereEmoji(emoji)"
            >
              {{ emoji }}
            </button>
          </div>
        </section>
      </div>
    </Popover>

    <Dialog v-model:visible="iconeOuverte" modal header="Icône" class="dialogue-large">
      <form class="champ" @submit.prevent="insereIcone">
        <label :for="id + '-icone'">Icône (recherche par son nom anglais)</label>
        <ChoixIcone :input-id="id + '-icone'" v-model="iconeChoisie" class="choix-icone-editeur" />
        <p v-if="iconeChoisie" class="apercu-icone">
          Aperçu : <i :class="iconeChoisie" aria-hidden="true" /> dans le texte
        </p>
      </form>
      <template #footer>
        <Button type="button" label="Insérer" icon="pi pi-check" size="large" :disabled="!iconeChoisie" @click="insereIcone" />
      </template>
    </Dialog>

    <Dialog
      :visible="!!insertion"
      modal
      :header="INSERTIONS[insertion]?.titre"
      class="dialogue-large"
      @update:visible="insertion = null"
    >
      <form v-if="insertion" class="champ" @submit.prevent="appliqueInsertion">
        <label :for="id + '-insertion'">{{ INSERTIONS[insertion].libelle }}</label>
        <Textarea
          v-if="insertion === 'blocHtml'"
          :id="id + '-insertion'"
          v-model="saisie"
          :placeholder="INSERTIONS[insertion].exemple"
          class="code-html"
          rows="12"
          spellcheck="false"
          autofocus
          fluid
        />
        <InputText
          v-else
          :id="id + '-insertion'"
          v-model="saisie"
          :placeholder="INSERTIONS[insertion].exemple"
          size="large"
          autofocus
          fluid
        />
        <template v-if="insertion === 'image'">
          <div v-if="adresseImages" class="envoi">
            <Button
              type="button"
              severity="secondary"
              outlined
              label="Choisir sur l'ordinateur"
              icon="pi pi-upload"
              :loading="envoiEnCours"
              @click="choixImage.click()"
            />
            <input ref="choixImage" type="file" accept="image/*" hidden @change="envoieImage">
          </div>
          <Message v-if="erreurEnvoi" severity="error" :closable="false">{{ erreurEnvoi }}</Message>
          <img v-if="saisie.trim()" :src="saisie.trim()" alt="" class="apercu">
          <label :for="id + '-alt'">Description (lue à la place de l'image)</label>
          <InputText :id="id + '-alt'" v-model="texteAlternatif" size="large" fluid />
        </template>
        <div v-else-if="insertion === 'cadre'" class="explication">
          <p v-if="ECHANGE">
            Pour une vidéo déposée sur Échange, collez son lien de partage public
            (« Partager » puis « Lien public », de la forme {{ ECHANGE }}/s/…).
          </p>
          <Message v-if="erreurEnvoi" severity="error" :closable="false">{{ erreurEnvoi }}</Message>
        </div>
        <div v-else-if="insertion === 'blocHtml'" class="explication">
          <p>
            Le code est affiché tel quel dans le texte. Les scripts ne sont pas exécutés,
            et une balise <code>&lt;style&gt;</code> s'appliquerait à tout le site.
          </p>
          <p>Pour le modifier ensuite, cliquez sur le bloc puis sur le bouton « HTML ».</p>
        </div>
        <div v-else-if="insertion === 'ancre'" class="explication">
          <p>
            Une ancre est un repère invisible sur la page, placé à l'endroit du curseur.
            Un lien peut y mener directement, par exemple depuis un sommaire en haut de page.
          </p>
          <p>Pour créer ce lien :</p>
          <ol>
            <li>insérez l'ancre ;</li>
            <li>sélectionnez le texte qui doit servir de lien ;</li>
            <li>
              cliquez sur le bouton <i class="pi pi-link" aria-hidden="true" /> « Lien » et choisissez
              <code>{{ saisie.trim().replace(/\s+/g, '-') || 'nom' }}</code> dans la liste des ancres.
            </li>
          </ol>
          <p class="ailleurs">
            Depuis une autre page, l'adresse du lien est
            <code>/nom_de_page#{{ saisie.trim().replace(/\s+/g, '-') || 'nom' }}</code>.
          </p>
        </div>
        <!-- validation par Entrée depuis n'importe quel champ -->
        <button type="submit" hidden />
      </form>
      <template #footer>
        <Button
          type="button"
          label="Insérer"
          icon="pi pi-check"
          size="large"
          :disabled="!saisie.trim() || envoiEnCours"
          @click="appliqueInsertion"
        />
      </template>
    </Dialog>
  </div>
</template>

<style scoped>
.editeur {
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
}

.editeur:focus-within {
  border-color: var(--p-primary-color);
}

/* la barre reste visible sous le menu quand le texte est long */
.outils {
  position: sticky;
  top: var(--hauteur-menu);
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem 0.3rem;
  align-items: center;
  padding: 0.3rem 0.4rem;
  border-bottom: 1px solid var(--p-content-border-color);
  border-radius: 6px 6px 0 0;
  background-color: var(--p-surface-50);
}

.groupe {
  display: flex;
  gap: 0;
  align-items: center;
  padding-left: 0.3rem;
  border-left: 1px solid var(--p-content-border-color);
}

.groupe.tableau {
  flex-basis: 100%;
  padding-left: 0;
  border-left: 0;
}

.style {
  width: 10.5rem;
}

.taille {
  width: 8.5rem;
}

/* boutons resserrés pour que la barre tienne sur une ligne, icônes gardées
   assez grandes pour rester lisibles */
.outils .p-button {
  min-width: 2.1rem;
  padding: 0.3rem 0.35rem;
  color: var(--p-text-color);
  font-size: 1rem;
}

.outils .p-button :deep(.p-button-icon) {
  font-size: 1.1rem;
}

.outils .p-button.actif {
  background-color: var(--p-primary-100);
}

.gras { font-weight: 700; }
.italique { font-style: italic; font-family: Georgia, serif; }
.souligne { text-decoration: underline; }
.barre { text-decoration: line-through; }

.outils :deep(.retourne) {
  transform: scaleX(-1);
}

.zone :deep(.tiptap) {
  min-height: 22em;
  padding: 0.5rem 1.5rem;
  outline: none;
}

.zone :deep(.tiptap > :first-child) {
  margin-top: 0.6em;
}

/* cellules sélectionnées à la souris */
.zone :deep(.selectedCell) {
  background-color: var(--p-primary-50);
}

/* vidéo ou cadre intégré : le pourtour sert à sélectionner le bloc */
.zone :deep(.bloc-integre) {
  width: fit-content;
  max-width: 100%;
  margin: 1em 0;
  padding: 0.4rem;
  border: 1px dashed var(--p-content-border-color);
  border-radius: 6px;
  line-height: 0;
  cursor: pointer;
}

.zone :deep(.bloc-integre) {
  position: relative;
}

.zone :deep(.poignee-bloc) {
  position: absolute;
  right: -6px;
  bottom: -6px;
  width: 14px;
  height: 14px;
  background-color: var(--p-primary-color);
  border: 2px solid #fff;
  border-radius: 3px;
  cursor: nwse-resize;
  touch-action: none;
}

/* image : poignées d'angle, visibles au survol et quand elle est sélectionnée */
.zone :deep([data-resize-handle]) {
  display: none;
  width: 12px;
  height: 12px;
  background-color: var(--p-primary-color);
  border: 2px solid #fff;
  border-radius: 3px;
  z-index: 2;
}

.zone :deep([data-resize-container]:hover [data-resize-handle]),
.zone :deep([data-resize-container].ProseMirror-selectednode [data-resize-handle]),
.zone :deep([data-resize-state='true'] [data-resize-handle]) {
  display: block;
}

.zone :deep([data-resize-handle='top-left']) { cursor: nwse-resize; transform: translate(-50%, -50%); }
.zone :deep([data-resize-handle='bottom-right']) { cursor: nwse-resize; transform: translate(50%, 50%); }
.zone :deep([data-resize-handle='top-right']) { cursor: nesw-resize; transform: translate(50%, -50%); }
.zone :deep([data-resize-handle='bottom-left']) { cursor: nesw-resize; transform: translate(-50%, 50%); }

/* tableau : bord des colonnes à tirer */
.zone :deep(.tiptap .tableWrapper) {
  overflow-x: auto;
}

.zone :deep(.tiptap td),
.zone :deep(.tiptap th) {
  position: relative;
}

.zone :deep(.column-resize-handle) {
  position: absolute;
  top: 0;
  right: -2px;
  bottom: -2px;
  width: 4px;
  background-color: var(--p-primary-color);
  pointer-events: none;
}

.zone :deep(.tiptap.resize-cursor) {
  cursor: col-resize;
}

.zone :deep(.bloc-integre.ProseMirror-selectednode),
.zone :deep(i.ProseMirror-selectednode),
.zone :deep(a[name].ProseMirror-selectednode) {
  outline: 2px solid var(--p-primary-color);
}

/* ancre : invisible sur la page, signalée dans l'éditeur par son nom */
.zone :deep(a[name])::before {
  content: '⚓ ' attr(name);
  padding: 0.05em 0.4em;
  border-radius: 4px;
  background-color: var(--p-surface-100);
  color: var(--p-text-muted-color);
  font-size: 0.8rem;
  font-weight: 400;
}

/* code HTML : le pourtour et le contenu sélectionnent le bloc */
.zone :deep(.bloc-html) {
  margin: 1em 0;
  padding: 0.4rem;
  border: 1px dashed var(--p-content-border-color);
  border-radius: 6px;
  white-space: normal;
  overflow: auto;
  cursor: pointer;
}

.zone :deep(.bloc-html > div) {
  pointer-events: none;
}

.zone :deep(.bloc-html.ProseMirror-selectednode) {
  outline: 2px solid var(--p-primary-color);
}

.code-html {
  font-family: monospace;
  font-size: 0.95rem;
}

.champ .choix-icone-editeur {
  width: 100%;
}

/* mode d'emploi des ancres */
.explication {
  color: var(--p-text-muted-color);
  font-size: 0.95rem;
}

.explication p {
  margin: 0 0 0.5rem;
}

.explication .ailleurs {
  margin: 0.5rem 0 0;
}

.explication ol {
  margin: 0;
  padding-left: 1.4rem;
}

.apercu-icone {
  margin: 0;
  font-size: 1.2rem;
}

/* choix de la couleur du texte */
.couleurs {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 12rem;
}

.couleurs .grille {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.3rem;
}

.couleurs .grille button {
  aspect-ratio: 1;
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
  cursor: pointer;
}

.couleurs .grille button.choisie,
.couleurs .grille button:hover,
.couleurs .grille button:focus-visible {
  outline: 2px solid var(--p-primary-color);
  outline-offset: 1px;
}

.couleurs .libre {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.9rem;
}

/* choix d'un smiley */
.emojis {
  width: min(24rem, 85vw);
  max-height: 22rem;
  overflow-y: auto;
}

.emojis h3 {
  margin: 0.4rem 0 0.2rem;
  color: var(--p-text-muted-color);
  font-size: 0.85rem;
  font-weight: 600;
}

.emojis .grille {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(2.3rem, 1fr));
}

.emojis button {
  padding: 0.2rem;
  border: 0;
  border-radius: 6px;
  background: none;
  font-size: 1.4rem;
  line-height: 1.4;
  cursor: pointer;
}

.emojis button:hover,
.emojis button:focus-visible {
  background-color: var(--p-primary-100);
}

.envoi {
  display: flex;
}

/* aperçu de l'image à insérer */
.apercu {
  align-self: flex-start;
  max-width: 100%;
  max-height: 18rem;
  border: 1px solid var(--p-content-border-color);
  border-radius: 4px;
}

.zone :deep(td),
.zone :deep(th) {
  min-width: 3em;
  vertical-align: top;
}
</style>
