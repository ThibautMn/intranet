<script setup>
// Aperçu d'un document Word (.docx), converti en HTML dans le navigateur par
// docx-preview (chargé à la demande). La mise en page est approchée.
import { onMounted, ref } from 'vue'

import { useChargement } from '@/core/chargement'
import EtatChargement from '@/components/EtatChargement.vue'

const props = defineProps({
  url: { type: String, required: true },
  nom: { type: String, required: true }
})

const cadre = ref(null)
const { etat, charge } = useChargement()

// le document vient d'un utilisateur : il est affiché dans un cadre isolé, où
// aucun script (lien javascript: compris) ne s'exécute, et dont les styles ne
// débordent pas sur le site
async function affiche () {
  const [{ renderAsync }, reponse] = await Promise.all([import('docx-preview'), fetch(props.url)])
  if (!reponse.ok) throw new Error(reponse.statusText)
  const page = cadre.value.contentDocument
  await renderAsync(await reponse.blob(), page.body, page.head, {
    // pas de HTML embarqué dans le document (cadre avec son propre contenu)
    renderAltChunks: false,
    // images et polices en data:, seules permises par la CSP du site
    useBase64URL: true,
    // sauts de page enregistrés par Word
    ignoreLastRenderedPageBreak: false
  })
  for (const lien of page.querySelectorAll('a[href]')) {
    const adresse = lien.getAttribute('href')
    if (adresse.startsWith('#')) {
      // seul, « #ancre » chargerait la page de l'intranet dans le cadre
      lien.setAttribute('href', 'about:blank' + adresse)
    } else if (/^(https?|mailto):/i.test(adresse)) {
      lien.target = '_blank'
      lien.rel = 'noopener'
    } else {
      lien.removeAttribute('href')
    }
  }
}

onMounted(() => charge(affiche))
</script>

<template>
  <!-- le cadre reste dans la page pendant le chargement : le rendu s'y fait -->
  <EtatChargement
    v-if="etat !== 'ok'"
    :etat="etat"
    erreur="Ce document ne peut pas être affiché : téléchargez-le pour l'ouvrir."
    libelle="Préparation de l'aperçu"
  />
  <iframe
    v-show="etat === 'ok'"
    ref="cadre"
    :title="nom"
    sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"
    class="cadre-docx"
  />
</template>

<style scoped>
.cadre-docx {
  display: block;
  width: 100%;
  height: 85vh;
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
}
</style>
