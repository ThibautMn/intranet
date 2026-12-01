<script setup>
// Fichiers joints à une page, dans une fenêtre modale ouverte depuis
// l'éditeur : ajout, aperçu, suppression et insertion dans le texte.
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import api, { messageEnvoi } from '@/core/api'
import { useConfirmeSuppression } from '@/core/confirmation'
import { cheminUpload, genreFichier } from '@/core/fichiers'
import { adressePage } from './pages'
import TeleversementFichier from '@/components/TeleversementFichier.vue'

const visible = defineModel('visible', { type: Boolean, default: false })
const fichiers = defineModel('fichiers', { type: Array, required: true })

const props = defineProps({
  slug: { type: String, default: '' },
  // une page pas encore enregistrée ne peut pas recevoir de fichiers
  existe: Boolean
})

// inserer : le fichier à insérer dans le texte (la fenêtre se ferme)
const emit = defineEmits(['inserer'])

const confirmeSuppression = useConfirmeSuppression()
const message = ref('')
const router = useRouter()

// un docx n'est pas affiché par le navigateur : son aperçu passe par la route fichier
function adresseApercu (fichier) {
  const chemin = genreFichier(fichier.nom) === 'docx' && cheminUpload(fichier.url)
  return chemin ? router.resolve('/fichier/' + chemin).href : fichier.url
}

watch(visible, () => { message.value = '' })

function insere (fichier) {
  visible.value = false
  emit('inserer', fichier)
}

function fichierEnvoye (data) {
  message.value = ''
  fichiers.value = [...fichiers.value.filter((f) => f.id !== data.id), data]
    .sort((a, b) => a.nom.localeCompare(b.nom))
}

function echecEnvoi (err) {
  message.value = messageEnvoi(err)
}

function supprime (fichier) {
  confirmeSuppression(
    'Supprimer le fichier',
    `Supprimer le fichier « ${fichier.nom} » ? Les liens vers ce fichier ne fonctionneront plus.`,
    async () => {
      try {
        await api.delete(adressePage(props.slug, '/fichiers/' + fichier.id))
        fichiers.value = fichiers.value.filter((f) => f.id !== fichier.id)
      } catch (err) {
        message.value = "Le fichier n'a pas pu être supprimé."
      }
    }
  )
}
</script>

<template>
  <Dialog v-model:visible="visible" modal header="Fichiers de la page" class="dialogue-large">
    <p v-if="!existe">Enregistrez d'abord la page pour pouvoir y joindre des fichiers.</p>
    <template v-else>
      <TeleversementFichier
        :adresse="adressePage(slug, '/fichiers')"
        @envoye="fichierEnvoye"
        @echec="echecEnvoi"
      />
      <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>
      <ul v-if="fichiers.length" class="fichiers">
        <li v-for="fichier in fichiers" :key="fichier.id">
          <button type="button" class="nom" title="Insérer dans le texte" @click="insere(fichier)">
            {{ fichier.nom }}
          </button>
          <Button
            v-tooltip.top="{ value: 'Insérer dans le texte', class: 'infobulle-large' }"
            icon="pi pi-file-import"
            severity="secondary"
            text
            rounded
            aria-label="Insérer dans le texte"
            @click="insere(fichier)"
          />
          <Button
            v-tooltip.top="{ value: 'Aperçu', class: 'infobulle-large' }"
            as="a"
            :href="adresseApercu(fichier)"
            target="_blank"
            rel="noopener"
            icon="pi pi-eye"
            severity="secondary"
            text
            rounded
            aria-label="Aperçu"
          />
          <Button
            v-tooltip.top="{ value: 'Supprimer', class: 'infobulle-large' }"
            icon="pi pi-trash"
            severity="danger"
            text
            rounded
            aria-label="Supprimer"
            @click="supprime(fichier)"
          />
        </li>
      </ul>
      <p v-else class="discret">Aucun fichier joint.</p>
      <small v-if="fichiers.length" class="discret">
        Le texte sélectionné devient un lien vers le fichier. Sans sélection, l'image ou la vidéo
        est affichée à l'endroit du curseur, sinon un lien portant le nom du fichier.
      </small>
    </template>
  </Dialog>
</template>

<style scoped>
.fichiers {
  margin: 1rem 0;
  padding: 0;
  list-style: none;
}

.fichiers li {
  display: flex;
  gap: 0.3rem;
  align-items: center;
  padding: 0.3rem 0;
  border-bottom: 1px solid var(--p-content-border-color);
}

/* le nom du fichier insère celui-ci : un bouton présenté comme un lien */
.fichiers .nom {
  flex: 1;
  min-width: 0;
  padding: 0;
  border: 0;
  background: none;
  color: var(--p-primary-700);
  font: inherit;
  text-align: left;
  overflow-wrap: anywhere;
  cursor: pointer;
}

.fichiers .nom:hover {
  text-decoration: underline;
}
</style>
