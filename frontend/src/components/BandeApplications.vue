<script setup>
import { computed } from 'vue'

import LienMenu from '@/components/LienMenu.vue'
import VignetteApplication from '@/components/VignetteApplication.vue'

// Bande de l'accueil : une liste de liens (ex. « Applications internes »), avec
// l'icône et la description saisies dans l'éditeur de menu.
const props = defineProps({
  // titre de la bande
  titre: { type: String, required: true },
  // icône du titre
  icone: { type: String, default: 'pi pi-th-large' },
  // liens {label, target, open_ext, icone?, description?, notice?, desactive?} ;
  // les liens désactivés ne sont pas affichés
  liens: { type: Array, required: true },
  // aperçu : liens inactifs
  apercu: { type: Boolean, default: false }
})

const actifs = computed(() => props.liens.filter((lien) => !lien.desactive))
</script>

<template>
  <aside v-if="actifs.length" class="applications carte encart print-hidden" :class="{ apercu }">
    <h1><i :class="icone" aria-hidden="true" /> {{ titre }}</h1>
    <ul>
      <!-- toute la ligne mène à l'outil (le lien du titre la recouvre) ; la notice est un lien à part -->
      <li v-for="lien in actifs" :key="lien.label + lien.target" class="application" :title="lien.description || null">
        <VignetteApplication :icone="lien.icone" />
        <span class="texte">
          <LienMenu :lien="lien" :apercu="apercu" class="titre" />
          <span v-if="lien.description || lien.notice" class="description">
            <span v-if="lien.description" class="texte-description">{{ lien.description }}</span>
            <template v-if="lien.notice">
              {{ ' ' }}<component
                :is="apercu ? 'span' : 'a'"
                v-bind="apercu ? {} : { href: lien.notice, target: '_blank', rel: 'noopener' }"
                class="notice"
                :title="'Notice de ' + lien.label"
              >(notice)</component>
            </template>
          </span>
        </span>
      </li>
    </ul>
  </aside>
</template>

<style scoped>
.applications {
  /* les tailles suivent la largeur de la bande (requêtes @container plus bas) */
  container-type: inline-size;
  padding: 1.2rem 0.8rem;
}

h1 {
  margin-left: 0.5rem;
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.application {
  --taille-titre: 1.15rem;
  --taille-titre-survol: 1rem;
  --taille-description: 0.9rem;
  --taille-vignette: 3rem;
  --taille-icone: 1.85rem;

  position: relative;
  display: flex;
  gap: 0.8rem;
  align-items: center;
  padding: 0.35rem 0.5rem;
  border-radius: 8px;
  color: var(--p-text-color);
  text-decoration: none;
  transition: background-color 0.2s;
}

.application:hover,
.application:focus-within {
  background-color: var(--p-surface-100);
}

.application:hover .vignette,
.application:focus-within .vignette {
  background-color: var(--orange-pnc);
  color: #fff;
}

.texte {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.titre {
  color: var(--p-text-color);
  font-weight: 600;
  text-decoration: none;
  transition: font-size 0.2s;
}

.titre:focus-visible {
  outline: 0;
}

/* le lien du titre couvre toute la ligne */
a.titre::after {
  position: absolute;
  inset: 0;
  border-radius: 8px;
  content: '';
}

.application:hover .titre,
.application:focus-within .titre {
  color: var(--p-primary-700);
}

/* au-dessus du lien du titre */
.notice {
  position: relative;
  z-index: 1;
  color: var(--p-primary-700);
  font-weight: 600;
  text-decoration: none;
}

a.notice:hover,
a.notice:focus-visible {
  outline: 0;
  text-decoration: underline;
}

/* deux lignes au plus */
.description {
  display: -webkit-box;
  overflow: hidden;
  color: var(--p-text-muted-color);
  font-size: var(--taille-description);
  line-height: 1.3;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}

/* avec une souris : titre seul, en plus gros et centré ; la description (et
   la notice) n'apparaît qu'au survol ou au focus clavier, le titre remontant et
   reprenant sa taille. La place de la description (deux lignes) reste réservée
   et la hauteur de ligne du titre est fixe : la ligne ne change pas de hauteur.
   Le titre est centré par des marges opposées de la moitié de cette place (pas
   de transform ni de position, qui borneraient le ::after qui couvre la ligne).
   Sur écran tactile, sans survol, tout reste affiché. */
@media (hover: hover) {
  .titre {
    font-size: var(--taille-titre);
    line-height: 1.6rem;
    transition: font-size 0.2s, margin 0.2s;
  }

  /* moitié de la description : 2 lignes × 1.3 × sa taille */
  .titre:not(:only-child) {
    margin: calc(var(--taille-description) * 1.3) 0 calc(var(--taille-description) * -1.3);
  }

  .description {
    min-height: 2.6em;
    visibility: hidden;
    opacity: 0;
    transition: opacity 0.2s, visibility 0.2s;
  }

  .application:hover .titre,
  .application:focus-within .titre {
    margin: 0;
    font-size: var(--taille-titre-survol);
  }

  .application:hover .description,
  .application:focus-within .description {
    visibility: visible;
    opacity: 1;
  }
}

/* bande étroite (fenêtre moyenne) : icônes, titres et descriptions plus petits */
@container (max-width: 20rem) {
  .application {
    --taille-titre: 1.05rem;
    --taille-titre-survol: 0.95rem;
    --taille-description: 0.85rem;
    --taille-vignette: 2.5rem;
    --taille-icone: 1.5rem;

    gap: 0.6rem;
  }
}

@container (max-width: 16rem) {
  h1 {
    font-size: 0.95rem;
  }

  .application {
    --taille-titre: 0.95rem;
    --taille-titre-survol: 0.9rem;
    --taille-description: 0.8rem;
    --taille-vignette: 2.1rem;
    --taille-icone: 1.25rem;

    gap: 0.5rem;
    padding: 0.3rem 0.4rem;
  }
}

/* petit écran : tuiles sous les brèves */
@media (max-width: 900px) {
  ul {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr));
  }
}
</style>
