import { definePreset, palette } from '@primeuix/themes'
import Aura from '@primeuix/themes/aura'

// Thème PrimeVue de l'intranet : Aura avec l'orange du Parc en couleur primaire.
// Le texte des boutons pleins est sombre, le blanc étant peu lisible sur l'orange.
export default definePreset(Aura, {
  semantic: {
    primary: palette('#ef8809'),
    colorScheme: {
      light: {
        primary: {
          color: '{primary.500}',
          contrastColor: '{surface.900}',
          hoverColor: '{primary.400}',
          activeColor: '{primary.600}'
        }
      }
    }
  }
})
