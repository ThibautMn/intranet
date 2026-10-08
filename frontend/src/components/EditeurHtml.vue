<script setup>
import { computed, ref, watch } from 'vue'
import { useEditor, EditorContent } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import TextAlign from '@tiptap/extension-text-align'
import { TableKit } from '@tiptap/extension-table'

import { Ancre, Cadre, ImageTexte, Lien, Video } from '@/core/editeurExtensions'

// Éditeur visuel (Tiptap) : le texte est mis en forme directement, comme dans
// un traitement de texte, et le modèle reçoit le HTML correspondant.
const contenu = defineModel({ type: String, default: '' })

const props = defineProps({
  id: { type: String, default: 'contenu' },
  // identifiant du libellé du champ (le <label> ne peut pas cibler l'éditeur)
  libellePar: { type: String, default: null },
  // niveaux de titre proposés dans la barre d'outils
  niveaux: { type: Array, default: () => [1, 2, 3] }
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
    Ancre,
    TextAlign.configure({ types: ['heading', 'paragraph'] }),
    TableKit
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

// --- lien ---
const lienOuvert = ref(false)
const adresse = ref('')

function ouvreLien () {
  adresse.value = editeur.value.getAttributes('link').href || ''
  lienOuvert.value = true
}

function appliqueLien () {
  let href = adresse.value.trim()
  lienOuvert.value = false
  if (!href) return retireLien()
  // « www.exemple.fr » : adresse externe saisie sans son protocole
  if (!/^([a-z][a-z0-9+.-]*:|\/|#)/i.test(href)) href = 'https://' + href
  const editor = editeur.value
  if (editor.state.selection.empty && !editor.isActive('link')) {
    // rien de sélectionné : l'adresse elle-même sert de texte au lien
    commande().insertContent({ type: 'text', text: adresse.value.trim(), marks: [{ type: 'link', attrs: { href } }] }).run()
    return
  }
  commande().extendMarkRange('link').setLink({ href }).run()
}

function retireLien () {
  lienOuvert.value = false
  commande().extendMarkRange('link').unsetLink().run()
}

// --- fichier joint : image ou vidéo affichée dans le texte, ou lien vers le fichier ---
function insereFichier ({ nom, url }) {
  if (/\.(png|jpe?g|gif|webp|svg)$/i.test(nom)) {
    commande().setImage({ src: url, alt: nom }).run()
  } else if (/\.(mp4|webm|ogv)$/i.test(nom)) {
    commande().insertContent({ type: 'video', attrs: { attributs: { controls: '' }, sources: [{ src: url }] } }).run()
  } else {
    commande().insertContent({ type: 'text', text: nom, marks: [{ type: 'link', attrs: { href: url } }] }).run()
  }
}

defineExpose({ insereFichier })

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
    {
      titre: 'Insérer un tableau',
      icone: 'pi pi-table',
      action: () => commande().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run(),
      inactif: () => actif('table')
    }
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
        size="small"
        class="style"
        aria-label="Style du paragraphe"
        @hide="editeur.commands.focus()"
      />
      <div v-for="(groupe, rang) in groupes" :key="rang" class="groupe">
        <Button
          v-for="outil in groupe"
          :key="outil.titre"
          v-tooltip.top="outil.titre"
          type="button"
          size="small"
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
          v-tooltip.top="outil.titre"
          type="button"
          size="small"
          severity="secondary"
          text
          :icon="outil.icone"
          :label="outil.libelle"
          @click="outil.action"
        />
      </div>
    </div>

    <EditorContent :editor="editeur" class="zone" />

    <Dialog v-model:visible="lienOuvert" modal header="Lien" class="dialogue-lien">
      <form class="champ" @submit.prevent="appliqueLien">
        <label :for="id + '-lien'">Adresse</label>
        <InputText :id="id + '-lien'" v-model="adresse" placeholder="https://… ou /nom_de_page" autofocus fluid />
      </form>
      <template #footer>
        <Button v-if="editeur.isActive('link')" type="button" severity="secondary" text label="Retirer le lien" @click="retireLien" />
        <Button type="button" label="Appliquer" icon="pi pi-check" @click="appliqueLien" />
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
  gap: 0.2rem 0.4rem;
  align-items: center;
  padding: 0.35rem 0.5rem;
  border-bottom: 1px solid var(--p-content-border-color);
  border-radius: 6px 6px 0 0;
  background-color: var(--p-surface-50);
}

.groupe {
  display: flex;
  gap: 0.1rem;
  align-items: center;
  padding-left: 0.4rem;
  border-left: 1px solid var(--p-content-border-color);
}

.groupe.tableau {
  flex-basis: 100%;
  padding-left: 0;
  border-left: 0;
}

.style {
  width: 9.5rem;
}

.outils .p-button {
  min-width: 2.1rem;
  color: var(--p-text-color);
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

.zone :deep(.bloc-integre.ProseMirror-selectednode),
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

.zone :deep(td),
.zone :deep(th) {
  min-width: 3em;
  vertical-align: top;
}
</style>
